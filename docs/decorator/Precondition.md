# Precondition

スクリプトの条件が真のときだけ子を実行します。偽なら、子を実行せずに `else` の値を返します。

## イメージ

遊園地の「身長 120 cm 以上」の看板です。条件を満たす人だけが先へ進めます。確かめるのは**入口で 1 回だけ**です。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `if` | 入力 | string | なし(必須) | 条件の[スクリプト](../scripting/README.md) |
| `else` | 入力 | NodeStatus | `FAILURE` | 条件が偽のときの戻り値。`SUCCESS` / `FAILURE` / `SKIPPED` / `RUNNING` |

## 動作

- 条件が真なら子を tick し、その戻り値をそのまま返します。
- 子が RUNNING の間は、**条件を再評価しません**。
- `else="RUNNING"` にすると、条件が真になるまで待つノードになります。

## XML で書く

XML では `>` を `&gt;` と書きます。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="PreconditionExample">
    <Precondition if="battery_level &gt; 20" else="FAILURE">
      <GoTo goal="{target}"/>
    </Precondition>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `PreconditionExample`

## Groot2 で編集する

![Groot2 での Precondition](../images/decorator/PreconditionExample.png)

**Models → Decorator → Precondition** をドラッグします。Groot2 の欄には `>` をそのまま書けます。保存時に `&gt;` に直されます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/decorators/script_precondition.h` L69–L95](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/decorators/script_precondition.h#L69-L95)

```cpp
virtual BT::NodeStatus tick() override
{
  loadExecutor();

  BT::NodeStatus else_return = NodeStatus::FAILURE;
  if(!getInput("else", else_return))
  {
    throw RuntimeError("Missing parameter [else] in Precondition");
  }

  // Only check the 'if' script if we haven't started ticking the children yet.
  Ast::Environment env = { config().blackboard, config().enums };
  bool tick_children = _children_running || _executor(env).cast<bool>();

  if(!tick_children)
  {
    return else_return;
  }

  auto const child_status = child_node_->executeTick();
  _children_running = (child_status == NodeStatus::RUNNING);
  if(isStatusCompleted(child_status))
  {
    resetChild();
  }
  return child_status;
}
```

## 似た機能との使い分け

どのノードにも直接書ける[事前条件の属性](../scripting/pre-post-conditions.md)でも、ほぼ同じことができます。

| 書き方 | 条件が偽のとき | 実行中の再評価 |
|---|---|---|
| `<Precondition if="X" else="FAILURE">` | FAILURE | しない |
| `_failureIf="!X"` | FAILURE | しない |
| `_skipIf="!X"` | SKIPPED | しない |
| `_while="X"` | SKIPPED(実行中なら中断) | **毎 tick** |

属性のほうがツリーは小さくなります。Precondition は、条件をノードとして目立たせたいときに向いています。

## 発展

- プログラミングの「ガード節」や、契約による設計の「事前条件」と同じ考えです。
- 行動の**始められる範囲**を書く場所と考えられます。この範囲が、前の行動の「成功」の範囲を含んでいれば、安心してつなげます。[漏斗の説明](../basics/theory.md#3-なぜつなげると目標に着くのか)
- `else="RUNNING"` は、条件が満たされないと永遠に待ちます。[Timeout](Timeout.md) で包みます。
