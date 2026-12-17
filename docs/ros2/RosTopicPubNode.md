# RosTopicPubNode

tick のたびに、トピックへ**メッセージを 1 つ送る**ノードを作るための基底クラスです。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。

## イメージ

**館内放送**です。話したら終わりで、誰が聞いたかは分かりません。

## 基本情報

| 分類 | 子の数 | ヘッダー |
|---|---|---|
| Condition | 0 | `behaviortree_ros2/bt_topic_pub_node.hpp` |

送るという動作をしますが、基底クラスは `ConditionNode` です。Groot2 のモデルでも **Condition** にします。

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `topic_name` | 入力 | string | 登録時の `default_port_value` | トピックの名前 |

## 動作

書く関数は `setMessage(msg)` だけです。`msg` に値を入れ、`true` を返すと送信して SUCCESS、`false` を返すと送らずに FAILURE になります。

## C++ で書く

```cpp
#include <behaviortree_ros2/bt_topic_pub_node.hpp>
#include <std_msgs/msg/string.hpp>

class PublishString : public BT::RosTopicPubNode<std_msgs::msg::String>
{
public:
  PublishString(const std::string& name, const BT::NodeConfig& conf,
                const BT::RosNodeParams& params)
    : RosTopicPubNode<std_msgs::msg::String>(name, conf, params)
  {}

  static BT::PortsList providedPorts()
  {
    return providedBasicPorts({ BT::InputPort<std::string>("text") });
  }

  bool setMessage(std_msgs::msg::String& msg) override
  {
    return static_cast<bool>(getInput("text", msg.data));   // 値がなければ送らない
  }
};
```

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RosTopicPubExample">
    <Sequence>
      <PublishString topic_name="robot_status" text="作業開始"/>
      <SleepAction action_name="sleep_service" msec="2000"/>
      <PublishString topic_name="robot_status" text="作業終了"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/ros2.xml`](../../examples/ros2.xml) の `RosTopicPubExample`

## Groot2 で編集する

![Groot2 での RosTopicPubNode](../images/ros2/RosTopicPubExample.png)

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`behaviortree_ros2/include/behaviortree_ros2/bt_topic_pub_node.hpp` L167–L189](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/include/behaviortree_ros2/bt_topic_pub_node.hpp#L167-L189)

```cpp
inline NodeStatus RosTopicPubNode<T>::tick()
{
  // First, check if the subscriber_ is valid and that the name of the
  // topic_name in the port didn't change.
  // otherwise, create a new subscriber
  if(!publisher_ || (status() == NodeStatus::IDLE && topic_name_may_change_))
  {
    std::string topic_name;
    getInput("topic_name", topic_name);
    if(prev_topic_name_ != topic_name)
    {
      createPublisher(topic_name);
    }
  }

  T msg;
  if(!setMessage(msg))
  {
    return NodeStatus::FAILURE;
  }
  publisher_->publish(msg);
  return NodeStatus::SUCCESS;
}
```

## 注意点

- **SUCCESS は「送った」であって、「届いた」ではありません。** 届いたことを確かめたいなら、サービスかアクションを使います。
- **最初の 1 回は、相手に届かないことがあります。** `topic_name="{name}"` のように Blackboard から読む場合、送信者は最初の tick で作られ、その直後に送ります。受け取る側がまだ見つかっていなければ失われます。名前を XML に直接書くと、ツリーを作るときに準備されるので、余裕ができます。
- QoS は「1 件だけためる、reliable、volatile」で固定です。後から購読した相手には、過去の分は届きません。
- `ReactiveSequence` の前のほうに置くと、**毎 tick 送り続けます**。
- `params.nh` の ROS ノードがすでになくなっていると、ノードを作るときに例外になります。

## 発展

**速度指令 (`cmd_vel`) を、このノードで送らないでください。** 理由は 3 つあります。

1. 間隔が、ツリーの tick に左右されます。他のノードが時間を使うと途切れます。
2. 中断されても、「止まれ」は送られません。このノードには、中断のときの処理がありません。
3. 加速度の制限や障害物の確認を、ツリーの側で行うことになります。

一定の周期で動く制御ノードをアクションサーバーとして作り、ツリーからは目標だけを渡します。[設計と実時間性](design.md)
