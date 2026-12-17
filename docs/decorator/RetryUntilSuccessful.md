# RetryUntilSuccessful

子が **SUCCESS を返すまで**、最大 `num_attempts` 回試します。

## イメージ

鍵が固いとき、3 回まで回してみるのと同じです。1 回で開けば、そこで終わります。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `num_attempts` | 入力 | int | なし(必須) | 試す回数の上限。`-1` で無限 |

## 動作

| 子の戻り値 | RetryUntilSuccessful の動き |
|---|---|
| SUCCESS | そこで終わって SUCCESS |
| FAILURE | 回数を 1 増やして再挑戦。`num_attempts` に達したら FAILURE |
| RUNNING | RUNNING を返す。次回は同じ回の続きから |
| SKIPPED | SKIPPED を返す |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RetryExample">
    <RetryUntilSuccessful num_attempts="5">
      <PickLock/>
    </RetryUntilSuccessful>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `RetryExample`

## Groot2 で編集する

![Groot2 での RetryUntilSuccessful](../images/decorator/RetryExample.png)

**Models → Decorator → RetryUntilSuccessful** をドラッグし、`num_attempts` に回数を入れます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/decorators/retry_node.cpp` L40–L103](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/decorators/retry_node.cpp#L40-L103)

```cpp
NodeStatus RetryNode::tick()
{
  if(read_parameter_from_ports_)
  {
    if(!getInput(NUM_ATTEMPTS, max_attempts_))
    {
      throw RuntimeError("Missing parameter [", NUM_ATTEMPTS, "] in RetryNode");
    }
  }

  bool do_loop = try_count_ < max_attempts_ || max_attempts_ == -1;
  setStatus(NodeStatus::RUNNING);

  while(do_loop)
  {
    const NodeStatus prev_status = child_node_->status();
    const NodeStatus child_status = child_node_->executeTick();

    switch(child_status)
    {
      case NodeStatus::SUCCESS: {
        try_count_ = 0;
        resetChild();
        return (NodeStatus::SUCCESS);
      }

      case NodeStatus::FAILURE: {
        try_count_++;
        // Refresh max_attempts_ in case it changed in one of the child nodes
        getInput(NUM_ATTEMPTS, max_attempts_);
        do_loop = try_count_ < max_attempts_ || max_attempts_ == -1;

        resetChild();

        // Return the execution flow if the child is async,
        // to make this interruptible.
        if(requiresWakeUp() && prev_status == NodeStatus::IDLE && do_loop)
        {
          emitWakeUpSignal();
          return NodeStatus::RUNNING;
        }
      }
      break;

      case NodeStatus::RUNNING: {
        return NodeStatus::RUNNING;
      }

      case NodeStatus::SKIPPED: {
        // to allow it to be skipped again, we must reset the node
        resetChild();
        // the child has been skipped. Slip this too
        return NodeStatus::SKIPPED;
      }

      case NodeStatus::IDLE: {
        throw LogicError("[", name(), "]: A children should not return IDLE");
      }
    }
  }

  try_count_ = 0;
  return NodeStatus::FAILURE;
}
```

## 注意点

- `num_attempts` は「**やり直す**回数」ではなく「**試す**回数」です。`1` だと 1 回しか実行しません。
- `num_attempts="0"` だと、子を一度も tick せずに FAILURE を返します。
- 失敗するたびに `num_attempts` を読み直すので、子の中で値を変えると上限を途中で変えられます。
- 間隔を空けずに再挑戦します。間を空けたいときは子を [Delay](Delay.md) で包みます。

## 発展

- 1 回の成功率が $p$ で、各回が独立なら、 $n$ 回以内に成功する確率は $1-(1-p)^n$ です。 $p=0.7$ 、 $n=3$ で約 97 % です。
- **独立でない失敗には効きません。** 鍵がかかったドアは、何度押しても開きません。やり直すたびに何かを変えます(位置を少しずらす、別の鍵を使う)。
- 最悪の時間は「1 回の時間 × 回数」です。`Timeout` 5 秒を 3 回なら 15 秒です。
- 通信のやり直しでは、待ち時間を少しずつ延ばす方法(指数バックオフ)がよく使われます。
