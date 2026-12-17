# 監視とログ再生

「監視」は**生中継**、「ログ再生」は**録画**です。作りながら確かめるときは監視、起きた問題を調べるときはログ再生を使います。

## 実行中のツリーを監視する

### 1. C++ 側で公開する

ツリーを作った後に `Groot2Publisher` を置きます。

```cpp
#include "behaviortree_cpp/loggers/groot2_publisher.h"

auto tree = factory.createTree("MainTree");
BT::Groot2Publisher publisher(tree, 1667);   // 1667 は既定のポート番号

tree.tickWhileRunning();
```

指定した番号と、その次の番号(1667 と 1668)の 2 つを使います。

> ⚠️ **既定では、ネットワーク上のどこからでも接続でき、認証もありません。** 4.9.0 で動かすと `0.0.0.0` で待ち受けていました。同じコンピューターから見るだけなら、接続を受け付けるアドレスを絞ります(4.11.0 以降)。
>
> ```cpp
> BT::Groot2Publisher publisher(tree, 1667, "127.0.0.1");
> ```

### 2. Groot2 から接続する

1. 左端の電波の印(監視モード)を押します。
2. **Port** を `1667` に変えます。**Groot2 1.7.0 の初期値は 5555 で、そのままではつながりません。**
3. **Connect** を押します。

![接続した画面](../images/groot2/monitor-connected.png)

### 3. 見方

| 見た目 | 意味 |
|---|---|
| オレンジの枠 | RUNNING |
| 緑の枠 | SUCCESS |
| 赤の枠 | FAILURE |
| 点線の枠 | 今は IDLE。色は直前の結果 |

SubTree は `+` で展開できます。次は、鍵開けを何度も試している途中の画面です。

![再試行中の画面](../images/groot2/monitor-running.png)

`OpenDoor` が失敗し(赤)、`RetryUntilSuccessful` が実行中(オレンジ)で、`SmashDoor` はまだ実行されていないことが分かります。

この画面は無償版で撮りました。左下の **Breakpoints** は PRO 版の機能なので、灰色になっています。

### つながらないとき

| 確認すること | 方法 |
|---|---|
| ポート番号は合っているか | Groot2 の Port を、C++ で指定した番号にする |
| プログラムが動いているか | ツリーが終わると接続も切れる。`ss -ltn` で 1667 番が見えるか調べる |
| 2 つのツリーを同時に公開していないか | ポート番号を 2 つ以上離す(例: 1667 と 1669) |
| 別のコンピューターから見ているか | ファイアウォールで 2 つのポートを開ける |

### 自作の型を Blackboard に表示する

JSON への変換を定義して登録します。

```cpp
#include "behaviortree_cpp/json_export.h"

struct Pose2D { double x, y; };

BT_JSON_CONVERTER(Pose2D, pose)
{
  add_field("x", &pose.x);
  add_field("y", &pose.y);
}

// main() の中で、ツリーを作る前に
BT::RegisterJsonDefinition<Pose2D>();
```

## ログを再生する

### 1. 記録する

```cpp
#include "behaviortree_cpp/loggers/bt_file_logger_v2.h"

BT::FileLogger2 logger(tree, "my_tree.btlog");
tree.tickWhileRunning();
```

拡張子は `.btlog` にします。`SqliteLogger` で作る `.db3` も読めます。

### 2. 開く

1. 左端の **LOG** の印を押します。
2. 左上のフォルダーの印から `.btlog` を選びます。

![ログの再生](../images/groot2/log-replay.png)

| 場所 | 説明 |
|---|---|
| 下のスライダー、再生ボタン | 時刻を動かす。そのときの状態がツリーに色で出る |
| 右の表 | 状態の変化の一覧。名前で絞り込める |
| 左下の Query Builder | ノードが RUNNING だった時間を調べる |

監視と違い、後から何度でも見直せます。実機で起きた問題を調べるときは、いつも `FileLogger2` を有効にしておくと役立ちます。

## 発展: 画面から不具合を見つける

| 見え方 | 考えられる原因 |
|---|---|
| 同じノードがずっとオレンジ | 終わる条件を満たせていない。[Timeout](../decorator/Timeout.md) がない |
| 2 つの枝が交互にオレンジになる | しきい値のそばで切り替わっている([チャタリング](../basics/theory.md#5-チャタリングとヒステリシス)) |
| 画面全体が止まったように見える | `tick()` の中で長く待っている |
| 条件が途中から色を変えない | `Sequence` が再確認していない。`ReactiveSequence` にする |

監視は画面の更新が tick より遅いので、短い変化は見えないことがあります。正確な順番はログで確かめてください。
