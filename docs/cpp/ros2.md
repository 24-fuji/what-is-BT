# ROS 2 で使う

公式の [BehaviorTree.ROS2](https://github.com/BehaviorTree/BehaviorTree.ROS2) に、ROS 2 の通信を行うノードの基底クラスがあります。BT.CPP 4.6 以降、ROS 2 Humble 以降で使えます。

| クラス | 用途 | ヘッダー | 分類 |
|---|---|---|---|
| `RosActionNode<T>` | アクションを呼ぶ | `bt_action_node.hpp` | 非同期の Action |
| `RosServiceNode<T>` | サービスを呼ぶ | `bt_service_node.hpp` | 非同期の Action |
| `RosTopicSubNode<T>` | トピックを受け取る | `bt_topic_sub_node.hpp` | Condition |
| `RosTopicPubNode<T>` | トピックを送る | `bt_topic_pub_node.hpp` | Condition |

> **用語に注意**: BT の「ノード」「アクション」と、ROS の「ノード」「アクション」は別のものです。
>
> このページのコードは、公式の文書とソースをもとにしています。このドキュメントの作成時にはコンパイルしていません。

## はじめての人へ

ROS 2 では、ロボットの機能を小さなプログラム(ROS のノード)に分け、通信でつなぎます。BT は、その中の**司令塔**になります。言葉の意味は [ROS 2 の言葉](../basics/prerequisites.md#ros-2-の言葉)にあります。

| やりたいこと | ROS の通信 | BT のクラス |
|---|---|---|
| 移動のような、時間のかかる仕事を頼む | アクション | `RosActionNode` |
| 設定の変更のような、すぐ終わる仕事を頼む | サービス | `RosServiceNode` |
| センサの値を読む | トピック(受信) | `RosTopicSubNode` |
| 状態を知らせる | トピック(送信) | `RosTopicPubNode` |

## 全体の考え方

- ツリーを実行する ROS ノードを **1 つ**用意し、行動の判断をそこに集める。
- 他の ROS ノードは、アクションやサービスとして機能を提供するだけにする。

## アクションを呼ぶ

```cpp
#include <behaviortree_ros2/bt_action_node.hpp>
#include "action_tutorials_interfaces/action/fibonacci.hpp"

using Fibonacci = action_tutorials_interfaces::action::Fibonacci;
using namespace BT;

class FibonacciAction : public RosActionNode<Fibonacci>
{
public:
  FibonacciAction(const std::string& name, const NodeConfig& conf,
                  const RosNodeParams& params)
    : RosActionNode<Fibonacci>(name, conf, params)
  {}

  // 自分のポートを、基底クラスのポートに加える
  static PortsList providedPorts()
  {
    return providedBasicPorts({ InputPort<unsigned>("order") });
  }

  // tick されたとき: ゴールを作る。false を返すと失敗になる
  bool setGoal(RosActionNode::Goal& goal) override
  {
    return static_cast<bool>(getInput("order", goal.order));
  }

  // 結果が届いたとき: SUCCESS か FAILURE を返す
  NodeStatus onResultReceived(const WrappedResult& wr) override
  {
    RCLCPP_INFO(logger(), "%zu 個の結果を受信", wr.result->sequence.size());
    return NodeStatus::SUCCESS;
  }

  // 通信に失敗したとき
  NodeStatus onFailure(ActionNodeErrorCode error) override
  {
    RCLCPP_ERROR(logger(), "Error: %d", static_cast<int>(error));
    return NodeStatus::FAILURE;
  }

  // 途中経過が届いたとき: 普通は RUNNING。完了扱いにすると自動で取り消しを送る
  NodeStatus onFeedback(const std::shared_ptr<const Feedback> feedback) override
  {
    return NodeStatus::RUNNING;
  }
};
```

ツリーが中断されると、ROS のアクションにも自動で取り消しが送られます。

## サービスを呼ぶ

```cpp
#include <behaviortree_ros2/bt_service_node.hpp>
#include "example_interfaces/srv/add_two_ints.hpp"

using AddTwoInts = example_interfaces::srv::AddTwoInts;
using namespace BT;

class AddTwoIntsNode : public RosServiceNode<AddTwoInts>
{
public:
  AddTwoIntsNode(const std::string& name, const NodeConfig& conf,
                 const RosNodeParams& params)
    : RosServiceNode<AddTwoInts>(name, conf, params)
  {}

  static PortsList providedPorts()
  {
    return providedBasicPorts({ InputPort<unsigned>("A"), InputPort<unsigned>("B") });
  }

  bool setRequest(Request::SharedPtr& request) override
  {
    getInput("A", request->a);
    getInput("B", request->b);
    return true;
  }

  NodeStatus onResponseReceived(const Response::SharedPtr& response) override
  {
    RCLCPP_INFO(logger(), "Sum: %ld", response->sum);
    return NodeStatus::SUCCESS;
  }
};
```

## トピックを受け取る

```cpp
#include <behaviortree_ros2/bt_topic_sub_node.hpp>
#include <std_msgs/msg/string.hpp>

class ReceiveString : public BT::RosTopicSubNode<std_msgs::msg::String>
{
public:
  ReceiveString(const std::string& name, const BT::NodeConfig& conf,
                const BT::RosNodeParams& params)
    : RosTopicSubNode<std_msgs::msg::String>(name, conf, params)
  {}

  static BT::PortsList providedPorts()
  {
    return providedBasicPorts({});
  }

  // 前回の tick の後に新しいメッセージがなければ nullptr
  BT::NodeStatus onTick(const std::shared_ptr<std_msgs::msg::String>& last_msg) override
  {
    return last_msg ? BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
  }
};
```

既定では、受け取ったメッセージは 1 回の tick で使い切ります。最後のメッセージを残しておきたいときは、`latchLastMessage()` を上書きして `true` を返します。

## 登録する

`RosNodeParams` で ROS ノードと名前を渡します。

```cpp
auto node = std::make_shared<rclcpp::Node>("bt_executor");

BT::RosNodeParams params;
params.nh = node;
params.default_port_value = "fibonacci";   // アクション、サービス、トピックの名前

BT::BehaviorTreeFactory factory;
factory.registerNodeType<FibonacciAction>("Fibonacci", params);
```

| 項目 | 既定値 | 意味 |
|---|---|---|
| `nh` | — | ROS ノード |
| `default_port_value` | — | 接続先の名前。XML のポートでも指定できる |
| `server_timeout` | 1000 ms | 応答を待つ時間 |
| `wait_for_server_timeout` | 500 ms | 最初にサーバーを探す時間 |

XML 側では、接続先をポートで変えられます。

```xml
<Fibonacci order="5" action_name="other_fibonacci"/>
```

## ツリーを ROS のアクションとして公開する

`TreeExecutionServer` を使うと、外から「このツリーを実行して」と頼めるようになります。詳しくは公式の [TreeExecutionServer の説明](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/humble/behaviortree_ros2/tree_execution_server.md)を見てください。

## 発展

- **中断できる仕事はアクションにします。** サービスには取り消しの仕組みがないので、BT が中断しても、頼んだ先の処理は続きます。
- **取り消しを送ることと、止まることは別です。** アクションサーバーの側で、取り消しを受けたらすぐ安全に止まるように作ります。
- **速度指令をツリーから出さないでください。** ツリーの tick は一定の周期ではありません。速度指令は、一定周期で動く制御ノードから出します。
- **通信が切れたとき**に備え、モーターに近い側で「一定時間、指令が来なければ止まる」監視を入れます。BT の側では、`server_timeout` と `onFailure()` で別の手段へ進みます。
- **時刻を確かめます。** 受け取ったメッセージの `header.stamp` を見て、古い値で判断しないようにします。
