# AlwaysFailure

何もせずに **FAILURE** を返します。

## イメージ

何もしないで「できませんでした」と答えるノードです。失敗したときの道を試すのに便利です。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.0 以降 | あり |

ポートはありません。

## 使いどころ

- 未実装の部分をわざと失敗させ、Fallback の次の案へ進める。
- 失敗したときの動きを試す。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="AlwaysFailureExample">
    <Fallback>
      <Sequence>
        <SaySomething message="プランAは未実装です"/>
        <AlwaysFailure name="not_implemented"/>
      </Sequence>
      <SaySomething message="プランBを実行します"/>
    </Fallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `AlwaysFailureExample`

## Groot2 で編集する

![Groot2 での AlwaysFailure](../images/action/AlwaysFailureExample.png)

**Models → Action → AlwaysFailure** をドラッグします。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/actions/always_failure_node.h` L31–L34](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/actions/always_failure_node.h#L31-L34)

```cpp
virtual BT::NodeStatus tick() override
{
  return NodeStatus::FAILURE;
}
```

## 発展

- Fallback の**単位元**です。`Fallback(A, AlwaysFailure)` の結果は `A` と同じです。
- わざと失敗させて回復の動きを確かめる方法を、**故障注入**と呼びます。失敗の道は普段通らないので、意識して試験します。XML を変えずに差し替える方法は[テストとモック](../cpp/testing.md)にあります。
