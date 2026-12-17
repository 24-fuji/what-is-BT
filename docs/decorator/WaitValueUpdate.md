# WaitValueUpdate

Blackboard の値が**更新されるまで RUNNING を返して待ち**、更新されたら子を実行します。

## イメージ

バス停で次のバスを待つのと同じです。来るまで待ち、来たら乗ります。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.6.0 以降 | なし([モデルの追加](../groot2/models.md#内蔵されていないノードのモデル)が必要) |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `entry` | 入力 | 任意 | なし(必須) | 監視する値。`{target}` のように指定 |

## 動作

| 状況 | 動き |
|---|---|
| 前回の確認から更新された(最初の 1 回を含む) | 子を tick し、その戻り値を返す |
| 更新されていない、または値がまだない | **RUNNING** |
| 子が RUNNING | 更新を確認せず、子を続ける |

## XML で書く

新しい目標が来るたびに移動します。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="WaitValueUpdateExample">
    <WaitValueUpdate entry="{target}">
      <GoTo goal="{target}"/>
    </WaitValueUpdate>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `WaitValueUpdateExample`

## Groot2 で編集する

![Groot2 での WaitValueUpdate](../images/decorator/WaitValueUpdateExample.png)

Groot2 1.7.0 のパレットには入っていません。次のモデルを加えてください。

```xml
<Decorator ID="WaitValueUpdate" editable="true">
    <input_port name="entry"/>
</Decorator>
```

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

[SkipUnlessUpdated](SkipUnlessUpdated.md#内部コード) と同じクラスを、`if_not_updated_` に RUNNING を渡して登録したものです。

出典: [`src/bt_factory.cpp` L177–L177](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/bt_factory.cpp#L177-L177)

```cpp
registerNodeType<EntryUpdatedDecorator>("WaitValueUpdate", NodeStatus::RUNNING);
```

## 注意点

- **すでに値が入っていると、最初の tick では待たずに実行します**。「これから来る値」だけを待つ機能はないので、値を書く側を工夫してください。
- `UnsetBlackboard` で消してから書き直すと、更新の番号が 1 から数え直しになり、**更新を見落とすことがあります**(下の補足を参照)。
- 実行中に新しい値が来ても、子は中断されません。完了後の次の tick で、もう一度実行します。

### 補足: 消して書き直したときの見落とし

`sequence_id` は Blackboard の項目ごとの番号で、項目を消すと失われます。「1 回書く → 確認 → 消す → 1 回書く → 確認」の順だと、2 回目の番号も `1` なので「更新なし」と判定されます。4.9.0 で実行して確認しました。4.11.2 のソースでも数え方は同じです。この判定を使う値は、消さずに上書きしてください。

## 発展

- データが届いたことをきっかけに動く、**イベント駆動**の書き方です。
- 届かなければ永遠に待ちます。[Timeout](Timeout.md) で包むと、「1 秒届かなければ異常」を表せます。ただし、届いた後に子が動く時間も、この 1 秒に含まれます。
- tick の間に 2 回書き込まれると、途中の値は見えません。全部を処理したいときは、キューを使います。
