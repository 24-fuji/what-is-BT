# Condition ノード

Condition ノードは**子を持たない葉**で、状態を調べて SUCCESS(真)か FAILURE(偽)を返します。**RUNNING を返してはいけません**。値を変えるような副作用も避けます。`ReactiveSequence` などから毎 tick 呼ばれるためです。

## はじめての人へ

Condition は、「はい」か「いいえ」で答える**質問係**です。「電池は十分?」「ドアは開いている?」に答えるだけで、何も変えません。

「いいえ」は `FAILURE` で返しますが、故障やエラーの意味ではありません。

## 一覧

組み込みの Condition は 1 つだけです。

| ノード | 一言でいうと |
|---|---|
| [ScriptCondition](ScriptCondition.md) | スクリプトの真偽を返す |

## 自作する

センサの確認などは自分で作ります。簡単なものなら関数 1 つで登録できます。

```cpp
factory.registerSimpleCondition("IsBatteryOK",
    [](BT::TreeNode&) {
      return readBattery() > 20 ? BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
    });
```

ポートが必要なら `BT::ConditionNode` を継承します。詳しくは [カスタムノードの作り方](../cpp/custom-nodes.md#conditionnode) を見てください。

## 条件を書く方法の選び方

| やりたいこと | 方法 |
|---|---|
| センサや外部の状態を調べる | 自作の Condition |
| Blackboard の値を比べる | ScriptCondition |
| 1 つのノードだけに条件を付ける | [`_skipIf` などの属性](../scripting/pre-post-conditions.md) |
| 実行中も監視し続ける | [ReactiveSequence](../control/ReactiveSequence.md) の先頭に置く、または `_while` 属性 |
| 値が更新されたかを調べる | [WasEntryUpdated](../action/WasEntryUpdated.md)(分類は Action) |

## 発展

- 理論では、Condition は「実行中」の範囲を持たない BT です。状態空間を 2 つに分ける**境界**を決める役目をします。[式での定義](../basics/theory.md#1-bt-を式で書く)
- **しきい値のそばで答えが揺れる**と、行動が切り替わり続けます。[ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)を入れます。
- センサの判定には 2 種類の誤りがあります。どちらが危険かで、しきい値を決めます。

| | 本当は障害物がある | 本当は何もない |
|---|---|---|
| 「ある」と判定 | 正しい | 誤検出: 無駄に止まる |
| 「ない」と判定 | **見逃し: 衝突する** | 正しい |

安全に関わる条件では、見逃しを減らすほうへ寄せます。

- **データが来ないとき**の答えも決めておきます。「障害物が見えない」と「センサが壊れて見えない」は違います。安全側の答え(障害物あり)にするのが基本です。
