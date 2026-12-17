# WhileDoElse

[IfThenElse](IfThenElse.md) のリアクティブ版です。1 番目の子(条件)を**毎 tick 評価**し、結果が変わったら実行中の子を止めて、もう一方に切り替えます。

## イメージ

冷暖房の切り替えに似ています。暑い間は冷房、そうでなければ暖房、と**ずっと確かめながら**切り替えます。

## 基本情報

| 分類 | 子の数 | 使えるバージョン | Groot2 1.7.0 の内蔵モデル |
|---|---|---|---|
| Control | 2 または 3 | 4.0 以降 | あり |

ポートはありません。

| 子 | 役割 |
|---|---|
| 1 番目 | 条件。毎 tick 評価 |
| 2 番目 | 条件が SUCCESS の間に実行 (do) |
| 3 番目(省略可) | 条件が FAILURE の間に実行 (else) |

## 動作

- 選んだ子の戻り値をそのまま返します。
- 3 番目がなく、条件が FAILURE になると、2 番目を止めて FAILURE を返します。
- 条件が SKIPPED なら、全部の子を止めて SKIPPED を返します。

## 実際の動き

条件が tick 3 で失敗に変わる場合です。

| tick | 呼ばれた子 | 戻り値 |
|---|---|---|
| 1 | 条件=S → X=R | RUNNING |
| 2 | 条件=S → X=R | RUNNING |
| 3 | 条件=**F**(`X` を中断)→ Y=R | RUNNING |
| 4 | 条件=F → Y=S | SUCCESS |

`=` の右は、その tick で子が返した状態です(S = SUCCESS、F = FAILURE、R = RUNNING)。BehaviorTree.CPP 4.9.0 で記録しました。

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="WhileDoElseExample">
    <WhileDoElse>
      <IsBatteryOK/>
      <ContinueMission/>
      <GoToChargingStation/>
    </WhileDoElse>
  </BehaviorTree>
</root>
```

サンプル: [`examples/control.xml`](../../examples/control.xml) の `WhileDoElseExample`

バッテリーが十分な間は任務を続け、減ったら任務を中断して充電に向かいます。

## Groot2 で編集する

![Groot2 での WhileDoElse](../images/control/WhileDoElseExample.png)

**Models → Control → WhileDoElse** をドラッグします。左から条件、do、else の順です。

## 内部コード

読み方は[「内部コード」の読み方](../basics/prerequisites.md#内部コードの読み方)で説明しています。

出典: [`src/controls/while_do_else_node.cpp` L28–L80](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/controls/while_do_else_node.cpp#L28-L80)

```cpp
NodeStatus WhileDoElseNode::tick()
{
  const size_t children_count = children_nodes_.size();

  if(children_count != 2 && children_count != 3)
  {
    throw std::logic_error("WhileDoElseNode must have either 2 or 3 children");
  }

  setStatus(NodeStatus::RUNNING);

  const NodeStatus condition_status = children_nodes_[0]->executeTick();

  if(condition_status == NodeStatus::RUNNING)
  {
    return condition_status;
  }
  if(condition_status == NodeStatus::SKIPPED)
  {
    resetChildren();
    return condition_status;
  }

  NodeStatus status = NodeStatus::IDLE;

  if(condition_status == NodeStatus::SUCCESS)
  {
    if(children_count == 3)
    {
      haltChild(2);
    }
    status = children_nodes_[1]->executeTick();
  }
  else if(condition_status == NodeStatus::FAILURE)
  {
    if(children_count == 3)
    {
      haltChild(1);
      status = children_nodes_[2]->executeTick();
    }
    else if(children_count == 2)
    {
      status = NodeStatus::FAILURE;
    }
  }

  if(status == NodeStatus::RUNNING)
  {
    return NodeStatus::RUNNING;
  }
  resetChildren();
  return status;
}
```

## 注意点

- 名前に While とありますが、**ループではありません**。2 番目の子が SUCCESS を返せば、WhileDoElse も SUCCESS で終わります。
- 条件の値が境界付近で揺れると、2 つの子が交互に中断されます。条件側に[ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)を持たせてください。
- 子の数の誤りは最初の tick で例外になります。

## 発展

- 制御理論では、状態空間を条件で 2 つに分け、それぞれで別の制御器を使う**切り替えシステム**に当たります。それぞれの制御器が安定でも、切り替え方が悪いと全体は安定しないことがあります。
- 2 つの行動が境目へ押し合うと、高速に切り替わり続けます。実際の例と直し方は[チャタリングとヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)にあります。
- 切り替わる瞬間に、指令値が飛ばないようにします。[切り替え時の注意](../basics/theory.md#7-tick-は標本化である)
