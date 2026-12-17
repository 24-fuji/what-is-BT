# AsyncFallback

動作は [Fallback](Fallback.md) と同じですが、**子が 1 つ失敗するたびに RUNNING を返して**、いったん親に制御を戻します。

## イメージ

案を 1 つ試すたびに、「まだ必要か」を親に確かめてもらう [Fallback](Fallback.md) です。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 1 以上 | 4.2.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | 動き |
|---|---|
| SUCCESS | SUCCESS を返す |
| FAILURE(同じ tick 内で完了し、次の子がある) | RUNNING を返し、すぐ次の tick を要求する |
| FAILURE(最後の子) | FAILURE を返す |
| RUNNING | RUNNING を返す。次回は同じ子から |
| SKIPPED | その子を飛ばして次へ進む |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="AsyncFallbackExample">
    <ReactiveSequence>
      <IsHungry/>
      <AsyncFallback>
        <FindFoodInBackpack/>
        <FindNearbyRestaurant/>
        <OrderFoodDelivery/>
      </AsyncFallback>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `AsyncFallbackExample`

`FindFoodInBackpack` が失敗すると、次の案に進む前に `IsHungry` が確認し直されます。もう空腹でなければ、残りの案は試しません。

## Groot2 で編集する

![Groot2 での AsyncFallback](../images/control/AsyncFallbackExample.png)

既存の Fallback は、右クリックの **Morph Into... → AsyncFallback** で置き換えられます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

`FallbackNode` を `make_asynch = true` で登録したものです。違いは子が FAILURE を返したときの次の部分だけです。

出典: [`src/controls/fallback_node.cpp` L59–L70](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/fallback_node.cpp#L59-L70)

```cpp
case NodeStatus::FAILURE: {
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

## 注意点

- `ReactiveSequence` の直下に `AsyncSequence` / `AsyncFallback` を 2 つ以上置くと、XML の読み込みでエラーになります。

## 発展

- 試す案が多く、それぞれがすぐ終わるときに意味があります。案の 1 つ 1 つが RUNNING を返すなら、普通の Fallback でもその間に割り込めます。
- 割り込みの間隔についての考え方は [AsyncSequence](AsyncSequence.md#発展) と同じです。
