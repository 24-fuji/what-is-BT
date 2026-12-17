# 全ノード一覧

BehaviorTree.CPP 4.11.2 のファクトリに最初から登録されている **43 個**と、自分で登録して使うノードです。

- **版**: その ID で使えるようになった版。4.0.1 から 4.11.2 までのタグのソースを比べて調べました。「4.0」は 4.0.1 の時点ですでにあったものです。
- **Groot2**: 1.7.0 のパレットに最初から入っているか。

## Control(18 個)

| ID | 子の数 | ポート(既定値) | 版 | Groot2 |
|---|---|---|---|---|
| [Sequence](../control/Sequence.md) | 1 以上 | — | 4.0 | ○ |
| [AsyncSequence](../control/AsyncSequence.md) | 1 以上 | — | 4.2.0 | ○ |
| [SequenceWithMemory](../control/SequenceWithMemory.md) | 1 以上 | — | 4.0 | ○ |
| [ReactiveSequence](../control/ReactiveSequence.md) | 1 以上 | — | 4.0 | ○ |
| [Fallback](../control/Fallback.md) | 1 以上 | — | 4.0 | ○ |
| [AsyncFallback](../control/AsyncFallback.md) | 1 以上 | — | 4.2.0 | ○ |
| [ReactiveFallback](../control/ReactiveFallback.md) | 1 以上 | — | 4.0 | ○ |
| [Parallel](../control/Parallel.md) | 1 以上 | `success_count`(-1)、`failure_count`(1) | 4.0 | ○ |
| [ParallelAll](../control/ParallelAll.md) | 1 以上 | `max_failures`(1) | 4.3.2 | ○ |
| [IfThenElse](../control/IfThenElse.md) | 2 か 3 | — | 4.0 | ○ |
| [WhileDoElse](../control/WhileDoElse.md) | 2 か 3 | — | 4.0 | ○ |
| [Switch2 〜 Switch6](../control/Switch.md)(5 個) | 分岐数 + 1 | `variable`、`case_1` 〜 `case_N` | 4.0 | ○ |
| [TryCatch](../control/TryCatch.md) | 2 以上 | `catch_on_halt`(false) | 4.9.0 | × |
| [Finally](../control/Finally.md) | 2 | `halt_timeout_msec`(0) | 4.11.0 | × |

## Decorator(16 個)

| ID | ポート(既定値) | 版 | Groot2 |
|---|---|---|---|
| [Inverter](../decorator/Inverter.md) | — | 4.0 | ○ |
| [ForceSuccess](../decorator/ForceSuccess.md) | — | 4.0 | ○ |
| [ForceFailure](../decorator/ForceFailure.md) | — | 4.0 | ○ |
| [Repeat](../decorator/Repeat.md) | `num_cycles` | 4.0 | ○ |
| [RetryUntilSuccessful](../decorator/RetryUntilSuccessful.md) | `num_attempts` | 4.0 | ○ |
| [KeepRunningUntilFailure](../decorator/KeepRunningUntilFailure.md) | — | 4.0 | ○ |
| [Delay](../decorator/Delay.md) | `delay_msec` | 4.0 | ○ |
| [Timeout](../decorator/Timeout.md) | `msec` | 4.0 | ○ |
| [RunOnce](../decorator/RunOnce.md) | `then_skip`(true) | 4.2.0 | ○ |
| [Precondition](../decorator/Precondition.md) | `if`、`else`(FAILURE) | 4.0 | ○ |
| [LoopDouble / LoopString](../decorator/Loop.md) | `queue`、`value`、`if_empty`(SUCCESS) | 4.2.0 | ○ |
| [LoopInt / LoopBool](../decorator/Loop.md) | 同上 | 4.3.5 | ○ |
| [SkipUnlessUpdated](../decorator/SkipUnlessUpdated.md) | `entry` | 4.6.0 | × |
| [WaitValueUpdate](../decorator/WaitValueUpdate.md) | `entry` | 4.6.0 | × |

## Action(7 個)

| ID | ポート(既定値) | 版 | Groot2 |
|---|---|---|---|
| [AlwaysSuccess](../action/AlwaysSuccess.md) | — | 4.0 | ○ |
| [AlwaysFailure](../action/AlwaysFailure.md) | — | 4.0 | ○ |
| [Script](../action/Script.md) | `code` | 4.0 | ○ |
| [SetBlackboard](../action/SetBlackboard.md) | `value`、`output_key` | 4.0 | ○ |
| [UnsetBlackboard](../action/UnsetBlackboard.md) | `key` | 4.4.3 | × |
| [Sleep](../action/Sleep.md) | `msec` | 4.3.0 | ○ |
| [WasEntryUpdated](../action/WasEntryUpdated.md) | `entry` | 4.6.0 | × |

## Condition(1 個)

| ID | ポート | 版 | Groot2 |
|---|---|---|---|
| [ScriptCondition](../condition/ScriptCondition.md) | `code` | 4.3.1 | ○ |

## SubTree(1 個)

| ID | 属性(既定値) | 版 | Groot2 |
|---|---|---|---|
| [SubTree](../subtree/README.md) | `ID`、`_autoremap`(false) | 4.0 | ○ |

## 自分で登録するノード

| クラス | 用途 |
|---|---|
| [`PopFromQueue<T>`、`QueueSize<T>`](../action/PopFromQueue.md) | キューの操作 |
| [`LoopNode<T>`](../decorator/Loop.md) | 自作の型のリストを繰り返す |
| `SwitchNode<N>` | 7 分岐以上の [Switch](../control/Switch.md) |
| [`ManualSelectorNode`](../control/ManualSelector.md) | 人が選ぶ。ソースを自分でビルドする必要がある |
| `ConsumeQueue<T>` | 非推奨。`LoopNode` を使う |

`TestNode` は XML には書かず、[ノードの差し替え](../cpp/testing.md)で使います。

## どのノードにも付けられる属性

| 属性 | 種類 | 備考 |
|---|---|---|
| `name` | 名前 | |
| `_failureIf`、`_successIf`、`_skipIf`、`_while` | [事前条件](../scripting/pre-post-conditions.md) | |
| `_onlyIf`、`_onStart` | 事前条件 | 4.11 以降。Groot2 1.7.0 で保存すると消える |
| `_onSuccess`、`_onFailure`、`_onHalted`、`_post` | [事後条件](../scripting/pre-post-conditions.md) | |
