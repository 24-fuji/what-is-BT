# what-is-BT

**BehaviorTree.CPP、Groot2、BehaviorTree.ROS2 の日本語ドキュメント**です。

> 🤖 このドキュメントは AI(Claude Opus 5.5)が生成したものです。
>
> 最終更新日: 2026-12-17

公式の資料はほとんどが英語なので、日本語で、組み込みノードの機能を 1 つずつ説明します。ノードのページには **身近なたとえ**、**XML での書き方**、**Groot2 での操作とスクリーンショット**、**実装のソースコード**があります。

![ドアを通るツリーの例](docs/images/tutorial/CrossDoor.png)

## 対象のバージョン

| ソフトウェア | 版 |
|---|---|
| BehaviorTree.CPP | **4.11.2**(2026-12-14 公開) |
| BehaviorTree.ROS2 | **0.3.0**(コミット `6c6aa07`、2025-11-25) |
| Groot2 | 画面と動作は **1.7.0**(2026 年 12 月時点の最新版は 1.10.0) |

## 読む人と読み方

エンジニアリングを学ぶ学生を主な読者に想定しています。プログラミングを始めたばかりの人から、制御理論と結び付けて理解を深めたい人まで読めるように、各ページを次の順で書いています。

| 部分 | 対象 |
|---|---|
| **イメージ**、**はじめての人へ** | はじめての人。身近な例で役割をつかむ |
| 基本情報、動作、実際の動き、XML、Groot2 | 使う人 |
| 内部コード、注意点 | 正確な動作を知りたい人 |
| **発展** | 理論や設計まで理解を深めたい人 |

### プログラミングが初めての人

1. [前提知識](docs/basics/prerequisites.md) → [Behavior Tree の基本](docs/basics/README.md) → [考え方と設計の基本](docs/basics/concepts.md)
2. [Sequence](docs/control/Sequence.md) と [Fallback](docs/control/Fallback.md)
3. [Groot2 でツリーを編集する](docs/groot2/editing.md)
4. [最初の C++ プログラム](docs/cpp/README.md)

### C++ や ROS 2 に慣れている人

1. [考え方と設計の基本](docs/basics/concepts.md) → [XML の書き方](docs/basics/xml-format.md) → [ポートと Blackboard](docs/basics/ports-and-blackboard.md)
2. [Control ノードの選び方](docs/control/README.md)
3. [カスタムノードの作り方](docs/cpp/custom-nodes.md) → [ROS 2 で使う](docs/ros2/README.md)

### 理論を知りたい人

1. [制御理論から見た Behavior Tree](docs/basics/theory.md)(定式化、収束、安全、チャタリング、後ろ向き連鎖、参考文献)
2. [ReactiveSequence](docs/control/ReactiveSequence.md)、[Parallel](docs/control/Parallel.md)、[Timeout](docs/decorator/Timeout.md) などの「発展」
3. [ROS 2 での設計と実時間性](docs/ros2/design.md)

## 目次

### ノード

| 分類 | ノード |
|---|---|
| [Control](docs/control/README.md) | [Sequence](docs/control/Sequence.md) ・ [AsyncSequence](docs/control/AsyncSequence.md) ・ [SequenceWithMemory](docs/control/SequenceWithMemory.md) ・ [ReactiveSequence](docs/control/ReactiveSequence.md) ・ [Fallback](docs/control/Fallback.md) ・ [AsyncFallback](docs/control/AsyncFallback.md) ・ [ReactiveFallback](docs/control/ReactiveFallback.md) ・ [Parallel](docs/control/Parallel.md) ・ [ParallelAll](docs/control/ParallelAll.md) ・ [IfThenElse](docs/control/IfThenElse.md) ・ [WhileDoElse](docs/control/WhileDoElse.md) ・ [Switch2〜6](docs/control/Switch.md) ・ [TryCatch](docs/control/TryCatch.md) ・ [Finally](docs/control/Finally.md) ・ [ManualSelector](docs/control/ManualSelector.md) |
| [Decorator](docs/decorator/README.md) | [Inverter](docs/decorator/Inverter.md) ・ [ForceSuccess](docs/decorator/ForceSuccess.md) ・ [ForceFailure](docs/decorator/ForceFailure.md) ・ [Repeat](docs/decorator/Repeat.md) ・ [RetryUntilSuccessful](docs/decorator/RetryUntilSuccessful.md) ・ [KeepRunningUntilFailure](docs/decorator/KeepRunningUntilFailure.md) ・ [Delay](docs/decorator/Delay.md) ・ [Timeout](docs/decorator/Timeout.md) ・ [RunOnce](docs/decorator/RunOnce.md) ・ [Precondition](docs/decorator/Precondition.md) ・ [Loop 系](docs/decorator/Loop.md) ・ [SkipUnlessUpdated](docs/decorator/SkipUnlessUpdated.md) ・ [WaitValueUpdate](docs/decorator/WaitValueUpdate.md) |
| [Action](docs/action/README.md) | [AlwaysSuccess](docs/action/AlwaysSuccess.md) ・ [AlwaysFailure](docs/action/AlwaysFailure.md) ・ [Script](docs/action/Script.md) ・ [SetBlackboard](docs/action/SetBlackboard.md) ・ [UnsetBlackboard](docs/action/UnsetBlackboard.md) ・ [Sleep](docs/action/Sleep.md) ・ [WasEntryUpdated](docs/action/WasEntryUpdated.md) ・ [PopFromQueue / QueueSize](docs/action/PopFromQueue.md) |
| [Condition](docs/condition/README.md) | [ScriptCondition](docs/condition/ScriptCondition.md) |
| [SubTree](docs/subtree/README.md) | [SubTree](docs/subtree/README.md) |

ポートと対応バージョンをまとめて見るには[全ノード一覧](docs/reference/all-nodes.md)が便利です。

### 基本と言語

- [前提知識](docs/basics/prerequisites.md) / [Behavior Tree の基本](docs/basics/README.md) / [**考え方と設計の基本**](docs/basics/concepts.md)
- [XML の書き方](docs/basics/xml-format.md) / [ポートと Blackboard](docs/basics/ports-and-blackboard.md)
- [制御理論から見た Behavior Tree](docs/basics/theory.md)(発展)
- [スクリプト](docs/scripting/README.md) / [事前条件と事後条件](docs/scripting/pre-post-conditions.md)

### Groot2

- [画面の見方](docs/groot2/README.md) / [ツリーを編集する](docs/groot2/editing.md) / [ノードのモデル](docs/groot2/models.md)
- [XML と Groot2 を併用する](docs/groot2/xml-workflow.md) — **保存で消える属性があります。併用する前に読んでください**
- [監視とログ再生](docs/groot2/monitor-and-log.md)

### C++

- [導入と最初のプログラム](docs/cpp/README.md) / [カスタムノードの作り方](docs/cpp/custom-nodes.md) / [ツリーの作成と実行](docs/cpp/running-trees.md)
- [ロガー](docs/cpp/loggers.md) / [テストとモック](docs/cpp/testing.md)

### ROS 2 (BehaviorTree.ROS2)

- [概要、導入、最小のプログラム](docs/ros2/README.md) / [公式のサンプルを動かす](docs/ros2/samples.md)
- 通信のノード: [RosActionNode](docs/ros2/RosActionNode.md) / [RosServiceNode](docs/ros2/RosServiceNode.md) / [RosTopicSubNode](docs/ros2/RosTopicSubNode.md) / [RosTopicPubNode](docs/ros2/RosTopicPubNode.md)
- [登録、名前、プラグイン](docs/ros2/registration.md) / [TreeExecutionServer](docs/ros2/TreeExecutionServer.md)
- [設計と実時間性](docs/ros2/design.md)(反応の遅れ、止め方、QoS。発展)

### リファレンス

- [全ノード一覧](docs/reference/all-nodes.md) / [バージョン 3 から 4 への移行](docs/reference/migration-v3-to-v4.md) / [公式ドキュメントと実装の違い](docs/reference/doc-vs-implementation.md)

## サンプル

| ファイル | 内容 |
|---|---|
| [`examples/*.xml`](examples/) | 各ページのツリー |
| [`examples/bt_docs.btproj`](examples/bt_docs.btproj) | 上の XML を Groot2 でまとめて開くためのプロジェクト |
| [`examples/cpp/first_tree/`](examples/cpp/first_tree/) | 実行できる C++ のプログラム |

```bash
groot2 -f examples/bt_docs.btproj
```

`examples/*.xml` の `OpenDoor` や `GoTo` などは説明用の名前で、実装は入っていません。

## 内容の確かめ方

- ノードの動作は、4.11.2 のソースを読んで書きました。**4.11.2 そのものはビルドも実行もしていません。**
- 主な動作は、ROS 2 Humble の 4.9.0 で小さなプログラムを動かして確かめました。4.11 で加わった機能(`Finally`、`_onlyIf`、`_onStart` など)は、ソースだけで確かめています。
- 「実際の動き」の表と、チャタリングの図は、4.9.0 で実行した結果です。
- 「発展」と[制御理論のページ](docs/basics/theory.md)の定義と定理は、論文と教科書の arXiv 版をもとにしています。出典はページの最後にあります。設計の目安と数値例には、このドキュメントで加えた説明を含みます。
- XML のサンプルは、4.11.2 付属のスキーマ `bt4.xsd` で検証しています。
- **BehaviorTree.ROS2 の章は、ソースを読んで書きました。コンパイルも実行もしていません。** QoS の受信数だけは、ROS 2 Humble の標準機能で実測しました。
- 「内部コード」は、4.11.2(ROS 2 の章では BehaviorTree.ROS2 の上記のコミット)のソースからの引用です。各引用に元の場所へのリンクがあります。

## 出典とライセンス

- [BehaviorTree.CPP](https://github.com/BehaviorTree/BehaviorTree.CPP)(MIT License, Copyright (c) 2015-2018 Michele Colledanchise, 2018-2025 Davide Faconti, Eurecat)
- [公式ドキュメント](https://www.behaviortree.dev/)
- [BehaviorTree.ROS2](https://github.com/BehaviorTree/BehaviorTree.ROS2)(Apache License 2.0。一部のファイルは MIT License)
- [Groot2](https://www.behaviortree.dev/groot)(スクリーンショット)

「内部コード」とサンプルの一部は BehaviorTree.CPP からの引用で、元の著作権表示と [MIT License](docs/reference/BehaviorTree.CPP-LICENSE.txt) に従います。ROS 2 の章の引用は [Apache License 2.0](docs/reference/BehaviorTree.ROS2-LICENSE.txt) に従います。このリポジトリは非公式のもので、開発元とは関係ありません。
