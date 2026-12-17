# XML の書き方

ツリーは XML で書きます。Groot2 が読み書きするのも同じ XML です。

XML は、`<` と `>` で囲んだ**タグ**で、入れ子の構造を表す書き方です。タグや属性という言葉が初めてなら、先に[XML の言葉](prerequisites.md#xml-の言葉)を読んでください。

ツリーの「親と子」が、そのまま XML の「外側と内側」になります。**上に書いた子から順に**実行されます。

```text
Sequence            <Sequence>
├─ A                  <A/>
└─ B                  <B/>
                    </Sequence>
```

## 最小の例

```xml
<?xml version="1.0" encoding="UTF-8"?>
<root BTCPP_format="4" main_tree_to_execute="MainTree">
  <BehaviorTree ID="MainTree">
    <Sequence name="root_sequence">
      <SaySomething name="hello" message="こんにちは"/>
      <OpenGripper/>
    </Sequence>
  </BehaviorTree>
</root>
```

| 要素・属性 | 説明 |
|---|---|
| `<root>` | 一番外側の要素。1 つだけ |
| `BTCPP_format="4"` | 4.x の形式であることを示す。**必ず書く** |
| `main_tree_to_execute` | 最初に実行するツリーの ID。ツリーが複数あるときに使う |
| `<BehaviorTree ID="...">` | ツリーの定義。直下の子は**ちょうど 1 つ** |
| ノードのタグ名 | C++ で登録した ID。組み込みノードはそのままの名前 |
| `name` | そのノードだけの名前。省略可。ログや Groot2 に表示される |
| その他の属性 | [ポート](ports-and-blackboard.md)の値、または[事前・事後条件](../scripting/pre-post-conditions.md) |

## 2 通りのタグの書き方

| 形式 | 例 |
|---|---|
| 短い形式(推奨) | `<SaySomething message="hi"/>` |
| 明示する形式 | `<Action ID="SaySomething" message="hi"/>` |

どちらも同じ意味です。このドキュメントは短い形式で書いています。明示する形式のタグは `Action` / `Condition` / `Control` / `Decorator` / `SubTree` です。

## エスケープが必要な文字

[スクリプト](../scripting/README.md)を属性に書くときに必要です。

| 文字 | XML での書き方 |
|---|---|
| `<` | `&lt;` |
| `>` | `&gt;`(`>` のままでも読めるが、揃えて書くのが無難) |
| `&` | `&amp;`(`&&` は `&amp;&amp;`) |
| `"` | `&quot;`(スクリプトの文字列は `'...'` と書けば不要) |

Groot2 では元の文字のまま入力します。保存時に自動で変換されます。

## 複数のファイルに分ける

```xml
<root BTCPP_format="4">
  <include path="./subtree_A.xml"/>
  <include ros_pkg="my_robot_bt" path="trees/subtree_B.xml"/>

  <BehaviorTree ID="MainTree">
    <Sequence>
      <SubTree ID="SubTreeA"/>
      <SubTree ID="SubTreeB"/>
    </Sequence>
  </BehaviorTree>
</root>
```

`ros_pkg` を付けると、その ROS パッケージの share ディレクトリからの相対パスになります。

C++ 側でファイルを順に登録する方法もあります。[ツリーの作成と実行](../cpp/running-trees.md#複数のファイルを登録する) を見てください。

## TreeNodesModel

Groot2 に「どんな自作ノードがあり、どんなポートを持つか」を教える部分です。**SubTree のモデルを除き、実行には影響しません**。

```xml
<TreeNodesModel>
  <Action ID="SaySomething" editable="true">
    <input_port name="message" type="std::string" default="hello">話す内容</input_port>
  </Action>
  <Action ID="CalculateGoal" editable="true">
    <output_port name="goal"/>
  </Action>
</TreeNodesModel>
```

タグは `<TreeNodesModel>` で、Nodes と**複数形**です。公式チュートリアルの一部に `<TreeNodeModel>` と書かれていますが、誤りです。C++ から自動で作る方法は [Groot2 のモデル](../groot2/models.md) を見てください。

## 名前の規則

4.8.4 から厳しくなりました。違反すると例外になります。

| 名前 | 使えないもの |
|---|---|
| ツリーとノードの ID | 空白、`< > & " ' / \ : * ? \| .`、`Root` / `root` |
| ポート名 | 上の文字、英字以外で始まる名前、`name`、`ID`、`_autoremap`、`_skipIf` などの予約語 |
| `name` 属性 | 制御文字だけ。空白も日本語も使える |

ID には日本語も使えますが、C++ のクラス名と揃えて英字にしておくのが無難です。

## XML を検証する

4.11 には、XML の文法を調べるスキーマが入っています。実行する前に間違いを見つけられます。

```bash
xmllint --noout --schema BehaviorTree.CPP/tools/generated/bt4.xsd my_tree.xml
# 成功すると: my_tree.xml validates
```

このドキュメントの [`examples/`](../../examples/) にある XML も、すべてこの方法で確認しています。

> 調べるのは XML の形だけです。自作ノードの名前の間違いや、ポートの型の不一致は、C++ で `createTree()` を呼んだときに初めて見つかります。

Groot2 のプロジェクトファイル (`.btproj`) は `project_name` という独自の属性を持つため、このスキーマではエラーになります。

## よくある間違い

| 間違い | 例 | 直し方 |
|---|---|---|
| `/` の付け忘れ | `<OpenGripper>` だけで終わる | `<OpenGripper/>` |
| 閉じる順番が逆 | `<A><B></A></B>` | 内側から閉じる。`<A><B></B></A>` |
| 大文字と小文字 | `<sequence>` | `<Sequence>`。区別される |
| `<BehaviorTree>` の直下に子が 2 つ | `<A/><B/>` を並べる | `<Sequence>` などで包む |
| `&&` をそのまま書く | `code="a && b"` | `code="a &amp;&amp; b"` |

## 発展

- **XML はプログラムとして扱います。** 動作を決めるのは XML なので、Git で変更を記録し、レビューし、[テスト](../cpp/testing.md)します。
- **自動で検査できます。** 上の `xmllint` と、全部のツリーに `createTree()` を呼ぶだけのテストを CI に入れると、名前や型の間違いを実機に載せる前に見つけられます。
- XML は宣言的な記述で、ツリーの形しか表しません。そのため、別のプログラムからツリーを生成することも簡単です。[後ろ向き連鎖](theory.md#6-後ろ向き連鎖-backchaining)のように、規則に従って自動で作る研究もあります。
