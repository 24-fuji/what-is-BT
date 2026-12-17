# Decorator ノード

Decorator ノードは**子をちょうど 1 つ**持ち、子の結果を変えたり、繰り返したり、実行するかどうかを決めたりします。子が 0 個や 2 個以上だと、XML の読み込みでエラーになります。複数の処理を入れたいときは `Sequence` などでまとめます。

## はじめての人へ

Decorator は、子を包む**包み紙**です。中の子は変えずに、「3 回まで」「5 秒以内」「結果を逆に」といった性質を足します。子のほうは、包まれていることを知りません。

まず使うのは、[RetryUntilSuccessful](RetryUntilSuccessful.md)(やり直す)、[Timeout](Timeout.md)(時間切れ)、[Inverter](Inverter.md)(逆にする)の 3 つです。

**包む順番で意味が変わります。** 外側から読んでください。

| 書き方 | 意味 |
|---|---|
| `Retry(3) > Timeout(5 秒) > 行動` | 1 回 5 秒までを、3 回試す(最長 15 秒) |
| `Timeout(5 秒) > Retry(3) > 行動` | 3 回分を合わせて 5 秒以内 |

## 一覧

| 目的 | ノード | 一言でいうと |
|---|---|---|
| 結果を変える | [Inverter](Inverter.md) | 成功と失敗を逆にする |
| | [ForceSuccess](ForceSuccess.md) | 必ず成功にする |
| | [ForceFailure](ForceFailure.md) | 必ず失敗にする |
| 繰り返す | [Repeat](Repeat.md) | 成功する限り N 回繰り返す |
| | [RetryUntilSuccessful](RetryUntilSuccessful.md) | 成功するまで最大 N 回試す |
| | [KeepRunningUntilFailure](KeepRunningUntilFailure.md) | 失敗するまで続ける |
| | [LoopInt / LoopBool / LoopDouble / LoopString](Loop.md) | リストの要素を 1 つずつ処理する |
| 時間を扱う | [Delay](Delay.md) | 待ってから実行する |
| | [Timeout](Timeout.md) | 時間切れで中断する |
| 実行するかを決める | [RunOnce](RunOnce.md) | 1 回だけ実行する |
| | [Precondition](Precondition.md) | スクリプトの条件を満たすときだけ実行する |
| | [SkipUnlessUpdated](SkipUnlessUpdated.md) | 値が更新されていなければ飛ばす |
| | [WaitValueUpdate](WaitValueUpdate.md) | 値が更新されるまで待つ |

`SubTree` も内部では Decorator ですが、役割が違うので [SubTree](../subtree/README.md) にまとめています。

## 繰り返し系の選び方

| やりたいこと | ノード | 終わったときの戻り値 |
|---|---|---|
| 決まった回数だけ繰り返す | Repeat | 全部成功で SUCCESS、途中の失敗で FAILURE |
| 失敗したらやり直す | RetryUntilSuccessful | 1 回成功で SUCCESS、使い切ると FAILURE |
| 失敗するまでずっと続ける | KeepRunningUntilFailure | FAILURE だけ |
| リストの要素ごとに実行する | LoopString など | 全要素を処理すると `if_empty` の値 |

## 非推奨: ConsumeQueue

`ConsumeQueue<T>` は [Loop 系](Loop.md) に置き換えられ、ソースに `[[deprecated]]` が付いています。ファクトリにも登録されていません。新しく使わないでください。

## 発展

Decorator は、子の返事を別の返事に写す**関数の合成**とみなせます。Inverter は成功と失敗の入れ替え、ForceSuccess は失敗を成功に写します。

回数や時間を数える Decorator は、内部に記憶を持ちます。中断されたときにその記憶が消えるかどうかが、ノードによって違います。`RunOnce` は消えず、`Delay` は最初から数え直します。各ページの「注意点」を確かめてください。
