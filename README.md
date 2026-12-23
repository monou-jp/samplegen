# samplegen

> テーブル定義から、日本語のダミーデータを作るツール

[![License: BSD 3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](LICENSE) ![Python 3.7+](https://img.shields.io/badge/Python-3.7%2B-blue.svg) ![依存なし](https://img.shields.io/badge/dependencies-none-green.svg) ![1ファイル](https://img.shields.io/badge/single--file-yes-green.svg)

デモや画面確認に、本物の顧客データは使えません。samplegen は、氏名とフリガナと性別、住所と都道府県のように、つじつまの合った架空のデータを作ります。SQLite なら、テーブル定義を読んでそのまま入れられます。

![用意された型で作る](docs/img/preset.png)

画像つきのマニュアル: [https://monou-jp.github.io/samplegen/](https://monou-jp.github.io/samplegen/)

## こんなときに

- デモ環境に、それらしいデータを入れたい
- 件数が多いときの画面や速度を確かめたい
- 営業資料の画面写真を、架空のデータで撮りたい
- CSV の取り込み機能を試したい

## 使い方の流れ

![使い方の流れ](docs/img/flow.svg)

## 用意するもの

- Python 3.7 以上
- `samplegen.py` の1ファイルだけ（追加のライブラリは不要）

```
curl -O https://raw.githubusercontent.com/monou-jp/samplegen/main/samplegen.py
```

コマンドとして入れることもできます。入れたあとは `samplegen` だけで呼び出せます。

```
python -m pip install git+https://github.com/monou-jp/samplegen
```

## 機能

| 機能 | 内容 |
|---|---|
| つじつまが合う | 氏名・フリガナ・性別・メール、住所と都道府県、生年月日と年齢 |
| DB の定義を読む | 列名と型から種類を推測。外部キー・UNIQUE・選択肢の制約も守る |
| 本番を守る | --write を付けるまで入れない。データのある表には、指定しない限り触らない |
| 日本の業務向け | フリガナ、和暦、郵便番号、病棟、診療科、株式会社の前後など |
| 実在と重なりにくい | example.com のメール、0000 局の電話番号、架空の町名 |
| 同じデータを再現 | --seed と --today を付けると、毎回同じ結果になる |

## コマンド

| コマンド | 内容 |
|---|---|
| `python3 samplegen.py --preset patients -n 100 -o patients.csv` | 用意された型で CSV を作る（patients / staff / customers / orders） |
| <code>python3 samplegen.py --columns &quot;番号:id,氏名:name,状態:choice(受付&#124;完了)&quot;</code> | 列を自分で決める |
| `python3 samplegen.py --db app.db -n 50` | DB の定義から作り、見本を表示する |
| `python3 samplegen.py --db app.db -n 50 --write` | 実際に DB へ入れる |
| <code>python3 samplegen.py --db app.db --table orders --set &quot;status=choice(受付&#124;完了)&quot; --write</code> | 表と列を指定する |
| `python3 samplegen.py --preset staff --encoding cp932 -o staff.csv` | Shift_JIS で出す |
| `python3 samplegen.py --types` | 使える種類の一覧 |

すべての指定は `python samplegen.py --help` で確認できます。

## 画面の例

### DB の定義から作る

![DB の定義から作る](docs/img/db.png)

### 列を自分で決める

![列を自分で決める](docs/img/columns.png)

## 注意点

- 氏名は、よくある姓と名の組み合わせです。**実在の人と偶然同じになることはあります。** 気になる場面では `--mark` で「（見本）」を付けてください。
- 都道府県と市区町村は実在の名前で、その先の町名は架空です。
- 郵便番号は 000 から始まる、実在しない番号です。住所検索では見つかりません。
- パスワードの列には、どのパスワードとも一致しない文字列を入れます。ログイン用の利用者は別に作ってください。
- DB から読めるのは SQLite だけです。ほかの DB には、--columns と .sql 出力を使ってください。

## 終了コード

0 = 成功 / 1 = 失敗 / 2 = 指定の間違い

## テスト

```
python -m unittest discover -s tests
```

## ライセンス

[BSD 3-Clause License](LICENSE)

制作: [門王](https://monou.jp)
