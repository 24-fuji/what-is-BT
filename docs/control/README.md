# Control ノード

Control ノードは**1 個以上の子**を持ち、「どの子を、どの順で、いつ tick するか」を決めます。自分自身は仕事をせず、子の戻り値だけを見て動きます。

## はじめての人へ

Control ノードは、チームの**まとめ役**です。自分では作業せず、担当者(子)に順に声をかけ、返事を聞いて次を決めます。

最初は 3 つだけ覚えれば十分です。

1. [Sequence](Sequence.md): 全部、順番にやる
2. [Fallback](Fallback.md): だめなら次の方法を試す
3. [ReactiveSequence](ReactiveSequence.md): 条件を見張りながらやる

### 選び方

| やりたいこと | 使うノード |
|---|---|
| 手順を順番に進める | Sequence |
| うまくいくまで別の方法を試す | Fallback |
| 条件が崩れたら、すぐやめる | ReactiveSequence |
| もっと優先する行動ができたら、乗り換える | ReactiveFallback |
| 2 つ以上を同時に進める | Parallel(全部待つなら ParallelAll) |
| 始めるときに 1 回だけ分岐する | IfThenElse |
| 実行中も分岐し直す | WhileDoElse、値で分けるなら Switch |
| 必ず片付ける | Finally、失敗したときだけなら TryCatch |

## 一覧

| ノード | 一言でいうと | 子の数 |
|---|---|---|
| [Sequence](Sequence.md) | 全部成功するまで順番に実行する (AND) | 1 以上 |
| [AsyncSequence](AsyncSequence.md) | 子と子の間で割り込める Sequence | 1 以上 |
| [SequenceWithMemory](SequenceWithMemory.md) | 失敗しても、成功済みの子はやり直さない Sequence | 1 以上 |
| [ReactiveSequence](ReactiveSequence.md) | 毎 tick、先頭の条件から確認し直す Sequence | 1 以上 |
| [Fallback](Fallback.md) | どれか 1 つ成功するまで順番に試す (OR) | 1 以上 |
| [AsyncFallback](AsyncFallback.md) | 子と子の間で割り込める Fallback | 1 以上 |
| [ReactiveFallback](ReactiveFallback.md) | 毎 tick、先頭の条件から確認し直す Fallback | 1 以上 |
| [Parallel](Parallel.md) | 同時に進め、成功数・失敗数で打ち切る | 1 以上 |
| [ParallelAll](ParallelAll.md) | 同時に進め、必ず全部完了させる | 1 以上 |
| [IfThenElse](IfThenElse.md) | 条件を 1 回だけ見て分岐する | 2 または 3 |
| [WhileDoElse](WhileDoElse.md) | 条件を毎 tick 見て分岐する | 2 または 3 |
| [Switch2 〜 Switch6](Switch.md) | 変数の値で分岐する | 分岐数 + 1 |
| [TryCatch](TryCatch.md) | 失敗したら後始末をする | 2 以上 |
| [Finally](Finally.md) | 成否にかかわらず必ず後始末をする | ちょうど 2 |
| [ManualSelector](ManualSelector.md) | 人が端末で子を選ぶ(4.1.1 以降は標準では使えない) | 0 以上 |

## Sequence 系の違い

「次に tick されたとき、どこから再開するか」で選びます。

| ノード | 子が FAILURE | 子が RUNNING | 同期ノードの子の間で RUNNING を返す |
|---|---|---|---|
| Sequence | 次回は最初から | 次回は同じ子から | 返さない |
| AsyncSequence | 次回は最初から | 次回は同じ子から | **返す** |
| SequenceWithMemory | 次回は**同じ子から** | 次回は同じ子から | **返す** |
| ReactiveSequence | 次回は最初から | 次回は**最初から** | 返さない |

> **公式ドキュメントとの違い**: 公式の比較表では SequenceWithMemory は「Yields between children: No」ですが、ソースでは子が成功するたびに RUNNING を返します。詳しくは [SequenceWithMemory](SequenceWithMemory.md#内部コード) を見てください。

## Fallback 系の違い

| ノード | 子が RUNNING | 同期ノードの子の間で RUNNING を返す |
|---|---|---|
| Fallback | 次回は同じ子から | 返さない |
| AsyncFallback | 次回は同じ子から | **返す** |
| ReactiveFallback | 次回は**最初から** | 返さない |

## SKIPPED の扱い

子が `SKIPPED` を返した場合([事前条件](../scripting/pre-post-conditions.md)の `_skipIf` など)、Sequence 系も Fallback 系もその子を飛ばして次へ進みます。**全部の子が SKIPPED だったときは、親も SKIPPED** を返します。

## 共通の基底クラス

自作の Control ノードは `BT::ControlNode` を継承します。子を止める処理は次のとおりで、RUNNING の子には `halt()` を呼び、その後 IDLE に戻します。

出典: [`src/control_node.cpp` L40–L55](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/control_node.cpp#L40-L55)

```cpp
void ControlNode::resetChildren()
{
  for(auto* child : children_nodes_)
  {
    if(child->status() == NodeStatus::RUNNING)
    {
      child->haltNode();
    }
    if(auto* finally_node = dynamic_cast<FinallyNode*>(child);
       finally_node != nullptr && finally_node->isHalting())
    {
      continue;
    }
    child->resetStatus();
  }
}
```

## 発展

- 論文の Sequence と Fallback は、毎回先頭から評価します。BehaviorTree.CPP では `ReactiveSequence` と `ReactiveFallback` に当たります。`Sequence` と `Fallback` は、途中の位置を覚える「記憶つき」です。[式での定義](../basics/theory.md#2-sequence-と-fallback-の定義)
- 覚えるノードは無駄が少なく、確かめ直すノードは外乱に強い、という関係があります。**外側(安全、電池)はリアクティブ、内側(手順)は記憶つき**にすると、両方の利点を得やすくなります。
