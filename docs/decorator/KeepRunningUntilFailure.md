# KeepRunningUntilFailure

子が **FAILURE を返すまで**、ずっと RUNNING を返し続けます。

## イメージ

「見張り番」です。異常がない限り、ずっと見張りを続けます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | KeepRunningUntilFailure の戻り値 |
|---|---|
| SUCCESS | RUNNING(次の tick で子を最初から実行) |
| FAILURE | FAILURE |
| RUNNING | RUNNING |
| SKIPPED | RUNNING |

## XML で書く

バッテリーが正常な間は RUNNING を返し続けます。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="KeepRunningUntilFailureExample">
    <KeepRunningUntilFailure>
      <IsBatteryOK/>
    </KeepRunningUntilFailure>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `KeepRunningUntilFailureExample`

## Groot2 で編集する

![Groot2 での KeepRunningUntilFailure](../images/decorator/KeepRunningUntilFailureExample.png)

**Models → Decorator → KeepRunningUntilFailure** をドラッグし、監視したいノードを下につなぎます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/decorators/keep_running_until_failure_node.h` L44–L69](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/decorators/keep_running_until_failure_node.h#L44-L69)

```cpp
inline NodeStatus KeepRunningUntilFailureNode::tick()
{
  setStatus(NodeStatus::RUNNING);

  const NodeStatus child_state = child_node_->executeTick();

  switch(child_state)
  {
    case NodeStatus::FAILURE: {
      resetChild();
      return NodeStatus::FAILURE;
    }
    case NodeStatus::SUCCESS: {
      resetChild();
      return NodeStatus::RUNNING;
    }
    case NodeStatus::RUNNING: {
      return NodeStatus::RUNNING;
    }

    default: {
      // TODO throw?
    }
  }
  return status();
}
```

## 注意点

- **SUCCESS で終わることはありません**。成功で終わりたいときは `Inverter` や `ForceSuccess` で包みます。
- `Repeat num_cycles="-1"` との違いは、次の回をすぐ始めるか、次の tick まで待つかです。KeepRunningUntilFailure は 1 tick に 1 回だけ子を実行します。

## 発展

- 終わりのない仕事(巡回、監視)を表すのに向いています。ロボット全体のツリーの一番上を「成功も失敗もせず、ずっと動き続ける」形にする設計もあります。
- 見張りと仕事を同時に進めるときは、[Parallel](../control/Parallel.md) の `failure_count="1"` と組み合わせます。見張りが失敗すると、仕事も中断されます。1 つの条件だけなら [ReactiveSequence](../control/ReactiveSequence.md) のほうが簡単です。
