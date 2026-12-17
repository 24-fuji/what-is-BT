# ReactiveSequence

**毎 tick、必ず先頭の子から** tick し直す Sequence です。長いアクションの実行中に条件を監視し続ける用途に使います。

## イメージ

自転車に乗っているときと同じです。「前は安全か」を**こいでいる間もずっと**確かめ、危なければすぐ止まります。出発の前に 1 回だけ見る [Sequence](Sequence.md) とは、ここが違います。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上(RUNNING になる子は 1 つまで) | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | 動き | 次に tick されたとき |
|---|---|---|
| SUCCESS | 次の子へ進む | — |
| FAILURE | 全部の子を止めて FAILURE を返す | 最初の子から |
| RUNNING | **他の子を全部止めて** RUNNING を返す | **最初の子から** |
| SKIPPED | その子を飛ばして次へ進む | — |

## 実際の動き

[Sequence](Sequence.md) の表と同じ子を入れた場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | A=S → B=R | RUNNING |
| 2 | **A=S** → B=R | RUNNING |
| 3 | **A=S** → B=S → C=F | FAILURE |
| 4 | A=S → B=S → C=S | SUCCESS |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

毎回 `A` から始まっています。ここで `A` が失敗すると、`B` は中断されます。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ReactiveSequenceExample">
    <ReactiveSequence>
      <IsEnemyVisible/>
      <ApproachEnemy/>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `ReactiveSequenceExample`

1. `IsEnemyVisible` が SUCCESS なら `ApproachEnemy` を tick します。
2. `ApproachEnemy` が RUNNING の間も、毎 tick `IsEnemyVisible` を確認します。
3. 敵が見えなくなると `IsEnemyVisible` が FAILURE になり、`ApproachEnemy` は `halt()` されます。

## Groot2 で編集する

![Groot2 での ReactiveSequence](../images/control/ReactiveSequenceExample.png)

**Models → Control → ReactiveSequence** をドラッグします。条件を左(横レイアウトなら上)に、時間のかかるアクションを最後に置きます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/reactive_sequence.cpp` L25–L91](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/reactive_sequence.cpp#L25-L91)

```cpp
NodeStatus ReactiveSequence::tick()
{
  bool all_skipped = true;
  if(status() == NodeStatus::IDLE)
  {
    running_child_ = -1;
  }
  setStatus(NodeStatus::RUNNING);

  for(size_t index = 0; index < childrenCount(); index++)
  {
    TreeNode* current_child_node = children_nodes_[index];
    const NodeStatus child_status = current_child_node->executeTick();

    // switch to RUNNING state as soon as you find an active child
    all_skipped &= (child_status == NodeStatus::SKIPPED);

    switch(child_status)
    {
      case NodeStatus::RUNNING: {
        // reset the previous children, to make sure that they are
        // in IDLE state the next time we tick them
        for(size_t i = 0; i < childrenCount(); i++)
        {
          if(i != index)
          {
            haltChild(i);
          }
        }
        if(running_child_ == -1)
        {
          running_child_ = int(index);
        }
        else if(throw_if_multiple_running && running_child_ != static_cast<int>(index))
        {
          throw LogicError("[ReactiveSequence]: only a single child can return RUNNING.\n"
                           "This throw can be disabled with "
                           "ReactiveSequence::EnableException(false)");
        }
        return NodeStatus::RUNNING;
      }

      case NodeStatus::FAILURE: {
        resetChildren();
        return NodeStatus::FAILURE;
      }
      // do nothing if SUCCESS
      case NodeStatus::SUCCESS:
        break;

      case NodeStatus::SKIPPED: {
        // to allow it to be skipped again, we must reset the node
        haltChild(index);
      }
      break;

      case NodeStatus::IDLE: {
        throw LogicError("[", name(), "]: A children should not return IDLE");
      }
    }  // end switch
  }    //end for

  resetChildren();

  // Skip if ALL the nodes have been skipped
  return all_skipped ? NodeStatus::SKIPPED : NodeStatus::SUCCESS;
}
```

`for` が毎回 `index = 0` から始まるのが「リアクティブ」の正体です。

## 注意点

- **RUNNING を返す非同期の子は 1 つだけ**にします。2 つ置くと、1 つ目が完了して 2 つ目が始まった次の tick で 1 つ目がもう一度始まり、2 つ目が止められます。4.9.0 で試すと、これを繰り返していつまでも完了しませんでした。
- ヘッダーのコメントには「2 つ以上あると例外を投げる」とありますが、4.11.2 の既定値は `throw_if_multiple_running = false` で、**例外は出ません**。検出したいときは次の 1 行を加えます。

  ```cpp
  BT::ReactiveSequence::EnableException(true);
  ```

- 前に置いた同期アクションも毎 tick 実行されます。前には副作用のない Condition だけを置くのが安全です。
- 直下に `AsyncSequence` / `AsyncFallback` を 2 つ以上置くと、XML の読み込みでエラーになります。

似た目的の機能に、事前条件の [`_while`](../scripting/pre-post-conditions.md) があります。こちらは条件が偽になると FAILURE ではなく SKIPPED を返します。

## 発展

- 前の条件を左、仕事を右に置く形は、**安全を保証する基本の形**です。右の動作の中身によらず、左の子と反応時間だけで安全を議論できます。[安全を保つ](../basics/theory.md#4-安全を保つ)
- 反応の速さは tick の間隔で決まります。1 m/s で動くロボットを 100 ms ごとに tick すると、条件が崩れてから気づくまでに最大 10 cm 進みます。
- 条件がしきい値の近くで揺れると、開始と中断を繰り返します。[ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)を入れてください。
- 条件は毎 tick 計算されます。画像認識のような重い処理は別に動かし、条件では結果だけを読みます。
