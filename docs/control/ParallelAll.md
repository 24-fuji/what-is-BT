# ParallelAll

全部の子を同時進行で tick し、[Parallel](Parallel.md) と違って**全部の子が完了するまで待ちます**。途中で打ち切りません。

## イメージ

クラス全員の提出を待ってから採点するようなものです。途中で 1 人が失敗しても、残りの人は最後まで続けられます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上 | 4.3.2 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `max_failures` | 入力 | int | `1` | 失敗した子の数が**この値以上**なら FAILURE |

## 動作

全部の子が完了したときに、失敗した数で結果を決めます。

| 子が 3 つのとき | 失敗 0 | 失敗 1 | 失敗 2 | 失敗 3 |
|---|---|---|---|---|
| `max_failures="1"`(既定) | SUCCESS | FAILURE | FAILURE | FAILURE |
| `max_failures="2"` | SUCCESS | SUCCESS | FAILURE | FAILURE |
| `max_failures="-1"` | SUCCESS | SUCCESS | SUCCESS | **FAILURE** |
| `max_failures="0"` | **FAILURE** | FAILURE | FAILURE | FAILURE |

## 実際の動き

既定の `max_failures="1"` で、`B` が 2 回目に失敗する場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | A=S, B=R, C=R | RUNNING |
| 2 | B=**F**, C=R | RUNNING |
| 3 | C=S | FAILURE |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

`B` が失敗した後も `C` は続き、全部が終わってから結果が決まります。

## XML で書く

どれかが失敗しても、残りの調整は最後まで実行する例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ParallelAllExample">
    <ParallelAll max_failures="2">
      <CalibrateArm/>
      <CalibrateCamera/>
      <CalibrateGripper/>
    </ParallelAll>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `ParallelAllExample`

## Groot2 で編集する

![Groot2 での ParallelAll](../images/control/ParallelAllExample.png)

**Models → Control → ParallelAll** をドラッグし、`max_failures` に数値を入れます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/parallel_all_node.cpp` L25–L103](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/parallel_all_node.cpp#L25-L103)

```cpp
NodeStatus ParallelAllNode::tick()
{
  int max_failures = 0;
  if(!getInput("max_failures", max_failures))
  {
    throw RuntimeError("Missing parameter [max_failures] in ParallelNode");
  }
  const size_t children_count = children_nodes_.size();
  setFailureThreshold(max_failures);

  size_t skipped_count = 0;

  if(children_count < failure_threshold_)
  {
    throw LogicError("Number of children is less than threshold. Can never fail.");
  }

  setStatus(NodeStatus::RUNNING);

  // Routing the tree according to the sequence node's logic:
  for(size_t index = 0; index < children_count; index++)
  {
    TreeNode* child_node = children_nodes_[index];

    // already completed
    if(completed_list_.count(index) != 0)
    {
      continue;
    }

    NodeStatus const child_status = child_node->executeTick();

    switch(child_status)
    {
      case NodeStatus::SUCCESS: {
        completed_list_.insert(index);
      }
      break;

      case NodeStatus::FAILURE: {
        completed_list_.insert(index);
        failure_count_++;
      }
      break;

      case NodeStatus::RUNNING: {
        // Still working. Check the next
      }
      break;

      case NodeStatus::SKIPPED: {
        skipped_count++;
      }
      break;

      case NodeStatus::IDLE: {
        throw LogicError("[", name(), "]: A children should not return IDLE");
      }
    }
  }

  if(skipped_count == children_count)
  {
    return NodeStatus::SKIPPED;
  }
  if(skipped_count + completed_list_.size() >= children_count)
  {
    // DONE
    haltChildren();
    completed_list_.clear();
    auto const status = (failure_count_ >= failure_threshold_) ? NodeStatus::FAILURE :
                                                                 NodeStatus::SUCCESS;
    failure_count_ = 0;
    return status;
  }

  // Some children haven't finished, yet.
  return NodeStatus::RUNNING;
}
```

判定は `failure_count_ >= failure_threshold_` です。

## 注意点

- **名前に反して「許容できる失敗数」ではありません**。`max_failures="1"` は「1 つ失敗したら FAILURE」です。ポートの説明文は「exceeds(超えたら)」ですが、実装は「以上」です。
- 公式ドキュメントは「`-1` なら子の結果によらず SUCCESS」としていますが、実装では**全部の子が失敗すると FAILURE** になります。4.9.0 で実行して確認しました。必ず SUCCESS にしたいときは [ForceSuccess](../decorator/ForceSuccess.md) で包みます。
- 子の数より大きい値を指定すると `LogicError` が発生します。

## 発展

- 途中でやめると危ない動作(アームを格納している途中など)や、全部の結果を集めてから判断したい診断に向いています。
- 1 つの子が終わらないと、全体も終わりません。それぞれの子に [Timeout](../decorator/Timeout.md) を付けると、待ち時間の上限が決まります。
- 子が同じ装置を取り合わないようにします。理由は [Parallel](Parallel.md#発展) と同じです。
