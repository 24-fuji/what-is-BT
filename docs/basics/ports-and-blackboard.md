# ポートと Blackboard

ノード同士のデータの受け渡しには、次の 2 つを使います。

- **Blackboard**: 名前と値の組を入れておく共有の置き場
- **ポート**: ノードの引数に当たるもの。値を直接受け取るか、Blackboard の変数につなぐ

## イメージ

Blackboard は、教室の**黒板**です。誰かが「目的地 = 台所」と書き、別の人がそれを読みます。書いた人と読む人は、互いを知らなくて構いません。

ポートは、ノードの**受け取り口と出し口**です。プログラムの関数なら、次の対応になります。

| 関数 | ノード |
|---|---|
| 引数 | 入力ポート |
| 戻り値(計算の結果) | 出力ポート |
| 変数 | Blackboard の項目 |
| `x = add(a, b)` の「どの変数を渡すか」 | XML の `{変数名}` |

ノードの中では変数名を決めず、XML でつなぎます。同じ `GoTo` を、ある場所では `{kitchen}`、別の場所では `{charger}` につないで使い回せます。

## ポートの書き方

| XML | 意味 |
|---|---|
| `message="hello"` | 文字列 `hello` を直接渡す |
| `message="{greeting}"` | Blackboard の変数 `greeting` を読む、または書く |
| `message="{=}"` | ポートと同じ名前の変数を使う。`{message}` と同じ |
| `message="{@greeting}"` | 一番上の Blackboard の変数を使う |

## 例

`ThinkWhatToSay` が変数に書き、`SaySomething` がそれを読みます。

```xml
<Sequence>
  <SaySomething   message="hello"/>
  <ThinkWhatToSay text="{the_answer}"/>
  <SaySomething   message="{the_answer}"/>
</Sequence>
```

Groot2 では、`{...}` で書いた値が**青い文字**で表示され、直接書いた値と見分けられます。

![変数は青い文字で表示される](../images/action/SetBlackboardExample.png)

## C++ 側の宣言

ポートの種類は 3 つです。

| 宣言 | 方向 | 読み書き |
|---|---|---|
| `InputPort<T>("name")` | 入力 | `getInput<T>("name")` |
| `OutputPort<T>("name")` | 出力 | `setOutput("name", value)` |
| `BidirectionalPort<T>("name")` | 入出力 | 両方 |

```cpp
static BT::PortsList providedPorts()
{
  return {
    BT::InputPort<std::string>("message"),                    // 必須
    BT::InputPort<int>("count", 3, "繰り返す回数"),            // 既定値と説明つき
    BT::InputPort<Pose2D>("goal", "{target}", "移動先"),       // 既定で変数 target につなぐ
    BT::OutputPort<double>("distance"),
  };
}
```

`getInput()` は `Expected<T>` を返します。値がないと失敗するので、必ず確認します。

```cpp
auto msg = getInput<std::string>("message");
if(!msg)
{
  throw BT::RuntimeError("missing port [message]: ", msg.error());
}
std::cout << msg.value() << std::endl;
```

入力は、コンストラクタではなく **`tick()` の中で**読みます。変数の値は実行中に変わるためです。

## 自作の型を使う

XML に書いた文字列を自作の型に変換するには、`convertFromString` を特殊化します。`goal="1.5;2.0"` のように書けるようになります。

出典: [`examples/t03_generic_ports.cpp` L20–L37](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/examples/t03_generic_ports.cpp#L20-L37)

```cpp
inline Position2D convertFromString(StringView str)
{
  printf("Converting string: \"%s\"\n", str.data());

  // real numbers separated by semicolons
  auto parts = splitString(str, ';');
  if(parts.size() != 2)
  {
    throw RuntimeError("invalid input)");
  }
  else
  {
    Position2D output;
    output.x = convertFromString<double>(parts[0]);
    output.y = convertFromString<double>(parts[1]);
    return output;
  }
}
```

上のコードの前に `namespace BT { template <> ... }` が必要です。特殊化は、そのポートを使うノードより前に書きます。

## 型の規則

つないだポート同士の型は、主に**ツリーの作成時**に調べられます。

| つなぐ組み合わせ | 結果 |
|---|---|
| 同じ型同士 | つながる |
| 型を指定しないポート(`InputPort<>` など)と何か | つながる |
| `std::string` の出力と、`convertFromString` がある型の入力 | つながる。変換に失敗すると実行時に例外 |
| `int` と `Pose2D` のように違う型 | 例外 |

- 変数の型は、最初に決まると後から変えられません。スクリプトで `x := 1` の後に `x := 'abc'` と書くと例外になります。
- スクリプトの `x := 1` は 64 ビット整数、`x := 1.5` は `double` になります。計算した結果(`1 + 2` など)は `double` です。`int` のポートで読むときは自動で変換されますが、`3.5` のように整数でない値だと失敗します。

## Blackboard の範囲

ツリーごとに専用の Blackboard があります。[SubTree](../subtree/README.md) の中から親の変数は見えません。つなぐ方法は 3 つあります。

| 方法 | 書き方 | 向いている場面 |
|---|---|---|
| リマップ | `<SubTree ID="X" target="{goal}"/>` | 何を受け渡すか明確にしたい(推奨) |
| 自動リマップ | `_autoremap="true"` | 共有する変数が多い |
| グローバル | `{@goal}` | 全ツリーで共有する |

### グローバルな Blackboard

名前の前に `@` を付けると、**一番上の** Blackboard を直接読み書きします。何段の SubTree の中からでも届きます。

```xml
<PrintNumber val="{@value}"/>
<Script code="@value_sqr := @value * @value"/>
```

C++ のアプリと値をやり取りするときは、ツリーの外に Blackboard を作り、親として渡します。

出典: [`examples/t16_global_blackboard.cpp` L76–L100](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/examples/t16_global_blackboard.cpp#L76-L100)

```cpp
int main()
{
  BehaviorTreeFactory factory;

  factory.registerNodeType<PrintNumber>("PrintNumber");
  factory.registerBehaviorTreeFromText(xml_main);

  // No one "own" this blackboard
  auto global_blackboard = BT::Blackboard::create();
  // This blackboard will be owned by "MainTree". Its parent is global_blackboard
  auto root_blackboard = BT::Blackboard::create(global_blackboard);

  auto tree = factory.createTree("MainTree", root_blackboard);

  // we can interact directly with global_blackboard
  for(int i = 1; i <= 3; i++)
  {
    global_blackboard->set("value", i);
    tree.tickOnce();
    int value_sqr = global_blackboard->get<int>("value_sqr");
    std::cout << "[While loop] value: " << i << " value_sqr: " << value_sqr << "\n\n";
  }

  return 0;
}
```

> どこからでも書き換えられるので、どのノードが変えたのか追いにくくなります。まずリマップで書けないか考えてください。

## 大きなデータをコピーせずに扱う

`getInput()` は値をコピーします。点群や画像のような大きなデータには、次のどちらかを使います。

1. `std::shared_ptr<T>` を変数に入れる。
2. `getLockedPortContent()` で、ロックしたまま直接触る。

出典: [`examples/t13_access_by_ref.cpp` L10–L54](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/examples/t13_access_by_ref.cpp#L10-L54)

```cpp
class PushIntoVector : public SyncActionNode
{
public:
  PushIntoVector(const std::string& name, const NodeConfig& config)
    : SyncActionNode(name, config)
  {}

  NodeStatus tick() override
  {
    const int number = getInput<int>("value").value();
    if(auto any_ptr = getLockedPortContent("vector"))
    {
      // inside this scope (as long as any_ptr exists) the access to
      // the entry in the blackboard is mutex-protected and thread-safe.

      // check if the entry contains a valid element
      if(any_ptr->empty())
      {
        // The entry hasn't been initialized by any other node, yet.
        // Let's initialize it ourselves
        std::vector<int> vect = { number };
        any_ptr.assign(vect);
        std::cout << "We created a new vector, containing value [" << number << "]\n";
      }
      else if(auto* vect_ptr = any_ptr->castPtr<std::vector<int>>())
      {
        // NOTE: vect_ptr would be nullptr, if we try to cast it to the wrong type
        vect_ptr->push_back(number);
        std::cout << "Value [" << number
                  << "] pushed into the vector. New size: " << vect_ptr->size() << "\n";
      }
      return NodeStatus::SUCCESS;
    }
    else
    {
      return NodeStatus::FAILURE;
    }
  }

  static PortsList providedPorts()
  {
    return { BT::BidirectionalPort<std::vector<int>>("vector"), BT::InputPort<int>("valu"
                                                                                   "e") };
  }
};
```

`any_ptr` が生きている間、その変数はロックされます。長い処理を入れないでください。

## 値の変化を通知で受け取る(4.11 以降)

`subscribeToInputPort()` を使うと、入力ポートの変数が書き換えられたときに関数を呼べます。次の tick を待たずに反応したいときに使います。

```cpp
topic_subscription_ = subscribeToInputPort("topic", [this] {
  if(auto topic = getInput<std::string>("topic"))
  {
    configureSubscription(topic.value());
  }
});
```

- 戻り値はメンバ変数に入れておきます。破棄すると通知も止まります。
- 関数は**値を書いたスレッド**で呼ばれます。同じ値を書いたときも呼ばれます。

詳しい決まりは、公式リポジトリの [INPUT_PORT_CALLBACKS.md](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/docs/INPUT_PORT_CALLBACKS.md) にあります。

## 発展

### Blackboard はツリーの「状態」

Blackboard に値を置くと、ツリーは今の入力だけでなく、**過去に書いた値**でも動きを変えます。できることが増える代わりに、ツリーの形だけでは動きを説明できなくなります([表現力の比較](theory.md#8-他の方法との比較))。次の順に検討すると、増えすぎを防げます。

1. センサからその都度調べ直せるなら、保存しない。
2. SubTree の中だけで使うなら、外に出さない。
3. 外に渡すなら、リマップで明示する。
4. グローバル (`@`) は、ロボット全体の設定のようなものに限る。

### データの古さ

Blackboard は、**最後に書かれた値をいつまでも持ち続けます**(制御でいう零次ホールド)。カメラが壊れても、最後に見えた物の位置が残ります。

- 位置などの測定値は、測った時刻と一緒に 1 つの構造体に入れ、読む側で古さを確かめます。
- 移動しながら使う位置は、測ったときの座標系も一緒に持ちます。

### 複数のスレッドから使うとき

1 つの値の読み書きは、ロックで守られています。しかし、**2 つの値の組**は守られません。`x` を読んだ直後に別のスレッドが `x` と `y` を書き換えると、古い `x` と新しい `y` の組になります。組で使う値は、1 つの構造体にまとめます。

また、「読む → 計算する → 書く」の間に他のスレッドが書くと、その変更は失われます。[`getLockedPortContent()`](#大きなデータをコピーせずに扱う) なら、その間ロックしたままにできます。
