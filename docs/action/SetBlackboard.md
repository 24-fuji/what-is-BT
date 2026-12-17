# SetBlackboard

Blackboard に値を書き込みます。直接書いた値も、別の変数のコピーも書き込めます。

## イメージ

掲示板に、決まった内容の紙を貼るノードです。「目的地 = 台所」のような設定に使います。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `value` | 入力 | 任意 | なし(必須) | 書き込む値。`{キー}` なら、その変数の値と型をコピーする |
| `output_key` | 入出力 | string | なし(必須) | 書き込み先の変数名。**波括弧は付けない** |

## 動作

| 状況 | 動き |
|---|---|
| `value="A"`、書き込み先が新しい | 文字列として保存 |
| `value="A"`、書き込み先に型がある | その型に変換して保存。変換できなければ例外 |
| `value="{src}"` | `src` の値を型ごとコピー |
| `{src}` の変数がない | 例外 |
| `{src}` はあるが値が空 | FAILURE |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="SetBlackboardExample">
    <Sequence>
      <SetBlackboard value="A" output_key="target"/>
      <SetBlackboard value="{target}" output_key="backup"/>
      <GoTo goal="{backup}"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `SetBlackboardExample`

## Groot2 で編集する

![Groot2 での SetBlackboard](../images/action/SetBlackboardExample.png)

**Models → Action → SetBlackboard** をドラッグします。`output_key` には `target` のように名前だけを書き、読む側では `{target}` と書きます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/actions/set_blackboard_node.h` L55–L128](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/actions/set_blackboard_node.h#L55-L128)

```cpp
virtual BT::NodeStatus tick() override
{
  std::string output_key;
  if(!getInput("output_key", output_key))
  {
    throw RuntimeError("missing port [output_key]");
  }

  const std::string value_str = config().input_ports.at("value");

  StringView stripped_key;
  BT::Any out_value;

  std::shared_ptr<Blackboard::Entry> dst_entry =
      config().blackboard->getEntry(output_key);

  if(isBlackboardPointer(value_str, &stripped_key))
  {
    const auto input_key = std::string(stripped_key);
    std::shared_ptr<Blackboard::Entry> src_entry =
        config().blackboard->getEntry(input_key);

    if(!src_entry)
    {
      throw RuntimeError("Can't find the port referred by [value]");
    }
    // Entry::value and Entry::info are shared with any thread that writes
    // the same entry (Blackboard::set holds entry_mutex while reassigning
    // them), so they must be copied under the same mutex.
    std::unique_lock src_lock(src_entry->entry_mutex);
    out_value = src_entry->value;
    const TypeInfo src_info = src_entry->info;
    src_lock.unlock();
    if(!dst_entry)
    {
      config().blackboard->createEntry(output_key, src_info);
      dst_entry = config().blackboard->getEntry(output_key);
    }
  }
  else
  {
    out_value = BT::Any(value_str);
  }

  if(out_value.empty())
    return NodeStatus::FAILURE;

  // avoid type issues when port is remapped: current implementation of the set might be a little bit problematic for initialized on the fly values
  // this still does not attack math issues
  if(dst_entry && out_value.isString())
  {
    // same as above: Entry::info may be reassigned under entry_mutex by a
    // concurrent Blackboard::set, so take a copy under the same mutex.
    std::unique_lock dst_lock(dst_entry->entry_mutex);
    const TypeInfo dst_info = dst_entry->info;
    dst_lock.unlock();
    if(dst_info.type() != typeid(std::string))
    {
      try
      {
        out_value = dst_info.parseString(out_value.cast<std::string>());
      }
      catch(const std::exception& e)
      {
        throw LogicError("Can't convert string [", out_value.cast<std::string>(),
                         "] to type [", BT::demangle(dst_info.type()), "]: ", e.what());
      }
    }
  }

  config().blackboard->set(output_key, out_value);

  return NodeStatus::SUCCESS;
}
```

## 注意点

- **`output_key="{target}"` は間違いやすい書き方です**。「変数 `target` に入っている文字列を、書き込み先の名前として使う」という意味になります。`target` がまだなければ `missing port [output_key]` という例外になります。
- `value="42"` は、書き込み先が新しいときは**文字列**の `"42"` として保存されます。数値として作りたいときは [Script](Script.md) で `x := 42` と書きます。
- 自作の型をそのままコピーできるのが、Script にない利点です。

## 発展

- 同じ値を書いても、更新の番号は進みます。[SkipUnlessUpdated](../decorator/SkipUnlessUpdated.md) などは「更新された」と判断します。
- 同じ名前を複数の場所から書くと、最後に書いた値だけが残ります。書く場所を 1 か所に決めると、追いやすくなります。
