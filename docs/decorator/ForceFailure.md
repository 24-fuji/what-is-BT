# ForceFailure

子が完了したら、結果によらず **FAILURE** を返します。「後始末はするが、失敗は親に伝えたい」ときに使います。

## イメージ

「片付けはしたけれど、本来の仕事はできなかった」と正直に伝えるための部品です。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | ForceFailure の戻り値 |
|---|---|
| SUCCESS / FAILURE | FAILURE |
| RUNNING | RUNNING |
| SKIPPED | SKIPPED |

## XML で書く

移動に失敗したらメッセージを出し、失敗として親に返します。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ForceFailureExample">
    <Fallback>
      <GoTo goal="{target}"/>
      <ForceFailure>
        <SaySomething message="到達できませんでした"/>
      </ForceFailure>
    </Fallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `ForceFailureExample`

## Groot2 で編集する

![Groot2 での ForceFailure](../images/decorator/ForceFailureExample.png)

**Models → Decorator → ForceFailure** をドラッグし、失敗時に行う処理を下につなぎます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/decorators/force_failure_node.h` L40–L54](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/decorators/force_failure_node.h#L40-L54)

```cpp
inline NodeStatus ForceFailureNode::tick()
{
  setStatus(NodeStatus::RUNNING);

  const NodeStatus child_status = child_node_->executeTick();

  if(isStatusCompleted(child_status))
  {
    resetChild();
    return NodeStatus::FAILURE;
  }

  // RUNNING or skipping
  return child_status;
}
```

## 注意点

- 4.9.0 以降なら、上の例と同じことを [TryCatch](../control/TryCatch.md) でも書けます。

## 発展

- Fallback の中に置くと、「何かをしてから次の案へ進む」が書けます。
- 包む範囲を広げすぎると、本当の成功まで失敗になります。後始末の部分だけを包みます。
