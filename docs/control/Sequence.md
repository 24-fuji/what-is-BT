# Sequence

子を**左から順に** tick し、全部 SUCCESS なら SUCCESS を返します。1 つでも FAILURE になったら、そこで打ち切って FAILURE を返します。

## イメージ

料理の手順と同じです。「切る → 炒める → 盛る」の順に進み、途中で失敗したら、その先へは進みません。「A **かつ** B **かつ** C」とも読めます。

「順番にやりたい」と思ったら、まずこれを使います。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上 | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | Sequence の動き | 次に tick されたとき |
|---|---|---|
| SUCCESS | 同じ tick の中で次の子へ進む | — |
| FAILURE | 全部の子をリセットして FAILURE を返す | 最初の子から |
| RUNNING | RUNNING を返す | **同じ子から**(成功済みの子は tick しない) |
| SKIPPED | その子を飛ばして次へ進む | — |

## 実際の動き

子 `A` はすぐ成功、`B` は 3 回目で完了、`C` は 1 回目に失敗して 2 回目に成功する場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | A=S → B=R | RUNNING |
| 2 | B=R | RUNNING |
| 3 | B=S → C=F | FAILURE |
| 4 | **A=S** → B=S → C=S | SUCCESS |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

tick 2 では `A` が飛ばされ、失敗した後の tick 4 では `A` からやり直しています。

## XML で書く

冷蔵庫からビールを取り出す例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="SequenceExample">
    <Sequence name="fetch_beer">
      <OpenFridge/>
      <GrabBeer/>
      <CloseFridge/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `SequenceExample`

## Groot2 で編集する

![Groot2 での Sequence](../images/control/SequenceExample.png)

1. 左下の **Models** の `Control` から `Sequence` をキャンバスへドラッグします。
2. Sequence の下の丸から、子ノードの上の丸へ線を引きます。
3. 実行順は**縦レイアウトでは左から右、横レイアウトでは上から下**です。順番を変えるには、ノードをドラッグして並べ替えます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/sequence_node.cpp` L39–L104](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/sequence_node.cpp#L39-L104)

```cpp
NodeStatus SequenceNode::tick()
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
        return NodeStatus::RUNNING;
      }
      case NodeStatus::FAILURE: {
        // Reset on failure
        resetChildren();
        current_child_idx_ = 0;
        return child_status;
      }
      case NodeStatus::SUCCESS: {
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

  // The entire while loop completed. This means that all the children returned SUCCESS.
  const bool all_children_skipped = (skipped_count_ == children_count);
  if(current_child_idx_ == children_count)
  {
    resetChildren();
    current_child_idx_ = 0;
    skipped_count_ = 0;
  }
  // Skip if ALL the nodes have been skipped
  return (all_children_skipped) ? NodeStatus::SKIPPED : NodeStatus::SUCCESS;
}
```

`current_child_idx_` はメンバ変数なので、RUNNING を返しても「何番目の子まで進んだか」を覚えています。FAILURE のときは `0` に戻るため、次回は最初からやり直しになります。`asynch_` は [AsyncSequence](AsyncSequence.md) のときだけ `true` です。

## 注意点

- 上の例では、`GrabBeer` が失敗すると `CloseFridge` が実行されず、冷蔵庫が開いたままになります。必ず後始末をしたいときは [Finally](Finally.md) か [TryCatch](TryCatch.md) を使います。
- 後ろの子が RUNNING の間、前にある条件は**再確認されません**。再確認したいときは [ReactiveSequence](ReactiveSequence.md) を使います。
- 子が同期ノードだけの Sequence は 1 回の tick で最後まで進むため、途中で割り込めません。割り込みたいときは [AsyncSequence](AsyncSequence.md) を使います。

## 発展

- **成功率は掛け算**になります。成功率 90 % の動作を 5 個並べると、互いに独立なら $0.9^5 \approx 0.59$ です。長い Sequence ほど、失敗したときの道を用意する価値があります。
- **順番で平均時間が変わります。** どの順でもよい確認が並ぶなら、「失敗しやすさ ÷ かかる時間」が大きいものを先に置くと、平均の時間が最小になります(互いに独立な場合)。
- 論文で「Sequence」と書かれているものは、毎回先頭から評価します。BehaviorTree.CPP では `ReactiveSequence` に当たります。[違いの説明](../basics/theory.md#2-sequence-と-fallback-の定義)
- 前の子の「成功」の範囲が、次の子の「始められる範囲」に入っていることが、つないで動く条件です。[制御理論での説明](../basics/theory.md#3-なぜつなげると目標に着くのか)
