# ForceSuccess

子が完了したら、結果によらず **SUCCESS** を返します。失敗しても構わない処理を Sequence に入れるときに使います。

## イメージ

「できればやる。できなくても気にしない」という手伝いです。例: 片付けのついでに写真を撮る。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.0 以降 | あり |

ポートはありません。

## 動作

| 子の戻り値 | ForceSuccess の戻り値 |
|---|---|
| SUCCESS / FAILURE | SUCCESS |
| RUNNING | RUNNING |
| SKIPPED | SKIPPED |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ForceSuccessExample">
    <Sequence>
      <ForceSuccess>
        <SaySomething message="失敗しても続行します"/>
      </ForceSuccess>
      <GoTo goal="A"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `ForceSuccessExample`

## Groot2 で編集する

![Groot2 での ForceSuccess](../images/decorator/ForceSuccessExample.png)

**Models → Decorator → ForceSuccess** をドラッグし、失敗してもよいノードを下につなぎます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/decorators/force_success_node.h` L40–L54](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/decorators/force_success_node.h#L40-L54)

```cpp
inline NodeStatus ForceSuccessNode::tick()
{
  setStatus(NodeStatus::RUNNING);

  const NodeStatus child_status = child_node_->executeTick();

  if(isStatusCompleted(child_status))
  {
    resetChild();
    return NodeStatus::SUCCESS;
  }

  // RUNNING or skipping
  return child_status;
}
```

## 注意点

- RUNNING と SKIPPED はそのまま通します。「必ず 1 回の tick で終わる」わけではありません。
- 失敗が表に出なくなるので、原因を追えるように子の側でログを残してください。

## 発展

- 失敗の範囲 $F$ を空にし、全部を成功とみなす操作です。**失敗の情報を捨てる**ので、次の行動がその成功を前提にしていないか確かめてください。「ドアを開ける」を包むと、閉まったドアに進んでしまいます。
- 記録や表示のような、動作の成否に関わらない処理だけに使うのが安全です。
