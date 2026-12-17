# UnsetBlackboard

Blackboard から変数を**消します**。

## イメージ

掲示板から紙をはがすノードです。「値が空」ではなく、**紙そのものがなくなります**。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.4.3 以降 | なし([モデルの追加](../groot2/models.md#内蔵されていないノードのモデル)が必要) |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `key` | 入力 | string | なし(必須) | 消す変数の名前。**波括弧は付けない** |

## 動作

- 変数があってもなくても SUCCESS を返します。
- `@` で始まる名前は、一番上のツリーの Blackboard から消します。
- SubTree の中で、親とつながっている(リマップされた)変数を指定すると、**親の変数を消します**(4.11.2 以降)。それより前の版では何も起きません。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="UnsetBlackboardExample">
    <Sequence>
      <Script code="target := 'A'"/>
      <GoTo goal="{target}"/>
      <UnsetBlackboard key="target"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `UnsetBlackboardExample`

## Groot2 で編集する

![Groot2 での UnsetBlackboard](../images/action/UnsetBlackboardExample.png)

Groot2 1.7.0 のパレットには入っていません。次のモデルを加えてください。

```xml
<Action ID="UnsetBlackboard" editable="true">
    <input_port name="key"/>
</Action>
```

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/actions/unset_blackboard_node.h` L39–L48](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/actions/unset_blackboard_node.h#L39-L48)

```cpp
virtual BT::NodeStatus tick() override
{
  std::string key;
  if(!getInput("key", key))
  {
    throw RuntimeError("missing input port [key]");
  }
  config().blackboard->unset(key);
  return NodeStatus::SUCCESS;
}
```

実際に消しているのは `Blackboard::unset()` です。

出典: [`include/behaviortree_cpp/blackboard.h` L303–L336](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/blackboard.h#L303-L336)

```cpp
inline void Blackboard::unset(const std::string& key)
{
  if(StartWith(key, '@'))
  {
    rootBlackboard()->unset(key.substr(1, key.size() - 1));
    return;
  }

  {
    // the entry (i.e. the stored value) is destroyed outside the lock
    std::shared_ptr<Entry> removed;
    std::unique_lock storage_lock(storage_mutex_);
    auto it = storage_.find(key);
    if(it != storage_.end())
    {
      removed = std::move(it->second);
      storage_.erase(it);
      return;
    }
  }
  // Not local: follow the same remapping as getEntry().
  if(auto parent = parent_bb_.lock())
  {
    auto remap_it = internal_to_external_.find(key);
    if(remap_it != internal_to_external_.cend())
    {
      parent->unset(remap_it->second);
    }
    else if(autoremapping_ && !StartWith(key, '_'))
    {
      parent->unset(key);
    }
  }
}
```

## 注意点

- 消した変数を `{target}` で読もうとしたノードは、入力の取得に失敗します。
- 消して書き直すと、値の更新を調べるノードが[更新を見落とす](../decorator/WaitValueUpdate.md#補足-消して書き直したときの見落とし)ことがあります。

## 発展

- 古い値を使い続ける誤りを防げます。「前に見つけた物の位置」を消しておけば、次の検出が失敗したときに、読む側がすぐ気づけます。
- ただし、消す場所が増えると「いつ値があるのか」が分かりにくくなります。位置に検出時刻を付け、古ければ使わない方法もあります。
