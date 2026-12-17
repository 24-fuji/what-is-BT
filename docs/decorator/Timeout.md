# Timeout

子が**制限時間内に終わらなければ中断**し、FAILURE を返します。

## イメージ

「5 分待って来なければ、先に行く」という約束です。終わらない行動に、出口を作ります。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `msec` | 入力 | unsigned | なし(必須) | 制限時間(ミリ秒)。`0` なら制限なし |

## 動作

| 状況 | 戻り値 |
|---|---|
| 時間内に子が完了 | 子の戻り値 |
| 時間内で子が RUNNING | RUNNING |
| 時間切れ | 子を `halt()` して FAILURE |

## XML で書く

5 秒以内に着かなければ中断し、最大 3 回試します。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="TimeoutExample">
    <RetryUntilSuccessful num_attempts="3">
      <Timeout msec="5000">
        <GoTo goal="{target}"/>
      </Timeout>
    </RetryUntilSuccessful>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `TimeoutExample`

`Timeout` と `RetryUntilSuccessful` を逆にすると、「3 回分を合わせて 5 秒以内」の意味になります。

## Groot2 で編集する

![Groot2 での Timeout](../images/decorator/TimeoutExample.png)

**Models → Decorator → Timeout** をドラッグし、`msec` にミリ秒で入れます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/decorators/timeout_node.cpp` L20–L88](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/decorators/timeout_node.cpp#L20-L88)

```cpp
NodeStatus TimeoutNode::tick()
{
  if(read_parameter_from_ports_)
  {
    if(!getInput("msec", msec_))
    {
      throw RuntimeError("Missing parameter [msec] in TimeoutNode");
    }
  }

  std::unique_lock<std::mutex> lk(timeout_mutex_);

  if(!timeout_started_)
  {
    timeout_started_ = true;
    setStatus(NodeStatus::RUNNING);
    child_halted_ = false;

    if(msec_ > 0)
    {
      // TimerQueue::cancel() cannot stop a handler that the worker thread
      // already picked up: after the child completed (or a halt()) and a
      // restart, the handler of the previous timer may still run, with
      // aborted == false. Each handler therefore checks that it belongs to
      // the current timer. Holding timeout_mutex_ across add() and the
      // assignment of timer_id_ means the handler, which locks it too, can
      // only compare after both are set.
      auto id = std::make_shared<uint64_t>(0);
      timer_id_ = timer_.add(std::chrono::milliseconds(msec_), [this, id](bool aborted) {
        // Return immediately if the timer was aborted.
        // This function could be invoked during destruction of this object and
        // we don't want to access member variables if not needed.
        if(aborted)
        {
          return;
        }
        const std::unique_lock<std::mutex> lk(timeout_mutex_);
        // halt() may have run between the timer firing and this lock: the
        // child was already halted and may not exist anymore.
        if(!timeout_started_ || *id != timer_id_)
        {
          return;
        }
        if(child()->status() == NodeStatus::RUNNING)
        {
          child_halted_ = true;
          haltChild();
          emitWakeUpSignal();
        }
      });
      *id = timer_id_;
    }
  }

  if(child_halted_)
  {
    timeout_started_ = false;
    return NodeStatus::FAILURE;
  }
  const NodeStatus child_status = child()->executeTick();
  if(isStatusCompleted(child_status))
  {
    timeout_started_ = false;
    timer_.cancel(timer_id_);
    timer_id_ = 0;
    resetChild();
  }
  return child_status;
}
```

## 注意点

- 中断できるのは **RUNNING を返す非同期の子だけ**です。同期アクションが `tick()` の中で 10 秒止まっていても、途中では止められません。
- 上のとおり、時間切れの `haltChild()` は**タイマーのスレッドから**呼ばれます。子の `onHalted()` で扱うデータは、他のスレッドと競合しないようにしてください。

## 発展

- 理論では、ツリー全体が目標に着くための条件の 1 つが「どの行動にも、長く留まりすぎない」ことです。Timeout はそれを保証します。ただし、時間切れの後に前へ進む道は、別に用意します。[全体の収束](../basics/theory.md#3-なぜつなげると目標に着くのか)
- **決め方**: 正常なときの時間を何回も測り、最も長い値に余裕を足します。平均に合わせると、正常な動作まで中断されます。距離で時間が変わる動作では、`距離 ÷ 速度 + 余裕` を計算して `msec="{limit_ms}"` の形で渡せます。
- 制限は内側ほど短くします。外側が先に切れると、内側のやり直しが働きません。
