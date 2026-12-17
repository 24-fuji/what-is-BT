# Parallel

全部の子を**同時進行**で tick し、成功または失敗の数がしきい値に達した時点で終わります。

## イメージ

1 人が複数の鍋を見ている様子に似ています。手は 2 本しかないので、鍋を**順番にちらっと見る**だけですが、どの鍋も同時に煮えていきます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上 | 4.0 以降 | あり |

> 「並列」といっても**別スレッドでは動きません**。1 回の tick の中で子を順番に tick するだけです。複数の子が同時に RUNNING になれるのは Parallel と ParallelAll だけです。

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `success_count` | 入力 | int | `-1` | この数の子が成功したら SUCCESS |
| `failure_count` | 入力 | int | `1` | この数の子が失敗したら FAILURE |

負の値は Python の添字と同じ数え方で、`-1` は「子の総数」、`-2` は「子の総数 − 1」です。既定では「全部成功で SUCCESS、1 つでも失敗で FAILURE」になります。

## 動作

- しきい値に達したら、まだ RUNNING の子は `halt()` されます。
- 成功数がしきい値に届く見込みがなくなった時点でも FAILURE を返します。
- 完了した子は、Parallel が終わるまで tick されません。
- 全部の子が SKIPPED なら SKIPPED を返します。

## 実際の動き

`success_count="2"` で、`A` は 2 回目、`B` は 3 回目に成功し、`C` は終わらない場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | A=R, B=R, C=R | RUNNING |
| 2 | A=S, B=R, C=R | RUNNING |
| 3 | B=S(`C` を中断) | SUCCESS |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

tick 3 では、終わった `A` は呼ばれません。2 つ成功した所で、`C` は中断されます。

## XML で書く

3 つのセンサのうち 2 つが検出できれば成功とする例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ParallelExample">
    <Parallel success_count="2" failure_count="2">
      <DetectByCamera/>
      <DetectByLidar/>
      <DetectByRadar/>
    </Parallel>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `ParallelExample`

## Groot2 で編集する

![Groot2 での Parallel](../images/control/ParallelExample.png)

**Models → Control → Parallel** をドラッグし、ノード上の白い欄に数値を入れます。Groot2 はポートをアルファベット順に並べるので、`failure_count` が上に来ます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/parallel_node.cpp` L40–L132](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/parallel_node.cpp#L40-L132)

```cpp
NodeStatus ParallelNode::tick()
{
  if(read_parameter_from_ports_)
  {
    if(!getInput(THRESHOLD_SUCCESS, success_threshold_))
    {
      throw RuntimeError("Missing parameter [", THRESHOLD_SUCCESS, "] in ParallelNode");
    }

    if(!getInput(THRESHOLD_FAILURE, failure_threshold_))
    {
      throw RuntimeError("Missing parameter [", THRESHOLD_FAILURE, "] in ParallelNode");
    }
  }

  const size_t children_count = children_nodes_.size();

  if(children_count < successThreshold())
  {
    throw LogicError("Number of children is less than threshold. Can never succeed.");
  }

  if(children_count < failureThreshold())
  {
    throw LogicError("Number of children is less than threshold. Can never fail.");
  }

  setStatus(NodeStatus::RUNNING);

  size_t skipped_count = 0;

  // Routing the tree according to the sequence node's logic:
  for(size_t i = 0; i < children_count; i++)
  {
    if(completed_list_.count(i) == 0)
    {
      TreeNode* child_node = children_nodes_[i];
      NodeStatus const child_status = child_node->executeTick();

      switch(child_status)
      {
        case NodeStatus::SKIPPED: {
          skipped_count++;
        }
        break;

        case NodeStatus::SUCCESS: {
          completed_list_.insert(i);
          success_count_++;
        }
        break;

        case NodeStatus::FAILURE: {
          completed_list_.insert(i);
          failure_count_++;
        }
        break;

        case NodeStatus::RUNNING: {
          // Still working. Check the next
        }
        break;

        case NodeStatus::IDLE: {
          throw LogicError("[", name(), "]: A children should not return IDLE");
        }
      }
    }

    const size_t required_success_count = successThreshold();

    if(success_count_ >= required_success_count ||
       (success_threshold_ < 0 &&
        (success_count_ + skipped_count) >= required_success_count))
    {
      clear();
      resetChildren();
      return NodeStatus::SUCCESS;
    }

    // It fails if it is not possible to succeed anymore or if
    // number of failures are equal to failure_threshold_
    if(((children_count - failure_count_) < required_success_count) ||
       (failure_count_ == failureThreshold()))
    {
      clear();
      resetChildren();
      return NodeStatus::FAILURE;
    }
  }
  // Skip if ALL the nodes have been skipped
  return (skipped_count == children_count) ? NodeStatus::SKIPPED : NodeStatus::RUNNING;
}
```

負の値の変換は次のとおりです。

出典: [`src/controls/parallel_node.cpp` L147–L157](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/parallel_node.cpp#L147-L157)

```cpp
size_t ParallelNode::successThreshold() const
{
  if(success_threshold_ < 0)
  {
    return size_t(std::max(int(children_nodes_.size()) + success_threshold_ + 1, 0));
  }
  else
  {
    return size_t(success_threshold_);
  }
}
```

## 注意点

- しきい値の判定は**子を 1 つ tick するたび**に行います。先に並べた子でしきい値に達すると、その tick では後ろの子は tick されません。
- しきい値が子の数より大きいと `LogicError` が発生します。
- SKIPPED を成功として数えるのは、`success_count` が負の値のときだけです。

## 発展

- **多数決**に使えます。正しく検出する確率が 0.9 のセンサ 3 つのうち 2 つで決めると、互いに独立なら $3 \times 0.9^2 \times 0.1 + 0.9^3 = 0.972$ です。
- 理論では、Parallel の子は**互いに別の状態を動かす**ことが前提です [(教科書の定義 5.4)](../basics/theory.md#参考文献)。2 つの子が同じ車輪に別の指令を出すと、後から出した指令が勝つだけで、協調にはなりません。「移動」と「アーム」のように、動かすものを分けます。
- 子がそれぞれ時間 $\tau_i$ 以内に終わるなら、全部を待つ場合は $\max_i \tau_i$ 、1 つを待つ場合は $\min_i \tau_i$ が目安です。
- 本当に同時に計算したいときは、子の中で別のスレッドや別のプロセスを使います。
