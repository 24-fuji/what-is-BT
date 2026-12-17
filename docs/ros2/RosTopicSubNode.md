# RosTopicSubNode

トピックを購読し、**届いた最新のメッセージを見て SUCCESS か FAILURE を返す**ノードを作るための基底クラスです。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。 QoS の表だけは、ROS 2 Humble の標準機能(rclpy)で同じ設定の購読を作り、実測した結果です。

## イメージ

**掲示板を見に行く人**です。tick のたびに見に行き、新しい紙があれば読みます。新しい紙が来るまで待つのではなく、「あったか、なかったか」をすぐに答えます。

## 基本情報

| 分類 | 子の数 | ヘッダー |
|---|---|---|
| Condition | 0 | `behaviortree_ros2/bt_topic_sub_node.hpp` |

Condition なので、RUNNING は返せません。返すと例外になります。

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `topic_name` | 入力 | string | 登録時の `default_port_value` | トピックの名前 |

## 動作

| 関数 | 必須 | 説明 |
|---|---|---|
| `onTick(last_msg)` | ○ | tick のたびに呼ばれる。前回の tick から新しいメッセージがなければ `last_msg` は空 (`nullptr`) |
| `latchLastMessage()` | | `true` を返すと、新しいものが来なくても最後のメッセージを渡し続ける。既定は `false` |

| 前回の tick の後に | `latchLastMessage()` が `false` | `true` |
|---|---|---|
| 1 つ届いた | そのメッセージ | そのメッセージ |
| 10 個届いた | **最後の 1 つだけ** | 最後の 1 つだけ |
| 届いていない | 空 | 前と同じメッセージ |
| まだ一度も届いていない | 空 | 空 |

## C++ で書く

電池の残量がしきい値より大きいかを調べる例です。

```cpp
#include <behaviortree_ros2/bt_topic_sub_node.hpp>
#include <std_msgs/msg/float32.hpp>

class IsBatteryHigh : public BT::RosTopicSubNode<std_msgs::msg::Float32>
{
public:
  IsBatteryHigh(const std::string& name, const BT::NodeConfig& conf,
                const BT::RosNodeParams& params)
    : RosTopicSubNode<std_msgs::msg::Float32>(name, conf, params)
  {}

  static BT::PortsList providedPorts()
  {
    return providedBasicPorts({ BT::InputPort<double>("min", 20.0, "しきい値") });
  }

  // 残量は変化が遅いので、最後の値を使い続ける
  bool latchLastMessage() const override
  {
    return true;
  }

  BT::NodeStatus onTick(const std::shared_ptr<std_msgs::msg::Float32>& last_msg) override
  {
    if(!last_msg)                       // まだ一度も届いていない
    {
      return BT::NodeStatus::FAILURE;   // 分からないときは、安全な側に答える
    }
    auto min = getInput<double>("min");
    if(!min)
    {
      throw BT::RuntimeError("missing port [min]: ", min.error());
    }
    return last_msg->data > min.value() ? BT::NodeStatus::SUCCESS
                                        : BT::NodeStatus::FAILURE;
  }
};
```

**`last_msg` が空かどうかを、必ず先に確かめます。** 確かめずに `last_msg->data` と書くと、プログラムが落ちます。

## XML で書く

電池が十分な間だけ、動作を続けます。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RosTopicSubExample">
    <ReactiveSequence>
      <IsBatteryHigh topic_name="battery_level" min="20.0"/>
      <SleepAction action_name="sleep_service" msec="10000"/>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/ros2.xml`](../../examples/ros2.xml) の `RosTopicSubExample`

## Groot2 で編集する

![Groot2 での RosTopicSubNode](../images/ros2/RosTopicSubExample.png)

[モデルを加えて](registration.md#groot2-のモデル)から使います。種類は **Condition** です。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`behaviortree_ros2/include/behaviortree_ros2/bt_topic_sub_node.hpp` L290–L324](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/include/behaviortree_ros2/bt_topic_sub_node.hpp#L290-L324)

```cpp
inline NodeStatus RosTopicSubNode<T>::tick()
{
  // First, check if the subscriber_ is valid and that the name of the
  // topic_name in the port didn't change.
  // otherwise, create a new subscriber
  std::string topic_name;
  getInput("topic_name", topic_name);

  if(!topic_name.empty() && topic_name != "__default__placeholder__" &&
     topic_name != topic_name_)
  {
    sub_instance_.reset();
  }

  if(!sub_instance_)
  {
    createSubscriber(topic_name);
  }

  auto CheckStatus = [](NodeStatus status) {
    if(!isStatusCompleted(status))
    {
      throw std::logic_error("RosTopicSubNode: the callback must return"
                             "either SUCCESS or FAILURE");
    }
    return status;
  };
  sub_instance_->callback_group_executor.spin_some();
  auto status = CheckStatus(onTick(last_msg_));
  if(!latchLastMessage())
  {
    last_msg_.reset();
  }
  return status;
}
```

購読を作る部分です。`create_subscription` の 2 つ目の引数 `1` が、ためておく数です。

出典: [`behaviortree_ros2/include/behaviortree_ros2/bt_topic_sub_node.hpp` L166–L184](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/include/behaviortree_ros2/bt_topic_sub_node.hpp#L166-L184)

```cpp
inline RosTopicSubNode<T>::SubscriberInstance::SubscriberInstance(
    std::shared_ptr<rclcpp::Node> node, const std::string& topic_name)
{
  // create a callback group for this particular instance
  callback_group =
      node->create_callback_group(rclcpp::CallbackGroupType::MutuallyExclusive, false);
  callback_group_executor.add_callback_group(callback_group,
                                             node->get_node_base_interface());

  rclcpp::SubscriptionOptions option;
  option.callback_group = callback_group;

  // The callback will broadcast to all the instances of RosTopicSubNode<T>
  auto callback = [this](const std::shared_ptr<T> msg) {
    last_msg = msg;
    broadcaster(msg);
  };
  subscriber = node->create_subscription<T>(topic_name, 1, callback, option);
}
```

同じトピックを使うノードがいくつあっても、購読は 1 つを共有し、届いたメッセージを全員に配ります。

## 注意点

### QoS が固定で、つながらないトピックがある

上のコードのとおり、QoS(通信の品質の設定)は「1 件だけためる、再送あり (reliable)、過去の分は受け取らない (volatile)」で**固定**です。変える引数はありません。

同じ設定の購読を作り、相手を変えて受信数を数えました。

| 送る側の設定 | 送った数 | 届いた数 |
|---|---|---|
| reliable | 16306 | 16306 |
| **best effort** | 42 | **0** |
| transient local(購読する前に 3 件を送信) | 3 | **0** |
| reliable(tick の間に 10 件を送信) | 10 | 1(最後の値) |

- **カメラや LiDAR のトピックは、best effort で送られることが多く、その場合は 1 件も届きません。** プログラムは止まらず、`last_msg` がずっと空になるだけなので、気づきにくい問題です。
- `/map` のような「一度だけ送って残しておく」トピックも、先に送られた分は届きません。

調べ方と対処です。

```bash
ros2 topic info -v /scan      # Reliability と Durability を見る
```

1. 送る側の設定を変えられるなら、reliable にする。
2. 変えられないなら、自分で購読を作り、値を [Blackboard に書く](TreeExecutionServer.md#グローバルな-blackboard-に値を流す)。
3. 中継する ROS ノードを間に置く。

### 古い値に気をつける

- tick されない間、通信は処理されません。しばらく tick されなかったノードが次に受け取るのは、**最後に届いていた 1 件**です。それは何秒も前のものかもしれません。
- `latchLastMessage()` を `true` にすると、送る側が壊れても、最後の値で判断し続けます。

時刻の付いた型(`header.stamp` を持つもの)を使い、古さを確かめます。

```cpp
// now() は ROS ノードの時計。基底クラスの node_ から取る
auto node = node_.lock();
const double age = (node->now() - rclcpp::Time(last_msg->header.stamp)).seconds();
if(age > 1.0)
{
  return BT::NodeStatus::FAILURE;       // 1 秒より古ければ信用しない
}
```

### 全部のメッセージを処理する用途には使えない

残るのは最新の 1 件だけです。ボタンが押された回数のように、1 件も落とせないデータは、自分で購読を作ってためます。

## 発展

- これは**標本化**そのものです。100 Hz のセンサを 10 Hz で tick すると、10 件のうち 9 件は見ません。間に起きた短い異常を見逃さないためには、センサに近い側で検出し、「異常があった」ことを保持して送ります。[標本化の説明](../basics/theory.md#7-tick-は標本化である)
- しきい値の近くで値が揺れると、上の例の `SleepAction` は開始と中断を繰り返します。しかも、ROS のアクションの中断はツリーを止めます。[ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)を、`min` と別の「再開する値」として入れるとよいでしょう。
- 「データが来ない」ことを FAILURE にするか、別の扱いにするかは設計の判断です。安全に関わる条件では、**分からないなら危険とみなす**のが基本です。
