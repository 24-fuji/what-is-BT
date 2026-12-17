# Sleep

指定した時間だけ RUNNING を返し、その後 **SUCCESS** を返します。

## イメージ

「3 秒休む」です。プログラムの `sleep` と違い、**休んでいる間もツリーは止まりません**。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Action | 0 | 4.3.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `msec` | 入力 | unsigned | なし(必須) | 待つ時間(ミリ秒)。`0` ならすぐ SUCCESS |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="SleepExample">
    <Sequence>
      <SaySomething message="2秒待ちます"/>
      <Sleep msec="2000"/>
      <SaySomething message="再開します"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/action.xml`](../../examples/action.xml) の `SleepExample`

## Groot2 で編集する

![Groot2 での Sleep](../images/action/SleepExample.png)

**Models → Action → Sleep** をドラッグし、`msec` にミリ秒で入れます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

[StatefulActionNode](../cpp/custom-nodes.md#statefulactionnode) の手本になるコードです。

出典: [`src/actions/sleep_node.cpp` L12–L52](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/actions/sleep_node.cpp#L12-L52)

```cpp
NodeStatus SleepNode::onStart()
{
  unsigned msec = 0;
  if(!getInput("msec", msec))
  {
    throw RuntimeError("Missing parameter [msec] in SleepNode");
  }

  if(msec <= 0)
  {
    return NodeStatus::SUCCESS;
  }

  setStatus(NodeStatus::RUNNING);

  // TimerQueue::cancel() cannot stop a handler that the worker thread already
  // picked up: after a halt() and a restart, the handler of the previous timer
  // may still run, with aborted == false. Each handler therefore checks that it
  // belongs to the current timer. Holding delay_mutex_ across add() and the
  // assignment of timer_id_ means the handler, which locks it too, can only
  // compare after both its own id and timer_id_ are set.
  auto id = std::make_shared<uint64_t>(0);
  const std::unique_lock<std::mutex> lk(delay_mutex_);
  timer_waiting_ = true;
  timer_id_ = timer_.add(std::chrono::milliseconds(msec), [this, id](bool aborted) {
    if(aborted)
    {
      return;
    }
    const std::unique_lock<std::mutex> lk(delay_mutex_);
    if(*id != timer_id_)
    {
      return;
    }
    timer_waiting_ = false;
    emitWakeUpSignal();
  });
  *id = timer_id_;

  return NodeStatus::RUNNING;
}
```

出典: [`src/actions/sleep_node.cpp` L54–L57](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/actions/sleep_node.cpp#L54-L57)

```cpp
NodeStatus SleepNode::onRunning()
{
  return timer_waiting_ ? NodeStatus::RUNNING : NodeStatus::SUCCESS;
}
```

出典: [`src/actions/sleep_node.cpp` L59–L66](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/actions/sleep_node.cpp#L59-L66)

```cpp
void SleepNode::onHalted()
{
  const std::unique_lock<std::mutex> lk(delay_mutex_);
  timer_waiting_ = false;
  timer_.cancel(timer_id_);
  // a handler that the worker thread already picked up must not wake us up
  timer_id_ = 0;
}
```

## 注意点

- `std::this_thread::sleep_for` と違い、待っている間も他のノードは動きます。途中で中断もできます。
- 待った後に特定のノードを実行するなら、[Delay](../decorator/Delay.md) でも書けます。

## 発展

- 時間で待つより、終わったことを確かめるほうが確実です。考え方は [Delay](../decorator/Delay.md#発展) と同じです。
- ちょうどの時間で終わるとは限りません。精密な時間の制御には使わないでください。[標本化の説明](../basics/theory.md#7-tick-は標本化である)
