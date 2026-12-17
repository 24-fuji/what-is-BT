# PopFromQueue / QueueSize

キューから要素を 1 つ取り出す `PopFromQueue<T>` と、要素数を調べる `QueueSize<T>` です。どちらも**型ごとに自分で登録**して使います。

## イメージ

待ち行列の先頭の人を 1 人呼ぶのが `PopFromQueue`、何人並んでいるかを数えるのが `QueueSize` です。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.0 以降(要登録) | なし(自作ノード扱い) |

> 新しく書くなら [LoopNode](../decorator/Loop.md) のほうが簡単です。公式サンプル `t18_waypoints.cpp` も LoopNode を使っています。

```cpp
#include "behaviortree_cpp/actions/pop_from_queue.hpp"

factory.registerNodeType<BT::PopFromQueue<Pose2D>>("PopFromQueue");
factory.registerNodeType<BT::QueueSize<Pose2D>>("QueueSize");
```

## ポート

| ノード | ポート | 方向 | 型 |
|---|---|---|---|
| PopFromQueue | `queue` | 入力 | `std::shared_ptr<ProtectedQueue<T>>` |
| PopFromQueue | `popped_item` | 出力 | `T` |
| QueueSize | `queue` | 入力 | `std::shared_ptr<ProtectedQueue<T>>` |
| QueueSize | `size` | 出力 | `int` |

## 動作

どちらも、**キューが空なら FAILURE**、そうでなければ SUCCESS を返します。

## XML で書く

空になるまで 1 つずつ処理する例です。空になると `PopFromQueue` が FAILURE を返し、ループが終わります。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="PopFromQueueExample">
    <KeepRunningUntilFailure>
      <Sequence>
        <PopFromQueue queue="{waypoints}" popped_item="{waypoint}"/>
        <UseWaypoint waypoint="{waypoint}"/>
      </Sequence>
    </KeepRunningUntilFailure>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `PopFromQueueExample`

## Groot2 で編集する

![Groot2 での PopFromQueue](../images/action/PopFromQueueExample.png)

自作ノードと同じ扱いなので、[モデルを加えて](../groot2/models.md)から使います。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/actions/pop_from_queue.hpp` L63–L81](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/actions/pop_from_queue.hpp#L63-L81)

```cpp
NodeStatus tick() override
{
  std::shared_ptr<ProtectedQueue<T>> queue;
  if(getInput("queue", queue) && queue)
  {
    std::unique_lock<std::mutex> lk(queue->mtx);
    auto& items = queue->items;

    if(items.empty())
    {
      return NodeStatus::FAILURE;
    }
    T val = items.front();
    items.pop_front();
    setOutput("popped_item", val);
    return NodeStatus::SUCCESS;
  }
  return NodeStatus::FAILURE;
}
```

## 注意点

- 上の例のループ全体は、正常に終わっても **FAILURE** を返します(`KeepRunningUntilFailure` の仕様)。成功にしたいときは `ForceSuccess` などで包みます。ただし、`UseWaypoint` の失敗と区別できなくなります。
- `QueueSize` は、空のときに `0` を書き込まず FAILURE を返します。
- `LoopNode` が使う `SharedQueue<T>` と、ここで使う `ProtectedQueue<T>` は**別の型**で、同じ変数を共用できません。

## 発展

- データを作る側と使う側の速さが違うときに、間に行列を置く形を**生産者・消費者パターン**と呼びます。`ProtectedQueue` は `mutex`(同時に触らないための鍵)を持つので、別のスレッドから追加できます。
- 入る速さが処理の速さを上回り続けると、行列は際限なく長くなります。上限を決め、古いものを捨てるか、新しいものを断るかを選びます。
