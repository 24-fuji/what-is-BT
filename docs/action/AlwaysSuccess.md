# AlwaysSuccess

何もせずに **SUCCESS** を返します。

## イメージ

何もしないで「できました」と答えるノードです。ツリーの空き地を埋めるのに使います。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.0 以降 | あり |

ポートはありません。

## 使いどころ

- Fallback の最後に置き、「全部失敗しても失敗扱いにしない」ようにする。
- `Switch` や `IfThenElse` で「何もしない」分岐を埋める。
- まだ作っていないノードの仮置きにする。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="AlwaysSuccessExample">
    <Fallback>
      <PickLock/>
      <AlwaysSuccess name="ignore_failure"/>
    </Fallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `AlwaysSuccessExample`

## Groot2 で編集する

![Groot2 での AlwaysSuccess](../images/action/AlwaysSuccessExample.png)

**Models → Action → AlwaysSuccess** をドラッグします。`name` を付けておくと、何のために置いたかが分かります。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/actions/always_success_node.h` L31–L34](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/actions/always_success_node.h#L31-L34)

```cpp
virtual BT::NodeStatus tick() override
{
  return NodeStatus::SUCCESS;
}
```

## 注意点

- 1 つのノードの失敗を無視したいだけなら、[ForceSuccess](../decorator/ForceSuccess.md) のほうが意図が伝わります。

## 発展

- 足し算の 0、掛け算の 1 のような**単位元**です。`Sequence(A, AlwaysSuccess)` の結果は `A` と同じです。Fallback の単位元は [AlwaysFailure](AlwaysFailure.md) です。
