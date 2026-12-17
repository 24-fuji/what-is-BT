# C++ で使う

BT を動かすには、2 つのものを用意します。

| 用意するもの | 役割 | 書く言葉 |
|---|---|---|
| ツリー | いつ、何をするか | XML(または Groot2) |
| ノード | どうやってするか | C++ |

ライブラリは、XML を読んでツリーを組み立て、`<GoTo/>` があれば登録された C++ のクラス `GoTo` を呼び出します。クラスや継承が初めてなら、先に[プログラムの言葉](../basics/prerequisites.md#プログラムの言葉)を読んでください。

| ページ | 内容 |
|---|---|
| このページ | 導入と、最初のプログラム |
| [カスタムノードの作り方](custom-nodes.md) | 基底クラスの選び方と書き方 |
| [ツリーの作成と実行](running-trees.md) | ファクトリ、tick の方法、中断 |
| [ロガー](loggers.md) | 状態の変化を記録する |
| [テストとモック](testing.md) | ノードを差し替えて試す |
| [ROS 2 で使う](../ros2/README.md) | 別の章。BehaviorTree.ROS2 の使い方 |

## 導入

### ROS 2

```bash
sudo apt install ros-$ROS_DISTRO-behaviortree-cpp
```

apt で入る版は、公式の最新版より古いことがあります。次のコマンドで確かめてください。

```bash
grep -m1 '<version>' /opt/ros/$ROS_DISTRO/share/behaviortree_cpp/package.xml
```

たとえば 4.9.0 なら、[Finally](../control/Finally.md) や `_onlyIf` は使えません。どの版から使えるかは[全ノード一覧](../reference/all-nodes.md)にあります。最新版が必要なら、[ソース](https://github.com/BehaviorTree/BehaviorTree.CPP)をワークスペースの `src` に置いて `colcon build` します。

### ROS を使わない場合

公式の手順は Conan を使うもの、pixi を使うもの、CMake だけのものがあります。[公式の README](https://github.com/BehaviorTree/BehaviorTree.CPP/tree/4.11.2#readme) を見てください。

## 最初のプログラム

バッテリーを確認しながら移動するプログラムです。全体は [`examples/cpp/first_tree/`](../../examples/cpp/first_tree/) にあります。4.9.0 でコンパイルと実行を確認しました。

```cpp
#include <chrono>
#include <iostream>

#include "behaviortree_cpp/bt_factory.h"

// 同期アクション: 1 回の tick で終わる処理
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

// 非同期アクション: 何回かの tick にまたがる処理
class GoTo : public BT::StatefulActionNode
{
public:
  GoTo(const std::string& name, const BT::NodeConfig& config)
    : BT::StatefulActionNode(name, config)
  {}

  static BT::PortsList providedPorts()
  {
    return { BT::InputPort<std::string>("goal", "移動先") };
  }

  // IDLE から始まるときに 1 回だけ呼ばれる
  BT::NodeStatus onStart() override
  {
    auto goal = getInput<std::string>("goal");
    if(!goal)
    {
      throw BT::RuntimeError("missing port [goal]: ", goal.error());
    }
    std::cout << "移動開始: " << goal.value() << std::endl;
    finish_time_ = std::chrono::steady_clock::now() + std::chrono::milliseconds(200);
    return BT::NodeStatus::RUNNING;
  }

  // RUNNING の間、tick のたびに呼ばれる。ここで待ってはいけない
  BT::NodeStatus onRunning() override
  {
    if(std::chrono::steady_clock::now() < finish_time_)
    {
      return BT::NodeStatus::RUNNING;
    }
    std::cout << "到着" << std::endl;
    return BT::NodeStatus::SUCCESS;
  }

  // RUNNING の間に中断されたときに呼ばれる
  void onHalted() override
  {
    std::cout << "移動を中断" << std::endl;
  }

private:
  std::chrono::steady_clock::time_point finish_time_;
};

static const char* xml_text = R"(
<root BTCPP_format="4">
  <BehaviorTree ID="MainTree">
    <ReactiveSequence>
      <IsBatteryOK/>
      <Sequence>
        <SaySomething message="出発します"/>
        <GoTo goal="{target}"/>
        <SaySomething message="着きました"/>
      </Sequence>
    </ReactiveSequence>
  </BehaviorTree>
</root>
)";

int main()
{
  BT::BehaviorTreeFactory factory;

  // ノードを登録する。ID は XML のタグ名になる
  factory.registerNodeType<SaySomething>("SaySomething");
  factory.registerNodeType<GoTo>("GoTo");
  factory.registerSimpleCondition("IsBatteryOK",
                                  [](BT::TreeNode&) { return BT::NodeStatus::SUCCESS; });

  // Blackboard に初期値を入れてツリーを作る
  auto blackboard = BT::Blackboard::create();
  blackboard->set("target", std::string("台所"));

  factory.registerBehaviorTreeFromText(xml_text);
  auto tree = factory.createTree("MainTree", blackboard);

  // 完了するまで tick する
  BT::NodeStatus status = tree.tickWhileRunning();
  std::cout << "結果: " << BT::toStr(status) << std::endl;
  return 0;
}
```

### プログラムの読み方

| 部分 | していること |
|---|---|
| `class SaySomething` | すぐ終わる行動。`tick()` に中身を書く |
| `class GoTo` | 時間のかかる行動。始める、確かめる、中断するの 3 つに分ける |
| `providedPorts()` | XML から受け取る値の宣言 |
| `xml_text` | ツリー。普通は別のファイルにする |
| `registerNodeType<GoTo>("GoTo")` | XML の `<GoTo/>` と、C++ のクラスを結び付ける |
| `blackboard->set("target", ...)` | 共有の掲示板に、行き先を書いておく |
| `tickWhileRunning()` | 終わるまで tick を繰り返す |

**試してみましょう**

1. `IsBatteryOK` が 10 回目に `FAILURE` を返すように変えると、「移動を中断」が表示されます。
2. `ReactiveSequence` を `Sequence` に変えると、1 の変更をしても移動は中断されません。違いは[リアクティブ](../basics/concepts.md#7-リアクティブ-途中でも確認し直す)で説明しています。

### CMakeLists.txt

```cmake
cmake_minimum_required(VERSION 3.16)
project(my_first_bt CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(behaviortree_cpp REQUIRED)

add_executable(my_first_bt main.cpp)
target_link_libraries(my_first_bt behaviortree_cpp::behaviortree_cpp)
```

> **ターゲット名に注意**: ROS 2 でビルドした版は `behaviortree_cpp::behaviortree_cpp`、Conan / CMake でビルドした版は `BT::behaviortree_cpp` です。

### 実行する

```bash
source /opt/ros/$ROS_DISTRO/setup.bash
cmake -S examples/cpp/first_tree -B build
cmake --build build
./build/my_first_bt
```

```text
Robot says: 出発します
移動開始: 台所
到着
Robot says: 着きました
結果: SUCCESS
```
