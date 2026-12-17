# 公式のサンプルを動かす

`btcpp_ros2_samples` に入っているサンプルの動かし方です。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。 表示の例は、公式の README と XML から書き起こしたものです。

準備は[導入](README.md#導入)を見てください。端末を開くたびに `source ~/bt_ws/install/setup.bash` を実行します。

## 1. アクションを呼ぶ

「指定した時間だけ待つ」アクションのサーバーと、それを使うツリーです。**端末を 2 つ**使います。

```bash
# 端末 1: 仕事をする側
ros2 run btcpp_ros2_samples sleep_server

# 端末 2: 頼む側(ツリー)
ros2 run btcpp_ros2_samples sleep_client
```

ツリーは次のとおりです。

出典: [`btcpp_ros2_samples/src/sleep_client.cpp` L48–L64](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/sleep_client.cpp#L48-L64)

```cpp
static const char* xml_text = R"(
 <root BTCPP_format="4">
     <BehaviorTree>
        <Sequence>
            <PrintValue message="start"/>
            <SleepAction name="sleepA" msec="2000"/>
            <PrintValue message="sleep completed"/>
            <Fallback>
                <Timeout msec="1500">
                   <SleepAction name="sleepB" action_name="sleep_service" msec="2000"/>
                </Timeout>
                <PrintValue message="sleep aborted"/>
            </Fallback>
        </Sequence>
     </BehaviorTree>
 </root>
 )";
```

| 順 | 起きること |
|---|---|
| 1 | `sleepA` が 2 秒待って成功する |
| 2 | `sleepB` も 2 秒かかるが、`Timeout` は 1.5 秒なので取り消される |
| 3 | `Fallback` が次の案へ進み、`sleep aborted` と表示する |

端末 1 には、取り消しの要求が届いたことが表示されます。

**試してみましょう**

1. 端末 1 を止めてから、端末 2 を動かします。`SERVER_UNREACHABLE` になり、ツリーが失敗します。
2. `sleep_server.cpp` は `rclcpp::Rate` で 5 Hz の繰り返しをしています。取り消しに気づくまで最大で約 0.2 秒かかり、その間ツリーも止まります。理由は[取り消しの間、ツリー全体が止まる](RosActionNode.md#取り消しの間ツリー全体が止まる)にあります。

## 2. サービスを呼ぶ

```bash
ros2 run btcpp_ros2_samples bool_server
ros2 run btcpp_ros2_samples bool_client
```

同じクラスを、接続先の決め方を変えて 3 通りに登録しています。

出典: [`btcpp_ros2_samples/src/bool_client.cpp` L30–L38](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/btcpp_ros2_samples/src/bool_client.cpp#L30-L38)

```cpp
// version with default port
factory.registerNodeType<SetBoolService>("SetBoolA", BT::RosNodeParams(nh, "robotA/"
                                                                           "set_bool"));

// version without default port
factory.registerNodeType<SetBoolService>("SetBool", BT::RosNodeParams(nh));

// namespace version
factory.registerNodeType<SetRobotBoolService>("SetRobotBool", nh, "set_bool");
```

3 つ目は、`robot="robotA"` という短い書き方から、サービスの名前を組み立てるノードです。

## 3. トピックを受け取る

```bash
ros2 run btcpp_ros2_samples subscriber_test

# 別の端末から送る
ros2 topic pub --once /btcpp_string std_msgs/msg/String "{data: hello}"
```

同じトピックを使うノードが 3 つ (A、B、C) あり、購読を共有しているので、1 回の送信が 3 つ全部に届きます。

## 4. サーバーにツリーを実行してもらう

```bash
# サーバーと sleep_server をまとめて起動する
ros2 launch btcpp_ros2_samples sample_bt_executor.launch.xml

# 別の端末から頼む
ros2 action send_goal /behavior_server btcpp_ros2_interfaces/action/ExecuteTree "{target_tree: CrossDoor}"
ros2 action send_goal /behavior_server btcpp_ros2_interfaces/action/ExecuteTree "{target_tree: SleepActionSample}"
```

`CrossDoor` は、[Behavior Tree の基本](../basics/README.md)で使っているツリーと同じ形です。

実行中に Groot2 の監視モードで `1667` につなぐと、動きが見えます。

## うまくいかないとき

| 症状 | 確かめること |
|---|---|
| `Package 'btcpp_ros2_samples' not found` | `source install/setup.bash` を実行したか |
| `is not reachable` と出る | `ros2 action list`、`ros2 service list` に名前があるか。名前空間は合っているか |
| 2 つの端末が互いに見えない | `ROS_DOMAIN_ID` が同じか |
| 受信のノードがずっと空を受け取る | `ros2 topic info -v` で [QoS](RosTopicSubNode.md#qos-が固定でつながらないトピックがある) を見る |
| `Node not recognized` | 起動のログに、プラグインの読み込みの失敗が出ていないか |
| ツリーが見つからない | `ros2 service call /get_loaded_trees btcpp_ros2_interfaces/srv/GetTrees` の結果に入っているか |
| `RosLogger` の表示が出ない | 出力は DEBUG の段階。`--ros-args --log-level debug` を付ける |
