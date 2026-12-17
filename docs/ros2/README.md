# BehaviorTree.ROS2

**BehaviorTree.CPP のツリーから、ROS 2 の通信を使うための公式ライブラリ**です。アクション、サービス、トピックを、ツリーのノードとして書けるようにします。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。 ROS 2 の標準機能だけで確かめた点は、その場所に書いてあります。

## はじめての人へ

ROS 2 では、ロボットの機能を小さなプログラムに分け、通信でつなぎます。「移動する係」「腕を動かす係」「カメラの係」が別々に動いています。

ツリーは、その中の**司令塔**です。自分では動かず、各係に頼み、返事を聞いて次を決めます。BehaviorTree.ROS2 は、この「頼む」「返事を聞く」の部分を用意してくれます。

![全体の構成](../images/ros2/architecture.png)

アクションやサービスという言葉が初めてなら、先に [ROS 2 の言葉](../basics/prerequisites.md#ros-2-の言葉)を読んでください。

> **言葉に注意**: BT の「ノード」「アクション」と、ROS の「ノード」「アクション」は別のものです。このドキュメントでは、ROS のほうを「ROS ノード」「ROS のアクション」と書きます。

## 一覧

| やりたいこと | クラス | BT での分類 |
|---|---|---|
| 時間のかかる仕事を頼む(移動、把持) | [RosActionNode](RosActionNode.md) | Action(非同期) |
| すぐ終わる仕事を頼む(設定、切り替え) | [RosServiceNode](RosServiceNode.md) | Action(非同期) |
| 流れてくる値を読む(センサ、状態) | [RosTopicSubNode](RosTopicSubNode.md) | Condition |
| 値を流す(表示、通知) | [RosTopicPubNode](RosTopicPubNode.md) | Condition |
| ツリーの実行を、外から頼めるようにする | [TreeExecutionServer](TreeExecutionServer.md) | —(実行する側) |

| ほかのページ | 内容 |
|---|---|
| [登録、名前、プラグイン](registration.md) | `RosNodeParams`、接続先の決まり方、共有ライブラリ、Groot2 のモデル |
| [公式のサンプルを動かす](samples.md) | ビルドから実行までの手順 |
| [設計と実時間性](design.md) | スレッド、反応の遅れ、止め方、QoS(発展) |

### 選び方

1. 途中でやめたいことがある → **アクション**。取り消せるのはアクションだけです。
2. 必ず短時間で終わる → サービス。
3. 相手が勝手に流している → トピックの受信。
4. 返事が要らない → トピックの送信。

迷ったらアクションにします。「すぐ終わるはず」のサービスが遅れたとき、止める方法がないためです。

## 導入

### 必要なもの

| 項目 | 条件 |
|---|---|
| ROS 2 | Humble 以降 |
| BehaviorTree.CPP | 4.6 以降 |
| その他 | `generate_parameter_library`、Boost |

### ビルドする

ワークスペースにソースを置いてビルドします。

```bash
mkdir -p ~/bt_ws/src && cd ~/bt_ws/src
git clone https://github.com/BehaviorTree/BehaviorTree.ROS2.git
cd ~/bt_ws
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install
source install/setup.bash
```

入っているパッケージは 3 つです。

| パッケージ | 中身 |
|---|---|
| `behaviortree_ros2` | 本体 |
| `btcpp_ros2_interfaces` | 通信の型(`ExecuteTree`、`Sleep`、`GetTrees`、`NodeStatus`) |
| `btcpp_ros2_samples` | [サンプル](samples.md) |

### 自分のパッケージから使う

```xml
<!-- package.xml -->
<depend>behaviortree_ros2</depend>
<depend>btcpp_ros2_interfaces</depend>
```

```cmake
# CMakeLists.txt
find_package(ament_cmake REQUIRED)
find_package(behaviortree_ros2 REQUIRED)
find_package(btcpp_ros2_interfaces REQUIRED)

add_executable(my_bt_app src/main.cpp)
target_link_libraries(my_bt_app
  behaviortree_ros2::behaviortree_ros2
  ${btcpp_ros2_interfaces_TARGETS})
```

## 最小のプログラム

`SleepAction` は、公式サンプルにある「指定した時間だけ待つ」ノードです。

```cpp
#include "behaviortree_ros2/bt_action_node.hpp"
#include "sleep_action.hpp"

int main(int argc, char** argv)
{
  rclcpp::init(argc, argv);
  auto node = std::make_shared<rclcpp::Node>("bt_app");

  BT::RosNodeParams params;
  params.nh = node;                                // 使う ROS ノード
  params.default_port_value = "sleep_service";     // 接続先の名前

  BT::BehaviorTreeFactory factory;
  factory.registerNodeType<SleepAction>("SleepAction", params);
  factory.registerBehaviorTreeFromFile("my_tree.xml");

  auto tree = factory.createTree("MainTree");
  tree.tickWhileRunning();

  rclcpp::shutdown();
  return 0;
}
```

[ROS を使わない場合](../cpp/README.md)との違いは、登録するときに `params` を渡すことだけです。

`rclcpp::spin(node)` がないのは、書き忘れではありません。各ノードが tick の中で、自分の通信の分だけを処理するためです。ほかに購読やタイマーを `node` に付けたときは、別のスレッドで `spin` する必要があります。詳しくは[設計と実時間性](design.md#誰が通信を処理するのか)にあります。

## ライセンス

本体は Apache License 2.0 です([全文](../reference/BehaviorTree.ROS2-LICENSE.txt))。`bt_utils` とサンプルの実行プログラムなど、一部のファイルには MIT License の表示があります。このドキュメントの「内部コード」は、ここからの引用です。
