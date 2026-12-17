# TreeExecutionServer

**「このツリーを実行して」という依頼を、ROS のアクションとして受け付ける**サーバーです。ツリー (XML) とノード(プラグイン)の読み込み、tick の繰り返し、Groot2 への公開までを引き受けます。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。

## イメージ

レストランの**厨房**です。メニュー(ツリーの一覧)があり、「カレーをください」(ツリーの名前)と注文を受けると調理を始めます。途中の様子を伝え、できあがりを知らせ、取り消しも受け付けます。

注文する側は、作り方を知る必要がありません。

## 使うとよい場面

| 場面 | 選ぶもの |
|---|---|
| 決まったツリーを 1 つ、起動したら実行する | [普通のプログラム](README.md#最小のプログラム)で十分 |
| 画面や上位の計画から、ツリーを選んで実行したい | **TreeExecutionServer** |
| ノードやツリーを、実行側を作り直さずに足したい | **TreeExecutionServer** |

## 依頼の形: ExecuteTree

| 部分 | 項目 | 意味 |
|---|---|---|
| ゴール | `target_tree` | 実行するツリーの ID |
| | `payload` | 自由に使える文字列。JSON などを入れる |
| 結果 | `node_status` | 最後の状態 |
| | `return_message` | 文字列の結果、またはエラーの説明 |
| 途中経過 | `message` | 自由に使える文字列 |

端末からも頼めます。

```bash
ros2 action send_goal /behavior_server btcpp_ros2_interfaces/action/ExecuteTree "{target_tree: CrossDoor}"

# 読み込まれているツリーの一覧
ros2 service call /get_loaded_trees btcpp_ros2_interfaces/srv/GetTrees
```

ツリーの結果と、アクションの結果は次のように対応します。

| ツリー | アクションの結果 |
|---|---|
| SUCCESS | succeeded |
| FAILURE | **aborted** |
| 例外 | aborted。`return_message` に内容が入る |
| 依頼した側が取り消した | canceled。`node_status` は RUNNING |
| `onLoopAfterTick()` が値を返した | aborted(**SUCCESS を返しても aborted**) |
| ツリーの名前が間違っている | 受け付けた後に aborted |

## パラメータ

出典: [`btcpp_ros2_samples/config/sample_bt_executor.yaml` L1–L13](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/config/sample_bt_executor.yaml#L1-L13)

```yaml
bt_action_server:
  ros__parameters:
    action_name: "behavior_server" # Optional (defaults to `bt_action_server`)
    tick_frequency: 100 # Optional (defaults to 100 Hz)
    groot2_port: 1667 # Optional (defaults to 1667)
    ros_plugins_timeout: 1000  # Optional (defaults 1000 ms)

    plugins:
      - behaviortree_cpp/bt_plugins
      - btcpp_ros2_samples/bt_plugins

    behavior_trees:
      - btcpp_ros2_samples/behavior_trees
```

| 名前 | 既定値 | 実行中に変えられるか | 意味 |
|---|---|---|---|
| `action_name` | `bt_execution` | いいえ | 依頼を受け付けるアクションの名前 |
| `tick_frequency` | 100 | いいえ | 1 秒間の tick の回数。1〜1000 |
| `groot2_port` | 1667 | いいえ | [Groot2 の監視](../groot2/monitor-and-log.md)に使うポート |
| `plugins` | 空 | はい | プラグインのフォルダーの一覧 |
| `behavior_trees` | 空 | はい | XML のフォルダーの一覧 |
| `ros_plugins_timeout` | 1000 | はい | プラグインに渡す `server_timeout` と `wait_for_server_timeout`(ミリ秒) |

`plugins` と `behavior_trees` は `パッケージ名/フォルダー名` の形で書きます。そのパッケージの share フォルダーの中が読まれ、**さらに下のフォルダーは読まれません**。`/` は必ず入れてください。

> サンプルの yaml のコメントには「`action_name` の既定値は `bt_action_server`」とありますが、定義では `bt_execution` です。`bt_action_server` は、サーバーの ROS ノードの名前です。

## C++ で書く

公式サンプルです。ログの出力と、トピックの値を Blackboard に流す処理を加えています。

出典: [`btcpp_ros2_samples/src/sample_bt_executor.cpp` L25–L59](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/sample_bt_executor.cpp#L25-L59)

```cpp
class MyActionServer : public BT::TreeExecutionServer
{
public:
  MyActionServer(const rclcpp::NodeOptions& options) : TreeExecutionServer(options)
  {
    // here we assume that the battery voltage is published as a std_msgs::msg::Float32
    sub_ = node()->create_subscription<std_msgs::msg::Float32>(
        "battery_level", 10, [this](const std_msgs::msg::Float32::SharedPtr msg) {
          // Update the global blackboard
          globalBlackboard()->set("battery_level", msg->data);
        });
    // Note that the callback above and the execution of the tree accessing the
    // global blackboard happen in two different threads.
    // The former runs in the MultiThreadedExecutor, while the latter in the thread created
    // by TreeExecutionServer. But this is OK because the blackboard is thread-safe.
  }

  void onTreeCreated(BT::Tree& tree) override
  {
    logger_cout_ = std::make_shared<BT::StdCoutLogger>(tree);
  }

  std::optional<std::string> onTreeExecutionCompleted(BT::NodeStatus status,
                                                      bool was_cancelled) override
  {
    // NOT really needed, even if logger_cout_ may contain a dangling pointer of the tree
    // at this point
    logger_cout_.reset();
    return std::nullopt;
  }

private:
  std::shared_ptr<BT::StdCoutLogger> logger_cout_;
  rclcpp::Subscription<std_msgs::msg::Float32>::SharedPtr sub_;
};
```

出典: [`btcpp_ros2_samples/src/sample_bt_executor.cpp` L61–L77](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/sample_bt_executor.cpp#L61-L77)

```cpp
int main(int argc, char* argv[])
{
  rclcpp::init(argc, argv);

  rclcpp::NodeOptions options;
  auto action_server = std::make_shared<MyActionServer>(options);

  // TODO: This workaround is for a bug in MultiThreadedExecutor where it can deadlock when spinning without a timeout.
  // Deadlock is caused when Publishers or Subscribers are dynamically removed as the node is spinning.
  rclcpp::executors::MultiThreadedExecutor exec(rclcpp::ExecutorOptions(), 0, false,
                                                std::chrono::milliseconds(250));
  exec.add_node(action_server->node());
  exec.spin();
  exec.remove_node(action_server->node());

  rclcpp::shutdown();
}
```

何も変えなくてよいなら、`BT::TreeExecutionServer` をそのまま使えます。

### 上書きできる関数

| 関数 | いつ呼ばれるか | 使い道 |
|---|---|---|
| `registerNodesIntoFactory(factory)` | 起動時。**プラグインを読み込む前** | ノードを直接登録する |
| `onGoalReceived(tree, payload)` | 依頼が届いたとき | `false` を返すと断る |
| `onTreeCreated(tree)` | ツリーを作った直後 | ロガーを付ける。`payload` を Blackboard に入れる |
| `onLoopAfterTick(status)` | tick のたび | 値を返すと、ツリーを止めて終わる |
| `onLoopFeedback()` | tick のたび | 文字列を返すと、途中経過として送る |
| `onTreeExecutionCompleted(status, was_cancelled)` | 終わったとき | 文字列を返すと、`return_message` になる |

`was_cancelled` は、依頼した側の取り消しと、`onLoopAfterTick()` による中止のときに `true` です。ツリーが自分で終わったときは `false` です。例外で終わったときは、この関数は呼ばれません。

### payload を使う

```cpp
void onTreeCreated(BT::Tree& tree) override
{
  // 例: payload に "台所" と書いて頼まれたら、ツリーの {target} に入れる
  tree.rootBlackboard()->set("target", goalPayload());
}
```

### グローバルな Blackboard に値を流す

サンプルのように `globalBlackboard()->set("battery_level", ...)` と書いた値は、ツリーから `@battery_level` で読めます。購読は 1 か所で済み、QoS も自由に選べます。

```cpp
// best effort で送られるセンサの値を受け取る
sub_ = node()->create_subscription<sensor_msgs::msg::BatteryState>(
    "battery", rclcpp::SensorDataQoS(),
    [this](const sensor_msgs::msg::BatteryState::SharedPtr msg) {
      globalBlackboard()->set("battery_level", msg->percentage * 100.0);
    });
```

## XML で書く

グローバルな Blackboard の値を見張る例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RosGlobalBlackboardExample">
    <ReactiveSequence>
      <ScriptCondition name="電池は十分か" code="@battery_level &gt; 20"/>
      <SleepAction action_name="sleep_service" msec="10000"/>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/ros2.xml`](../../examples/ros2.xml) の `RosGlobalBlackboardExample`

最初の値が届く前に実行すると、`@battery_level` がないため例外になります。サーバーのコンストラクタで、安全な側の初期値を入れておきます。

```cpp
globalBlackboard()->set("battery_level", 0.0);   // 届くまでは「電池がない」とみなす
```

## Groot2 で編集する

![グローバルな Blackboard を使うツリー](../images/ros2/RosGlobalBlackboardExample.png)

実行中のツリーは、Groot2 の[監視モード](../groot2/monitor-and-log.md#実行中のツリーを監視する)で見られます。**ポートは `groot2_port` に合わせます。** 公開が始まるのは、最初の依頼を受けてツリーを作ったときです。それまではつながりません。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。実行の本体です。

出典: [`behaviortree_ros2/src/tree_execution_server.cpp` L228–L261](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/src/tree_execution_server.cpp#L228-L261)

```cpp
while(rclcpp::ok() && status == BT::NodeStatus::RUNNING)
{
  if(goal_handle->is_canceling())
  {
    stop_action(status, "Action Server canceling and halting Behavior Tree");
    goal_handle->canceled(action_result);
    return;
  }

  // tick the tree once and publish the action feedback
  status = p_->tree.tickExactlyOnce();

  if(const auto res = onLoopAfterTick(status); res.has_value())
  {
    stop_action(res.value(), "Action Server aborted by onLoopAfterTick()");
    goal_handle->abort(action_result);
    return;
  }

  if(const auto res = onLoopFeedback(); res.has_value())
  {
    auto feedback = std::make_shared<ExecuteTree::Feedback>();
    feedback->message = res.value();
    goal_handle->publish_feedback(feedback);
  }

  const auto now = std::chrono::steady_clock::now();
  if(now < loop_deadline)
  {
    p_->tree.sleep(std::chrono::duration_cast<std::chrono::system_clock::duration>(
        loop_deadline - now));
  }
  loop_deadline += period;
}
```

`loop_deadline` を `period` ずつ進めるので、1 回の tick が少し長くても、平均の間隔は保たれます。`tickWhileRunning()` より一定の周期に近くなります。

依頼を受けたときの処理です。

出典: [`behaviortree_ros2/src/tree_execution_server.cpp` L164–L174](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/src/tree_execution_server.cpp#L164-L174)

```cpp
void TreeExecutionServer::handle_accepted(
    const std::shared_ptr<GoalHandleExecuteTree> goal_handle)
{
  // Join the previous execute thread before replacing it with a new one
  if(p_->action_thread.joinable())
  {
    p_->action_thread.join();
  }
  // To avoid blocking the executor start a new thread to process the goal
  p_->action_thread = std::thread{ [=]() { execute(goal_handle); } };
}
```

## 注意点

以下は、ソースから読み取ったことです。サーバーを実行して確かめてはいません。

### 実行中に次の依頼が来ると、待たされる

`onGoalReceived()` の既定は「いつでも受け付ける」です。受け付けた後、上の `join()` が**前のツリーの終わりを待ちます**。前のツリーは中断されません。

待っている間、同じコールバックグループの処理も動けません。アクションサーバーと、グループを指定せずに作った購読は、どれも ROS ノードの既定のグループに入ります。そのため、**前のツリーの取り消しも、サンプルの `battery_level` の更新も届かなくなる**と考えられます。

実行中は断るのが安全です。

```cpp
class MyServer : public BT::TreeExecutionServer
{
  std::atomic<bool> busy_{ false };

  bool onGoalReceived(const std::string&, const std::string&) override
  {
    return !busy_.exchange(true);        // 実行中なら断る
  }
  std::optional<std::string> onTreeExecutionCompleted(BT::NodeStatus, bool) override
  {
    busy_ = false;
    return std::nullopt;
  }
  // 例外のとき onTreeExecutionCompleted() は呼ばれないので、
  // 例外を出しうるノードがあるなら、busy_ を戻す別の方法も要る
};
```

購読は、別のコールバックグループに入れておくと影響を受けません。

### 例外が起きても、実行中のアクションは取り消されない

取り消しのときは `haltTree()` が呼ばれますが、例外を捕まえる部分では呼ばれません。**移動の途中で別のノードが例外を出すと、ロボットは動き続ける**おそれがあります。

BehaviorTree.CPP 4.9.0 だけを使った小さなプログラムで、`Parallel` の片方が例外を出す場合を試しました。実行中だったもう片方の `onHalted()` は、例外のときも、次のツリーを同じ変数に代入したときも、呼ばれませんでした。

- ノードの中で例外を出さず、FAILURE を返す。
- アクションサーバーの側に、依頼した側がいなくなったら止まる仕組みを入れる。

### 実行中にパラメータを変えるとき

`plugins` などを変えると、次の依頼のときに登録がやり直されます。しかし、ツリーの登録は消されても、**ノードの登録は残ります**。`registerNodesIntoFactory()` で登録したノードは「登録済み」の例外になり、それを捕まえる場所がないため、プログラムごと終わると読めます。ノードを変えたときは、サーバーを起動し直してください。

### 存在しないフォルダーを書いたとき

パッケージが見つからない場合は、エラーのログが出て先へ進みます。パッケージはあるのにフォルダーがない場合は、例外になります。

### 終了するとき

デストラクタは、実行に使ったスレッドの終わりを待ちません。C++ の規則では、`join` されていないスレッドを壊すとプログラムが異常終了します。一度でもツリーを実行した後、終了のときに `terminate called` と出たら、これが原因かもしれません。

### Groot2 のポートは外から見える

アドレスの指定がないため、[既定の動き](../groot2/monitor-and-log.md#実行中のツリーを監視する)では、ネットワーク上のどこからでも接続できます。ファイアウォールで守ってください。

## 発展

- **層の分け方**: 上位の計画器は「どのツリーを、どの順で」を決め、サーバーは 1 つのツリーを実行します。ツリーをアクションとして公開しているので、**別のツリーの中から [RosActionNode](RosActionNode.md) で呼べます**。複数のロボットを 1 つのツリーで動かす構成も作れます。
- **途中経過の送りすぎ**: `onLoopFeedback()` は tick のたびに呼ばれます。100 Hz で毎回文字列を返すと、通信量が増えます。変化したときだけ返します。
- **グローバルな Blackboard は、依頼をまたいで残ります。** 前の依頼の値で動かないように、`onTreeCreated()` で初期化するものを決めておきます。一方、ツリーの Blackboard は毎回新しく作られます。
