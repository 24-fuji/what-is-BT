# TryCatch

最後の子を除く全部の子(try 部)を Sequence として実行し、**途中で失敗したら最後の子(catch 部)で後始末**をします。

## イメージ

実験中にこぼしたら片付けて、「失敗しました」と報告するようなものです。うまくいったときは、片付けは要りません。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 2 以上 | 4.9.0 以降 | なし([モデルの追加](../groot2/models.md#内蔵されていないノードのモデル)が必要) |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `catch_on_halt` | 入力 | bool | `false` | `true` なら、try 部の実行中に中断されたときも catch 部を実行する |

## 動作

| 状況 | 動き | 戻り値 |
|---|---|---|
| try 部が全部 SUCCESS | catch 部は実行しない | SUCCESS |
| try 部のどれかが FAILURE | catch 部を実行する | **必ず FAILURE** |
| try 部または catch 部が RUNNING | 次回は続きから | RUNNING |
| try 部が全部 SKIPPED | catch 部は実行しない | SKIPPED |

catch 部が SUCCESS を返しても、TryCatch は FAILURE を返します。「後始末はしたが、仕事は失敗した」と親に伝えるためです。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="TryCatchExample">
    <TryCatch catch_on_halt="true">
      <OpenGripper/>
      <ApproachObject/>
      <CloseGripper/>
      <ReturnToHome/>
    </TryCatch>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `TryCatchExample`

グリッパの操作のどこかで失敗すると、`ReturnToHome` を実行してから FAILURE を返します。

## Groot2 で編集する

![Groot2 での TryCatch](../images/control/TryCatchExample.png)

一番右の子が catch 部です。子を追加するときに、catch 部より右に置かないよう注意してください。

Groot2 1.7.0 のパレットには入っていません。サンプルの [`bt_docs.btproj`](../../examples/bt_docs.btproj) のように次のモデルを加えると使えます。

```xml
<Control ID="TryCatch" editable="true">
    <input_port name="catch_on_halt" type="bool" default="false"/>
</Control>
```

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/try_catch_node.cpp` L55–L132](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/try_catch_node.cpp#L55-L132)

```cpp
NodeStatus TryCatchNode::tick()
{
  const size_t children_count = children_nodes_.size();

  if(children_count < 2)
  {
    throw LogicError("[", name(), "]: TryCatch requires at least 2 children");
  }

  if(!isStatusActive(status()))
  {
    skipped_count_ = 0;
    in_catch_ = false;
  }

  setStatus(NodeStatus::RUNNING);

  const size_t try_count = children_count - 1;

  // If we are in catch mode, tick the last child (cleanup)
  if(in_catch_)
  {
    TreeNode* catch_child = children_nodes_.back();
    const NodeStatus catch_status = catch_child->executeTick();

    if(catch_status == NodeStatus::RUNNING)
    {
      return NodeStatus::RUNNING;
    }

    // Catch child finished (SUCCESS or FAILURE): return FAILURE
    resetChildren();
    current_child_idx_ = 0;
    in_catch_ = false;
    return NodeStatus::FAILURE;
  }

  // Try-block: execute children 0..N-2 as a Sequence
  while(current_child_idx_ < try_count)
  {
    TreeNode* current_child_node = children_nodes_[current_child_idx_];
    const NodeStatus child_status = current_child_node->executeTick();

    switch(child_status)
    {
      case NodeStatus::RUNNING: {
        return NodeStatus::RUNNING;
      }
      case NodeStatus::FAILURE: {
        // Enter catch mode: halt try-block children, then tick catch child
        resetChildren();
        current_child_idx_ = 0;
        in_catch_ = true;
        return tick();  // re-enter to tick the catch child
      }
      case NodeStatus::SUCCESS: {
        current_child_idx_++;
      }
      break;
      case NodeStatus::SKIPPED: {
        current_child_idx_++;
        skipped_count_++;
      }
      break;
      case NodeStatus::IDLE: {
        throw LogicError("[", name(), "]: A child should not return IDLE");
      }
    }
  }

  // All try-children completed successfully (or were skipped)
  const bool all_skipped = (skipped_count_ == try_count);
  resetChildren();
  current_child_idx_ = 0;
  skipped_count_ = 0;

  return all_skipped ? NodeStatus::SKIPPED : NodeStatus::SUCCESS;
}
```

中断されたときの処理は次のとおりです。

出典: [`src/controls/try_catch_node.cpp` L23–L53](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/try_catch_node.cpp#L23-L53)

```cpp
void TryCatchNode::halt()
{
  bool catch_on_halt = false;
  getInput("catch_on_halt", catch_on_halt);

  // If catch_on_halt is enabled and we were in the try-block (not already in catch),
  // execute the catch child synchronously before halting.
  if(catch_on_halt && !in_catch_ && isStatusActive(status()) &&
     children_nodes_.size() >= 2)
  {
    // Halt all try-block children first
    for(size_t i = 0; i < children_nodes_.size() - 1; i++)
    {
      haltChild(i);
    }

    // Tick the catch child. If it returns RUNNING, halt it too
    // (best-effort cleanup during halt).
    TreeNode* catch_child = children_nodes_.back();
    const NodeStatus catch_status = catch_child->executeTick();
    if(catch_status == NodeStatus::RUNNING)
    {
      haltChild(children_nodes_.size() - 1);
    }
  }

  current_child_idx_ = 0;
  skipped_count_ = 0;
  in_catch_ = false;
  ControlNode::halt();
}
```

## 注意点

- 捕まえるのは **FAILURE** で、C++ の例外ではありません。例外が起きたときも後始末をしたいなら [Finally](Finally.md) を使います。
- `catch_on_halt="true"` でも、中断時に catch 部が tick されるのは **1 回だけ**です。RUNNING を返すとその場で止められます。

## TryCatch と Finally の違い

| | TryCatch | Finally |
|---|---|---|
| 成功したとき | 後始末しない | 後始末する |
| 失敗したとき | 後始末する | 後始末する |
| 例外が起きたとき | 後始末しない | 後始末する |
| 中断されたとき | `catch_on_halt="true"` のときだけ | 常に後始末する |

## 発展

- 後始末は**何度実行しても安全な動作**(冪等)にします。「グリッパを開く」はよい例、「10 cm 下がる」は呼ばれた回数で結果が変わる悪い例です。
- 後始末の失敗も考えます。後始末が終わらない場合に備え、`Timeout` を付けます。
- 後始末が FAILURE を返しても SUCCESS を返しても、TryCatch の結果は FAILURE です。両者を区別したいときは、Blackboard かログに残します。
