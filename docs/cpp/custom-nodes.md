# カスタムノードの作り方

ノードを作るとは、「**どんな種類か**」を選び、「**何をするか**」を決まった関数に書くことです。種類ごとの土台(基底クラス)が、呼び出しの順番や中断を引き受けてくれます。

迷ったら、次の順で選びます。

1. 質問に答えるだけ → `ConditionNode`
2. 数ミリ秒で終わる → `SyncActionNode`
3. それより長い → `StatefulActionNode`

継承と `override` の意味は[継承と override](../basics/prerequisites.md#継承と-override)にあります。

## 基底クラスの選び方

| 作りたいもの | 基底クラス | 備考 |
|---|---|---|
| すぐ終わる処理 | [`SyncActionNode`](#syncactionnode) | RUNNING を返すと例外 |
| 時間のかかる処理 | [`StatefulActionNode`](#statefulactionnode) | **非同期ならまずこれ** |
| 止まってしまう関数しかない処理 | [`ThreadedAction`](#threadedaction) | 別スレッドで動く。正しく書くのが難しい |
| 待ちながら順に進む処理 | [`CoroActionNode`](#coroactionnode) | コルーチン |
| 条件の確認 | [`ConditionNode`](#conditionnode) | RUNNING を返してはいけない |
| 子が 1 つ | [`DecoratorNode`](#decoratornode) | |
| 子が複数 | [`ControlNode`](#controlnode) | |
| 関数 1 つで済むもの | [`registerSimpleAction` など](#関数だけで登録する) | クラスが要らない |

## 共通の決まり

ポートを持つクラスには、次の 2 つが必要です。

1. `(const std::string& name, const BT::NodeConfig& config)` を受け取るコンストラクタ
2. `static BT::PortsList providedPorts()`

登録は `factory.registerNodeType<クラス>("ID")` で行います。ID が XML のタグ名になります。ポートの読み書きは[ポートと Blackboard](../basics/ports-and-blackboard.md) を見てください。

## SyncActionNode

1 回の `tick()` で終わる処理です。

```cpp
class SaySomething : public BT::SyncActionNode
{
public:
  SaySomething(const std::string& name, const BT::NodeConfig& config)
    : BT::SyncActionNode(name, config)
  {}

  static BT::PortsList providedPorts()
  {
    return { BT::InputPort<std::string>("message", "話す内容") };
  }

  BT::NodeStatus tick() override
  {
    auto msg = getInput<std::string>("message");
    if(!msg)
    {
      throw BT::RuntimeError("missing port [message]: ", msg.error());
    }
    std::cout << "Robot says: " << msg.value() << std::endl;
    return BT::NodeStatus::SUCCESS;
  }
};
```

## StatefulActionNode

始める、確認する、中断するの 3 つに分けて書きます。

| 関数 | いつ呼ばれるか | すること |
|---|---|---|
| `onStart()` | IDLE から始まるときに 1 回 | 依頼を送る。RUNNING を返す |
| `onRunning()` | RUNNING の間、tick のたび | 終わったか確認する。**待たずにすぐ戻る** |
| `onHalted()` | RUNNING の間に中断されたとき | 依頼を取り消す、後始末をする |

公式サンプルの `MoveBaseAction` です。

出典: [`sample_nodes/movebase_node.cpp` L13–L27](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/sample_nodes/movebase_node.cpp#L13-L27)

```cpp
BT::NodeStatus MoveBaseAction::onStart()
{
  if(!getInput<Pose2D>("goal", _goal))
  {
    throw BT::RuntimeError("missing required input [goal]");
  }
  printf("[ MoveBase: SEND REQUEST ]. goal: x=%.1f y=%.1f theta=%.1f\n", _goal.x, _goal.y,
         _goal.theta);

  // We use this counter to simulate an action that takes a certain
  // amount of time to be completed (220 ms)
  _completion_time = chr::system_clock::now() + chr::milliseconds(220);

  return BT::NodeStatus::RUNNING;
}
```

出典: [`sample_nodes/movebase_node.cpp` L29–L43](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/sample_nodes/movebase_node.cpp#L29-L43)

```cpp
BT::NodeStatus MoveBaseAction::onRunning()
{
  // Pretend that we are checking if the reply has been received
  // you don't want to block inside this function too much time.
  std::this_thread::sleep_for(chr::milliseconds(10));

  // Pretend that, after a certain amount of time,
  // we have completed the operation
  if(chr::system_clock::now() >= _completion_time)
  {
    std::cout << "[ MoveBase: FINISHED ]" << std::endl;
    return BT::NodeStatus::SUCCESS;
  }
  return BT::NodeStatus::RUNNING;
}
```

出典: [`sample_nodes/movebase_node.cpp` L45–L48](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/sample_nodes/movebase_node.cpp#L45-L48)

```cpp
void MoveBaseAction::onHalted()
{
  printf("[ MoveBase: ABORTED ]");
}
```

基底クラスは、状態に応じて呼び分けているだけです。

出典: [`src/action_node.cpp` L174–L198](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/action_node.cpp#L174-L198)

```cpp
NodeStatus StatefulActionNode::tick()
{
  const NodeStatus prev_status = status();

  if(prev_status == NodeStatus::IDLE)
  {
    const NodeStatus new_status = onStart();
    if(new_status == NodeStatus::IDLE)
    {
      throw LogicError("StatefulActionNode::onStart() must not return IDLE");
    }
    return new_status;
  }
  //------------------------------------------
  if(prev_status == NodeStatus::RUNNING)
  {
    const NodeStatus new_status = onRunning();
    if(new_status == NodeStatus::IDLE)
    {
      throw LogicError("StatefulActionNode::onRunning() must not return IDLE");
    }
    return new_status;
  }
  return prev_status;
}
```

### 注意点

- `onHalted()` を空にしないでください。ノードが止まっても、依頼した先のロボットは動き続けます。
- 別のスレッドで処理が終わったことを知ったら、`emitWakeUpSignal()` を呼びます。次の tick がすぐ来ます。

## ThreadedAction

`tick()` を別スレッドで実行します。止まってしまう関数を呼ぶしかないときの手段です。

```cpp
class Heavy : public BT::ThreadedAction
{
public:
  Heavy(const std::string& name, const BT::NodeConfig& config)
    : BT::ThreadedAction(name, config)
  {}

  static BT::PortsList providedPorts() { return {}; }

  BT::NodeStatus tick() override
  {
    for(int i = 0; i < 10; i++)
    {
      if(isHaltRequested())            // こまめに確認する
      {
        return BT::NodeStatus::IDLE;   // 中断されたら IDLE を返す
      }
      std::this_thread::sleep_for(std::chrono::milliseconds(5));
    }
    return BT::NodeStatus::SUCCESS;
  }
};
```

### 注意点

- `halt()` は、`tick()` が終わるまで**待ちます**。`isHaltRequested()` を確認しないと、中断したときにツリー全体が止まります。
- **4.11.2 より前では、事前・事後条件が効きません**。4.9.0 で `_onSuccess` を付けて動かすと、実行されませんでした。4.11.2 のソースでは対応しています(公式のガイドにはまだ「使えない」と書かれています)。

## CoroActionNode

`setStatusRunningAndYield()` を呼ぶと RUNNING を返して戻り、次の tick で**その続きから**始まります。

```cpp
BT::NodeStatus tick() override
{
  sendRequest();
  while(!replyReceived())
  {
    setStatusRunningAndYield();   // ここで RUNNING を返し、次の tick で戻ってくる
  }
  return BT::NodeStatus::SUCCESS;
}

void halt() override
{
  cancelRequest();
  BT::CoroActionNode::halt();     // 必ず基底クラスの halt() を呼ぶ
}
```

上から順に書けるので、何段階もある通信に向いています。

## ConditionNode

```cpp
class IsNear : public BT::ConditionNode
{
public:
  IsNear(const std::string& name, const BT::NodeConfig& config)
    : BT::ConditionNode(name, config)
  {}

  static BT::PortsList providedPorts()
  {
    return { BT::InputPort<double>("distance") };
  }

  BT::NodeStatus tick() override
  {
    auto distance = getInput<double>("distance");
    if(!distance)
    {
      throw BT::RuntimeError("missing port [distance]: ", distance.error());
    }
    return distance.value() < 0.5 ? BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
  }
};
```

## DecoratorNode

子は `child_node_` です。子の結果を表示する例です。

```cpp
class LogResult : public BT::DecoratorNode
{
public:
  LogResult(const std::string& name, const BT::NodeConfig& config)
    : BT::DecoratorNode(name, config)
  {}

  static BT::PortsList providedPorts() { return {}; }

private:
  BT::NodeStatus tick() override
  {
    setStatus(BT::NodeStatus::RUNNING);
    const BT::NodeStatus child_status = child_node_->executeTick();

    if(BT::isStatusCompleted(child_status))   // SUCCESS か FAILURE
    {
      std::cout << child_node_->name() << ": " << BT::toStr(child_status) << std::endl;
      resetChild();                           // 子を IDLE に戻す
    }
    return child_status;                      // RUNNING と SKIPPED はそのまま返す
  }
};
```

## ControlNode

子は `children_nodes_` です。1 つをランダムに選ぶ例です。

```cpp
class RandomPick : public BT::ControlNode
{
public:
  RandomPick(const std::string& name, const BT::NodeConfig& config)
    : BT::ControlNode(name, config)
  {}

  static BT::PortsList providedPorts() { return {}; }

private:
  size_t index_ = 0;

  BT::NodeStatus tick() override
  {
    if(status() == BT::NodeStatus::IDLE)   // 新しく始まるときだけ選ぶ
    {
      index_ = std::rand() % childrenCount();
    }
    setStatus(BT::NodeStatus::RUNNING);

    const BT::NodeStatus child_status = children_nodes_[index_]->executeTick();
    if(BT::isStatusCompleted(child_status))
    {
      resetChildren();
    }
    return child_status;
  }
};
```

### Decorator と Control の決まり

- 子は `tick()` ではなく **`executeTick()`** で呼びます。事前・事後条件やログが働くのは `executeTick()` だけです。
- 子が完了したら `resetChild()` / `resetChildren()` で IDLE に戻します。
- 子が **SKIPPED** を返す場合も考えます。普通は「実行されなかった」とみなして次へ進むか、そのまま返します。
- メンバ変数に状態を持つなら、`halt()` を上書きして初期化します。その中で基底クラスの `halt()` も呼びます。

## 関数だけで登録する

```cpp
factory.registerSimpleAction("OpenGripper",
    [&](BT::TreeNode&) { return gripper.open(); });

factory.registerSimpleCondition("CheckBattery",
    [&](BT::TreeNode&) { return checkBattery(); });

// ポートも使える
factory.registerSimpleAction("Say",
    [](BT::TreeNode& self) {
      std::cout << self.getInput<std::string>("message").value() << std::endl;
      return BT::NodeStatus::SUCCESS;
    },
    { BT::InputPort<std::string>("message") });
```

`registerSimpleAction` で作れるのは同期アクションだけです。

## コンストラクタに引数を渡す

ロボットの制御クラスなどを渡したいときは、登録時に追加の引数を書きます。

```cpp
// コンストラクタ: MyNode(const std::string&, const BT::NodeConfig&, int, std::string)
factory.registerNodeType<MyNode>("MyNode", 42, "hello");

// 参照で渡す
factory.registerNodeType<Drive>("Drive", std::ref(robot));
```

ツリーを作った後で設定する方法もあります。

```cpp
tree.applyVisitor([](BT::TreeNode* node) {
  if(auto* my_node = dynamic_cast<MyNode*>(node))
  {
    my_node->initialize(69, "value");
  }
});
```

## プラグインにする

ノードを共有ライブラリに分け、実行時に読み込めます。

```cpp
// ノード側 (.cpp)
BT_REGISTER_NODES(factory)
{
  factory.registerNodeType<SaySomething>("SaySomething");
}

// 使う側
factory.registerFromPlugin("./libmy_nodes.so");
```

ノード側をビルドするときは `BT_PLUGIN_EXPORT` の定義が必要です。

```cmake
add_library(my_nodes SHARED my_nodes.cpp)
target_link_libraries(my_nodes behaviortree_cpp::behaviortree_cpp)
target_compile_definitions(my_nodes PRIVATE BT_PLUGIN_EXPORT)
```

## 発展

### 状態遷移図としてのノード

`StatefulActionNode` は、それ自体が小さな状態遷移図です。どの矢印でも正しく動くかを確かめます。

| 変化 | 呼ばれる関数 | 確かめること |
|---|---|---|
| IDLE → RUNNING | `onStart()` | 前回の記憶が残っていないか |
| RUNNING → RUNNING | `onRunning()` | 待たずに戻るか |
| RUNNING → SUCCESS / FAILURE | `onRunning()` | 指令が出たままにならないか |
| RUNNING → IDLE | `onHalted()` | 安全に止まるか。**止まるまで待たずに**戻るか |

### 中断の完了は別の問題

`onHalted()` は「止まれ」と伝えて、すぐ戻ります。しかし、ロボットは慣性で少し動き続けます。次の行動が停止を前提にするなら、「止まったか」を調べる Condition を間に置きます。

### 制御ループを中に書かない

tick の間隔は正確ではありません。PID などの計算は、一定の周期で動く別のプログラムに任せ、ノードは目標値の設定と監視だけを行います。[標本化の説明](../basics/theory.md#7-tick-は標本化である)

### スレッドを使うとき

別のスレッドと共有する変数は、`std::mutex` か `std::atomic` で守ります。守らないと、**データ競合**になり、めったに起きず再現もしない不具合の原因になります。GCC と Clang の `-fsanitize=thread` で見つけられることがあります。
