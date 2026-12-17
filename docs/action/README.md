# Action ノード

Action ノードは**子を持たない葉**で、ロボットを動かす、値を書き込むといった実際の仕事をします。SUCCESS / FAILURE / RUNNING のどれも返せます。

ほとんどの Action は自分で C++ で書きます。書き方は [カスタムノードの作り方](../cpp/custom-nodes.md) を見てください。ここでは、ライブラリに最初から入っているものを説明します。

## はじめての人へ

Action は、実際に**手を動かす担当者**です。「移動する」「つかむ」「話す」などを行い、結果を親に報告します。

「ロボットを動かす組み込みの Action」はありません。ロボットごとに違うからです。下の表は、待つ、値を書くといった汎用の部品です。

## 一覧

| ノード | 一言でいうと | 種類 |
|---|---|---|
| [AlwaysSuccess](AlwaysSuccess.md) | 何もせず成功する | 同期 |
| [AlwaysFailure](AlwaysFailure.md) | 何もせず失敗する | 同期 |
| [Script](Script.md) | スクリプトを実行する | 同期 |
| [SetBlackboard](SetBlackboard.md) | Blackboard に値を書く | 同期 |
| [UnsetBlackboard](UnsetBlackboard.md) | Blackboard から値を消す | 同期 |
| [Sleep](Sleep.md) | 指定した時間だけ待つ | **非同期** |
| [WasEntryUpdated](WasEntryUpdated.md) | 値が更新されたか調べる | 同期 |
| [PopFromQueue / QueueSize](PopFromQueue.md) | キューから 1 つ取り出す / 要素数を調べる(要登録) | 同期 |

## 同期と非同期

| | 同期 | 非同期 |
|---|---|---|
| 返す値 | SUCCESS / FAILURE | RUNNING も返す |
| `tick()` にかかる時間 | 終わるまで戻らない | すぐ戻る |
| 途中で止められるか | 止められない | `halt()` で止められる |
| 基底クラス | `SyncActionNode` | `StatefulActionNode` など |

`tick()` の中で長く待つと**ツリー全体が止まります**。数ミリ秒以上かかる処理は非同期にしてください。

待ち方のたとえと考え方は、[同期と非同期](../basics/concepts.md#6-同期と非同期-待っている間に固まらない)にあります。

## 発展: よい Action の条件

| 条件 | 理由 |
|---|---|
| 始められる範囲が決まっている | 前の行動の「成功」がそこに入っていれば、つないで動く([漏斗の説明](../basics/theory.md#3-なぜつなげると目標に着くのか)) |
| 成功の意味が、測れる形で決まっている | 「指令を送った」ではなく「目標から 5 cm 以内」 |
| 終わらないことがない | [Timeout](../decorator/Timeout.md) を付けるか、中で時間を見る |
| いつ中断されても安全 | `onHalted()` で安全な指令を出す |
| 途中からやり直しても困らない | 中断の後、もう一度始まることがある |

> 特に多いのは、**指令を送っただけで SUCCESS を返す**誤りです。次の行動が、ロボットがまだ動いているうちに始まります。
