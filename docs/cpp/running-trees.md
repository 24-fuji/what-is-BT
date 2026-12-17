# ツリーの作成と実行

ツリーは、作っただけでは動きません。**tick を送り続ける人**が必要です。ゲームの画面を 1 秒に何十回も描き直すのと同じように、「今、何をすべき?」を繰り返し問いかけます。このページは、その繰り返しの書き方です。

## 流れ

1. `BehaviorTreeFactory` にノードを登録する。
2. XML を登録する。
3. `createTree()` でツリーを作る。
4. tick する。

```cpp
BT::BehaviorTreeFactory factory;
factory.registerNodeType<SaySomething>("SaySomething");

factory.registerBehaviorTreeFromFile("./main_tree.xml");

auto tree = factory.createTree("MainTree");
BT::NodeStatus status = tree.tickWhileRunning();
```

ノードの登録は、ツリーを作る前に済ませます。`tree` がなくなると、中のノードも全部なくなります。

## 複数のファイルを登録する

順番は自由です。フォルダの中を全部登録する例です。

```cpp
for(const auto& entry : std::filesystem::directory_iterator("./trees"))
{
  if(entry.path().extension() == ".xml")
  {
    factory.registerBehaviorTreeFromFile(entry.path().string());
  }
}

// 登録されたツリーの ID を見る
for(const std::string& id : factory.registeredBehaviorTrees())
{
  std::cout << id << std::endl;
}
```

XML に `<include>` を書く方法もあります([XML の書き方](../basics/xml-format.md#複数のファイルに分ける))。

## tick の 3 つの方法

| 関数 | 動き | 向いている場面 |
|---|---|---|
| `tickWhileRunning(sleep)` | 完了するまで繰り返す。tick の間は `sleep`(既定 10 ms)待つ | ツリーを最後まで動かすだけのとき |
| `tickOnce()` | 1 回 tick する。**起こす信号があれば続けて tick する** | 自分のループに組み込むとき |
| `tickExactlyOnce()` | 必ず 1 回だけ | テスト、1 tick ずつ調べるとき |

自分でループを書く場合の例です。

```cpp
BT::NodeStatus status = BT::NodeStatus::RUNNING;
while(status == BT::NodeStatus::RUNNING)
{
  status = tree.tickOnce();
  // ここで他の処理をする
  tree.sleep(std::chrono::milliseconds(10));
}
```

`std::this_thread::sleep_for` ではなく **`tree.sleep()`** を使います。ノードが `emitWakeUpSignal()` を呼ぶと、待つのをやめてすぐ戻るためです。

3 つの関数は、どれも同じ処理を呼んでいます。

出典: [`src/bt_factory.cpp` L847–L896](https://github.com/BehaviorTree/BehaviorTree.CPP/blob/4.11.2/src/bt_factory.cpp#L847-L896)

```cpp
NodeStatus Tree::tickRoot(TickOption opt, std::chrono::milliseconds sleep_time)
{
  NodeStatus status = NodeStatus::IDLE;

  if(!wake_up_)
  {
    initialize();
  }

  if(rootNode() == nullptr)
  {
    throw RuntimeError("Empty Tree");
  }

  // haltTree() resets the root to IDLE. If that happens (from another thread)
  // while the last tick returned RUNNING, we must not tick again, because that
  // would restart the tree (issue #686).
  const auto halted = [&]() {
    return status == NodeStatus::RUNNING && rootNode()->status() == NodeStatus::IDLE;
  };

  while(status == NodeStatus::IDLE ||
        (opt == TickOption::WHILE_RUNNING && status == NodeStatus::RUNNING))
  {
    status = rootNode()->executeTick();

    // Inner loop. The previous tick might have triggered the wake-up
    // in this case, unless TickOption::EXACTLY_ONCE, we tick again
    while(opt != TickOption::EXACTLY_ONCE && !halted() && status == NodeStatus::RUNNING &&
          wake_up_->waitFor(std::chrono::milliseconds(0)))
    {
      status = rootNode()->executeTick();
    }

    if(isStatusCompleted(status))
    {
      rootNode()->resetStatus();
    }
    if(status == NodeStatus::RUNNING && sleep_time.count() > 0)
    {
      sleep(std::chrono::milliseconds(sleep_time));
    }
    if(halted())
    {
      return NodeStatus::IDLE;
    }
  }

  return status;
}
```

## 中断する

```cpp
tree.haltTree();
```

実行中のノードが全部 `halt()` され、ツリーは IDLE に戻ります。次に tick すると最初から始まります。

別のスレッドから呼ぶときは版に注意してください。**4.11.0 より前では、`tickWhileRunning()` が止まらず、ツリーが最初からやり直されます**(4.9.0 で実行して確認)。4.11.0 以降のソースでは、IDLE を返して終わるように直っています。古い版では、自分でループを書き、止めるためのフラグを調べてください。

## 例外

ノードの中で投げた例外は、`tickWhileRunning()` などの呼び出し元まで届きます。捕まえないとプログラムが終わります。

```cpp
try
{
  tree.tickWhileRunning();
}
catch(const std::exception& e)
{
  std::cerr << e.what() << std::endl;
  tree.haltTree();
}
```

メッセージには、どのノードで起きたかが入ります。

```text
Exception in node 'Script::1' [Script]: Error in script [nope = 3]
```

「起こりうる失敗」は FAILURE を返し、「設定やプログラムの誤り」だけ例外にするのが基本です。

## Blackboard に値を入れる、取り出す

```cpp
auto blackboard = BT::Blackboard::create();
blackboard->set("target", Pose2D{ 1.0, 2.0 });

auto tree = factory.createTree("MainTree", blackboard);
tree.tickWhileRunning();

double distance = blackboard->get<double>("distance");
```

## ノードを探す、調べる

```cpp
// 木の形を表示する
BT::printTreeRecursively(tree.rootNode());

// 全部のノードを順に調べる
tree.applyVisitor([](const BT::TreeNode* node) {
  std::cout << node->UID() << " " << node->fullPath() << std::endl;
});

// 名前で探す。* が使える
auto nodes = tree.getNodesByPath<SaySomething>("say_*");
```

`fullPath()` は `SubTree の名前/ノードの名前` の形です。`name` を省略したノードには `Sequence::1` のような番号付きの名前が付きます。

## 発展: tick の間隔を決める

| | 間隔が短い | 間隔が長い |
|---|---|---|
| 反応 | 速い | 遅い |
| CPU の負荷 | 大きい | 小さい |
| 雑音への敏感さ | 揺れを拾いやすい | 一瞬の変化を見逃す |

決め方の手順です。

1. 最も速く反応すべき出来事を選び、許される遅れを決める(例: 0.2 秒以内に停止指令)。
2. センサの周期と、停止指令が届くまでの時間を引く。
3. 残りの半分以下を、tick の間隔の目安にする。

停止距離の計算例は[安全を保つ](../basics/theory.md#4-安全を保つ)にあります。

**実際の間隔を測ります。** `tickWhileRunning()` の間隔は「1 回の実行時間 + 待ち時間」なので、重い条件を足すと延びます。一定の周期に近づけたいときは、次の時刻を決めて待ちます。

```cpp
using namespace std::chrono;
auto next = steady_clock::now();
BT::NodeStatus status = BT::NodeStatus::RUNNING;
while(status == BT::NodeStatus::RUNNING)
{
  status = tree.tickExactlyOnce();
  next += milliseconds(20);                 // 50 Hz
  std::this_thread::sleep_until(next);
}
```

この書き方では `emitWakeUpSignal()` で早く起きません。[AsyncSequence](../control/AsyncSequence.md) のように信号を使うノードも、次の周期まで待ちます。
