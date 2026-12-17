# Repeat

子が **SUCCESS を返す限り**、`num_cycles` 回まで繰り返します。

## イメージ

腹筋を 3 回する、という指示です。途中で 1 回でも失敗したら、そこで終わります。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `num_cycles` | 入力 | int | なし(必須) | 繰り返す回数。`-1` で無限 |

## 動作

| 子の戻り値 | Repeat の動き |
|---|---|
| SUCCESS | 回数を 1 増やして続ける。`num_cycles` に達したら SUCCESS |
| FAILURE | そこでやめて FAILURE。回数は 0 に戻る |
| RUNNING | RUNNING を返す。次回は同じ回の続きから |
| SKIPPED | SKIPPED を返す。**回数は 0 に戻らない** |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RepeatExample">
    <Repeat num_cycles="3">
      <ClapHands/>
    </Repeat>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `RepeatExample`

## Groot2 で編集する

![Groot2 での Repeat](../images/decorator/RepeatExample.png)

**Models → Decorator → Repeat** をドラッグし、`num_cycles` に回数を入れます。`{count}` のように書けば、Blackboard の値も使えます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/decorators/repeat_node.cpp` L35–L96](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/decorators/repeat_node.cpp#L35-L96)

```cpp
NodeStatus RepeatNode::tick()
{
  if(read_parameter_from_ports_)
  {
    if(!getInput(NUM_CYCLES, num_cycles_))
    {
      throw RuntimeError("Missing parameter [", NUM_CYCLES, "] in RepeatNode");
    }
  }

  bool do_loop = repeat_count_ < num_cycles_ || num_cycles_ == -1;
  setStatus(NodeStatus::RUNNING);

  while(do_loop)
  {
    const NodeStatus prev_status = child_node_->status();
    const NodeStatus child_status = child_node_->executeTick();

    switch(child_status)
    {
      case NodeStatus::SUCCESS: {
        repeat_count_++;
        do_loop = repeat_count_ < num_cycles_ || num_cycles_ == -1;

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

      case NodeStatus::FAILURE: {
        repeat_count_ = 0;
        resetChild();
        return (NodeStatus::FAILURE);
      }

      case NodeStatus::RUNNING: {
        return NodeStatus::RUNNING;
      }

      case NodeStatus::SKIPPED: {
        // to allow it to be skipped again, we must reset the node
        resetChild();
        // the child has been skipped. Skip the decorator too.
        // Don't reset the counter, though !
        return NodeStatus::SKIPPED;
      }
      case NodeStatus::IDLE: {
        throw LogicError("[", name(), "]: A children should not return IDLE");
      }
    }
  }

  repeat_count_ = 0;
  return NodeStatus::SUCCESS;
}
```

## 注意点

- 子が同期ノードのときは、**1 回ごとに RUNNING を返します**(割り込めるようにするため)。`tickExactlyOnce()` では 3 回の繰り返しに 3 tick かかります。`tickWhileRunning()` なら待たずに続きます。
- `num_cycles="0"` だと、子を一度も tick せずに SUCCESS を返します。
- 失敗したときにやり直したいなら [RetryUntilSuccessful](RetryUntilSuccessful.md) です。

## 発展

- 「3 回繰り返せば終わるはず」は、結果を見ない**開ループ**の考え方です。「壁が白くなるまで塗る」のように結果を確かめられるなら、回数ではなく条件で終わるほうが確実です。
- 互いに独立なら、 $N$ 回続けて成功する確率は $p^N$ です。 $p=0.95$ 、 $N=20$ では約 36 % です。
