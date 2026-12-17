# バージョン 3 から 4 への移行

公式の[移行ガイド](https://www.behaviortree.dev/docs/migration)と 4.11.2 のソースをもとにまとめました。

## 変換スクリプト

公式リポジトリの `convert_v3_to_v4.py` が XML の多くを自動で直します。結果は必ず目で確認してください。

## XML

| 3.x | 4.x |
|---|---|
| `<root>` | `<root BTCPP_format="4">` |
| `<SequenceStar>` | `<SequenceWithMemory>` |
| `<SubTreePlus>` | `<SubTree>` |
| `<SubTree>`(旧) | なくなった。`<SubTree>` は旧 SubTreePlus の動作 |
| `<BlackboardCheckInt>` など | [スクリプト](../scripting/README.md)と `_failureIf` など |

```xml
<!-- 3.x -->
<SetBlackboard output_key="port_A" value="42"/>
<SetBlackboard output_key="port_B" value="69"/>
<BlackboardCheckInt value_A="{port_A}" value_B="{port_B}" return_on_mismatch="FAILURE">
    <MyAction/>
</BlackboardCheckInt>

<!-- 4.x -->
<Script code="port_A := 42; port_B := 69"/>
<MyAction _failureIf="port_A != port_B"/>
```

## C++

| 3.x | 4.x |
|---|---|
| `NodeConfiguration` | `NodeConfig` |
| `AsyncActionNode` | `ThreadedAction` |
| `Optional` | `Expected` |
| `tree.tickRoot()` | `tree.tickWhileRunning()`、`tickOnce()`、`tickExactlyOnce()` |
| `std::this_thread::sleep_for()` | `tree.sleep()` |

3.x の `tickRoot()` と同じ動きをするのは `tickExactlyOnce()` です。

## SKIPPED への対応

4.x で状態 `SKIPPED` が加わりました。自作の **Control と Decorator** は、子が SKIPPED を返す場合の処理が必要です。普通は「実行されなかった」とみなして次の子へ進みます。自作の Action や Condition から SKIPPED を返してはいけません。

## 4.x の中での注意

| 版 | 変わったこと |
|---|---|
| 4.2.0 | Sequence の子の間で割り込みたいときは `AsyncSequence` を使う |
| 4.8.4 | ID とポート名の[規則](../basics/xml-format.md#名前の規則)が厳しくなった。空白や記号があると例外 |
| 4.11.0 | `Finally` という ID が組み込みになった。同じ ID の自作ノードは改名が必要 |
