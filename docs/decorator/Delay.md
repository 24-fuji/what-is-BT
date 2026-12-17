# Delay

指定した時間だけ**待ってから子を実行**します。

## イメージ

「ボタンを押して 3 秒たってから出発する」のような待ち時間です。待つ間も、ツリーの他の部分は動いています。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `delay_msec` | 入力 | unsigned | なし(必須) | 待つ時間(ミリ秒) |

## 動作

1. 最初の tick でタイマーを始め、RUNNING を返します。
2. 時間が来るまで RUNNING を返します。他のノードは止まりません。
3. 時間が来たら子を tick し、その戻り値をそのまま返します。

待っている間に中断されると、次回は最初から待ち直します。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="DelayExample">
    <Delay delay_msec="3000">
      <SaySomething message="3秒後に話します"/>
    </Delay>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `DelayExample`

## Groot2 で編集する

![Groot2 での Delay](../images/decorator/DelayExample.png)

**Models → Decorator → Delay** をドラッグし、`delay_msec` にミリ秒で入れます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/decorators/delay_node.cpp` L36–L92](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/decorators/delay_node.cpp#L36-L92)

```cpp
NodeStatus DelayNode::tick()
{
  if(read_parameter_from_ports_)
  {
    if(!getInput("delay_msec", msec_))
    {
      throw RuntimeError("Missing parameter [delay_msec] in DelayNode");
    }
  }

  std::unique_lock<std::mutex> lk(delay_mutex_);

  if(!delay_started_)
  {
    delay_complete_ = false;
    delay_aborted_ = false;
    delay_started_ = true;
    setStatus(NodeStatus::RUNNING);

    // TimerQueue::cancel() cannot stop a handler that the worker thread
    // already picked up: after a halt() and a restart, the handler of the
    // previous timer may still run, with aborted == false. Each handler
    // therefore checks that it belongs to the current timer. Holding
    // delay_mutex_ across add() and the assignment of timer_id_ means the
    // handler, which locks it too, can only compare after both are set.
    auto id = std::make_shared<uint64_t>(0);
    timer_id_ = timer_.add(std::chrono::milliseconds(msec_), [this, id](bool aborted) {
      const std::unique_lock<std::mutex> lk(delay_mutex_);
      if(aborted || *id != timer_id_)
      {
        return;
      }
      delay_complete_ = true;
      emitWakeUpSignal();
    });
    *id = timer_id_;
  }

  if(delay_aborted_)
  {
    delay_aborted_ = false;
    delay_started_ = false;
    return NodeStatus::FAILURE;
  }
  if(delay_complete_)
  {
    const NodeStatus child_status = child()->executeTick();
    if(isStatusCompleted(child_status))
    {
      delay_started_ = false;
      delay_aborted_ = false;
      resetChild();
    }
    return child_status;
  }
  return NodeStatus::RUNNING;
}
```

タイマーは別スレッドで動き、時間が来ると `emitWakeUpSignal()` でツリーを起こします。

## 注意点

- 子がなく、ただ待つだけなら [Sleep](../action/Sleep.md) を使います。
- 子が RUNNING の間は待ち直しません。待つのは子を始める前の 1 回だけです。

## 発展

- 時間で待つのは、「それだけ待てば終わっているはず」という**開ループ**の考え方です。グリッパが閉じたことをセンサで調べられるなら、条件を待つほうが速く、確実です。
- 待ち時間は反応の遅れ(むだ時間)になります。安全に関わる動作の前には入れません。
- 実際に始まる時刻は、tick の間隔と OS の都合でずれます。[標本化の説明](../basics/theory.md#7-tick-は標本化である)
