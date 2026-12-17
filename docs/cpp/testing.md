# テストとモック

実機やセンサがなくても、ノードを差し替えてツリーの流れを試せます。**XML もノードのコードも変えません**。

本物のロボットで「ドアの鍵が壊れていた場合」を何度も試すのは大変です。そこで、`OpenDoor` を**必ず失敗する偽物(モック)** に替え、ツリーが正しく次の手段へ進むかを確かめます。

## ノードを差し替える

`createTree()` の前に規則を登録します。

```cpp
factory.registerSimpleAction("DummyAction", [](BT::TreeNode& self) {
  std::cout << "代わりに実行: " << self.fullPath() << std::endl;
  return BT::NodeStatus::SUCCESS;
});

// mysub という SubTree の、action_ で始まるノードを差し替える
factory.addSubstitutionRule("mysub/action_*", "DummyAction");

auto tree = factory.createTree("MainTree");
```

1 つ目の引数はノードのパスです。SubTree の中のノードは `SubTree の name/ノードの name` になります。差し替えたいノードには、XML で `name` を付けておきます。

## TestNode

結果、かかる時間、実行するスクリプトを指定できる、差し替え専用のノードです。

```cpp
BT::TestNodeConfig config;
config.return_status = BT::NodeStatus::SUCCESS;
config.async_delay   = std::chrono::milliseconds(2000);   // 2 秒かかるふりをする
config.post_script   = "msg := 'message SUBSTITUTED'";

factory.addSubstitutionRule("set_message", config);
```

| 項目 | 意味 |
|---|---|
| `return_status` | 返す状態 |
| `async_delay` | 0 より大きければ、その時間だけ RUNNING を返す |
| `success_script` / `failure_script` | 成功 / 失敗のときに実行する[スクリプト](../scripting/README.md) |
| `post_script` | 完了したときに必ず実行するスクリプト |
| `complete_func` | 返す状態を決める C++ の関数 |
| `return_status_script` | 返す状態を決めるスクリプト(4.10.0 以降) |

子を持つノードを指定すると、**その下の枝ごと**差し替わります。

## JSON で指定する

```json
{
  "TestNodeConfigs": {
    "NewMessage": {
      "async_delay": 2000,
      "return_status": "SUCCESS",
      "post_script": "msg ='message SUBSTITUTED'"
    },
    "NoCounting": {
      "return_status": "SUCCESS"
    }
  },
  "SubstitutionRules": {
    "mysub/action_*": "DummyAction",
    "talk": "DummySaySomething",
    "set_message": "NewMessage",
    "counting": "NoCounting"
  }
}
```

```cpp
factory.loadSubstitutionRuleFromJSON(json_text);
```

`SubstitutionRules` の値には、登録済みのノードの ID か、`TestNodeConfigs` で付けた名前を書きます。

規則を全部消すには `factory.clearSubstitutionRules()` を呼びます。すでに作ったツリーには影響しません。

## 単体テストの例

[`TreeObserver`](loggers.md#treeobserver) と組み合わせると、どのノードが何回成功したかを確かめられます。GoogleTest を使う例です。

```cpp
TEST(CrossDoor, RetriesUntilDoorOpens)
{
  BT::BehaviorTreeFactory factory;
  registerMyNodes(factory);
  factory.registerBehaviorTreeFromFile("cross_door.xml");

  BT::TestNodeConfig fail;
  fail.return_status = BT::NodeStatus::FAILURE;
  factory.addSubstitutionRule("door/open_door", fail);

  auto tree = factory.createTree("MainTree");
  BT::TreeObserver observer(tree);

  EXPECT_EQ(tree.tickWhileRunning(), BT::NodeStatus::SUCCESS);
  EXPECT_EQ(observer.getStatistics("door/open_door").failure_count, 1);
}
```

## 発展: 何をテストするか

| 調べること | 方法 |
|---|---|
| 失敗の道を通るか | 葉を 1 つずつ FAILURE にする(故障注入) |
| 中断が効くか | 葉に長い `async_delay` を付け、途中で条件を偽にする |
| 終わらないことがないか | 葉を「ずっと RUNNING」にし、`Timeout` が働くか見る |
| 切り替わりすぎないか | 値に雑音を加え、状態が変わった回数を数える |

葉が $n$ 個あると、成功と失敗の組み合わせは最大 $2^n$ 通りです。全部は試せないので、まず「1 つだけ失敗する」場合を全部試します。

**確率で調べる**: `complete_func` で、決めた確率で失敗するノードを作り、ツリーを何千回も実行すると、全体の成功率を見積もれます。やり直しの回数を 2 回から 3 回にする価値があるかを、実機を使わずに比べられます。
