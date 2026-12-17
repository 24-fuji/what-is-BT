# 事前条件と事後条件

**どのノードにも付けられる属性**です。条件を満たすときだけ実行したり、結果に合わせてスクリプトを実行したりできます。Precondition ノードや Script ノードを増やさずに済み、ツリーが小さくなります。

## イメージ

事前条件は、部屋のドアに貼る「**入る前に確認**」の札です。事後条件は、出口の「**終わったら記入**」の札です。ノードの中身を変えずに、入口と出口に決まりを足せます。

まず使うのは、次の 2 つです。

- `_skipIf`: 条件が真なら飛ばす(もう済んでいるとき)
- `_while`: 条件が真の間だけ実行する(途中で崩れたら中断)

## 事前条件

`tick()` の前に、次の順番で評価されます。状態が決まると、残りは評価されません。

| 順 | 属性 | 条件が… | 結果 | いつ評価するか |
|---|---|---|---|---|
| 1 | `_failureIf` | 真 | 実行せず FAILURE | 始める前だけ |
| 2 | `_successIf` | 真 | 実行せず SUCCESS | 始める前だけ |
| 3 | `_skipIf` | 真 | 実行せず SKIPPED | 始める前だけ |
| 4 | `_while` | 偽 | 実行せず SKIPPED。**実行中なら中断**して SKIPPED | **毎 tick** |
| 5 | `_onlyIf` | 偽 | 実行せず SKIPPED | 始める前だけ |
| 6 | `_onStart` | — | 条件ではなく、実行直前にスクリプトを動かす | 始める前だけ |

`_onlyIf` と `_onStart` は **4.11 以降**です。それより前の版では、**エラーも出ずに無視されます**。

## 事後条件

`tick()` の後に、スクリプトを実行します。ノードの戻り値は変わりません。

| 属性 | いつ実行するか |
|---|---|
| `_onSuccess` | SUCCESS を返したとき |
| `_onFailure` | FAILURE を返したとき |
| `_post` | SUCCESS か FAILURE を返したとき(上の 2 つの後) |
| `_onHalted` | 実行中に中断されたとき |

## XML で書く

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="PrePostConditionExample">
    <Sequence>
      <Script code="door_closed := true; arrived := false"/>
      <OpenDoor _skipIf="!door_closed" _onSuccess="door_closed := false"/>
      <GoTo goal="{target}" _while="battery_level &gt; 20" _onSuccess="arrived := true" _onHalted="arrived := false"/>
      <SaySomething message="到着しました" _skipIf="!arrived"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/scripting.xml`](../../examples/scripting.xml) の `PrePostConditionExample`

| 部分 | 意味 |
|---|---|
| `_skipIf="!door_closed"` | ドアが閉まっていなければ、開ける動作を飛ばす |
| `_onSuccess="door_closed := false"` | 開けられたら変数を更新する |
| `_while="battery_level &gt; 20"` | 移動中もバッテリーを監視し、減ったら中断する |
| `_onHalted="arrived := false"` | 中断されたときの後始末 |

4.11 で加わった属性の例です。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="NewPreConditionExample">
    <Sequence>
      <Script code="door_closed := true"/>
      <OpenDoor _onlyIf="door_closed"/>
      <GoTo goal="{target}" _onStart="arrived := false" _onSuccess="arrived := true"/>
    </Sequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/new_preconditions_4_11.xml`](../../examples/new_preconditions_4_11.xml) の `NewPreConditionExample`

## Groot2 で編集する

![事前・事後条件が付いたノード](../images/scripting/PrePostConditionExample.png)

1. ノードを**ダブルクリック**します。
2. **Pre Conditions** タブに事前条件を書きます。

   ![事前条件の入力](../images/groot2/node-dialog-pre.png)

3. **Post Conditions** タブに事後条件を書きます。

   ![事後条件の入力](../images/groot2/node-dialog-post.png)

4. **OK** を押すと、条件がノードの上下に青い枠で表示されます。

属性名の `_` は、入力欄の左に表示されています。欄には `battery_level > 20` のように中身だけを、エスケープせずに書きます。

> ⚠️ **Groot2 1.7.0 で保存すると `_onlyIf` と `_onStart` が消えます。** 入力欄がなく、表示もされず、保存したファイルからもなくなります。警告は出ません。これらを使うファイルは Groot2 で保存しないでください。`_onlyIf="X"` は `_skipIf="!X"` と書き換えられます。詳しくは [XML と Groot2 を併用する](../groot2/xml-workflow.md) を見てください。

`_onlyIf` と `_onStart` を含む XML を開いたところです。`OpenDoor` に付けた `_onlyIf` と、`GoTo` に付けた `_onStart` が見えません。

![_onlyIf と _onStart が表示されない](../images/groot2/hidden-new-preconditions.png)

## 内部コード

事前条件の評価です。`_while` だけが RUNNING のときも評価されることが分かります。

出典: [`src/tree_node.cpp` L221–L290](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/tree_node.cpp#L221-L290)

```cpp
Expected<NodeStatus> TreeNode::checkPreConditions()
{
  Ast::Environment env = { config().blackboard, config().enums };

  // Check pre-conditions in the order of the PreCond enum.
  // IMPORTANT: all of them, except _while, are evaluated ONLY when the
  // node is IDLE or SKIPPED. They are NOT re-evaluated while the node is RUNNING.
  for(size_t index = 0; index < size_t(PreCond::COUNT_); index++)
  {
    const auto& parse_executor = _p->pre_parsed[index];
    if(!parse_executor)
    {
      continue;
    }

    const auto preID = static_cast<PreCond>(index);
    auto is_true = [&]() { return parse_executor(env).cast<bool>(); };

    // _while: checked here AND also when RUNNING (see below)
    if(_p->status == NodeStatus::IDLE || _p->status == NodeStatus::SKIPPED)
    {
      switch(preID)
      {
        case PreCond::FAILURE_IF:
          if(is_true())
          {
            return NodeStatus::FAILURE;
          }
          break;
        case PreCond::SUCCESS_IF:
          if(is_true())
          {
            return NodeStatus::SUCCESS;
          }
          break;
        case PreCond::SKIP_IF:
          if(is_true())
          {
            return NodeStatus::SKIPPED;
          }
          break;
        case PreCond::WHILE_TRUE:
        case PreCond::ONLY_IF:
          if(!is_true())
          {
            return NodeStatus::SKIPPED;
          }
          break;
        case PreCond::ON_START:
          // the last one: no precondition returned a status, so the node proceeds
          // to tick(). A pre-tick callback (e.g. Groot2) may still substitute the result.
          parse_executor(env);
          break;
        case PreCond::COUNT_:
          break;
      }
    }
    else if(_p->status == NodeStatus::RUNNING && preID == PreCond::WHILE_TRUE)
    {
      // _while is the ONLY precondition checked while RUNNING.
      // If the condition becomes false, halt the node and return SKIPPED.
      if(!parse_executor(env).cast<bool>())
      {
        haltNode();
        return NodeStatus::SKIPPED;
      }
    }
  }
  return nonstd::make_unexpected("");  // no precondition
}
```

事後条件は次のとおりです。

出典: [`src/tree_node.cpp` L292–L312](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/tree_node.cpp#L292-L312)

```cpp
void TreeNode::checkPostConditions(NodeStatus status)
{
  auto ExecuteScript = [this](const PostCond& cond) {
    const auto& parse_executor = _p->post_parsed[size_t(cond)];
    if(parse_executor)
    {
      Ast::Environment env = { config().blackboard, config().enums };
      parse_executor(env);
    }
  };

  if(status == NodeStatus::SUCCESS)
  {
    ExecuteScript(PostCond::ON_SUCCESS);
  }
  else if(status == NodeStatus::FAILURE)
  {
    ExecuteScript(PostCond::ON_FAILURE);
  }
  ExecuteScript(PostCond::ALWAYS);
}
```

`_onHalted` だけは `haltNode()` の中で実行されます。

出典: [`src/tree_node.cpp` L161–L181](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/tree_node.cpp#L161-L181)

```cpp
void TreeNode::haltNode()
{
  try
  {
    halt();
  }
  catch(...)
  {
    // Don't leave the node RUNNING, or the next reset would halt it again
    // (and throw again, possibly from a destructor).
    resetStatus();
    throw;
  }

  const auto& parse_executor = _p->post_parsed[size_t(PostCond::ON_HALTED)];
  if(parse_executor)
  {
    Ast::Environment env = { config().blackboard, config().enums };
    parse_executor(env);
  }
}
```

## 注意点

- 事前条件の `_successIf` や `_failureIf` で状態が決まったときも、`_onSuccess` や `_onFailure` は**実行されます**。
- 中断されたときに動くのは `_onHalted` だけです。公式リポジトリの文書には `_post` も動くと書かれていますが、実装では動きません(4.9.0 でも確認しました)。
- `_skipIf` で飛ばされたノードを親がどう扱うかは、親によって違います。`Sequence` と `Fallback` は次の子へ進みます。

## 発展

- 事前条件と事後条件は、**契約による設計**や、自動計画で使う行動の表し方と同じ形です。ただし、`_onSuccess="door_open := true"` は「開いた**はず**」と変数に書くだけです。誰かが閉めても変数は変わりません。測れるものは、変数ではなくセンサで確かめます。
- **どちらを使うか**: 属性は 1 つのノードだけに効き、ツリーが小さくなります。一方、ノードとして書いた条件は図の中で目立ち、ログにも残ります。安全に関わる条件は、ノードとして見える形で書くのがおすすめです。
- `_while` は条件が偽になると SKIPPED を返すので、親の Sequence は**次の子へ進みます**。中断したら全体を失敗にしたいときは、[ReactiveSequence](../control/ReactiveSequence.md) を使います。
