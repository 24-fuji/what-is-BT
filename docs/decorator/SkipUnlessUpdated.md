# SkipUnlessUpdated

Blackboard の値が**前回から更新されていなければ**、子を実行せずに SKIPPED を返します。

## イメージ

「新しいメールがあるときだけ読む」と同じです。なければ飛ばして、次の仕事へ進みます。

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
| 更新されていない、または値がまだない | SKIPPED |
| 子が RUNNING | 更新を確認せず、子を続ける |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="SkipUnlessUpdatedExample">
    <Sequence>
      <SkipUnlessUpdated entry="{target}">
        <SaySomething message="目標が更新されました"/>
      </SkipUnlessUpdated>
      <GoTo goal="{target}"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `SkipUnlessUpdatedExample`

目標が更新されたときだけメッセージを出し、どちらの場合も移動に進みます。

## Groot2 で編集する

![Groot2 での SkipUnlessUpdated](../images/decorator/SkipUnlessUpdatedExample.png)

Groot2 1.7.0 のパレットには入っていません。次のモデルを加えてください。

```xml
<Decorator ID="SkipUnlessUpdated" editable="true">
    <input_port name="entry"/>
</Decorator>
```

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

[WaitValueUpdate](WaitValueUpdate.md) と同じクラスで、`if_not_updated_` に SKIPPED を渡して登録しています。

出典: [`src/decorators/updated_decorator.cpp` L42–L72](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/decorators/updated_decorator.cpp#L42-L72)

```cpp
NodeStatus EntryUpdatedDecorator::tick()
{
  // continue executing an asynchronous child
  if(still_executing_child_)
  {
    auto status = child()->executeTick();
    still_executing_child_ = (status == NodeStatus::RUNNING);
    return status;
  }

  if(auto entry = config().blackboard->getEntry(entry_key_))
  {
    const std::unique_lock lk(entry->entry_mutex);
    const uint64_t current_id = entry->sequence_id;
    const uint64_t previous_id = sequence_id_;
    sequence_id_ = current_id;

    if(previous_id == current_id)
    {
      return if_not_updated_;
    }
  }
  else
  {
    return if_not_updated_;
  }

  auto status = child()->executeTick();
  still_executing_child_ = (status == NodeStatus::RUNNING);
  return status;
}
```

## 注意点

- 見ているのは**値の変化ではなく、書き込みの回数**(`sequence_id`)です。同じ値を書き直しても「更新された」になります。
- どこまで確認したかはノードごとに持ちます。他のノードが先に確認していても影響はありません。
- 値を `UnsetBlackboard` で消して書き直すと、更新を見落とすことがあります。[WaitValueUpdate の補足](WaitValueUpdate.md#補足-消して書き直したときの見落とし)を見てください。

## 発展

- **レベル**(今の値がどうか)ではなく**エッジ**(変わったか)に反応するノードです。電気回路の立ち上がり検出に似ています。重い再計算を、必要なときだけに減らせます。
- 更新されない理由は分かりません。「変化がない」と「センサが壊れて届かない」は同じに見えます。大事なデータには時刻を付け、古すぎないかを別に確かめます。
