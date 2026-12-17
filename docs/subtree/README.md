# SubTree

別の場所で定義したツリーを**1 つのノードとして呼び出します**。プログラムの関数に当たり、ツリーの整理と再利用に使います。

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| SubTree | 0(中身は別のツリー) | 4.0 以降 | あり |

## イメージ

料理の本の「作り方は 30 ページのソースを参照」と同じです。よく使う手順を 1 か所に書いておき、名前で呼び出します。直すときも 1 か所で済みます。

切り出す目安は次のとおりです。

- 同じ形が 2 回以上出てきた。
- 1 画面に収まらなくなった。
- 「ドアを開いた状態にする」のように、目的を 1 つの名前で言える。

SubTree は**専用の Blackboard** を持ちます。親の変数は、明示的につながない限り見えません。

## 属性

| 属性 | 説明 |
|---|---|
| `ID` | 呼び出すツリーの ID(必須) |
| `name` | この呼び出しの名前(省略可) |
| `_autoremap` | `true` なら、同じ名前の変数を全部自動でつなぐ。既定値は `false` |
| その他 | `子の変数名="{親の変数名}"` でつなぐ。`子の変数名="値"` なら値を渡す |

戻り値は、中身のツリーの戻り値と同じです。

## XML で書く

### ポートのリマップ

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="SubTreeExample">
    <Sequence>
      <Script code="move_goal := 'A'"/>
      <SubTree ID="MoveRobot" name="first_move" target="{move_goal}" result="{move_result}"/>
      <SaySomething message="{move_result}"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/subtree.xml`](../../examples/subtree.xml) の `SubTreeExample`

呼び出される側は次のとおりです。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="MoveRobot">
    <Fallback>
      <Sequence>
        <GoTo goal="{target}"/>
        <Script code="result := 'goal reached'"/>
      </Sequence>
      <ForceFailure>
        <Script code="result := 'error'"/>
      </ForceFailure>
    </Fallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/subtree.xml`](../../examples/subtree.xml) の `MoveRobot`

![MoveRobot の中身](../images/subtree/MoveRobot.png)

| SubTree の中での名前 | 親での名前 |
|---|---|
| `target` | `move_goal` |
| `result` | `move_result` |

同じ変数を指すので、SubTree の中で `result` に書き込むと、親の `move_result` も変わります。関数の引数と戻り値の両方の役割を果たします。

### 自動リマップ

名前が同じなら、`_autoremap="true"` で 1 つずつ書く手間を省けます。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="AutoremapExample">
    <Sequence>
      <Script code="target := 'B'; result := ''"/>
      <SubTree ID="MoveRobot" name="auto_move" _autoremap="true"/>
      <SaySomething message="{result}"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/subtree.xml`](../../examples/subtree.xml) の `AutoremapExample`

![_autoremap にチェックが入った SubTree](../images/subtree/AutoremapExample.png)

`_` で始まる変数は自動ではつながりません。SubTree の中だけで使う変数の名前に使えます。

### 既定値を決める

`<TreeNodesModel>` に SubTree のポートと既定値を書けます。

```xml
<TreeNodesModel>
  <SubTree ID="MoveRobot">
    <input_port  name="target" default="A">移動先</input_port>
    <output_port name="result" default="{move_result}">結果</output_port>
  </SubTree>
</TreeNodesModel>
```

呼び出し側で `target` を省略すると `A` が使われます。

### 別のファイルにあるツリーを呼ぶ

```xml
<root BTCPP_format="4">
  <include path="./subtree.xml"/>
  <BehaviorTree ID="MainTree">
    <SubTree ID="MoveRobot" target="A"/>
  </BehaviorTree>
</root>
```

## Groot2 で編集する

![Groot2 での SubTree](../images/subtree/SubTreeExample.png)

| やりたいこと | 操作 |
|---|---|
| ツリーを新しく作る | 左上の **Trees** でファイルを右クリック → **Add New Tree** |
| 既存の部分を切り出す | ノードを右クリック → **Create subtree here** |
| SubTree を置く | **Models → SubTree** から目的のツリーをドラッグ |
| 自動リマップにする | ノード上の `_autoremap` にチェックを入れる |
| ポートを加える | **Models → SubTree** の一覧でツリー名を右クリック → **Edit...** → `+` |
| 中身をその場で見る | ノード上の `+` ボタンで展開する |

ポートを加える画面です。

![SubTree のポートを編集する画面](../images/groot2/subtree-model-edit.png)

`DoorClosed` という SubTree を展開した様子です。

![SubTree を展開した様子](../images/groot2/subtree-expanded.png)

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/decorators/subtree_node.cpp` L20–L34](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/decorators/subtree_node.cpp#L20-L34)

```cpp
BT::NodeStatus BT::SubTreeNode::tick()
{
  const NodeStatus prev_status = status();
  if(prev_status == NodeStatus::IDLE)
  {
    setStatus(NodeStatus::RUNNING);
  }
  const NodeStatus child_status = child_node_->executeTick();
  if(isStatusCompleted(child_status))
  {
    resetChild();
  }

  return child_status;
}
```

`SubTreeNode` は、子を tick するだけの Decorator です。変数をつなぐ処理は、ツリーの作成時に `Blackboard::addSubtreeRemapping()` で行われます。

## 注意点

- 同じツリーの中で、SubTree の `name` を重複させるとエラーになります。`name` を省略すれば自動で区別されます。
- 自分自身を呼ぶ SubTree(循環)はエラーになります。
- `target="A"` のように値を渡した場合、その値はツリーの作成時に 1 回だけ書き込まれます。
- 全部のツリーで共有したい値には、`{@名前}` の[グローバルな Blackboard](../basics/ports-and-blackboard.md#グローバルな-blackboard) が使えます。

## 発展

- SubTree も、他のノードと同じ「状態を返す部品」です。部品として性質を調べておけば、呼び出す側では中身を考えずに済みます。理論の言葉では、「この範囲から始めれば、この時間以内に、この範囲で終わる」の 3 つが**仕様**になります。[漏斗の説明](../basics/theory.md#3-なぜつなげると目標に着くのか)
- 仕様は、SubTree の近くに書いておきます。

```xml
<!-- 始める条件: 地図上の位置が分かっている
     成功の意味: 目標から 0.1 m 以内で停止している
     最長時間  : 60 s
     中断したら: その場で停止する -->
<BehaviorTree ID="MoveRobot">
```

- Blackboard が分かれているのは、プログラムの**スコープ**(変数の見える範囲)と同じ理由です。中で使う変数の名前が、外とぶつかりません。`_autoremap` は便利ですが、この利点を弱めます。
