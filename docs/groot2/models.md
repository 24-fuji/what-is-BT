# ノードのモデル

Groot2 は C++ のコードを読みません。どんなノードがあり、どんなポートを持つかは、**モデル** (`<TreeNodesModel>`) で教えます。

モデルは、部品の**カタログ**です。名前、種類、つなぎ口だけが書かれていて、部品そのもの(C++ のコード)は入っていません。モデルを加えても、プログラムに登録していなければ実行はできません。

## モデルがない XML を開くと

次の画面が出ます。種類とポートの向きを選んで **OK** を押すと、仮のモデルが作られます。

![モデルが見つからないときの画面](../images/groot2/missing-model-dialog.png)

XML には、ポートの向き(入力か出力か)も、`Action` なのか `Condition` なのかも書かれていません。そのため Groot2 は推測しかできません。**先にモデルを用意しておくほうが確実です**。

## C++ から自動で作る

登録済みのノードからモデルを書き出せます。

```cpp
#include <fstream>
#include "behaviortree_cpp/xml_parsing.h"

BT::BehaviorTreeFactory factory;
// ... ここで全部のノードを登録する ...

std::ofstream("models.xml") << BT::writeTreeNodesModelXML(factory);
```

出力は次のような形です。

```xml
<root BTCPP_format="4">
    <TreeNodesModel>
        <Condition ID="IsNear">
            <input_port name="distance" type="double"/>
        </Condition>
    </TreeNodesModel>
</root>
```

できたファイルを、**Models** の右にある取り込みボタン(下向き矢印)で読み込みます。ノードを変えたら書き出し直してください。

## 手で書く

プロジェクトファイルか XML の `<root>` の中に書きます。

```xml
<TreeNodesModel>
    <Action ID="GoTo" editable="true">
        <input_port  name="goal" type="Pose2D" default="{target}">移動先</input_port>
        <output_port name="distance" type="double">残りの距離</output_port>
    </Action>
</TreeNodesModel>
```

| 部分 | 意味 |
|---|---|
| タグ | `Action` / `Condition` / `Control` / `Decorator` / `SubTree` |
| `ID` | C++ で登録した ID |
| `editable="true"` | Groot2 の中で編集できるようにする。ないと見るだけになる |
| `input_port` / `output_port` / `inout_port` | 入力 / 出力 / 入出力 |
| `type`、`default` | 型と既定値。省略できる |
| 中の文字 | 説明文 |

## 内蔵されていないノードのモデル

BehaviorTree.CPP 4.11.2 の組み込みノードのうち、次のものは **Groot2 1.7.0 に入っていません**。使うときは、下のモデルをプロジェクトに加えてください。

```xml
<TreeNodesModel>
    <Control ID="Finally" editable="true">
        <input_port name="halt_timeout_msec" type="unsigned int" default="0"/>
    </Control>
    <Control ID="TryCatch" editable="true">
        <input_port name="catch_on_halt" type="bool" default="false"/>
    </Control>
    <Decorator ID="SkipUnlessUpdated" editable="true">
        <input_port name="entry" type="BT::Any"/>
    </Decorator>
    <Decorator ID="WaitValueUpdate" editable="true">
        <input_port name="entry" type="BT::Any"/>
    </Decorator>
    <Action ID="UnsetBlackboard" editable="true">
        <input_port name="key" type="std::string"/>
    </Action>
    <Action ID="WasEntryUpdated" editable="true">
        <input_port name="entry" type="BT::Any"/>
    </Action>
</TreeNodesModel>
```

モデルを加えても、**実行する側の BehaviorTree.CPP が古ければ動きません**。各ノードが使えるバージョンは[全ノード一覧](../reference/all-nodes.md)にあります。
