# はじめての人のための前提知識

プログラミングやロボットのソフトウェアに慣れていない人のために、このドキュメントに出てくる言葉を説明します。知っている所は飛ばしてください。

## プログラムの言葉

| 言葉 | 意味 | このドキュメントでの例 |
|---|---|---|
| 変数 | 名前を付けた値の入れ物 | `count` に `3` を入れる |
| 型 | 値の種類 | `int`(整数)、`double`(小数)、`std::string`(文字列)、`bool`(真偽) |
| 関数 | 処理をまとめて名前を付けたもの | `openDoor()` |
| 引数 | 関数に渡す値 | `goTo("台所")` の `"台所"` |
| 戻り値 | 関数が返す値。`return` で返す | `return NodeStatus::SUCCESS;` |
| クラス | データと関数をまとめた設計図 | `class GoTo` |
| インスタンス | 設計図から作った実物 | XML に `<GoTo/>` を 2 つ書くと 2 個できる |
| ライブラリ | 他の人が作った、使い回せる部品 | BehaviorTree.CPP |
| コンパイル(ビルド) | C++ の文章を、実行できる形に変換すること | `cmake --build build` |
| 例外 | 続けられない異常を知らせる仕組み | `throw BT::RuntimeError("...")` |

### 継承と override

BT のノードを C++ で作るときに必ず出てきます。

```cpp
class SaySomething : public BT::SyncActionNode   // SyncActionNode を土台にする
{
  BT::NodeStatus tick() override                  // 土台の tick() を自分用に書き直す
  {
    std::cout << "こんにちは" << std::endl;
    return BT::NodeStatus::SUCCESS;
  }
};
```

- **継承**: すでにあるクラスを土台にして、新しいクラスを作ること。土台を**基底クラス**と呼びます。
- **override**: 土台の関数を、自分用に書き直すこと。

「呼び出す時期や記録は土台に任せ、**中身だけ自分で書く**」という分担です。ライブラリは、あなたのクラスを知らなくても `tick()` を呼べます。

### コールバックとラムダ式

「後で呼んでもらう関数」を**コールバック**と呼びます。その場で名前を付けずに書く関数が**ラムダ式**です。

```cpp
factory.registerSimpleAction("SayHello",
    [](BT::TreeNode&) {                      // [](引数) { 処理 } がラムダ式
      std::cout << "こんにちは" << std::endl;
      return BT::NodeStatus::SUCCESS;
    });
```

「`SayHello` を実行するときは、この処理を呼んで」と登録しています。

### スレッドとブロック

- **スレッド**: プログラムの処理の流れ。1 つの流れでは、一度に 1 つのことしかできません。
- **ブロックする**: 関数が終わるまで、その流れが先へ進めないこと。`sleep` や通信の返事待ちが代表です。

BT は 1 つの流れで動くので、ブロックする処理は避けます。理由は[考え方のページ](concepts.md#6-同期と非同期-待っている間に固まらない)にあります。

## XML の言葉

XML は、**入れ子の構造を文字で表す**書き方です。ツリーの形をそのまま書けます。

```xml
<Sequence name="朝の支度">
  <WakeUp/>
  <SaySomething message="おはよう"/>
</Sequence>
```

| 言葉 | 意味 | 例 |
|---|---|---|
| タグ | `< >` で囲んだ名前 | `<Sequence>` |
| 要素 | 始まりのタグから終わりのタグまで | `<Sequence> ... </Sequence>` |
| 空の要素 | 中身がないときの短い書き方 | `<WakeUp/>` は `<WakeUp></WakeUp>` と同じ |
| 属性 | タグの中に書く `名前="値"` | `message="おはよう"` |
| 入れ子 | 要素の中に要素を書くこと | `WakeUp` は `Sequence` の**子** |

間違いの多くは、閉じ忘れ (`</Sequence>` がない)、`/` の付け忘れ、`"` の閉じ忘れです。

## ロボットと制御の言葉

| 言葉 | 意味 |
|---|---|
| センサ | 周りや自分の状態を測るもの。カメラ、距離センサなど |
| アクチュエータ | 動かすもの。モーターなど |
| フィードバック制御 | 測った結果を見て、動かし方を直し続けること。エアコンが室温を見て強さを変えるのと同じ |
| 制御周期 | 「測る → 決める → 動かす」を繰り返す間隔。100 Hz なら 1 秒に 100 回 |
| 状態 | そのときの様子を表す値の組。位置、速度、電池の残量など |

## ROS 2 の言葉

ROS 2 は、ロボットのソフトウェアをつなぐ仕組みです。ROS を使わなくても、BehaviorTree.CPP は使えます。使い方は [BehaviorTree.ROS2](../ros2/README.md) の章にあります。

| 言葉 | 意味 | たとえ |
|---|---|---|
| ノード | 1 つの役割を持つプログラム。**BT のノードとは別のもの** | 係の人 |
| トピック | データを流し続ける通信 | 放送 |
| サービス | 頼んで、返事をもらう通信。すぐ終わる処理向き | 窓口での質問 |
| アクション | 頼んで、途中経過と結果をもらう通信。取り消せる。時間のかかる処理向き | 配達の依頼 |

## 「内部コード」の読み方

各ノードのページには、ライブラリの本物のコードが載っています。**読まなくても使えます**。読むと、説明にない細かな動きまで分かります。よく出てくる形は決まっています。

| コード | 意味 |
|---|---|
| `child->executeTick()` | 子を tick し、状態を受け取る |
| `children_nodes_[i]` | `i` 番目の子(0 から数える) |
| `setStatus(NodeStatus::RUNNING)` | 自分の状態を「実行中」にする |
| `switch(child_status) { case ... }` | 子の返事によって処理を分ける |
| `getInput("msec", msec_)` | ポートから値を読み、`msec_` に入れる。失敗なら偽 |
| `resetChildren()` / `resetChild()` | 子を最初の状態に戻す。実行中なら中断する |
| `haltChild()` | 子を中断する |
| `emitWakeUpSignal()` | 「すぐ次の tick をして」と知らせる |
| `current_child_idx_` | 今何番目の子か。最後の `_` は、ノードが**覚えておく値**(メンバ変数)の印 |
| `throw LogicError(...)` | 使い方の誤りを例外で知らせる |

### 練習: Sequence を読む

本物から、説明に必要な部分だけを抜き出して短くしたものです。

```cpp
while(current_child_idx_ < children_count)          // まだ子が残っている間
{
  auto child_status = children_nodes_[current_child_idx_]->executeTick();  // 今の子を tick

  switch(child_status)
  {
    case NodeStatus::RUNNING:                       // まだ途中なら
      return NodeStatus::RUNNING;                   //   番号はそのままで戻る
    case NodeStatus::FAILURE:                       // 失敗なら
      resetChildren();
      current_child_idx_ = 0;                       //   次回は最初から
      return NodeStatus::FAILURE;
    case NodeStatus::SUCCESS:                       // 成功なら
      current_child_idx_++;                         //   次の子へ
      break;
  }
}
return NodeStatus::SUCCESS;                         // 全部成功した
```

`RUNNING` で戻るとき、`current_child_idx_` を変えていません。だから次の tick は**同じ子から**始まります。「Sequence は途中の子から再開する」という説明は、この 1 行のことです。全体は [Sequence](../control/Sequence.md#内部コード) にあります。

次は[考え方と設計の基本](concepts.md)を読んでください。
