# RunOnce

子を **1 回だけ**実行します。初期化や較正に使います。

## イメージ

朝に 1 回だけ歯みがき粉のふたを開けるようなものです。2 回目からは「もう開けた」と飛ばします。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Decorator | 1 | 4.2.0 以降 | あり |

## ポート

| ポート | 方向 | 型 | 既定値 | 説明 |
|---|---|---|---|---|
| `then_skip` | 入力 | bool | `true` | 2 回目以降の動き。`true` なら SKIPPED、`false` なら 1 回目と同じ結果を返す |

## 動作

| 状況 | 戻り値 |
|---|---|
| まだ完了していない | 子を tick し、その戻り値を返す |
| 完了済みで `then_skip="true"` | SKIPPED |
| 完了済みで `then_skip="false"` | 1 回目の結果(SUCCESS または FAILURE) |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="RunOnceExample">
    <Sequence>
      <RunOnce then_skip="true">
        <CalibrateArm/>
      </RunOnce>
      <GoTo goal="{target}"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/decorator.xml`](../../examples/decorator.xml) の `RunOnceExample`

この Sequence を何度実行しても、較正は最初の 1 回だけです。

## Groot2 で編集する

![Groot2 での RunOnce](../images/decorator/RunOnceExample.png)

**Models → Decorator → RunOnce** をドラッグし、`then_skip` に `true` か `false` を入れます。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`include/behaviortree_cpp/decorators/run_once_node.h` L58–L81](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/include/behaviortree_cpp/decorators/run_once_node.h#L58-L81)

```cpp
inline NodeStatus RunOnceNode::tick()
{
  bool skip = true;
  if(auto const res = getInput<bool>("then_skip"))
  {
    skip = res.value();
  }

  if(already_ticked_)
  {
    return skip ? NodeStatus::SKIPPED : returned_status_;
  }

  setStatus(NodeStatus::RUNNING);
  const NodeStatus status = child_node_->executeTick();

  if(isStatusCompleted(status))
  {
    already_ticked_ = true;
    returned_status_ = status;
    resetChild();
  }
  return status;
}
```

## 注意点

- **FAILURE でも「1 回実行した」と数えます**。成功するまで試したいときは、子を [RetryUntilSuccessful](RetryUntilSuccessful.md) で包みます。
- 記憶はノードごとに持ち、ツリーのオブジェクトがなくなるまで残ります。`haltTree()` でも消えません。
- 子が SKIPPED を返した場合は、実行したと数えません。

## 発展

- 「済んだ」という**1 ビットの記憶**を持つノードです。実際の状態は見ていないので、ロボットを再起動せずに較正がずれても、やり直しません。
- 状態を調べられるなら、「較正済みか → 較正する」の [Fallback](../control/Fallback.md) のほうが外乱に強くなります。
