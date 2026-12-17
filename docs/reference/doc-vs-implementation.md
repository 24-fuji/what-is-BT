# 公式ドキュメントと実装の違い

このドキュメントを作る途中で見つけた、公式の説明と実装の食い違いです。**本文では実装の動作を採用しています**。

「確認」の欄の意味:

- **実行**: 4.9.0 で実行して確かめ、4.11.2 のソースでも同じであることを読んで確かめた
- **ソース**: 4.11.2 のソースを読んで確かめた

| 対象 | 公式の説明 | 実装 | 確認 |
|---|---|---|---|
| [SequenceWithMemory](../control/SequenceWithMemory.md) | 子の間で RUNNING を返さない(比較表) | 同期の子が成功するたびに RUNNING を返す | 実行 |
| [ParallelAll](../control/ParallelAll.md) | `max_failures="-1"` なら必ず SUCCESS | 全部の子が失敗すると FAILURE | 実行 |
| ParallelAll | 失敗数が `max_failures` を**超えたら** FAILURE | **以上**なら FAILURE | 実行 |
| [ReactiveSequence](../control/ReactiveSequence.md)、[ReactiveFallback](../control/ReactiveFallback.md) | RUNNING の子が 2 つ以上あると例外(ヘッダーのコメント) | 既定では例外にならない | 実行 |
| [ThreadedAction](../cpp/custom-nodes.md#threadedaction) | 事前・事後条件は使えない | 4.11.2 では使える。4.9.0 では使えない | ソース(4.11.2)、実行(4.9.0) |
| [`_post`](../scripting/pre-post-conditions.md) | 中断されたときも実行される(リポジトリの文書) | 実行されない。動くのは `_onHalted` だけ | 実行 |
| [ManualSelector](../control/ManualSelector.md) | 公式サンプル `ex03` が使っている | 4.1.1 以降はビルドも登録もされない | ソース |
| Groot2 用のモデル | `<TreeNodeModel>`(チュートリアルの一部) | `<TreeNodesModel>` が正しい | ソース |
| Groot2 の監視 | PRO 版の機能(チュートリアル 11) | 無償版でもノード 20 個まで使える | Groot2 1.7.0 で接続 |

将来の版で直ることもあります。お使いの版で試すか、各ページの「内部コード」のリンクから最新のソースを確かめてください。
