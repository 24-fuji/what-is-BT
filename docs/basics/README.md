# Behavior Tree の基本

Behavior Tree (BT) は、「何を、いつ、どの条件で行うか」を木の形で表す方法です。ロボットやゲーム AI の行動の切り替えに使います。

料理にたとえると、材料を切る、炒めるといった**技術**ではなく、「次に何をするか、失敗したらどうするか」という**段取り**を書く道具です。

## この章の読み方

| 順 | ページ | 内容 | 難しさ |
|---|---|---|---|
| 0 | [はじめての人のための前提知識](prerequisites.md) | 関数、クラス、XML などの言葉。内部コードの読み方 | 入門 |
| 1 | このページ | 木の動き方のあらまし | 入門 |
| 2 | [考え方と設計の基本](concepts.md) | **全部のノードに共通する考え方**、組み立て方、よくある失敗、練習問題 | 入門〜中級 |
| 3 | [XML の書き方](xml-format.md) | ファイルの書き方 | 入門 |
| 4 | [ポートと Blackboard](ports-and-blackboard.md) | ノード間のデータの受け渡し | 中級 |
| 5 | [制御理論から見た Behavior Tree](theory.md) | 収束、安全、チャタリング、他の方法との比較 | 発展 |

## 例: ドアを通る

![ドアを通るツリー](../images/tutorial/CrossDoor.png)

「ドアが閉まっていなければ通る。閉まっていれば開けてから通る」というツリーです。`DoorClosed` は別に定義したツリー ([SubTree](../subtree/README.md)) で、中身は次のとおりです。

![DoorClosed の中身](../images/tutorial/DoorClosed.png)

「開けてみる → だめなら鍵を 5 回まで試す → それでもだめなら壊す」の順に試します。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="CrossDoor">
    <Sequence>
      <Fallback>
        <Inverter>
          <IsDoorClosed/>
        </Inverter>
        <SubTree ID="DoorClosed"/>
      </Fallback>
      <PassThroughDoor/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/tutorial.xml`](../../examples/tutorial.xml) の `CrossDoor`

## tick

ツリーは **tick** という信号で動きます。「今、何をすべき?」という問いかけと考えてください。tick は根 (Root) から入り、親が子へ順に渡します。tick を受けたノードは仕事をして、**状態**を親へ返します。

| 状態 | 意味 |
|---|---|
| `SUCCESS` | 成功した |
| `FAILURE` | 失敗した、または条件が偽だった |
| `RUNNING` | まだ終わっていない。次の tick で続ける |
| `SKIPPED` | 条件を満たさず、実行されなかった(4.x で追加) |
| `IDLE` | まだ実行されていない。`tick()` から返してはいけない |

例のツリーでドアが閉まっている場合は、次のように進みます。

1. `Sequence` が 1 番目の子 `Fallback` を tick する。
2. `Fallback` が `Inverter` を tick する。`IsDoorClosed` は SUCCESS なので、反転して FAILURE。
3. `Fallback` は次の子 `DoorClosed` を試す。中で `OpenDoor` が成功すれば SUCCESS。
4. `Sequence` は次の子 `PassThroughDoor` へ進む。

## ノードの分類

| 分類 | 子の数 | 役割 | 一覧 |
|---|---|---|---|
| Control | 1 以上 | 子を実行する順番を決める | [control](../control/README.md) |
| Decorator | 1 | 子の結果を変える、繰り返すなど | [decorator](../decorator/README.md) |
| Action | 0 | 実際の仕事をする | [action](../action/README.md) |
| Condition | 0 | 条件を調べる。RUNNING は返さない | [condition](../condition/README.md) |
| SubTree | 0 | 別のツリーを呼び出す | [subtree](../subtree/README.md) |

まず覚えるのは [Sequence](../control/Sequence.md)(全部成功するまで順に)と [Fallback](../control/Fallback.md)(どれか成功するまで順に)の 2 つです。

## RUNNING と中断

時間のかかる処理は RUNNING を返し、ツリーに制御を戻します。その間に他の条件を確認し、必要なら実行中のノードを `halt()` で**中断**できます。この仕組みを「リアクティブ」と呼びます。

**BehaviorTree.CPP のツリーは 1 つのスレッドで動きます**。ノードの `tick()` が戻らない間は、ツリー全体が止まります。同時に進んでいるように見える [Parallel](../control/Parallel.md) も、1 回の tick で子を順番に呼んでいるだけです。

## 内部コード: 1 回の tick で起きること

ここは飛ばしても構いません。読み方は[「内部コード」の読み方](prerequisites.md#内部コードの読み方)で説明しています。

全部のノードは `executeTick()` を通って実行されます。

出典: [`src/tree_node.cpp` L73–L159](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/tree_node.cpp#L73-L159)

```cpp
NodeStatus TreeNode::executeTick()
{
  auto new_status = _p->status;
  PreTickCallback pre_tick;
  PostTickCallback post_tick;
  TickMonitorCallback monitor_tick;
  {
    const std::scoped_lock lk(_p->callback_injection_mutex);
    pre_tick = _p->pre_tick_callback;
    post_tick = _p->post_tick_callback;
    monitor_tick = _p->tick_monitor_callback;
  }

  // a pre-condition may return the new status.
  // In this case it override the actual tick()
  if(auto precond = checkPreConditions())
  {
    new_status = precond.value();
  }
  else
  {
    // injected pre-callback
    bool substituted = false;
    if(pre_tick && !isStatusCompleted(_p->status))
    {
      auto override_status = pre_tick(*this);
      if(isStatusCompleted(override_status))
      {
        // don't execute the actual tick()
        substituted = true;
        new_status = override_status;
      }
    }

    // Call the ACTUAL tick
    if(!substituted)
    {
      using namespace std::chrono;
      // Use atomic_thread_fence to prevent compiler reordering of time measurements.
      // See issue #861 for details.
      const auto t1 = steady_clock::now();
      std::atomic_thread_fence(std::memory_order_seq_cst);
      try
      {
        new_status = tick();
      }
      catch(const NodeExecutionError&)
      {
        // Already wrapped by a child node, re-throw as-is to preserve original info
        throw;
      }
      catch(const std::exception& ex)
      {
        // Wrap the exception with this node's context
        throw NodeExecutionError({ name(), fullPath(), registrationName() }, ex.what());
      }
      std::atomic_thread_fence(std::memory_order_seq_cst);
      const auto t2 = steady_clock::now();
      if(monitor_tick)
      {
        monitor_tick(*this, new_status, duration_cast<microseconds>(t2 - t1));
      }
    }
  }

  // injected post callback
  if(isStatusCompleted(new_status))
  {
    checkPostConditions(new_status);
  }

  if(post_tick)
  {
    auto override_status = post_tick(*this, new_status);
    if(isStatusCompleted(override_status))
    {
      new_status = override_status;
    }
  }

  // preserve the IDLE state if skipped, but communicate SKIPPED to parent
  if(new_status != NodeStatus::SKIPPED)
  {
    setStatus(new_status);
  }
  return new_status;
}
```

順番は次のとおりです。

1. [事前条件](../scripting/pre-post-conditions.md)を調べる。ここで状態が決まれば `tick()` は呼ばない。
2. `tick()` を呼ぶ。例外が出たら、ノードの名前とパスを付けて投げ直す。
3. SUCCESS か FAILURE なら事後条件のスクリプトを実行する。
4. 状態を保存して親へ返す。SKIPPED のときは保存せず、IDLE のままにする。
