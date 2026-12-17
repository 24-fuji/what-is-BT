# LoopInt / LoopBool / LoopDouble / LoopString

リストの要素を**先頭から 1 つずつ取り出し**、`value` に書き込んで子を実行します。「for each」に当たります。

## イメージ

買い物メモを上から 1 つずつ読み、その品物をかごに入れる、という繰り返しです。`value` が「今読んでいる品物」です。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | LoopDouble・LoopString は 4.2.0、LoopInt・LoopBool は 4.3.5 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `queue` | 入出力 | リスト | なし(必須) | 処理するリスト。`"A;B;C"` のように直接書くか、`{キー}` を指定 |
| `value` | 出力 | T | — | 取り出した要素の書き込み先 |
| `if_empty` | 入力 | NodeStatus | `SUCCESS` | リストが空のときに返す値 |

`{キー}` に入れられるのは、`SharedQueue<T>`(`std::shared_ptr<std::deque<T>>`)、`std::vector<T>`、`;` 区切りの文字列のどれかです。

## 動作

| 状況 | 動き |
|---|---|
| 要素がある | 1 つ取り出して子を実行し、完了したら RUNNING を返す |
| 子が FAILURE | 残りを処理せずに FAILURE |
| 子が RUNNING | RUNNING を返す。次回は同じ要素の続きから |
| 要素がなくなった、または最初から空 | `if_empty` の値を返す |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="LoopExample">
    <LoopString queue="A;B;C" value="{waypoint}" if_empty="SUCCESS">
      <GoTo goal="{waypoint}"/>
    </LoopString>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `LoopExample`

## Groot2 で編集する

![Groot2 での LoopString](../images/decorator/LoopExample.png)

**Models → Decorator** から要素の型に合うものを選びます。`value` には `{waypoint}` のように波括弧付きで書き込み先を指定し、子のポートでも同じ `{waypoint}` を読みます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/decorators/loop_node.h` L56–L146](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/decorators/loop_node.h#L56-L146)

```cpp
NodeStatus tick() override
{
  bool popped = false;
  if(status() == NodeStatus::IDLE)
  {
    child_running_ = false;
    current_queue_.reset();

    // special case: the port contains a string that was converted to SharedQueue<T>
    if(static_queue_)
    {
      current_queue_ = std::make_shared<std::deque<T>>();
      *current_queue_ = *static_queue_;
    }
  }

  // Pop value from queue, if the child is not RUNNING
  if(!child_running_)
  {
    // if the port is static, any_ref is empty, otherwise it will keep access to
    // port locked for thread-safety
    AnyPtrLocked any_ref =
        static_queue_ ? AnyPtrLocked() : getLockedPortContent("queue");
    if(any_ref)
    {
      // Try SharedQueue<T> first, then fall back to std::vector<T>.
      // This allows upstream nodes that output vector<T> to be used
      // directly with LoopNode without manual conversion. Issue #969.
      auto queue_result = any_ref.get()->tryCast<SharedQueue<T>>();
      if(queue_result)
      {
        current_queue_ = queue_result.value();
      }
      else if(!current_queue_)
      {
        // Only convert on first read; after that, use the
        // already-converted current_queue_ (which gets popped).
        auto vec_result = any_ref.get()->tryCast<std::vector<T>>();
        if(vec_result)
        {
          // Accept std::vector<T> from upstream nodes. Issue #969.
          const auto& vec = vec_result.value();
          current_queue_ = std::make_shared<std::deque<T>>(vec.begin(), vec.end());
        }
        else if(any_ref.get()->isString())
        {
          // Accept string values (e.g. from subtree remapping). Issue #1065.
          auto str = any_ref.get()->cast<std::string>();
          current_queue_ = convertFromString<SharedQueue<T>>(str);
        }
        else
        {
          throw RuntimeError("LoopNode: port 'queue' must contain either "
                             "SharedQueue<T>, std::vector<T>, or a string");
        }
      }
    }

    if(current_queue_ && !current_queue_->empty())
    {
      auto value = std::move(current_queue_->front());
      current_queue_->pop_front();
      popped = true;
      setOutput("value", value);
    }
  }

  if(!popped && !child_running_)
  {
    return getInput<NodeStatus>("if_empty").value();
  }

  if(status() == NodeStatus::IDLE)
  {
    setStatus(NodeStatus::RUNNING);
  }

  NodeStatus child_state = child_node_->executeTick();
  child_running_ = (child_state == NodeStatus::RUNNING);

  if(isStatusCompleted(child_state))
  {
    resetChild();
  }

  if(child_state == NodeStatus::FAILURE)
  {
    return NodeStatus::FAILURE;
  }
  return NodeStatus::RUNNING;
}
```

## 注意点

- **`if_empty` は、全要素を処理し終えたときにも返されます**。`if_empty="FAILURE"` にすると、全部成功しても最後は必ず FAILURE になります(4.9.0 で実行して確認)。
- `SharedQueue<T>` を渡すと元のリストから要素が取り除かれるため、2 回目の実行では空になっています。`std::vector<T>` と文字列は元の値が残ります(4.9.0 以前では、`std::vector<T>` でも 2 回目が空になります)。
- 1 要素に 1 tick かかります。しかも [Repeat](Repeat.md) と違って次の tick を急がせないため、`tickWhileRunning()` では要素ごとに待ち時間(既定 10 ms)が入ります。
- 自作の型を使うには、自分で登録します。

  ```cpp
  factory.registerNodeType<BT::LoopNode<Pose2D>>("LoopPose");
  ```

## 発展

- 1 つ失敗しても残りを続けたいときは、子を [ForceSuccess](ForceSuccess.md) で包みます。どれが失敗したかは、別に記録します。
- 並んだ順に処理するだけで、**よい順番は考えません**。巡回する場所の順番を最適にするのは、巡回セールスマン問題のような計画の仕事です。計画を先に行い、結果のリストを渡します。
