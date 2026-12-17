# ロガー

ノードの状態が変わるたびに記録します。ツリーを作った後に 1 行書くだけで、ノード側のコードは変えません。

飛行機のフライトレコーダーのようなものです。ロボットが変な動きをしたとき、「どのノードが、いつ、何を返したか」を後から確かめられます。迷ったら、開発中は `StdCoutLogger`、実機では `FileLogger2` を使います。

| クラス | 出力 | 用途 |
|---|---|---|
| `StdCoutLogger` | 端末 | 手軽に動きを見る |
| `FileLogger2` | `.btlog` | **Groot2 で[再生](../groot2/monitor-and-log.md#ログを再生する)する** |
| `SqliteLogger` | `.db3` | SQL で集計する。Groot2 でも再生できる |
| `MinitraceLogger` | `.json` | `chrome://tracing` や Perfetto で時間の流れを見る |
| `TreeObserver` | メモリ上 | 成功や失敗の回数を数える。テスト向き |
| `Groot2Publisher` | ネットワーク | Groot2 で[実行中に見る](../groot2/monitor-and-log.md#実行中のツリーを監視する) |

```cpp
#include "behaviortree_cpp/loggers/bt_cout_logger.h"
#include "behaviortree_cpp/loggers/bt_file_logger_v2.h"
#include "behaviortree_cpp/loggers/bt_minitrace_logger.h"
#include "behaviortree_cpp/loggers/bt_sqlite_logger.h"

auto tree = factory.createTree("MainTree");

BT::StdCoutLogger   cout_logger(tree);
BT::FileLogger2     file_logger(tree, "trace.btlog");
BT::SqliteLogger    sqlite_logger(tree, "trace.db3");
BT::MinitraceLogger minitrace_logger(tree, "trace.json");

tree.tickWhileRunning();
```

いくつ同時に使っても構いません。`tree` より**後に**作り、先になくなるようにします。

## TreeObserver

```cpp
#include "behaviortree_cpp/loggers/bt_observer.h"

BT::TreeObserver observer(tree);
tree.tickWhileRunning();

const auto& stats = observer.getStatistics("last_action");   // ノードのパス
std::cout << stats.success_count << " / " << stats.failure_count << std::endl;
```

| 項目 | 意味 |
|---|---|
| `last_result` | 最後の結果(SUCCESS か FAILURE) |
| `current_status` | 今の状態 |
| `transitions_count` | 状態が変わった回数(IDLE への変化は除く) |
| `success_count` / `failure_count` / `skip_count` | それぞれの回数 |
| `last_timestamp` | 最後に変わった時刻 |

## 自分で作る

`StatusChangeLogger` を継承します。

```cpp
class MyLogger : public BT::StatusChangeLogger
{
public:
  MyLogger(const BT::Tree& tree) : BT::StatusChangeLogger(tree.rootNode())
  {}

  void callback(BT::Duration timestamp, const BT::TreeNode& node,
                BT::NodeStatus prev_status, BT::NodeStatus status) override
  {
    std::cout << node.name() << ": " << BT::toStr(prev_status) << " -> "
              << BT::toStr(status) << std::endl;
  }

  void flush() override
  {}
};
```

## XML を書き出す

| 関数 | 出力 |
|---|---|
| `BT::writeTreeNodesModelXML(factory)` | Groot2 用の[モデル](../groot2/models.md) |
| `BT::WriteTreeToXML(tree, false, false)` | 実行中のツリー |
| `BT::writeTreeXSD(factory)` | 自作ノードも含めた、XML を検証するためのスキーマ |

## 発展: 記録から設計を直す

| 記録から分かること | 直すところ |
|---|---|
| RUNNING だった時間の分布 | [Timeout](../decorator/Timeout.md) の値。最も長い正常値に余裕を足す |
| 失敗の多いノード | やり直し、別の手段、[Fallback](../control/Fallback.md) の順番 |
| 短い時間に何度も変わる状態 | [ヒステリシス](../basics/theory.md#5-チャタリングとヒステリシス)の不足 |
| 同じ所を行き来する動き | 行動が、別の条件を壊している |

成功率の見積もりには、回数が要ります。10 回中 9 回成功しても、本当の成功率は 90 % とは限りません。95 % 信頼区間は、およそ 60〜98 % です(Wilson の方法)。
