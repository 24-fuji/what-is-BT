# RosServiceNode

ROS のサービスを呼ぶノードを作るための基底クラスです。**要求を送り、応答を待つ**間、RUNNING を返します。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。

## イメージ

**窓口での質問**です。聞くと、すぐに答えが返ります。途中経過はなく、聞いた後で「やっぱりやめます」とも言えません。

## 基本情報

| 分類 | 子の数 | ヘッダー |
|---|---|---|
| Action(非同期) | 0 | `behaviortree_ros2/bt_service_node.hpp` |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `service_name` | 入力 | string | 空 | サービスの名前。空なら、登録時の `default_port_value` を使う |

## 動作

| 関数 | 必須 | いつ呼ばれるか | 返すもの |
|---|---|---|---|
| `setRequest(request)` | ○ | 始まるときに 1 回 | 送ってよければ `true` |
| `onResponseReceived(response)` | ○ | 応答が届いたとき | SUCCESS か FAILURE |
| `onFailure(error)` | | うまくいかなかったとき | SUCCESS か FAILURE(既定は FAILURE) |

| `onFailure` の値 | 意味 |
|---|---|
| `SERVICE_UNREACHABLE` | 始めるときに、サービスが見つからない |
| `SERVICE_TIMEOUT` | `server_timeout`(既定 1 秒)の間に応答がない |
| `INVALID_REQUEST` | `setRequest()` が `false` を返した |
| `SERVICE_ABORTED` | 定義だけがあり、0.3.0 のソースではどこからも使われていない |

## C++ で書く

公式サンプルの、真偽値を設定するサービスです。

出典: [`btcpp_ros2_samples/src/set_bool_node.hpp` L8–L29](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/set_bool_node.hpp#L8-L29)

```cpp
class SetBoolService : public BT::RosServiceNode<SetBool>
{
public:
  explicit SetBoolService(const std::string& name, const BT::NodeConfig& conf,
                          const BT::RosNodeParams& params)
    : RosServiceNode<SetBool>(name, conf, params)
  {}

  static BT::PortsList providedPorts()
  {
    return providedBasicPorts({ BT::InputPort<bool>("value") });
  }

  bool setRequest(Request::SharedPtr& request) override;

  BT::NodeStatus onResponseReceived(const Response::SharedPtr& response) override;

  virtual BT::NodeStatus onFailure(BT::ServiceNodeErrorCode error) override;

private:
  std::string service_suffix_;
};
```

出典: [`btcpp_ros2_samples/src/set_bool_node.cpp` L3–L8](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/set_bool_node.cpp#L3-L8)

```cpp
bool SetBoolService::setRequest(Request::SharedPtr& request)
{
  getInput("value", request->data);
  std::cout << "setRequest " << std::endl;
  return true;
}
```

出典: [`btcpp_ros2_samples/src/set_bool_node.cpp` L10–L23](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/set_bool_node.cpp#L10-L23)

```cpp
BT::NodeStatus SetBoolService::onResponseReceived(const Response::SharedPtr& response)
{
  std::cout << "onResponseReceived " << std::endl;
  if(response->success)
  {
    RCLCPP_INFO(logger(), "SetBool service succeeded.");
    return BT::NodeStatus::SUCCESS;
  }
  else
  {
    RCLCPP_INFO(logger(), "SetBool service failed: %s", response->message.c_str());
    return BT::NodeStatus::FAILURE;
  }
}
```

「応答が届いた」ことと「頼んだことが成功した」ことは別です。**応答の中身の `success` を必ず確かめます**。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RosServiceExample">
    <RetryUntilSuccessful num_attempts="3">
      <SetBool service_name="robotA/set_bool" value="true"/>
    </RetryUntilSuccessful>
  </BehaviorTree>
</root>
```

サンプル: [`examples/ros2.xml`](../../examples/ros2.xml) の `RosServiceExample`

## Groot2 で編集する

![Groot2 での RosServiceNode](../images/ros2/RosServiceExample.png)

[モデルを加えて](registration.md#groot2-のモデル)から使います。種類は **Action** です。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。送った後の処理です。

出典: [`behaviortree_ros2/include/behaviortree_ros2/bt_service_node.hpp` L379–L419](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/include/behaviortree_ros2/bt_service_node.hpp#L379-L419)

```cpp
if(status() == NodeStatus::RUNNING)
{
  srv_instance_->callback_executor.spin_some();

  // FIRST case: check if the goal request has a timeout
  if(!response_received_)
  {
    auto const nodelay = std::chrono::milliseconds(0);
    auto const timeout =
        rclcpp::Duration::from_seconds(double(service_timeout_.count()) / 1000);

    auto ret = srv_instance_->callback_executor.spin_until_future_complete(
        future_response_, nodelay);

    if(ret != rclcpp::FutureReturnCode::SUCCESS)
    {
      if((now() - time_request_sent_) > timeout)
      {
        return CheckStatus(onFailure(SERVICE_TIMEOUT));
      }
      else
      {
        return NodeStatus::RUNNING;
      }
    }
    else
    {
      response_received_ = true;
      response_ = future_response_.get();
      future_response_ = {};

      if(!response_)
      {
        throw RuntimeError("Request was rejected by the service");
      }
    }
  }

  // SECOND case: response received
  return CheckStatus(onResponseReceived(response_));
}
```

中断されたときの処理は、これだけです。

出典: [`behaviortree_ros2/include/behaviortree_ros2/bt_service_node.hpp` L424–L430](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/include/behaviortree_ros2/bt_service_node.hpp#L424-L430)

```cpp
inline void RosServiceNode<T>::halt()
{
  if(status() == NodeStatus::RUNNING)
  {
    resetStatus();
  }
}
```

## 注意点

- **中断しても、頼んだ先の処理は止まりません。** 上の `halt()` は、自分の状態を戻すだけです。時間のかかる仕事や、止める必要のある仕事には [RosActionNode](RosActionNode.md) を使います。
- **時間切れは「実行されなかった」ではありません。** 要求が届いて、応答だけが遅れた可能性があります。やり直すと、2 回実行されることがあります。「1 つ進める」ではなく「3 番にする」のように、**何度実行しても同じ結果になる**要求にします。
- 最初の tick で送り、次の tick 以降で応答を確かめます。すぐ応答が返るサービスでも、**2 回以上の tick** が必要です。
- サービスが見つからないときの待ち時間は、[RosActionNode](RosActionNode.md#ツリーを作るときに待たされる) と同じです。

## 発展

- 通信が失敗する環境では、「少なくとも 1 回届く」と「多くても 1 回届く」は両立が難しいことが知られています。要求に番号を付け、サーバー側で同じ番号を 2 回処理しないようにする方法がよく使われます。
- [RetryUntilSuccessful](../decorator/RetryUntilSuccessful.md) と組み合わせると、最悪の時間は「`server_timeout` × 回数」です。失敗してすぐ送り直すと混雑を悪くするので、[Delay](../decorator/Delay.md) で間を空けます。
