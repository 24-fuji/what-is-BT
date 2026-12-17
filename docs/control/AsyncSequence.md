# AsyncSequence

動作は [Sequence](Sequence.md) と同じですが、**子が 1 つ成功するたびに RUNNING を返して**、いったん親に制御を戻します。子と子の間で割り込めるようにするためのノードです。

## イメージ

長い会議で、議題が 1 つ終わるたびに「急ぎの用事はないか」を確かめるようなものです。普通の [Sequence](Sequence.md) は、すぐ終わる議題なら休みなしで最後まで進みます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上 | 4.2.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | 動き |
|---|---|
| SUCCESS(同じ tick 内で完了し、次の子がある) | RUNNING を返し、すぐ次の tick を要求する |
| SUCCESS(最後の子) | SUCCESS を返す |
| FAILURE | FAILURE を返す。次回は最初の子から |
| RUNNING | RUNNING を返す。次回は同じ子から |
| SKIPPED | その子を飛ばして次へ進む |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="AsyncSequenceExample">
    <ReactiveSequence>
      <IsEnemyVisible/>
      <AsyncSequence>
        <AimWeapon/>
        <FireWeapon/>
        <ReloadWeapon/>
      </AsyncSequence>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `AsyncSequenceExample`

`AimWeapon` が成功すると AsyncSequence は RUNNING を返します。次の tick で親の `ReactiveSequence` が `IsEnemyVisible` を確認し直すので、敵が見えなくなっていれば `FireWeapon` は実行されません。

中身が普通の `Sequence` だと、3 つの同期アクションが 1 回の tick で最後まで進み、`IsEnemyVisible` は途中で確認されません。

## Groot2 で編集する

![Groot2 での AsyncSequence](../images/control/AsyncSequenceExample.png)

既に置いてある Sequence を変えるときは、ノードを右クリックして **Morph Into... → AsyncSequence** を選びます。子と接続はそのまま残ります。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

`SequenceNode` を `make_async = true` で登録しているだけです。

```cpp
registerNodeType<SequenceNode>("Sequence");
registerNodeType<SequenceNode>("AsyncSequence", true);
```

違いが出るのは、子が SUCCESS を返したときの次の部分だけです。

出典: [`src/controls/sequence_node.cpp` L68–L79](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/sequence_node.cpp#L68-L79)

```cpp
case NodeStatus::SUCCESS: {
  current_child_idx_++;
  // Return the execution flow if the child is async,
  // to make this interruptible.
  if(asynch_ && requiresWakeUp() && prev_status == NodeStatus::IDLE &&
     current_child_idx_ < children_count)
  {
    emitWakeUpSignal();
    return NodeStatus::RUNNING;
  }
}
break;
```

`prev_status == NodeStatus::IDLE` は「この子は今回の tick で始まり、今回の tick で終わった」、つまり同期的に完了したことを示します。`emitWakeUpSignal()` があるので、`tickWhileRunning()` の待ち時間を待たずにすぐ次の tick が来ます。

## 注意点

- `ReactiveSequence` の直下に `AsyncSequence` / `AsyncFallback` を**2 つ以上置くと、XML の読み込みでエラー**になります。
- `tickExactlyOnce()` で動かしている場合は、子の数だけ tick が必要です。

## 発展

- 1 回の tick で続けて実行する量が減るので、上の層が割り込める間隔が短くなります。OS の協調的マルチタスクで、処理の区切りに `yield` を入れるのと同じ考えです。
- 1 つ 1 つの子が長い時間ブロックする場合は、これでは解決しません。子を[非同期](../basics/concepts.md#6-同期と非同期-待っている間に固まらない)にします。
