# ScriptCondition

[スクリプト](../scripting/README.md)を評価し、真なら SUCCESS、偽なら FAILURE を返します。

## イメージ

「電池は 20 より多い?」のような質問を、C++ を書かずに XML へ直接書けるノードです。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Condition | 0 | 4.3.1 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `code` | 入力 | string | なし(必須) | 真偽値になるスクリプト |

## XML で書く

移動中も毎 tick バッテリーを確認する例です。XML では `>` を `&gt;` と書きます。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ScriptConditionExample">
    <ReactiveSequence>
      <ScriptCondition name="battery_ok" code="battery_level &gt; 20"/>
      <GoTo goal="{target}"/>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/condition.xml`](../../examples/condition.xml) の `ScriptConditionExample`

よく使う条件の例です。

| 条件 | `code` の書き方(XML) |
|---|---|
| 範囲内 | `x &gt; 0 &amp;&amp; x &lt; 10` |
| 文字列の比較 | `state == 'READY'` |
| 否定 | `!door_closed` |

## Groot2 で編集する

![Groot2 での ScriptCondition](../images/condition/ScriptConditionExample.png)

**Models → Condition → ScriptCondition** をドラッグし、`code` の欄に条件を書きます。Groot2 の欄では `&gt;` ではなく `>` と書きます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/actions/script_condition.h` L42–L49](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/actions/script_condition.h#L42-L49)

```cpp
virtual BT::NodeStatus tick() override
{
  loadExecutor();

  Ast::Environment env = { config().blackboard, config().enums };
  auto result = _executor(env);
  return (result.cast<bool>()) ? NodeStatus::SUCCESS : NodeStatus::FAILURE;
}
```

## 注意点

- 存在しない変数を参照すると、FAILURE ではなく**例外**になります。先に `Script` で初期値を入れておきます。
- `battery = 20` のように `=` を 1 つだけ書くと、**代入**になります。比較は `==` です。

## 発展

- 実数どうしの `==` は、差が約 $1.2 \times 10^{-7}$ 以下なら「等しい」とみなします。センサの値の揺れはこれよりずっと大きいので、`==` ではなく範囲で比べます。
- しきい値ぎりぎりで答えが揺れると、行動が切り替わり続けます。上の値と下の値を分ける[ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)を使います。
- 状態空間を境界 $s(x)=0$ で 2 つに分ける役目をします。境界のどちら側にいるかだけを答え、RUNNING は返しません。
