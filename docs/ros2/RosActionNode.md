# RosActionNode

ROS のアクションを呼ぶノードを作るための基底クラスです。**ゴールを送り、途中経過を受け取り、結果を待つ**までを、ツリーを止めずに行います。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。

## イメージ

**配達の依頼**です。行き先を伝えると(ゴール)、「今どこにいます」と連絡が来て(途中経過)、最後に「届けました」と報告があります(結果)。途中で「やっぱりやめて」とも言えます(取り消し)。

待っている間、頼んだ側は別のことができます。

## 基本情報

| 分類 | 子の数 | ヘッダー |
|---|---|---|
| Action(非同期) | 0 | `behaviortree_ros2/bt_action_node.hpp` |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `action_name` | 入力 | string | 空 | アクションの名前。空なら、登録時の `default_port_value` を使う |

自分のポートは、`providedBasicPorts({...})` で加えます。

## 動作

![アクションを呼ぶ流れ](../images/ros2/action-sequence.png)

### 書く関数

| 関数 | 必須 | いつ呼ばれるか | 返すもの |
|---|---|---|---|
| `setGoal(goal)` | ○ | 始まるときに 1 回 | 送ってよければ `true` |
| `onResultReceived(wr)` | ○ | 仕事が成功で終わったとき | SUCCESS か FAILURE |
| `onFeedback(feedback)` | | 途中経過が届いたとき | 続けるなら RUNNING。**SUCCESS か FAILURE を返すと、取り消して終わる** |
| `onFailure(error)` | | うまくいかなかったとき | SUCCESS か FAILURE(既定は FAILURE) |
| `onHalt()` | | 中断され、取り消しを送った後 | — |

`onFailure(error, result)` という、結果も受け取る形もあります。どちらか片方だけを書けば十分です。

### onFailure に渡される理由

| 値 | 意味 | 確かめること |
|---|---|---|
| `SERVER_UNREACHABLE` | 始めるときに、サーバーが見つからない | 起動しているか。名前は合っているか |
| `SEND_GOAL_TIMEOUT` | `server_timeout` の間に、受け付けの返事がない | サーバーが固まっていないか |
| `GOAL_REJECTED_BY_SERVER` | サーバーが断った | ゴールの値。別の仕事の途中ではないか |
| `ACTION_ABORTED` | サーバーが途中であきらめた | サーバー側のログ |
| `ACTION_CANCELLED` | 自分以外の誰かが取り消した | 他のクライアント |
| `INVALID_GOAL` | `setGoal()` が `false` を返した | 入力ポートの値 |

## C++ で書く

公式サンプルの `SleepAction` です。宣言は次のとおりです。

出典: [`btcpp_ros2_samples/src/sleep_action.hpp` L6–L26](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/sleep_action.hpp#L6-L26)

```cpp
class SleepAction : public RosActionNode<btcpp_ros2_interfaces::action::Sleep>
{
public:
  SleepAction(const std::string& name, const NodeConfig& conf,
              const RosNodeParams& params)
    : RosActionNode<btcpp_ros2_interfaces::action::Sleep>(name, conf, params)
  {}

  static BT::PortsList providedPorts()
  {
    return providedBasicPorts({ InputPort<unsigned>("msec") });
  }

  bool setGoal(Goal& goal) override;

  void onHalt() override;

  BT::NodeStatus onResultReceived(const WrappedResult& wr) override;

  virtual BT::NodeStatus onFailure(ActionNodeErrorCode error) override;
};
```

中身です。

出典: [`btcpp_ros2_samples/src/sleep_action.cpp` L4–L9](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/sleep_action.cpp#L4-L9)

```cpp
bool SleepAction::setGoal(RosActionNode::Goal& goal)
{
  auto timeout = getInput<unsigned>("msec");
  goal.msec_timeout = timeout.value();
  return true;
}
```

出典: [`btcpp_ros2_samples/src/sleep_action.cpp` L11–L17](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/sleep_action.cpp#L11-L17)

```cpp
NodeStatus SleepAction::onResultReceived(const RosActionNode::WrappedResult& wr)
{
  RCLCPP_INFO(logger(), "%s: onResultReceived. Done = %s", name().c_str(),
              wr.result->done ? "true" : "false");

  return wr.result->done ? NodeStatus::SUCCESS : NodeStatus::FAILURE;
}
```

出典: [`btcpp_ros2_samples/src/sleep_action.cpp` L19–L23](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/sleep_action.cpp#L19-L23)

```cpp
NodeStatus SleepAction::onFailure(ActionNodeErrorCode error)
{
  RCLCPP_ERROR(logger(), "%s: onFailure with error: %s", name().c_str(), toStr(error));
  return NodeStatus::FAILURE;
}
```

`setGoal()` の `timeout.value()` は、ポートに値がないと例外になります。自分で書くときは、値を確かめて `false` を返すほうが安全です。

```cpp
bool setGoal(Goal& goal) override
{
  auto msec = getInput<unsigned>("msec");
  if(!msec)
  {
    RCLCPP_ERROR(logger(), "%s: %s", name().c_str(), msec.error().c_str());
    return false;                       // onFailure(INVALID_GOAL) が呼ばれる
  }
  goal.msec_timeout = msec.value();
  return true;
}
```

## XML で書く

3 秒以内に終わらなければ取り消し、メッセージを出す例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RosActionExample">
    <Fallback>
      <Timeout msec="3000">
        <SleepAction action_name="sleep_service" msec="2000"/>
      </Timeout>
      <SaySomething message="時間内に終わりませんでした"/>
    </Fallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/ros2.xml`](../../examples/ros2.xml) の `RosActionExample`

## Groot2 で編集する

![Groot2 での RosActionNode](../images/ros2/RosActionExample.png)

自作ノードと同じ扱いなので、[モデルを加えて](registration.md#groot2-のモデル)から使います。種類は **Action** です。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。2 回目以降の tick の処理です。

出典: [`behaviortree_ros2/include/behaviortree_ros2/bt_action_node.hpp` L456–L516](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/include/behaviortree_ros2/bt_action_node.hpp#L456-L516)

```cpp
if(status() == NodeStatus::RUNNING)
{
  std::unique_lock<std::mutex> lock(getMutex());
  client_instance_->callback_executor.spin_some();

  // FIRST case: check if the goal request has a timeout
  if(!goal_received_)
  {
    auto nodelay = std::chrono::milliseconds(0);
    auto timeout =
        rclcpp::Duration::from_seconds(double(server_timeout_.count()) / 1000);

    auto ret = client_instance_->callback_executor.spin_until_future_complete(
        future_goal_handle_, nodelay);
    if(ret != rclcpp::FutureReturnCode::SUCCESS)
    {
      if((now() - time_goal_sent_) > timeout)
      {
        return CheckStatus(onFailure(SEND_GOAL_TIMEOUT, {}));
      }
      else
      {
        return NodeStatus::RUNNING;
      }
    }
    else
    {
      goal_received_ = true;
      goal_handle_ = future_goal_handle_.get();
      future_goal_handle_ = {};

      if(!goal_handle_)
      {
        return CheckStatus(onFailure(GOAL_REJECTED_BY_SERVER));
      }
    }
  }

  // SECOND case: onFeedback requested a stop
  if(on_feedback_state_change_ != NodeStatus::RUNNING)
  {
    cancelGoal();
    return on_feedback_state_change_;
  }
  // THIRD case: result received, requested a stop
  if(result_.code != rclcpp_action::ResultCode::UNKNOWN)
  {
    if(result_.code == rclcpp_action::ResultCode::ABORTED)
    {
      return CheckStatus(onFailure(ACTION_ABORTED, result_));
    }
    else if(result_.code == rclcpp_action::ResultCode::CANCELED)
    {
      return CheckStatus(onFailure(ACTION_CANCELLED, result_));
    }
    else
    {
      return CheckStatus(onResultReceived(result_));
    }
  }
}
```

`spin_some()` は「届いている通信を、今ここで処理する」という意味です。`onFeedback()` は、この中から呼ばれます。**別のスレッドからは呼ばれない**ので、ノードのメンバ変数をロックなしで使えます。

取り消しの処理です。

出典: [`behaviortree_ros2/include/behaviortree_ros2/bt_action_node.hpp` L531–L577](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/include/behaviortree_ros2/bt_action_node.hpp#L531-L577)

```cpp
inline void RosActionNode<T>::cancelGoal()
{
  auto& executor = client_instance_->callback_executor;
  if(!goal_handle_)
  {
    if(future_goal_handle_.valid())
    {
      // Here the discussion is if we should block or put a timer for the waiting
      auto ret =
          executor.spin_until_future_complete(future_goal_handle_, server_timeout_);
      if(ret != rclcpp::FutureReturnCode::SUCCESS)
      {
        // In that case the goal was not accepted or timed out so probably we should do nothing.
        return;
      }
      else
      {
        goal_handle_ = future_goal_handle_.get();
        future_goal_handle_ = {};
      }
    }
    else
    {
      RCLCPP_WARN(logger(), "cancelGoal called on an empty goal_handle");
      return;
    }
  }

  auto& action_client = client_instance_->action_client;

  auto future_result = action_client->async_get_result(goal_handle_);
  auto future_cancel = action_client->async_cancel_goal(goal_handle_);

  constexpr auto SUCCESS = rclcpp::FutureReturnCode::SUCCESS;

  if(executor.spin_until_future_complete(future_cancel, server_timeout_) != SUCCESS)
  {
    RCLCPP_ERROR(logger(), "Failed to cancel action server for [%s]",
                 action_name_.c_str());
  }

  if(executor.spin_until_future_complete(future_result, server_timeout_) != SUCCESS)
  {
    RCLCPP_ERROR(logger(), "Failed to get result call failed :( for [%s]",
                 action_name_.c_str());
  }
}
```

## 注意点

### 取り消しの間、ツリー全体が止まる

![取り消しの流れ](../images/ros2/cancel-sequence.png)

上のコードは、**取り消しの応答と、最後の結果が届くまで待ちます**。待つ時間は、それぞれ最大 `server_timeout`(既定 1 秒)です。ゴールが受け付けられる前に中断されたときは、受け付けの返事も待ちます。

つまり、ロボットが 0.8 秒かけて減速するアクションを中断すると、ツリーもその間止まります。`Parallel` で動かしている他の枝も、安全の条件も、その間は確認されません。

- アクションサーバーは、**取り消しを受けたらすぐに結果を返す**ように作ります。
- `server_timeout` を、許せる停止時間に合わせて短くします。

### アクション全体の制限時間はない

`server_timeout` は、**受け付けの返事**を待つ時間です。仕事が終わるまでの時間ではありません。終わらないアクションに備え、XML で [Timeout](../decorator/Timeout.md) を付けます。

### ツリーを作るときに待たされる

`action_name` が XML に直接書かれていると、サーバーを `createTree()` の中で探します。見つからないと、`wait_for_server_timeout`(既定 0.5 秒)だけ待ってから進みます。**例外にはならず**、エラーのログが出るだけです。10 種類の名前が全部見つからなければ、5 秒かかります。

### 2 回目の実行を、すぐに中断したとき

ソースを読むと、1 回前のゴールの記録 (`goal_handle_`) が、新しく始めるときに消されていません。2 回目のゴールを送った直後、受け付けの返事を処理する前に中断されると、**前のゴールを取り消そうとする**ように読めます。その場合は `UnknownGoalHandleError` の例外になるか、新しいゴールが取り消されずに残ると考えられます。実行して確かめたものではありません。

## 発展

- **反応の遅れ**: 通信は tick のときにしか処理しません。結果が届いてからツリーが気づくまで、最大で tick の間隔 1 回分かかります。
- **途中経過で終わる条件を決める**: 「残り 10 cm 以下なら成功とみなす」を `onFeedback()` に書くと、次の行動へ早く移れます。ただし、取り消しを送るので、ロボットはそこで減速します。動きをつなげたいときは、サーバー側で次の目標を受け取れる設計にします。
- **時刻**: 時間切れの判定には ROS ノードの時計を使います。`use_sim_time` を有効にして、シミュレーションを止めると、時間切れも止まります。
- **始められる範囲と成功の範囲**: アクションの「成功」は、サーバーが決めます。移動の許容誤差が、次の行動の始められる範囲に入っているかを確かめてください。[漏斗の説明](../basics/theory.md#3-なぜつなげると目標に着くのか)
