# Script

[スクリプト](../scripting/README.md)を実行し、**SUCCESS** を返します。変数の作成、代入、計算に使います。

## イメージ

メモ帳に「回数 = 1」と書いたり、数を 1 増やしたりする小さな計算係です。C++ を書かずに使えます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `code` | 入力 | string | なし(必須) | 実行するスクリプト。`;` で区切って複数書ける |

## 動作

- 式の値が何であっても SUCCESS を返します。真偽で分岐したいときは [ScriptCondition](../condition/ScriptCondition.md) を使います。
- 文法の誤りは**ツリーの作成時**に、存在しない変数の参照などは**実行時**に例外になります。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ScriptExample">
    <Sequence>
      <Script code="msg := 'こんにちは'; count := 1"/>
      <Script code="count += 1"/>
      <SaySomething message="{msg}"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `ScriptExample`

| 書き方 | 意味 |
|---|---|
| `count := 1` | 変数を作る。すでにあれば上書きする |
| `count = 1` | **すでにある**変数に代入する。なければ例外 |
| `count += 1` | すでにある変数に足す |

## Groot2 で編集する

![Groot2 での Script](../images/action/ScriptExample.png)

**Models → Action → Script** をドラッグし、`code` の欄に書きます。`<` や `&&` もそのまま書けます。保存時に `&lt;` や `&amp;&amp;` に直されます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/actions/script_node.h` L50–L59](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/actions/script_node.h#L50-L59)

```cpp
virtual BT::NodeStatus tick() override
{
  loadExecutor();
  if(_executor)
  {
    Ast::Environment env = { config().blackboard, config().enums };
    _executor(env);
  }
  return NodeStatus::SUCCESS;
}
```

`loadExecutor()` は、前回と同じ文字列なら構文解析を省きます。`code="{script}"` のように Blackboard から読み込むこともできます。

## 注意点

- `=` と `:=` を間違えると、次の例外になります。

  ```text
  Error in script [nope = 3]
  The blackboard entry [nope] doesn't exist, yet.
  If you want to create a new one, use the operator [:=] instead of [=]
  ```

- 特定のノードの成否に合わせて代入したいときは、[`_onSuccess` などの事後条件](../scripting/pre-post-conditions.md)を使うとノードを増やさずに済みます。

## 発展

- 変数は、ツリーが覚えている**状態**です。増やすほど書けることは増えますが、ツリーの形から動きが読めなくなります。[表現力の比較](../basics/theory.md#8-他の方法との比較)
- 2、3 個の短い式までにし、長い計算は C++ のノードにします。C++ なら、型の確認と単体テストができます。
