# ManualSelector

端末 (ncurses) に子の一覧を表示し、**人が矢印キーで選んだ子**を実行します。手動テスト用のノードです。

## イメージ

リモコンで人が操作する選択肢です。「次はこれを試す」を、プログラムを書き直さずに選べます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 0 以上 | 4.1.0 まで(以降はソースのみ) | なし([モデルの追加](../groot2/models.md#内蔵されていないノードのモデル)が必要) |

> **4.11.2 では、ライブラリを入れただけでは使えません。** ソースコード(`manual_node.h` / `manual_node.cpp`)は残っていますが、4.1.1 以降は `CMakeLists.txt` のビルド対象からもファクトリの登録からも外れています。そのまま XML に書くと `Node not recognized: ManualSelector` になります。公式サンプルの `ex03_ncurses_manual_selector.cpp` も、このままでは動かないはずです。

使うには、`manual_node.cpp` を自分のプロジェクトに加えてコンパイルし、ncurses をリンクした上で登録します。次は手順の例です(動作は未確認)。

```cmake
find_package(Curses REQUIRED)
add_executable(my_app main.cpp third_party/manual_node.cpp)
target_include_directories(my_app PRIVATE ${CURSES_INCLUDE_DIRS})
target_link_libraries(my_app behaviortree_cpp::behaviortree_cpp ${CURSES_LIBRARIES})
```

```cpp
#include "behaviortree_cpp/controls/manual_node.h"

factory.registerNodeType<BT::ManualSelectorNode>("ManualSelector");
```

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `repeat_last_selection` | 入力 | bool | `false` | `true` なら、2 回目以降は前回選んだ子を自動で実行する |

## 動作

| キー | 動き |
|---|---|
| ↑ / ↓ → Enter | 選んだ子を実行し、その戻り値を返す |
| S | 子を実行せずに SUCCESS を返す |
| F | 子を実行せずに FAILURE を返す |
| R | 子を実行せずに RUNNING を返す |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ManualSelectorExample">
    <ManualSelector repeat_last_selection="false">
      <GoTo goal="A"/>
      <GoTo goal="B"/>
      <SaySomething message="何もしない"/>
    </ManualSelector>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `ManualSelectorExample`

## Groot2 で編集する

![Groot2 での ManualSelector](../images/control/ManualSelectorExample.png)

次のモデルを加えると置けるようになります。

```xml
<Control ID="ManualSelector" editable="true">
    <input_port name="repeat_last_selection" type="bool" default="false"/>
</Control>
```

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/manual_node.cpp` L40–L84](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/manual_node.cpp#L40-L84)

```cpp
NodeStatus ManualSelectorNode::tick()
{
  const size_t children_count = children_nodes_.size();

  if(children_count == 0)
  {
    return selectStatus();
  }

  bool repeat_last = false;
  getInput(REPEAT_LAST_SELECTION, repeat_last);

  int idx = 0;

  if(repeat_last && previously_executed_idx_ >= 0)
  {
    idx = previously_executed_idx_;
  }
  else
  {
    setStatus(NodeStatus::RUNNING);
    idx = selectChild();
    previously_executed_idx_ = idx;

    if(idx == NUM_SUCCESS)
    {
      return NodeStatus::SUCCESS;
    }
    if(idx == NUM_FAILURE)
    {
      return NodeStatus::FAILURE;
    }
    if(idx == NUM_RUNNING)
    {
      return NodeStatus::RUNNING;
    }
  }

  const NodeStatus ret = children_nodes_[idx]->executeTick();
  if(ret == NodeStatus::RUNNING)
  {
    running_child_idx_ = idx;
  }
  return ret;
}
```

## 注意点

- 選ぶまで `tick()` から戻らないので、**ツリー全体が止まります**。実機の運用には使わないでください。
- 同じ目的なら、[テスト用のノード置き換え](../cpp/testing.md) のほうが手軽で、自動テストにも使えます。
