# SequenceWithMemory

どの子まで成功したかを**失敗しても覚えている** Sequence です。次に tick されたときは、失敗した子から再開します。3.x では `SequenceStar` という名前でした。

## イメージ

スタンプラリーと同じです。3 か所目で失敗しても、押し終わった 1、2 か所目へは戻らず、3 か所目からやり直します。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上 | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | 動き | 次に tick されたとき |
|---|---|---|
| SUCCESS | 次の子へ進む(同期的に完了した場合は、いったん RUNNING を返す) | 次の子から |
| FAILURE | FAILURE を返す | **失敗した子から** |
| RUNNING | RUNNING を返す | 同じ子から |
| SKIPPED | その子を飛ばして次へ進む | — |

全部の子が終わると位置は先頭に戻ります。

## 実際の動き

[Sequence](Sequence.md) の表と同じ子を入れた場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | A=S | RUNNING |
| 2 | B=R | RUNNING |
| 3 | B=R | RUNNING |
| 4 | B=S → C=F | FAILURE |
| 5 | **C=S** | SUCCESS |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

失敗した次の tick 5 は、`C` から始まっています。tick 1 では、`A` が成功した所でいったん RUNNING を返しています。

## XML で書く

A・B・C を 1 回ずつ巡回する例です。`GoTo(B)` が失敗しても、次回は A に戻らず B からやり直します。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="SequenceWithMemoryExample">
    <ReactiveSequence>
      <IsBatteryOK/>
      <SequenceWithMemory name="patrol">
        <GoTo goal="A"/>
        <GoTo goal="B"/>
        <GoTo goal="C"/>
      </SequenceWithMemory>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `SequenceWithMemoryExample`

## Groot2 で編集する

![Groot2 での SequenceWithMemory](../images/control/SequenceWithMemoryExample.png)

**Models → Control → SequenceWithMemory** をドラッグします。バッテリーのように常に確認したい条件は、この中に入れず、親の `ReactiveSequence` の直下に置きます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/sequence_with_memory_node.cpp` L24–L91](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/sequence_with_memory_node.cpp#L24-L91)

```cpp
NodeStatus SequenceWithMemory::tick()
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
      case NodeStatus::FAILURE: {
        // DO NOT reset current_child_idx_ on failure
        for(size_t i = current_child_idx_; i < childrenCount(); i++)
        {
          haltChild(i);
        }

        return child_status;
      }
      case NodeStatus::SUCCESS: {
        current_child_idx_++;
        // Return the execution flow if the child is async,
        // to make this interruptible.
        if(requiresWakeUp() && prev_status == NodeStatus::IDLE &&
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

[Sequence](Sequence.md#内部コード) と見比べると、違いは次の 2 点です。

- FAILURE のときに `current_child_idx_ = 0` がない(コメントにも `DO NOT reset` とあります)。
- SUCCESS のときの RUNNING を返す処理に `asynch_` の条件がない。つまり**常に AsyncSequence と同じように、子の間で RUNNING を返します**。公式ドキュメントの比較表の「Yields: No」とは異なります。4.9.0 で実行しても RUNNING が返ることを確認しました。

出典: [`src/controls/sequence_with_memory_node.cpp` L93–L98](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/sequence_with_memory_node.cpp#L93-L98)

```cpp
void SequenceWithMemory::halt()
{
  // should we add this line of code or not?
  // current_child_idx_ = 0;
  ControlNode::halt();
}
```

## 注意点

- 上のコードのとおり、**`halt()` されても位置はリセットされません**。親に中断された後、次に tick されると途中から再開します。先頭からやり直したい用途には向きません。

## 発展

- 済んだ手順を確かめ直さないので、その部分は**開ループ**です。「箱を開けた」の後で箱が閉じても気づきません。状態をセンサで調べられるなら、「条件 → 行動」の [Fallback](Fallback.md) を並べるほうが外乱に強くなります。
- 調べる方法がない手順(あいさつをした、写真を撮った)に向いています。
- 記憶を持つノードを加えると、表せる振る舞いは増えます。[表現力の比較](../basics/theory.md#8-他の方法との比較)
