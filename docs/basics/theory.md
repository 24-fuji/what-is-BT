# 制御理論から見た Behavior Tree

Behavior Tree (BT) を「行動を切り替える**制御器**」として見ると、なぜ部品を組み合わせても壊れにくいのか、どんなときに壊れるのかを説明できます。

**発展的な内容です。** 読まなくても BT は使えます。先に[考え方と設計の基本](concepts.md)を読んでください。必要な知識は、集合の記号( $\cup$ 、 $\cap$ 、 $\subset$ )と、状態方程式 $x_{k+1}=f(x_k)$ の意味です。

各節の最初に**一言でいうと**を置きました。式を飛ばしても、そこだけで要点は分かります。

## 1. BT を式で書く

> **一言でいうと**: BT は「今の状態を見て、動かし方と返事の 2 つを決める関数」です。

ロボットと環境の状態をまとめて $x \in \mathbb{R}^n$ と書きます。位置、速度、電池の残量、ドアの角度などです。BT $\mathcal{T}_i$ は、次の 3 つの組で表せます [1]。

```math
\mathcal{T}_i = \lbrace f_i,\ r_i,\ \Delta t \rbrace
```

| 記号 | 意味 |
|---|---|
| $f_i$ | その BT を実行したとき、状態がどう変わるか。 $x_{k+1} = f_i(x_k)$ |
| $r_i$ | 今の状態に対する返事。 $r_i(x) \in \lbrace \mathcal{R}, \mathcal{S}, \mathcal{F} \rbrace$ (実行中、成功、失敗) |
| $\Delta t$ | tick の間隔 |

返事は状態だけで決まるので、状態空間は 3 つの領域に分かれます。

- $S_i$ : 成功と答える範囲(目標に着いた)
- $F_i$ : 失敗と答える範囲(もう無理)
- $R_i$ : 実行中と答える範囲(続ければよい)

葉のノードも、100 個のノードを持つツリーも、**同じ形** $(f, r)$ です。だから入れ子にできます。

Condition は、 $R_i = \emptyset$ の BT です。

## 2. Sequence と Fallback の定義

> **一言でいうと**: 組み合わせとは、「今の状態がどの領域にあるか」で、動かす制御器を選ぶことです。

**Sequence** $\mathcal{T}_0 = \mathrm{Sequence}(\mathcal{T}_1, \mathcal{T}_2)$

```math
(f_0, r_0)(x) =
\begin{cases}
(f_2, r_2)(x) & x \in S_1 \\
(f_1, r_1)(x) & x \notin S_1
\end{cases}
```

**Fallback** $\mathcal{T}_0 = \mathrm{Fallback}(\mathcal{T}_1, \mathcal{T}_2)$

```math
(f_0, r_0)(x) =
\begin{cases}
(f_2, r_2)(x) & x \in F_1 \\
(f_1, r_1)(x) & x \notin F_1
\end{cases}
```

ここから、全体の領域が計算できます [2]。

| | Sequence | Fallback |
|---|---|---|
| 成功 $S_0$ | $S_1 \cap S_2$ | $S_1 \cup (F_1 \cap S_2)$ |
| 失敗 $F_0$ | $F_1 \cup (S_1 \cap F_2)$ | $F_1 \cap F_2$ |
| 実行中 $R_0$ | $R_1 \cup (S_1 \cap R_2)$ | $R_1 \cup (F_1 \cap R_2)$ |

$S$ と $F$ を入れ替えると、Sequence と Fallback が入れ替わります。「全部」と「どれか」が鏡の関係にあることの、式での姿です。

### BehaviorTree.CPP との対応に注意

この定義では、**毎回 $x \in S_1$ を調べ直します**。つまり、論文の Sequence は、BehaviorTree.CPP の `Sequence` ではなく **`ReactiveSequence`** に当たります。

| 論文 | BehaviorTree.CPP |
|---|---|
| Sequence、Fallback | `ReactiveSequence`、`ReactiveFallback` |
| 記憶を持つ (with memory) Sequence、Fallback | `Sequence`、`Fallback`、`SequenceWithMemory` などに近い |

BehaviorTree.CPP の `Sequence` は「何番目の子まで進んだか」 $m$ を覚えています。動きは $x$ だけでは決まらず、 $(x, m)$ で決まります。以下の定理を使うときは、リアクティブなノードで組むか、 $m$ を状態に含めて考えます。

記憶を持つと、次の違いが出ます。

- **利点**: やり直したくない手順を飛ばせる。条件を毎回計算しなくてよい。
- **欠点**: 済んだはずの条件が外乱で崩れても気づかない。フィードバックが切れ、その部分は**開ループ**になる。

## 3. なぜつなげると目標に着くのか

> **一言でいうと**: 前の行動の「終わり」が、次の行動の「始められる範囲」に入っていれば、つないでも目標に着きます。

### 有限時間で成功する

BT が**有限時間成功 (Finite-Time Successful, FTS)** であるとは、ある範囲 $R' \subset R$ から始めれば、決まった時間 $\tau$ 以内に必ず $S$ に着くことです [1]。途中で $R'$ の外には出ません。この $R'$ を**吸引領域**と呼びます。

指数安定な制御器は、目標の近くを成功の範囲とすれば FTS になります。PID などで設計した安定な動作は、この条件を満たす部品になれます。

### 漏斗をつなぐ

吸引領域が広く、成功の範囲が狭い制御器は、**漏斗(じょうご)** の形に描けます。どこから入れても、出口は同じ狭い場所です。

![制御器を漏斗としてつなぐ](../images/concepts/funnel.png)

出口が次の漏斗の入口に収まっていれば、いくつでもつなげます。この考えは、BT より前の 1999 年に、制御器の逐次合成として発表されています [3]。

Sequence では、次のようになります [1]。

> $\mathcal{T}_1$ 、 $\mathcal{T}_2$ が FTS で、 $S_1 = R_2' \cup S_2$ なら、 $\mathrm{Sequence}(\mathcal{T}_1, \mathcal{T}_2)$ も FTS である。かかる時間は $\tau_1 + \tau_2$ 以内、吸引領域は $R_1' \cup R_2'$ である。

$S_1 = R_2' \cup S_2$ は、「1 番目が成功と言う範囲は、2 番目が始められるか、もう終わっている範囲と一致する」という意味です。

**設計で使うとき**: `GoToObject` が「着いた」と言う範囲が 30 cm で、`GraspObject` が 10 cm 以内でしか働かないなら、この条件は崩れています。つかむ動作の失敗ではなく、**2 つの境目の設計ミス**です。移動の許容誤差を小さくするか、間に位置合わせを足します。

### Fallback は手順を逆から書いたもの

Fallback でも、同じことが言えます。「ドアを通る」を 1 番目、「ドアを開ける」を 2 番目に置きます。

```xml
<ReactiveFallback>
  <PassThroughDoor/>
  <OpenDoor/>
</ReactiveFallback>
```

通れなければ開け、開けた結果 `PassThroughDoor` が始められる範囲に入れば、次の tick では通ります。 $S_2 \subset R_1'$ (2 番目の成功の範囲が、1 番目の吸引領域に入る)が主な条件です [1]。

Fallback が、実際には「開ける → 通る」の順に進みます。[1] では implicit sequence(暗黙の Sequence)と呼んでいます。始められる範囲が $R_1'$ から $R_1' \cup R_2'$ に**広がる**のが利点です。

> このツリーが期待どおり動くのは、`PassThroughDoor` がドアの閉まっている間は FAILURE を、開いたら RUNNING を返す場合です。

### 全体の収束

ツリー全体では、状態空間が「どの葉が動くか」という**動作領域** $\Omega_i$ に分かれます。番号をうまく付け直して、次の 2 つを満たせれば、有限時間で成功の範囲に着きます [2]。

1. どの領域にも、ある時間 $\tau$ より長くは留まらない。
2. 移る先は、番号の大きい領域か、成功の範囲だけである。

領域が $N$ 個なら、時間は $N\tau$ 以内です。言いかえると、「**各行動は必ず前に進み、後ろには戻らない**」ことを確かめればよい、ということです。

1 つ目の条件は、実装では `Timeout` を付けることに近い意味を持ちます。ただし `Timeout` が保証するのは「留まらない」ことだけです。時間切れの後に前へ進むことは、別に設計する必要があります。

## 4. 安全を保つ

> **一言でいうと**: 安全を守る行動を左上に置き、余裕を持って反応させます。

入ってはいけない範囲を $O$ とします。初期状態の範囲 $I$ から始めて、ずっと $x \notin O$ なら、その BT は $I$ と $O$ について**安全**です [1]。

次の形を考えます。

```xml
<ReactiveSequence>
  <KeepSafe/>        <!-- 安全なら SUCCESS、危なければ回避して RUNNING -->
  <DoMainTask/>
</ReactiveSequence>
```

`DoMainTask` がどんな動作でも、次の 2 つが成り立てば全体は安全です。

- `KeepSafe` は、 $I$ の中から始めれば $O$ に入らない。
- `DoMainTask` が **1 tick で動く量**が、 $O$ までの余裕 $d$ より小さい。

仕事の側が未完成でも、学習で作った中身の分からない制御器でも、安全の議論は左の子だけでできます。モジュール性の大きな利点です。

### tick の間隔と余裕

2 つ目の条件は、**tick が遅いほど余裕が必要**だと言っています。異常が起きてから反応するまでの時間は、最悪でおよそ次の和です。

```math
T_{\mathrm{react}} \approx T_{\mathrm{sensor}} + T_{\mathrm{tick}} + T_{\mathrm{exec}} + T_{\mathrm{act}}
```

センサの周期、tick の間隔、ツリー 1 回の実行時間、停止指令が効くまでの時間です。

例: 速度 1.0 m/s、 $T_{\mathrm{react}}$ = 0.15 s、減速度 2.0 m/s² のとき、止まるまでに進む距離は次のとおりです。

```math
d > v\,T_{\mathrm{react}} + \frac{v^2}{2a} = 1.0 \times 0.15 + \frac{1.0^2}{2 \times 2.0} = 0.40\ \mathrm{m}
```

障害物を 0.3 m 手前で検知する設計では、ツリーが正しくても間に合いません。

### 制御バリア関数 (CBF)

安全な範囲を $C = \lbrace x : h(x) \ge 0 \rbrace$ と関数 $h$ で表します。入力 $u$ を、次の式を満たすものに限れば、 $C$ から出ません [2]。

```math
\frac{\partial h}{\partial x} f(x, u) \ge -\alpha(h(x))
```

$\alpha$ は、 $\alpha(0)=0$ で増加する関数です。境界に近づくほど( $h \to 0$ )、近づく速さを小さくさせる条件です。

BT の切り替えは「危なくなったら別の行動に替える」離散的な方法、CBF は「危ない入力を連続的に削る」方法です。[2] は、BT が持つ目標の優先順位を使って、両立しない目標があるときに CBF の条件を選ぶ方法を示しています。

> **人に危害が及ぶ装置の安全を、BT だけに任せてはいけません。** プログラムが止まれば、BT も止まります。非常停止、トルクの制限、監視タイマーは、独立した仕組みで用意します。

## 5. チャタリングとヒステリシス

> **一言でいうと**: 境目で 2 つの行動が互いに押し返すと、高速に切り替わり続けます。切り替える値と戻す値をずらして防ぎます。

「電池が 20 % 以下なら充電する」を、そのまま書きます。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="ChatteringExample">
    <ReactiveSequence>
      <ReactiveFallback name="電池を確保する">
        <ScriptCondition name="電池は十分か" code="battery &gt; 20"/>
        <Recharge/>
      </ReactiveFallback>
      <DoMainTask/>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/concepts.xml`](../../examples/concepts.xml) の `ChatteringExample`

![しきい値が1つのツリー](../images/concepts/ChatteringExample.png)

20 % を少し超えるとすぐ仕事に戻り、すぐまた 20 % になります。

![チャタリングとヒステリシスの比較](../images/concepts/chattering.png)

この図は、上のツリーと下のツリーを BehaviorTree.CPP 4.9.0 で 400 回 tick した**シミュレーション**です。1 tick で仕事は 0.5 %、充電は 1 % だけ残量を変える、と仮定しています。

### なぜ起きるか

境界を $s(x) = 0$ とします。 $s > 0$ で充電し、 $s < 0$ で仕事をします。この例では $s = 20 - b$ ( $b$ は残量)です。

- 充電中は $s$ が**減る**( $s<0$ の側へ押す)。
- 仕事中は $s$ が**増える**( $s>0$ の側へ押す)。

両側から境界へ押し合うので、境界から離れられません。どちらか一方でも境界から離れる向きなら、切り替わり続けることはありません。これはスライディングモード制御のチャタリングと同じ構造です。

> 教科書 [1] の補題 5.6 が同じ議論を扱っています。ただし、arXiv 版の条件式は、直後の証明の説明と符号の向きが逆に読めます。使うときは、図を描いて向きを確かめてください。

### 直し方: ヒステリシス

「20 % で充電を始め、100 % になるまで続ける」にします。そのために、**充電中であること**を覚えます。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="HysteresisExample">
    <ReactiveSequence>
      <ReactiveFallback name="電池を確保する">
        <ScriptCondition name="電池は十分か" code="battery &gt; 20 &amp;&amp; !charging"/>
        <Sequence>
          <Script code="charging := true"/>
          <Recharge/>
          <Script code="charging := false"/>
        </Sequence>
      </ReactiveFallback>
      <DoMainTask/>
    </ReactiveSequence>
  </BehaviorTree>
</root>
```

サンプル: [`examples/concepts.xml`](../../examples/concepts.xml) の `HysteresisExample`

![ヒステリシスを入れたツリー](../images/concepts/HysteresisExample.png)

同じ条件で、切り替えは 254 回から 4 回に減りました。残量が同じ 50 % でも、充電中か仕事中かで行動が変わります。**1 つ分の記憶を、わざと足した**ことになります。

他の直し方もあります。

| 方法 | 向いている場面 |
|---|---|
| ヒステリシス(始める値と終える値を分ける) | 電池、温度、距離 |
| 最小の継続時間を決める | 切り替え自体に時間や費用がかかる |
| 入力をならす(ローパスフィルタ) | センサの雑音が原因のとき。遅れが増える |
| 充電を普通の `Sequence` や SubTree にまとめ、終わるまで続ける | 途中でやめる必要がない。安全の確認は外側に残す |

## 6. 後ろ向き連鎖 (backchaining)

> **一言でいうと**: 目標から逆にたどって、「満たしていなければ、満たす行動をする」を入れ子にします。

ツリーを思いつきで作らず、**手順に従って作る**方法です [4]。行動ごとに、始める前に必要な条件(事前条件)と、終わると満たされる条件(事後条件)を書き出します。

| 行動 | 事前条件 | 事後条件 |
|---|---|---|
| `GoToObject` | なし | 物の近くにいる |
| `GraspObject` | 物の近くにいる | 物を持っている |
| `GoToGoal` | 物を持っている | 目的地の近くにいる |
| `PlaceObject` | 物を持っている、目的地の近くにいる | 物が目的地にある |

1 つの条件 $C$ を、次の部品に置き換えます。

```text
Fallback
├─ C を満たしているか?
└─ Sequence
   ├─ 事前条件 1
   ├─ 事前条件 2
   └─ C を満たす行動
```

目標「物が目的地にある」から始め、事前条件をまた同じ部品で置き換えます。全部の条件が置き換わるまで繰り返します。

```xml
<root BTCPP_format="4">
  <BehaviorTree ID="BackchainingExample">
    <ReactiveFallback name="物が目的地にある">
      <IsObjectAtGoal/>
      <ReactiveSequence>
        <ReactiveFallback name="物を持っている">
          <IsHoldingObject/>
          <ReactiveSequence>
            <ReactiveFallback name="物の近くにいる">
              <IsNearObject/>
              <GoToObject/>
            </ReactiveFallback>
            <GraspObject/>
          </ReactiveSequence>
        </ReactiveFallback>
        <ReactiveFallback name="目的地の近くにいる">
          <IsNearGoal/>
          <GoToGoal/>
        </ReactiveFallback>
        <PlaceObject/>
      </ReactiveSequence>
    </ReactiveFallback>
  </BehaviorTree>
</root>
```

サンプル: [`examples/concepts.xml`](../../examples/concepts.xml) の `BackchainingExample`

![後ろ向き連鎖で作ったツリー](../images/concepts/BackchainingExample.png)

このツリーでは、`GoToGoal` の事前条件「物を持っている」を左の枝がすでに確認しているので、重ねて書いていません。

### 外乱への強さ

運んでいる途中の 4 回目の tick で、物を落とした場合の記録です(4.9.0 で実行)。

| tick | 実行された行動 | ツリーの状態 |
|---|---|---|
| 1 | GoToObject | RUNNING |
| 2 | GoToObject → GraspObject | RUNNING |
| 3 | GraspObject → GoToGoal | RUNNING |
| 4 | **落とした** → GoToObject(GoToGoal は中断) | RUNNING |
| 5 | GoToObject → GraspObject | RUNNING |
| 6 | GraspObject → GoToGoal | RUNNING |
| 7 | GoToGoal → PlaceObject | RUNNING |
| 8 | PlaceObject | SUCCESS |

「落としたら拾い直す」とは、どこにも書いていません。毎回、目標の側から条件を調べ直しているので、満たされていない所から自動で再開します。フィードバック制御が外乱を打ち消すのと同じ働きを、行動の順番で実現しています。

### 気をつけること

- **条件の打ち消し合い**: ある行動が、左で満たした条件を壊すと、行ったり来たりします。たとえば「充電器につながっている」と「目的地にいる」は同時に満たせません。先に片方だけを満たせる順に並べます。
- **条件の誤判定**: 「物を持っている」のセンサが一瞬途切れると、つかみ直しを始めます。条件の側で雑音を取り除きます。

## 7. tick は標本化である

> **一言でいうと**: BT は、連続した世界を飛び飛びに見ている離散時間系です。速い制御は BT の外に置きます。

- tick の間に起きて消えた出来事は見えません。一瞬の信号は、受け取る側で記録しておきます。
- `tickWhileRunning()` の間隔は、**1 回の実行時間 + 待ち時間(既定 10 ms)** です。正確な一定周期ではなく、[`emitWakeUpSignal()`](../cpp/running-trees.md) で早まることもあります。
- `tick()` の中で $\int e\,dt$ のような計算をするときは、間隔を一定と仮定せず、実際の経過時間を測ります。

これらの理由から、モーターの制御ループを `tick()` の中に書くのは避けます。一定周期の制御器を別に動かし、BT は目標値の設定、開始、停止だけを行います。

切り替えの瞬間にも注意が必要です。制御器 A から B に替わると、指令値が急に飛ぶことがあります。

- `onHalted()` で安全な指令(速度 0 など)を出す。
- 新しい制御器の初期値を、今の状態に合わせる(バンプレス切り替え)。
- 積分器をリセットする。
- 下の層で、加速度や躍度を制限する。

## 8. 他の方法との比較

> **一言でいうと**: 記憶のない BT は、状態遷移図より書けることが少ない。その代わり、読みやすく組み替えやすい。

行動選択の方法を「どれだけの振る舞いを表せるか」で比べた結果があります [5]。

```math
\text{記憶のない BT} = \text{決定木} \ \subset\ \text{記憶ノードを持つ BT} \ \subset\ \text{自由に変数を使える BT} = \text{FSM}
```

- **記憶のない BT**: 今の入力だけで行動が決まる。決定木と同じ範囲を表せる。
- **記憶ノードを持つ BT**: 表せる範囲は広がるが、FSM には届かない。
- **変数を使える BT**(Blackboard を自由に読み書きする): FSM と同じ範囲を表せる。

つまり、Blackboard に `state` のような変数を置けば、何でも書けます。しかしそれは、**ツリーの形を見ても動きが分からない**状態に近づくことでもあります。`state` を見て分岐する枝が増えてきたら、その部分は FSM で書くほうが素直です。

### 構造の複雑さ

ツリーには「前の行動へ戻る矢印」がありません。[2] では、行動選択の構造をグラフとして調べ、BT が**最もモジュール化された**構造(本質的複雑度が 1)に当たることを紹介しています。プログラムで `goto` をやめ、`if` と `while` の入れ子で書くようになったことに似ています。

### BT が苦手なこと

- **最適化**: BT は「よい順番」を計算しない。順番は設計者が決める。
- **確率**: 成功率や費用を自動では考えない。
- **長い計画**: 多くの手順の組み合わせを探すのは、計画器(プランナ)の仕事。計画の結果を BT として実行する組み合わせがよく使われる。
- **大きなツリーの計算量**: リアクティブなノードが多いと、毎回たくさんの条件を調べる。重い計算は条件の外で済ませ、結果だけを読む。

## 9. 設計の確認表

| 確認すること | 節 |
|---|---|
| 各行動の「成功」の範囲は、次の行動が始められる範囲に入っているか | 3 |
| どの行動にも、終わらないときの出口(時間切れ)があるか | 3 |
| 安全の条件は、リアクティブなノードの左側にあるか | 4 |
| 1 回の tick と反応の遅れに対して、距離の余裕は足りるか | 4 |
| しきい値の両側で、行動が押し合っていないか | 5 |
| 右の行動が、左の条件を壊さないか | 6 |
| 中断されたとき、指令値が安全な値になるか | 7 |
| Blackboard の変数で、状態遷移図を作ってしまっていないか | 8 |

## 練習問題

<details>
<summary><b>問1.</b> <code>Sequence(T1, T2)</code> で、 S1 の中に T2 が失敗する範囲 F2 があります。全体は何を返しますか。</summary>

$F_0 = F_1 \cup (S_1 \cap F_2)$ なので、全体も失敗します。この範囲をなくすには、 $S_1$ を狭くする(1 番目の目標を厳しくする)か、Fallback で別の手段を足します。

</details>

<details>
<summary><b>問2.</b> 速度 0.5 m/s、減速度 1.0 m/s²、センサ 100 ms、tick 100 ms、実行と停止指令の遅れが合計 50 ms です。必要な余裕は?</summary>

$T_{\mathrm{react}} = 0.25$ s なので、 $0.5 \times 0.25 + 0.5^2 / 2 = 0.125 + 0.125 = 0.25$ m です。

tick を 10 ms にすると $0.5 \times 0.16 + 0.125 = 0.205$ m です。センサの周期が残るので、tick だけ速くしても効果は限られます。

</details>

<details>
<summary><b>問3.</b> ヒステリシスの例で、充電中に <code>ReactiveSequence</code> 全体が中断されました。 <code>charging</code> は <code>true</code> のままです。次に実行すると、どうなりますか。</summary>

残量が 20 % を超えていても、`!charging` が偽なので、充電から再開し、100 % まで続けます。この例では望ましい動きですが、「中断したら忘れる」ほうがよい場面では、後始末で `false` に戻す必要があります。記憶を足すと、こうした場合分けが増えます。

</details>

## 参考文献

1. M. Colledanchise, P. Ögren, *Behavior Trees in Robotics and AI: An Introduction*. [arXiv:1709.00084](https://arxiv.org/abs/1709.00084) — 教科書。1、2 節は第 5 章の定義 5.1〜5.3、3 節は定義 5.5 と補題 5.1〜5.3、4 節は定義 5.6、5.7 と補題 5.5、5 節の電池の例は 3.4 節に当たります。
2. P. Ögren, C. I. Sprague, *Behavior Trees in Robot Control Systems*. [arXiv:2203.13083](https://arxiv.org/abs/2203.13083) — 収束(定理 3)、モジュール性(定理 2)、CBF(7 節)。
3. R. R. Burridge, A. A. Rizzi, D. E. Koditschek, *Sequential Composition of Dynamically Dexterous Robot Behaviors*, The International Journal of Robotics Research, 18(6), 534–555, 1999. [リンク](https://deepblue.lib.umich.edu/items/c91d6559-3e62-4409-83ad-da109180d639/full)
4. M. Colledanchise, D. Almeida, P. Ögren, *Towards Blended Reactive Planning and Acting using Behavior Trees*. [arXiv:1611.00230](https://arxiv.org/abs/1611.00230)
5. O. Biggar, M. Zamani, I. Shames, *An expressiveness hierarchy of Behavior Trees and related architectures*, IEEE Robotics and Automation Letters, 2021. [arXiv:2104.07919](https://arxiv.org/abs/2104.07919) — 定理 4.4、4.5。

ほかに読むとよいもの:

- M. Iovino ほか, *A Survey of Behavior Trees in Robotics and AI*. [arXiv:2005.05842](https://arxiv.org/abs/2005.05842) — 研究の全体像。
- M. Colledanchise, P. Ögren, *How Behavior Trees Modularize Hybrid Control Systems and Generalize Sequential Behavior Compositions, the Subsumption Architecture, and Decision Trees*, IEEE Transactions on Robotics, 33(2), 372–389, 2017. [DOI](https://doi.org/10.1109/TRO.2016.2633567)

式と定理は、上の文献の arXiv 版を読んで、条件を分かりやすく言いかえたものです。厳密な仮定は原文を確かめてください。3 は書誌情報だけを確かめ、本文は読んでいません。「設計で使うとき」の数値例、tick と反応時間の式、7 節は、このドキュメントで加えた説明です。
