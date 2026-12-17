# CLAUDE.md

BehaviorTree.CPP、Groot2、BehaviorTree.ROS2 の**日本語ドキュメント**。公式の資料はほとんどが英語なので、日本語版を作ることが目的。このファイルは、次回以降の更新のための決まりと手順。

## 依頼者の方針

- **最新の仕様で、組み込みノードの機能を全部**紹介する。Action などの分類ごとにディレクトリを分ける。
- **XML での編集と Groot2 (GUI) での編集の両方**に対応する。内部のコードとスクリーンショットを載せる。公式のチュートリアルや wiki も参考にする。
- 読むのは**エンジニアリングをする学生**。コード初心者も読むので、**基礎的な概念から導入する**。同時に、理解を深めたい人のために**制御理論などの難しめの内容も入れる**。
- root の `README.md` に、**AI(Claude Opus 5.5)が生成したこと**と**最終更新日**を書く。内容を変えたら日付を更新する。別のモデルが更新したら、モデル名も事実に合わせる。
- 目次の表では、ノード名を必ずリンクにする(SubTree がリンクになっておらず指摘された)。

## 対象の版

| ソフトウェア | 版 | 確かめ方 |
|---|---|---|
| BehaviorTree.CPP | 4.11.2 | ソースを読む。主な動作は ROS 2 Humble の **4.9.0** で実行 |
| BehaviorTree.ROS2 | 0.3.0(コミット `6c6aa07`) | **ソースを読むだけ。未ビルド、未実行** |
| Groot2 | 1.7.0(調査時の最新は 1.10.0) | 実際の画面 |

4.11.2 本体と BehaviorTree.ROS2 のビルドは、作成時に Claude Code の権限の判定で拒否された。必要になったら、回り道をせず依頼者に確認する。

## 構成

| 場所 | 内容 |
|---|---|
| `docs/basics/` | `prerequisites`(前提知識)、`README`、`concepts`(考え方)、`xml-format`、`ports-and-blackboard`、`theory`(制御理論) |
| `docs/{control,decorator,action,condition,subtree}/` | ノードごとに 1 ページ。`README.md` が分類の入口 |
| `docs/scripting/`、`docs/groot2/`、`docs/cpp/` | スクリプト、GUI、C++ |
| `docs/ros2/` | BehaviorTree.ROS2 |
| `docs/reference/` | 全ノード一覧、3→4 の移行、公式文書と実装の違い、引用元のライセンス |
| `docs/images/` | 画像。フォルダー名は分類に合わせる |
| `examples/` | ページに載せたツリー、`bt_docs.btproj`、動く C++ のサンプル |
| `tools/check_docs.py` | 点検ツール |

Markdown を直接編集する(生成用のスクリプトはない)。

## ノードのページの形

次の順に書く。当てはまらない見出しは省く。

1. `# 名前` と 1〜2 文の要約
2. `## イメージ` — 身近なたとえ。初心者はここだけで役割が分かるようにする
3. `## 基本情報` — 表: 分類、子の数、使えるバージョン、Groot2 の内蔵モデルの有無
4. `## ポート`
5. `## 動作` — 戻り値ごとの表
6. `## 実際の動き` — tick ごとの表。**実行して記録したものだけ**を載せる
7. `## XML で書く` — `examples/*.xml` のツリーと同じものを載せ、ファイル名とツリーの ID を書く
8. `## Groot2 で編集する` — 同じツリーのスクリーンショットと操作
9. `## 内部コード` — 冒頭で `prerequisites.md#内部コードの読み方` へリンクする
10. `## 注意点`
11. `## 発展` — 制御理論、確率、設計。`docs/basics/theory.md` の節へリンクする

分類の入口(`README.md`)には「はじめての人へ」と「選び方」を置く。

## 文章の決まり

- です・ます調。短い文で、専門用語は最初に説明するか `prerequisites.md` へリンクする。
- 状態名は `SUCCESS` `FAILURE` `RUNNING` `SKIPPED` `IDLE` のまま書く。
- **FAILURE を「エラー」と訳さない。** 普通の返事の 1 つ。
- 論文の Sequence / Fallback は、BehaviorTree.CPP の `ReactiveSequence` / `ReactiveFallback` に当たる。混同しない。
- 太字の `**` を全角の括弧の隣で閉じると崩れる。悪い例: `**冪等性(べきとうせい)**と`。良い例: `**冪等性**(べきとうせい)と`。
- 数式は `$...$` の両側に半角の空白を入れる。別行立ての式は ` ```math ` で囲む。集合の波括弧は `\lbrace` `\rbrace`。
- 内部コードの引用は、次の形を崩さない(点検ツールが照合する)。版を固定した URL と行番号を付ける。

  ```text
  出典: [`パス` L10–L20](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/パス#L10-L20)
  ```

## 正確さの決まり

- **公式の文書より、ソースを優先する。** 食い違いは `docs/reference/doc-vs-implementation.md`(ROS 2 は `docs/ros2/design.md`)に記録する。ヘッダーのコメントも、実装と違うことがある。
- 「実行して確かめた」「ソースを読んだだけ」「推測」を書き分ける。実行していないものを、確かめたように書かない。
- 実測、シミュレーション、説明用の仮の数値を区別して書く。
- 理論の主張には出典を付ける。論文を読まずに内容を書かない。式はそのまま写さず、意味が通るか確かめる(例: 教科書 arXiv:1709.00084 の補題 5.6 は、証明と符号の向きが逆に読める)。
- 新しいノードや属性には、使えるようになった版を書く。

### 間違えやすい点(確認済み)

- `ParallelAll` の `max_failures` は「以上」で判定する。`-1` でも、全部が失敗すれば FAILURE。
- `SequenceWithMemory` は、同期ノードの子の間でも RUNNING を返す。
- `ReactiveSequence` に非同期の子を 2 つ置いても、既定では例外にならない。
- `_post` は中断のときに実行されない。`_onlyIf` と `_onStart` は 4.11 以降で、古い版では無視される。
- Groot2 1.7.0 で保存すると、`_onlyIf`、`_onStart`、コメントが消える。
- `ManualSelector` は 4.1.1 以降、ライブラリに入っていない。
- CMake のターゲットは、ROS 2 でビルドした版が `behaviortree_cpp::behaviortree_cpp`、それ以外が `BT::behaviortree_cpp`。
- `RosTopicSubNode` の QoS は固定(reliable、volatile、depth 1)。best effort のトピックは届かない。

## 更新の手順

1. 対象の版を決め、公式リポジトリの**タグ**を、このリポジトリの外に取得する。
2. 前の版との差を見る。

   ```bash
   git diff --stat 4.11.2 <新しいタグ> -- include src docs examples tools
   ```

   特に `src/bt_factory.cpp`(登録されるノード)、`src/controls/`、`src/decorators/`、`src/actions/`、`src/tree_node.cpp`、`tools/generated/bt4.xsd`。ROS 2 は `behaviortree_ros2/include/`、`src/tree_execution_server.cpp`、`src/bt_executor_parameters.yaml`。
3. 新しいソースで引用を照合し、違いが出たページの本文も見直す。**コードだけでなく、動作の説明が今も正しいか**を確かめる。

   ```bash
   python3 tools/check_docs.py --btcpp <取得先> --btros2 <取得先>
   ```
4. ノードが増えたら: ページを作る → 分類の `README.md` → `docs/reference/all-nodes.md` → root の `README.md` の目次。
5. 版の表記を直す(root の `README.md`、`docs/reference/all-nodes.md`、引用の URL、このファイル)。「○ 以降」と、過去の版で実行した記録は書き換えない。
6. root の `README.md` の最終更新日を直す。
7. 下の点検をすべて行う。

### 点検

```bash
python3 tools/check_docs.py                                   # リンク、見出し、画像、太字
for f in examples/*.xml; do
  xmllint --noout --schema <BehaviorTree.CPP>/tools/generated/bt4.xsd "$f"
done
xmllint --noout examples/bt_docs.btproj                        # スキーマには合わないので、形だけ
```

`examples/cpp/first_tree` を変えたら、ビルドして実行し、`docs/cpp/README.md` の表示と同じになるか確かめる。

### ツリーとスクリーンショットを足すとき

1. `examples/<分類>.xml` にツリーを足し、ページの XML と揃える。
2. 自作ノードのモデルと `<include>` を `examples/bt_docs.btproj` に足す。
3. Groot2 で `bt_docs.btproj` の**コピー**を開いて撮る。Groot2 は保存のときに XML を書き換えるので、リポジトリのファイルを直接開かない。
4. 依頼者の Groot2 の設定やライセンス情報を、読んだり画像に写したりしない。別の `HOME` と仮想ディスプレイ(Xvfb)を使う。
5. ツリーの部分だけを切り抜き、`docs/images/<分類>/<ツリーの ID>.png` に置く。

グラフと図は PNG にする。色は青 `#257de0` とオレンジ `#f47230`、背景は白。シミュレーションの図は、本文にそう書く。

ROS 2 で試すときは、`ROS_DOMAIN_ID` を普段と違う値にし、`ROS_LOCALHOST_ONLY=1` を付けて、動いているロボットに影響しないようにする。

## Git

- コミットと push は、依頼されたときだけ行う。`main` に直接コミットせず、ブランチを作る。
- 個人情報、ホームディレクトリのパス、一時ファイルを入れない。
- 引用元のライセンス(BehaviorTree.CPP は MIT、BehaviorTree.ROS2 は Apache-2.0)の文書を消さない。

## 残っている課題

- BehaviorTree.ROS2 の章を、実際にビルドして確かめる。特に `docs/ros2/TreeExecutionServer.md` の「注意点」と、`docs/ros2/RosActionNode.md` の「2 回目の実行を、すぐに中断したとき」。
- 4.11 で加わった機能(`Finally`、`_onlyIf`、`_onStart` など)を、4.11 で実行して確かめる。
- Groot2 の最新版で、画面と「保存で消える属性」を確かめ直す。
