# Finally

1 番目の子(main)を実行した後、**成功しても失敗しても** 2 番目の子(cleanup)を実行します。`try / finally` に当たります。

## イメージ

冷蔵庫を開けたら、目当ての物があってもなくても**必ず閉める**、という約束です。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | ちょうど 2 | **4.11.0 以降** | なし([モデルの追加](../groot2/models.md#内蔵されていないノードのモデル)が必要) |

> 4.11.0 より前の版では `Node not recognized: Finally` というエラーになります。反対に、`Finally` という ID の自作ノードがあるアプリは、4.11 に上げると `ID [Finally] already registered` になるので改名が必要です。

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `halt_timeout_msec` | 入力 | unsigned | `0` | 中断されたとき、cleanup の完了を待つ最大時間(ミリ秒)。10 以下なら 1 回だけ tick する |

## 動作

| main の結果 | cleanup | Finally の戻り値 |
|---|---|---|
| SUCCESS | 実行する | cleanup が成功なら SUCCESS、失敗なら FAILURE |
| FAILURE | 実行する | FAILURE |
| 例外 | 実行する | cleanup の後で同じ例外を投げ直す |
| 最初の tick で SKIPPED | **実行しない** | SKIPPED |
| RUNNING の後に SKIPPED(`_while` など) | 実行する | SKIPPED(cleanup が失敗なら FAILURE) |

Finally 自体が中断(`halt()`)されたときも、main を止めてから cleanup を tick します。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="FinallyExample">
    <Finally halt_timeout_msec="200">
      <Sequence>
        <EnableMotors/>
        <GoTo goal="{target}"/>
      </Sequence>
      <DisableMotors/>
    </Finally>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `FinallyExample`

移動が成功しても失敗しても、途中で止められても、`DisableMotors` が実行されます。

## Groot2 で編集する

![Groot2 での Finally](../images/control/FinallyExample.png)

左が main、右が cleanup です。main に複数の処理を入れるときは、図のように `Sequence` でまとめます。

Groot2 1.7.0 のパレットには入っていません。次のモデルを加えてください。

```xml
<Control ID="Finally" editable="true">
    <input_port name="halt_timeout_msec" type="unsigned int" default="0"/>
</Control>
```

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/finally_node.cpp` L210–L305](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/finally_node.cpp#L210-L305)

```cpp
NodeStatus FinallyNode::tick()
{
  if(children_nodes_.size() != 2)
  {
    throw LogicError("[", name(), "]: Finally requires exactly 2 children");
  }

  if(!isStatusActive(status()))
  {
    in_cleanup_ = false;
    main_started_ = false;
    main_exception_ = nullptr;
  }

  setStatus(NodeStatus::RUNNING);
  tick_thread_.store(std::this_thread::get_id());

  if(!in_cleanup_)
  {
    try
    {
      main_status_ = children_nodes_[0]->executeTick();
    }
    catch(...)
    {
      main_exception_ = std::current_exception();
      haltChildNoThrow(0);
      main_status_ = NodeStatus::FAILURE;
    }

    if(main_status_ == NodeStatus::RUNNING)
    {
      main_started_ = true;
      return NodeStatus::RUNNING;
    }
    if(main_status_ == NodeStatus::IDLE)
    {
      throw LogicError("[", name(), "]: A child should not return IDLE");
    }
    if(main_status_ == NodeStatus::SKIPPED && !main_started_)
    {
      // Main did nothing, so there is nothing to clean up. executeTick() keeps our RUNNING
      // status on SKIPPED, and halt() would run cleanup.
      resetChildren();
      resetStatus();
      return NodeStatus::SKIPPED;
    }
    in_cleanup_ = true;
    main_started_ = false;
  }

  NodeStatus cleanup_status = NodeStatus::IDLE;
  try
  {
    cleanup_status = children_nodes_[1]->executeTick();
  }
  catch(...)
  {
    // As in a finally block, the exception replaces main's outcome and ends this run, so a later
    // halt, such as the one ~Tree() runs, does not retry cleanup.
    // Main finished but was not reset yet. haltChildNoThrow() resets both without throwing, so the
    // cleanup exception is the one that propagates.
    for(size_t i = 0; i < children_nodes_.size(); i++)
    {
      haltChildNoThrow(i);
    }
    in_cleanup_ = false;
    main_exception_ = nullptr;
    resetStatus();
    throw;
  }
  if(cleanup_status == NodeStatus::RUNNING)
  {
    return NodeStatus::RUNNING;
  }

  resetChildren();
  in_cleanup_ = false;
  if(main_exception_)
  {
    // executeTick() keeps our RUNNING status when tick() throws, and halt() would rerun cleanup.
    resetStatus();
    std::rethrow_exception(std::exchange(main_exception_, nullptr));
  }
  if(cleanup_status == NodeStatus::FAILURE)
  {
    return NodeStatus::FAILURE;
  }
  if(main_status_ == NodeStatus::SKIPPED)
  {
    // Main was skipped after it started, e.g. by _while. executeTick() keeps our RUNNING status
    // on SKIPPED, and halt() would rerun cleanup.
    resetStatus();
  }
  return main_status_;
}
```

中断されたときに cleanup を待つ部分は次のとおりです。

出典: [`src/controls/finally_node.cpp` L145–L196](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/finally_node.cpp#L145-L196)

```cpp
void FinallyNode::finishCleanupDuringHalt(bool foreign_thread)
{
  unsigned timeout_msec = kDefaultHaltTimeoutMsec;
  if(auto input = getInput<unsigned>("halt_timeout_msec"))
  {
    timeout_msec = input.value();
  }
  else
  {
    std::cerr << "[" << name() << "]: cannot read halt_timeout_msec (" << input.error()
              << "), using " << kDefaultHaltTimeoutMsec << " ms" << std::endl;
  }
  const auto deadline =
      std::chrono::steady_clock::now() + std::chrono::milliseconds(timeout_msec);
  try
  {
    NodeStatus cleanup_status = children_nodes_[1]->executeTick();
    // Cleanup gets one tick. Keep ticking only if halt_timeout_msec > 0 and this is the thread
    // that ticks the tree, so a halt from a timer or service thread does not block its caller.
    if(timeout_msec > 0 && foreign_thread && cleanup_status == NodeStatus::RUNNING)
    {
      std::cerr << "[" << name()
                << "]: halted from a thread that does not tick this node, cleanup gets a "
                   "single tick instead of halt_timeout_msec"
                << std::endl;
    }
    const bool keep_ticking = timeout_msec > 0 && !foreign_thread;
    while(keep_ticking && cleanup_status == NodeStatus::RUNNING)
    {
      // Start no tick after the deadline, so a tick that blocks cannot extend the wait.
      const auto next_tick = std::chrono::steady_clock::now() + kHaltTickPeriod;
      if(next_tick > deadline)
      {
        std::cerr << "[" << name()
                  << "]: cleanup did not finish within halt_timeout_msec ("
                  << timeout_msec << " ms), halting it unfinished" << std::endl;
        return;
      }
      std::this_thread::sleep_until(next_tick);
      cleanup_status = children_nodes_[1]->executeTick();
    }
    if(cleanup_status == NodeStatus::FAILURE)
    {
      std::cerr << "[" << name() << "]: cleanup returned FAILURE during halt"
                << std::endl;
    }
  }
  catch(...)
  {
    printException(name(), "cleanup threw during halt", std::current_exception());
  }
}
```

## 注意点

- 既定の `halt_timeout_msec="0"` では、中断時の cleanup は **1 回しか tick されません**。cleanup が非同期アクションだと、`onStart()` の直後に `onHalted()` が呼ばれます。cleanup は同期アクションにするか、`halt_timeout_msec` を 10 より大きくします。
- `halt_timeout_msec` の待ち時間中は**ツリー全体が止まります**。短い値にしてください。
- 待つのは、ツリーを tick しているスレッドから中断されたときだけです。`Timeout` や、別スレッドからの `haltTree()` による中断では、cleanup の tick は 1 回です。
- 子の数が 2 でないと、XML の読み込みでエラーになります。

## 発展

- C++ の RAII(デストラクタで必ず片付ける)や、Python の `with` と同じ考え方です。「確保」と「解放」を 1 つのノードにまとめるので、解放を忘れにくくなります。
- 保証されるのは、**プログラムが動いている間だけ**です。電源断や強制終了では実行されません。モーターの停止のような安全に関わる後始末は、指令が途切れたら止まる仕組みを下の層にも用意します。[安全を保つ](../basics/theory.md#4-安全を保つ)
