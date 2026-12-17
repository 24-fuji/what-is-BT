# IfThenElse

1 番目の子を条件として **1 回だけ**評価し、その結果で 2 番目か 3 番目の子を実行します。

## イメージ

プログラムの `if` 文と同じです。**分かれ道で 1 回だけ**地図を見て、その後は選んだ道を進みます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 2 または 3 | 4.0 以降 | あり |

ポートはありません。子の役割は位置で決まります。

| 子 | 役割 |
|---|---|
| 1 番目 | 条件 (if) |
| 2 番目 | 条件が SUCCESS のときに実行 (then) |
| 3 番目(省略可) | 条件が FAILURE のときに実行 (else) |

## 動作

- 選んだ子の戻り値をそのまま返します。
- 選んだ子が RUNNING の間は、**条件を再評価しません**。
- 3 番目がなく、条件が FAILURE なら FAILURE を返します。
- 条件が SKIPPED なら SKIPPED を返します。

## 実際の動き

条件が tick 1 で成功し、`X`(2 番目の子)が終わらない場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | 条件=S → X=R | RUNNING |
| 2 | X=R | RUNNING |
| 3 | X=R | RUNNING |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

tick 2 からは、条件が呼ばれていません。[WhileDoElse](WhileDoElse.md) の表と比べてください。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="IfThenElseExample">
    <IfThenElse>
      <IsDoorOpen/>
      <PassThroughDoor/>
      <TryAnotherPath/>
    </IfThenElse>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `IfThenElseExample`

## Groot2 で編集する

![Groot2 での IfThenElse](../images/control/IfThenElseExample.png)

**Models → Control → IfThenElse** をドラッグします。左から条件、then、else の順です。並び順を入れ替えると意味が変わるので注意してください。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/if_then_else_node.cpp` L29–L84](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/if_then_else_node.cpp#L29-L84)

```cpp
NodeStatus IfThenElseNode::tick()
{
  const size_t children_count = children_nodes_.size();

  if(children_count != 2 && children_count != 3)
  {
    throw std::logic_error("IfThenElseNode must have either 2 or 3 children");
  }

  setStatus(NodeStatus::RUNNING);

  if(child_idx_ == 0)
  {
    const NodeStatus condition_status = children_nodes_[0]->executeTick();

    if(condition_status == NodeStatus::RUNNING)
    {
      return condition_status;
    }
    if(condition_status == NodeStatus::SKIPPED)
    {
      resetChildren();
      return condition_status;
    }
    if(condition_status == NodeStatus::SUCCESS)
    {
      child_idx_ = 1;
    }
    else if(condition_status == NodeStatus::FAILURE)
    {
      if(children_count == 3)
      {
        child_idx_ = 2;
      }
      else
      {
        resetChildren();
        return condition_status;
      }
    }
  }
  // not an else
  if(child_idx_ > 0)
  {
    const NodeStatus status = children_nodes_[child_idx_]->executeTick();
    if(status == NodeStatus::RUNNING)
    {
      return NodeStatus::RUNNING;
    }
    resetChildren();
    child_idx_ = 0;
    return status;
  }

  throw std::logic_error("Something unexpected happened in IfThenElseNode");
}
```

`child_idx_` が 0 でなくなると条件の評価を飛ばします。これが「1 回だけ評価」の仕組みです。

## 注意点

- 子の数の誤りは XML の読み込みでは検出されず、**最初の tick で例外**になります。
- 実行中に条件の変化に反応させたいときは [WhileDoElse](WhileDoElse.md) を使います。

## 発展

- `Fallback[Sequence[条件, A], B]` とは同じになりません。こちらは **`A` が失敗したときにも `B` を実行**します。IfThenElse は、選ばれなかったほうを実行しません。
- 記憶のない BT で表せる振る舞いは、決定木と同じ範囲です。[表現力の比較](../basics/theory.md#8-他の方法との比較)
