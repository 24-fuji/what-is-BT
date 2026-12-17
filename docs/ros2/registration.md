# 登録、名前、プラグイン

ROS 用のノードをファクトリに登録する方法と、接続先の名前の決まり方です。

> このページは、BehaviorTree.ROS2 **0.3.0**(コミット `6c6aa07`、2025-11-25)のソースを読んで書きました。コードは**コンパイルも実行もしていません**。

## イメージ

クラス(`SleepAction`)は**電話機**、`RosNodeParams` は**電話帳と契約**です。どの回線を使い、どこへかけ、何秒待つかを、登録するときに渡します。

## RosNodeParams

```cpp
BT::RosNodeParams params;
params.nh = node;
params.default_port_value = "sleep_service";
params.server_timeout = std::chrono::milliseconds(500);
factory.registerNodeType<SleepAction>("SleepAction", params);

// 短い書き方
factory.registerNodeType<SleepAction>("SleepB", BT::RosNodeParams(node, "sleep_service_b"));
```

| 項目 | 既定値 | 意味 |
|---|---|---|
| `nh` | なし(必須) | 使う ROS ノード。**弱い参照**なので、呼ぶ側で `node` を持ち続ける |
| `default_port_value` | 空 | 接続先の名前。クラスによって、アクション、サービス、トピックの名前になる |
| `server_timeout` | 1000 ms | アクション: 受け付けの返事と、取り消しを待つ時間。サービス: 応答を待つ時間 |
| `wait_for_server_timeout` | 500 ms | 接続先を最初に探すときに待つ時間 |

同じクラスを、別の ID と `params` で何回でも登録できます。

## 接続先の名前の決まり方

| XML のポート | 使われる名前 | いつ決まるか |
|---|---|---|
| `action_name="sleep_service"` | 書いた名前 | ツリーを作るとき |
| `action_name="{name}"` | Blackboard の値 | **tick のとき** |
| 書かない、または空 | `default_port_value` | ツリーを作るとき |

どちらもないときの動きは、クラスによって違います。

| クラス | 名前がないと |
|---|---|
| `RosTopicSubNode`、`RosTopicPubNode` | `createTree()` で例外 |
| `RosActionNode`、`RosServiceNode` | 最初の tick で例外 |

`{name}` を使う場合は、アクションとサービスでは**新しく始まるたびに**、受信では tick のたびに読み直します。実行中のアクションの接続先が、途中で変わることはありません。

### 名前空間

名前の先頭に `/` を付けないと、ROS ノードの名前空間が前に付きます。

| ROS ノードの名前空間 | XML | 実際の名前 |
|---|---|---|
| `/robotA` | `sleep_service` | `/robotA/sleep_service` |
| `/robotA` | `/sleep_service` | `/sleep_service` |

同じツリーを複数のロボットで使うなら、`/` を付けずに書き、起動するときの名前空間で分けるのが簡単です。

## プラグイン

ノードを共有ライブラリ (`.so`) に分けると、[TreeExecutionServer](TreeExecutionServer.md) が起動時に読み込めます。実行するプログラムを作り直さずに、ノードを足せます。

### 1 つのノードを入れる

```cpp
// .cpp ファイルに書く。ヘッダーには書かない
#include "behaviortree_ros2/plugins.hpp"
CreateRosNodePlugin(SleepAction, "SleepAction");
```

### 複数のノードを入れる

`CreateRosNodePlugin` は、同じ名前の関数を 1 つ作るマクロなので、**1 つのライブラリに 1 回しか書けません**。複数なら次の形にします。

```cpp
BT_REGISTER_ROS_NODES(factory, params)
{
  factory.registerNodeType<SleepAction>("SleepAction", params);
  factory.registerNodeType<SetBoolService>("SetBool", params);
  factory.registerNodeType<SaySomething>("SaySomething");   // ROS を使わないノードも入れられる
}
```

### CMake

```cmake
add_library(my_bt_nodes SHARED src/my_nodes.cpp)
target_compile_definitions(my_bt_nodes PRIVATE BT_PLUGIN_EXPORT)   # 忘れると読み込めない
target_link_libraries(my_bt_nodes behaviortree_ros2::behaviortree_ros2)

install(TARGETS my_bt_nodes
  LIBRARY DESTINATION share/${PROJECT_NAME}/bt_plugins)
```

### 自分で読み込む

```cpp
RegisterRosNode(factory, "path/to/libmy_bt_nodes.so", params);
```

### 読み込みのコード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`behaviortree_ros2/src/bt_utils.cpp` L101–L132](https://github.com/BehaviorTree/BehaviorTree.ROS2/blob/6c6aa078ee7bc52fec98984bed4964556abf5beb/behaviortree_ros2/src/bt_utils.cpp#L101-L132)

```cpp
void LoadPlugin(BT::BehaviorTreeFactory& factory, const std::filesystem::path& file_path,
                BT::RosNodeParams params)
{
  const auto filename = file_path.filename();
  try
  {
    BT::SharedLibrary loader(file_path.string());
    if(loader.hasSymbol(BT::PLUGIN_SYMBOL))
    {
      typedef void (*Func)(BehaviorTreeFactory&);
      auto func = (Func)loader.getSymbol(BT::PLUGIN_SYMBOL);
      func(factory);
    }
    else if(loader.hasSymbol(BT::ROS_PLUGIN_SYMBOL))
    {
      typedef void (*Func)(BT::BehaviorTreeFactory&, const BT::RosNodeParams&);
      auto func = (Func)loader.getSymbol(BT::ROS_PLUGIN_SYMBOL);
      func(factory, params);
    }
    else
    {
      RCLCPP_ERROR(kLogger, "Failed to load Plugin from file: %s.", filename.c_str());
      return;
    }
    RCLCPP_INFO(kLogger, "Loaded ROS Plugin: %s", filename.c_str());
  }
  catch(const std::exception& ex)
  {
    RCLCPP_ERROR(kLogger, "Failed to load ROS Plugin: %s \n %s", filename.c_str(),
                 ex.what());
  }
}
```

`if` と `else if` なので、**ROS を使わない `BT_REGISTER_NODES` と、`BT_REGISTER_ROS_NODES` の両方を 1 つのライブラリに書くと、ROS のほうは無視されます**。どちらか片方にまとめます。

失敗したときは、ログにエラーが出るだけで先へ進みます。後で `Node not recognized` と言われたら、起動したときのログを見返してください。

> サーバーから読み込むときは、`default_port_value` が**空**です。接続先は、XML のポートに書きます。書かないと、上の表のとおり例外になります。

## Groot2 のモデル

Groot2 は C++ を読まないので、[モデル](../groot2/models.md)が要ります。このドキュメントの例で使うモデルです。

```xml
<TreeNodesModel>
  <Action ID="SleepAction" editable="true">
    <input_port name="action_name" type="std::string"/>
    <input_port name="msec" type="unsigned int"/>
  </Action>
  <Action ID="SetBool" editable="true">
    <input_port name="service_name" type="std::string"/>
    <input_port name="value" type="bool"/>
  </Action>
  <Condition ID="IsBatteryHigh" editable="true">
    <input_port name="topic_name" type="std::string"/>
    <input_port name="min" type="double"/>
  </Condition>
  <Condition ID="PublishString" editable="true">
    <input_port name="topic_name" type="std::string"/>
    <input_port name="text" type="std::string"/>
  </Condition>
</TreeNodesModel>
```

手で書かなくても、登録が済んだファクトリから[自動で作れます](../groot2/models.md#c-から自動で作る)。ROS 用のノードも、普通の自作ノードと同じように出力されます。

## 発展

- **接続の共有**: 同じ ROS ノードで同じ名前を使うクライアントと購読は、内部で 1 つを共有します。`GoTo` を 50 個書いても、アクションクライアントは 1 つです。
- **依存の向き**: プラグインにすると、「ツリーを実行するプログラム」は個々の機能を知らずに済みます。機能を足すときに、実行側を変えなくてよい設計です。代わりに、つながりの誤りはコンパイル時ではなく、起動時に見つかります。起動のログを確かめる自動テストを入れておくと安心です。
- **名前を実行時に決める**ときは、値の誤りも実行時まで分かりません。決まった候補から選ぶだけなら、[Switch](../control/Switch.md) で分けて名前を直接書くほうが、図からも読めます。
