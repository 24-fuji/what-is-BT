# Inverter

子の SUCCESS と FAILURE を**逆にします**。

## イメージ

「はい」と「いいえ」を逆にします。「ドアは閉まっているか」を「ドアは閉まって**いない**か」に変えられます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | Inverter の戻り値 |
|---|---|
| SUCCESS | FAILURE |
| FAILURE | SUCCESS |
| RUNNING | RUNNING |
| SKIPPED | SKIPPED |

## XML で書く

「ドアが閉まって**いなければ**通る」の例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="InverterExample">
    <Sequence>
      <Inverter>
        <IsDoorClosed/>
      </Inverter>
      <PassThroughDoor/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `InverterExample`

## Groot2 で編集する

![Groot2 での Inverter](../images/decorator/InverterExample.png)

**Models → Decorator → Inverter** をドラッグし、下に反転したいノードを 1 つつなぎます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/decorators/inverter_node.cpp` L23–L50](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/decorators/inverter_node.cpp#L23-L50)

```cpp
NodeStatus InverterNode::tick()
{
  setStatus(NodeStatus::RUNNING);
  const NodeStatus child_status = child_node_->executeTick();

  switch(child_status)
  {
    case NodeStatus::SUCCESS: {
      resetChild();
      return NodeStatus::FAILURE;
    }

    case NodeStatus::FAILURE: {
      resetChild();
      return NodeStatus::SUCCESS;
    }

    case NodeStatus::RUNNING:
    case NodeStatus::SKIPPED: {
      return child_status;
    }

    case NodeStatus::IDLE: {
      throw LogicError("[", name(), "]: A children should not return IDLE");
    }
  }
  return status();
}
```

## 注意点

- 反転したいのがスクリプトで書ける条件なら、[ScriptCondition](../condition/ScriptCondition.md) で `!door_closed` のように書くほうが短くなります。

## 発展

- 成功の範囲 $S$ と失敗の範囲 $F$ を入れ替える操作です。RUNNING の範囲は変わりません。
- **ド・モルガンの法則**が成り立ちます。`Inverter(Sequence(A, B))` は `Fallback(Inverter(A), Inverter(B))` と同じ結果です。否定が重なって読みにくいツリーは、これで書き直せます。
- 行動(Action)を反転すると、「成功したら失敗」になり、読む人が混乱します。条件にだけ使うのがおすすめです。
