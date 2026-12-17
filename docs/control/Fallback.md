# Fallback

子を**左から順に**試し、1 つでも SUCCESS になったらそこで SUCCESS を返します。全部 FAILURE なら FAILURE です。他のフレームワークでは Selector や Priority とも呼ばれます。

## イメージ

連絡の手段と同じです。電話がだめならメール、それもだめなら訪問、と順に試し、**どれか 1 つ**うまくいけば終わりです。「A **または** B **または** C」とも読めます。

左ほど優先したい方法を置きます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上 | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | Fallback の動き | 次に tick されたとき |
|---|---|---|
| SUCCESS | 全部の子をリセットして SUCCESS を返す | 最初の子から |
| FAILURE | 同じ tick の中で次の子を試す | — |
| RUNNING | RUNNING を返す | **同じ子から**(失敗済みの子は tick しない) |
| SKIPPED | その子を飛ばして次へ進む | — |

## 実際の動き

子 `A` は 2 回失敗した後に成功、`B` は 3 回目で失敗、`C` はすぐ成功する場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | A=F → B=R | RUNNING |
| 2 | B=R | RUNNING |
| 3 | B=F → C=S | SUCCESS |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

`A` は tick 1 で失敗した後、確認し直されていません。[ReactiveFallback](ReactiveFallback.md) の表と比べてください。

## XML で書く

ドアが開いていれば何もせず、閉まっていれば「開ける → 鍵を開ける → 壊す」の順に試します。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="FallbackExample">
    <Fallback name="open_the_door">
      <IsDoorOpen/>
      <OpenDoor/>
      <UnlockDoor/>
      <SmashDoor/>
    </Fallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `FallbackExample`

## Groot2 で編集する

![Groot2 での Fallback](../images/control/FallbackExample.png)

**Models → Control → Fallback** をドラッグします。優先したい方法ほど左(横レイアウトなら上)に置きます。ノードの下の `open_the_door` は `name` 属性で、ノードをダブルクリックして **Instance name** で変えられます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/fallback_node.cpp` L31–L94](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/fallback_node.cpp#L31-L94)

```cpp
NodeStatus FallbackNode::tick()
{
  const size_t children_count = children_nodes_.size();

  if(!isStatusActive(status()))
  {
    skipped_count_ = 0;
  }

  setStatus(NodeStatus::RUNNING);

  while(current_child_idx_ < children_count)
  {
    TreeNode* current_child_node = children_nodes_[current_child_idx_];

    auto prev_status = current_child_node->status();
    const NodeStatus child_status = current_child_node->executeTick();

    switch(child_status)
    {
      case NodeStatus::RUNNING: {
        return child_status;
      }
      case NodeStatus::SUCCESS: {
        resetChildren();
        current_child_idx_ = 0;
        return child_status;
      }
      case NodeStatus::FAILURE: {
        current_child_idx_++;
        // Return the execution flow if the child is async,
        // to make this interruptible.
        if(asynch_ && requiresWakeUp() && prev_status == NodeStatus::IDLE &&
           current_child_idx_ < children_count)
        {
          emitWakeUpSignal();
          return NodeStatus::RUNNING;
        }
      }
      break;
      case NodeStatus::SKIPPED: {
        // It was requested to skip this node
        current_child_idx_++;
        skipped_count_++;
      }
      break;
      case NodeStatus::IDLE: {
        throw LogicError("[", name(), "]: A children should not return IDLE");
      }
    }  // end switch
  }    // end while loop

  // The entire while loop completed. This means that all the children returned FAILURE.
  const bool all_children_skipped = (skipped_count_ == children_count);
  if(current_child_idx_ == children_count)
  {
    resetChildren();
    current_child_idx_ = 0;
    skipped_count_ = 0;
  }

  // Skip if ALL the nodes have been skipped
  return (all_children_skipped) ? NodeStatus::SKIPPED : NodeStatus::FAILURE;
}
```

[Sequence](Sequence.md#内部コード) の SUCCESS と FAILURE をちょうど入れ替えた形です。

## 注意点

- 「先頭に Condition、後ろに Action」の Fallback は「条件を満たしていなければ実行する」の意味になります。1 つの条件だけなら、[`_skipIf`](../scripting/pre-post-conditions.md) のほうが短く書けます。
- 後ろの子が RUNNING の間、前の条件は再確認されません。再確認したいときは [ReactiveFallback](ReactiveFallback.md) を使います。

## 発展

- 互いに独立なら、全体の成功率は $1-\prod_i(1-p_i)$ です。成功率 70 % の方法を 3 つ並べると、約 97 % になります。同じ原因で全部が失敗する場合(停電など)は、この計算より悪くなります。
- どの順でもよいなら、「成功しやすさ ÷ かかる時間」が大きいものを先に置くと、平均の時間が最小になります(互いに独立な場合)。
- 「条件 → 行動」の形は、目標から逆算してツリーを作る[後ろ向き連鎖](../basics/theory.md#6-後ろ向き連鎖-backchaining)の部品です。
