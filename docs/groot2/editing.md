# ツリーを編集する

「`Hello` と `World` を順に話す」ツリーを、何もない状態から作ります。

## 手順

### 1. 新しいファイルを作る

起動画面で **Create Empty File** を押します。`Root` と `AlwaysSuccess` だけのツリーができます。`AlwaysSuccess` はクリックして選び、**Delete** キーで消します。

![新しいツリー](../images/groot2/step1-empty.png)

### 2. ノードのモデルを作る

自作ノード `SaySomething` を Groot2 に教えます。**Models** の `+` を押し、種類、名前、ポートを入れます。

![モデルの作成](../images/groot2/step2-new-model.png)

ポートの行は、表の上の `+` で増やします。C++ でノードを作ってあるなら、手で入力せずに[自動で作る](models.md#c-から自動で作る)ほうが確実です。

### 3. ノードを置く

**Models** の一覧から `Sequence` をキャンバスへドラッグします。

![ドラッグして置く](../images/groot2/step3-drag.png)

### 4. つなぐ

親の下の丸から、子の上の丸へドラッグします。

![線でつなぐ](../images/groot2/step4-connect.png)

### 5. 残りのノードを置く

下の丸から**何もない場所**へドラッグして離すと、ノードを選ぶ画面が出ます。名前の一部を入れて絞り込み、選びます。置くのとつなぐのを一度に済ませられる方法です。

![ノードを選ぶ画面](../images/groot2/step5-popup.png)

### 6. 値を入れて整える

ノードの白い欄に `Hello` と `World` を入れ、右上の**魔法の杖**を押すと自動で整列します。

![完成したツリー](../images/groot2/step6-arranged.png)

### 7. XML を確かめて保存する

左上の一覧でファイル名を右クリックし、**Show XML preview** を選びます。

![XML のプレビュー](../images/groot2/step7-xml-preview.png)

問題がなければ、右クリック → **Save as...** で保存します。

## 操作の一覧

### キャンバス

| やりたいこと | 操作 |
|---|---|
| ノードを置く | Models からドラッグ、または何もない場所をダブルクリック |
| 値を変える | ノードの白い欄に入力 |
| `name` や[事前・事後条件](../scripting/pre-post-conditions.md)を変える | ノードをダブルクリック |
| 別の種類に変える | 右クリック → **Morph Into...** |
| 部分を SubTree に切り出す | 右クリック → **Create subtree here** |
| 消す | 選んで **Delete** キー、または右クリック → **Remove** |
| 整列する | 右上の魔法の杖 |

ノードの右クリックメニューです。`Sequence` を `ReactiveSequence` に変えるときなどは、**Morph Into...** を使うと子や接続が残ります。

![ノードのメニュー](../images/groot2/node-menu-morph.png)

### ツリーとファイル

ツリー名を右クリックしたときのメニューです。最初に実行するツリーを決めたり、名前を変えたりします。

![ツリーのメニュー](../images/groot2/tree-menu.png)

ファイル名を右クリックしたときのメニューです。

![ファイルのメニュー](../images/groot2/file-menu.png)

| 項目 | 動き |
|---|---|
| Add New Tree | ファイルにツリーを追加する |
| Reload | ファイルを読み直す。外で XML を変えたときに使う |
| Save / Save as... | 保存する |
| Show XML preview | 保存される XML を見る |
| Remove from Project | プロジェクトから外す |

## 保存できないとき

![つながっていないノードがある](../images/groot2/invalid-tree.png)

つながっていないノードがあると、ツリー名とタブが**赤く**なり、保存のボタンが押せなくなります。つなぐか、消してください。

## プロジェクト

複数の XML をまとめて扱うには、プロジェクト (`.btproj`) を使います。中身は XML で、ファイルの一覧とモデルが入っています。

```xml
<root BTCPP_format="4" project_name="what-is-BT">
    <include path="control.xml"/>
    <include path="decorator.xml"/>
    <TreeNodesModel>
        <Action ID="SaySomething" editable="true">
            <input_port name="message"/>
        </Action>
    </TreeNodesModel>
</root>
```

このリポジトリの [`examples/bt_docs.btproj`](../../examples/bt_docs.btproj) を開くと、このドキュメントの例を全部見られます。
