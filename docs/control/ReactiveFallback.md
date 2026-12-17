# ReactiveFallback

**毎 tick、必ず先頭の子から**試し直す Fallback です。前にある条件が FAILURE から SUCCESS に変わったら、実行中の子を止めて SUCCESS を返します。

## イメージ

眠っている間に「もう十分休めたか」を確かめ続けるようなものです。目的が別の理由で達成されたら、今の行動をやめます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上(RUNNING になる子は 1 つまで) | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | 動き | 次に tick されたとき |
|---|---|---|
| SUCCESS | 全部の子を止めて SUCCESS を返す | 最初の子から |
| FAILURE | 次の子を試す | — |
| RUNNING | **他の子を全部止めて** RUNNING を返す | **最初の子から** |
| SKIPPED | その子を飛ばして次へ進む | — |

## 実際の動き

[Fallback](Fallback.md) の表と同じ子を入れた場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | A=F → B=R | RUNNING |
| 2 | **A=F** → B=R | RUNNING |
| 3 | **A=S**(`B` を中断) | SUCCESS |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

`A` が成功に変わった tick 3 で、実行中の `B` が中断されています。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ReactiveFallbackExample">
    <ReactiveFallback>
      <IsRested/>
      <SleepInBed/>
    </ReactiveFallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `ReactiveFallbackExample`

`SleepInBed` の実行中も毎 tick `IsRested` を確認し、疲れが取れた時点で `SleepInBed` を止めて SUCCESS を返します。

## Groot2 で編集する

![Groot2 での ReactiveFallback](../images/control/ReactiveFallbackExample.png)

**Models → Control → ReactiveFallback** をドラッグし、「もう終わってよい条件」を左に、時間のかかるアクションを右に置きます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/reactive_fallback.cpp` L25–L91](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/reactive_fallback.cpp#L25-L91)

```cpp
NodeStatus ReactiveFallback::tick()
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
          running_child_ = static_cast<int>(index);
        }
        else if(throw_if_multiple_running && running_child_ != static_cast<int>(index))
        {
          throw LogicError("[ReactiveFallback]: only a single child can return RUNNING.\n"
                           "This throw can be disabled with "
                           "ReactiveFallback::EnableException(false)");
        }
        return NodeStatus::RUNNING;
      }

      case NodeStatus::FAILURE:
        break;

      case NodeStatus::SUCCESS: {
        resetChildren();
        return NodeStatus::SUCCESS;
      }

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
  return all_skipped ? NodeStatus::SKIPPED : NodeStatus::FAILURE;
}
```

## 注意点

- RUNNING を返す子は 1 つだけにします。ヘッダーのコメントは「例外を投げる」としていますが、4.11.2 の既定では投げません。検出したいときは `BT::ReactiveFallback::EnableException(true);` を呼びます。
- 前に置いた子は毎 tick 実行されます。副作用のない Condition を置きます。

## 発展

- 左から優先度の高い順に並べると、「**より優先する行動ができるようになったら乗り換える**」選択器になります。
- [後ろ向き連鎖](../basics/theory.md#6-後ろ向き連鎖-backchaining)で作るツリーでは、目標が偶然達成された場合も、途中で壊された場合も、この形が自動で対応します。
- 左の行動が少しの間だけ可能になることを繰り返すと、乗り換えが続きます。[ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)を検討してください。
