# WasEntryUpdated

Blackboard の値が、**前回このノードで調べてから書き込まれたか**を調べます。

## イメージ

郵便受けを見て、「前に見たときから新しい手紙が来たか」だけを答えるノードです。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.6.0 以降 | なし([モデルの追加](../groot2/models.md#内蔵されていないノードのモデル)が必要) |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `entry` | 入力 | 任意 | なし(必須) | 調べる値。`{target}` のように指定 |

## 動作

| 状況 | 戻り値 |
|---|---|
| 前回から書き込まれた(最初の 1 回を含む) | SUCCESS |
| 書き込まれていない | FAILURE |
| 値がまだない | FAILURE |

## XML で書く

「更新されていなければ何もしない、更新されていればメッセージを出す」の例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="WasEntryUpdatedExample">
    <Fallback>
      <Inverter>
        <WasEntryUpdated entry="{target}"/>
      </Inverter>
      <SaySomething message="目標が変わりました"/>
    </Fallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `WasEntryUpdatedExample`

## Groot2 で編集する

![Groot2 での WasEntryUpdated](../images/action/WasEntryUpdatedExample.png)

Groot2 1.7.0 のパレットには入っていません。次のモデルを加えてください。

```xml
<Action ID="WasEntryUpdated" editable="true">
    <input_port name="entry"/>
</Action>
```

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/actions/updated_action.cpp` L40–L68](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/actions/updated_action.cpp#L40-L68)

```cpp
NodeStatus EntryUpdatedAction::tick()
{
  if(auto entry = config().blackboard->getEntry(entry_key_))
  {
    const std::unique_lock lk(entry->entry_mutex);
    const uint64_t current_id = entry->sequence_id;
    const uint64_t previous_id = sequence_id_;
    sequence_id_ = current_id;
    /*
    uint64_t previous_id = 0;
    auto& previous_id_registry = details::GlobalSequenceRegistry();

    // find the previous id in the registry.
    auto it = previous_id_registry.find(entry.get());
    if(it != previous_id_registry.end())
    {
      previous_id = it->second;
    }
    if(previous_id != current_id)
    {
      previous_id_registry[entry.get()] = current_id;
    }*/
    return (previous_id != current_id) ? NodeStatus::SUCCESS : NodeStatus::FAILURE;
  }
  else
  {
    return NodeStatus::FAILURE;
  }
}
```

## 注意点

- 役割は条件ですが、分類は **Action** です。Groot2 でモデルを作るときに `Condition` を選ばないでください。
- 同じ値を書き直しても「更新された」になります。
- 子を包む形で使いたいときは、[SkipUnlessUpdated](../decorator/SkipUnlessUpdated.md) か [WaitValueUpdate](../decorator/WaitValueUpdate.md) のほうが短く書けます。
- 値を消して書き直すと、[更新を見落とす](../decorator/WaitValueUpdate.md#補足-消して書き直したときの見落とし)ことがあります。

## 発展

- 答えは「前回この**ノード**が確認したとき」との比較です。同じ値を見る別のノードとは、別々に数えます。
- 呼ぶだけで「確認済み」に変わるので、**見るだけの条件ではありません**。[ReactiveSequence](../control/ReactiveSequence.md) の先頭に置くと、2 回目の tick では「更新なし」になります。
