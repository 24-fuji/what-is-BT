# Switch2 / Switch3 / Switch4 / Switch5 / Switch6

`variable` の値を `case_1`, `case_2`, … と順に比べ、最初に一致した位置の子を実行します。C++ の `switch` 文に当たります。

## イメージ

自動販売機のボタンです。押した番号に合った品物が出ます。どの番号でもなければ、最後の「その他」になります。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 分岐数 + 1(最後は既定の子) | 4.0 以降 | あり |

## ポート(Switch3 の場合)

| ポート | 方向 | 型 | 説明 |
|---|---|---|---|
| `variable` | 入力 | string | 比べる値。普通は `{キー}` を指定 |
| `case_1` | 入力 | string | 1 番目の子に対応する値 |
| `case_2` | 入力 | string | 2 番目の子に対応する値 |
| `case_3` | 入力 | string | 3 番目の子に対応する値 |

## 動作

- どの case にも一致しなければ、**最後の子**(既定の子)を実行します。`variable` を読めないときも同じです。
- `variable` は毎 tick 評価します。実行中に値が変わると、実行中の子を止めて新しい子に切り替えます。
- 実行した子の戻り値をそのまま返します。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="SwitchExample">
    <Switch3 variable="{robot_state}" case_1="IDLE" case_2="WORKING" case_3="ERROR">
      <HandleIdle/>
      <HandleWorking/>
      <HandleError/>
      <HandleUnknownState/>
    </Switch3>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `SwitchExample`

## Groot2 で編集する

![Groot2 での Switch3](../images/control/SwitchExample.png)

分岐数に合わせて **Models → Control → Switch2 〜 Switch6** を選びます。子は左から `case_1`, `case_2`, `case_3`, 既定の順です。ポートはアルファベット順に並ぶため、`variable` が一番下に来ます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/controls/switch_node.h` L112–L167](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/controls/switch_node.h#L112-L167)

```cpp
inline NodeStatus SwitchNode<NUM_CASES>::tick()
{
  if(childrenCount() != NUM_CASES + 1)
  {
    throw LogicError("Wrong number of children in SwitchNode; "
                     "must be (num_cases + default)");
  }

  std::string variable;
  std::string value;
  int match_index = int(NUM_CASES);  // default index;

  // no variable? jump to default
  if(getInput("variable", variable))
  {
    // check each case until you find a match
    for(int index = 0; index < int(NUM_CASES); ++index)
    {
      const std::string& case_key = case_keys_[index];
      if(getInput(case_key, value))
      {
        if(details::CheckStringEquality(variable, value, this->config().enums.get()))
        {
          match_index = index;
          break;
        }
      }
    }
  }

  // if another one was running earlier, halt it
  if(running_child_ != -1 && running_child_ != match_index)
  {
    haltChild(running_child_);
  }

  auto& selected_child = children_nodes_[match_index];
  NodeStatus ret = selected_child->executeTick();
  if(ret == NodeStatus::SKIPPED)
  {
    // if the matching child is SKIPPED, should I jump to default or
    // be SKIPPED myself? Going with the former, for the time being.
    running_child_ = -1;
    return NodeStatus::SKIPPED;
  }
  else if(ret == NodeStatus::RUNNING)
  {
    running_child_ = match_index;
  }
  else
  {
    resetChildren();
    running_child_ = -1;
  }
  return ret;
}
```

比較は、文字列 → 整数 → 実数の順に行います。

出典: [`src/controls/switch_node.cpp` L22–L88](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/switch_node.cpp#L22-L88)

```cpp
bool CheckStringEquality(const std::string& v1, const std::string& v2,
                         const ScriptingEnumsRegistry* enums)
{
  // compare strings first
  if(v1 == v2)
  {
    return true;
  }
  // compare as integers next
  auto ToInt = [enums](const std::string& str, auto& result) -> bool {
    if(enums)
    {
      auto it = enums->find(str);
      if(it != enums->end())
      {
        result = it->second;
        return true;
      }
    }
#if __cpp_lib_to_chars >= 201611L
    const char* end = str.data() + str.size();
    auto [ptr, ec] = std::from_chars(str.data(), end, result);
    return ec == std::errc() && ptr == end;
#else
    try
    {
      std::size_t pos = 0;
      result = std::stoi(str, &pos);
      return pos == str.size();
    }
    catch(...)
    {
      return false;
    }
#endif
  };
  int v1_int = 0;
  int v2_int = 0;
  if(ToInt(v1, v1_int) && ToInt(v2, v2_int) && v1_int == v2_int)
  {
    return true;
  }
  // compare as real numbers next
  auto ToReal = [enums](const std::string& str, auto& result) -> bool {
    if(enums)
    {
      auto it = enums->find(str);
      if(it != enums->end())
      {
        result = it->second;
        return true;
      }
    }
#if __cpp_lib_to_chars >= 201611L
    const char* end = str.data() + str.size();
    auto [ptr, ec] = std::from_chars(str.data(), end, result);
    return ec == std::errc() && ptr == end;
#else
    // locale-independent, unlike std::stod (see parseDouble)
    return parseDouble(str, result, /*require_full_consumption=*/true);
#endif
  };
  double v1_real = 0;
  double v2_real = 0;
  constexpr auto eps = double(std::numeric_limits<float>::epsilon());
  return ToReal(v1, v1_real) && ToReal(v2, v2_real) && std::abs(v1_real - v2_real) <= eps;
}
```

このため `1` と `1.0` は一致します。`registerScriptingEnum()` で登録した enum の名前も数値に直して比べます。

## 注意点

- 子の数が「分岐数 + 1」でないと、**最初の tick で例外**になります。既定の処理が要らないときも `AlwaysSuccess` などを置いてください。
- 7 分岐以上が必要なら、`factory.registerNodeType<BT::SwitchNode<8>>("Switch8");` のように自分で登録できます。

## 発展

- `variable` に「今のモード」を入れ、子の中でそれを書き換えると、**ツリーの中に状態遷移図を作った**ことになります。どこから変わるのかが図から読めなくなるので、書き換える場所を 1 か所にまとめます。モードが多いなら、外側を本物の状態遷移図にすることも考えます。[表現力の比較](../basics/theory.md#8-他の方法との比較)
- 毎 tick 評価するので、値が揺れると子が中断されます。[ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)
