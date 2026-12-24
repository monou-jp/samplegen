# samplegen

> テーブル定義から、日本語のダミーデータを作るツール

[![test](https://github.com/monou-jp/samplegen/actions/workflows/test.yml/badge.svg)](https://github.com/monou-jp/samplegen/actions/workflows/test.yml) [![License: BSD 3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](LICENSE) ![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg) ![依存なし](https://img.shields.io/badge/dependencies-none-green.svg) ![1ファイル](https://img.shields.io/badge/single--file-yes-green.svg)

デモや画面確認に、本物の顧客データは使えません。samplegen は、氏名とフリガナと性別、住所と都道府県、生年月日と年齢のように、**つじつまの合った架空のデータ**を作ります。SQLite ならテーブル定義を読んでそのまま入れられ、MySQL や PostgreSQL の CREATE TABLE 文からは INSERT 文を作れます。

![用意された型で作る](docs/img/preset.png)

📖 画像つきの紹介ページ: **https://monou-jp.github.io/samplegen/**

## 目次

- [こんなときに](#こんなときに)
- [5分で試す](#5分で試す)
- [インストール](#インストール)
- [使い方](#使い方)
  - [用意された型で作る（--preset）](#用意された型で作る--preset)
  - [列を自分で決める（--columns）](#列を自分で決める--columns)
  - [SQLite の DB に入れる（--db）](#sqlite-の-db-に入れる--db)
  - [CREATE TABLE 文から INSERT 文を作る（--schema）](#create-table-文から-insert-文を作る--schema)
- [種類の一覧](#種類の一覧)
- [オプションの一覧](#オプションの一覧)
- [安全のための仕組み](#安全のための仕組み)
- [注意点・できないこと](#注意点できないこと)
- [開発に参加する](#開発に参加する)

## こんなときに

| 困りごと | samplegen でできること |
|---|---|
| デモ環境が空っぽで、画面がさみしい | DB の定義を読んで、それらしい行を表ごとに入れる |
| 件数が多いときの画面や速度を確かめたい | `-n 100000` のように行数を指定して一気に作る |
| 営業資料の画面写真に、本物の名前を写せない | 架空の氏名・会社名・住所で撮れる。`--mark` で「（見本）」も付く |
| CSV 取り込み機能のテストデータがほしい | CSV（UTF-8 BOM / Shift_JIS）・TSV・JSON などで書き出す |
| 開発メンバーで同じテストデータを使いたい | `--seed` と `--today` で、毎回まったく同じデータを作る |
| MySQL / PostgreSQL の初期データ（seed）を作りたい | CREATE TABLE 文から、外部キーの順番も考えた INSERT 文を作る |

## 5分で試す

Python 3.8 以上があれば、ダウンロードしてすぐ動きます。追加のライブラリはいりません。

```sh
curl -O https://raw.githubusercontent.com/monou-jp/samplegen/main/samplegen.py

python3 samplegen.py --preset patients            # 画面に見本を表示
python3 samplegen.py --preset patients -n 100 -o patients.csv
```

Windows では `python3` を `python` か `py` に読み替えてください。

リポジトリには試すための表の定義（[examples/](examples/)）が入っています。

```sh
git clone https://github.com/monou-jp/samplegen.git
cd samplegen
python3 -c "import sqlite3; sqlite3.connect('clinic.db').executescript(open('examples/clinic.sql', encoding='utf-8').read())"

python3 samplegen.py --db clinic.db -n 30           # 見本を表示（DB はまだ変わらない）
python3 samplegen.py --db clinic.db -n 30 --write   # 実際に入れる
```

## インストール

使い方は2通りです。

**1. ファイルを置くだけ（おすすめ）** — `samplegen.py` は1ファイルで完結しています。

```sh
curl -O https://raw.githubusercontent.com/monou-jp/samplegen/main/samplegen.py
python3 samplegen.py --version
```

**2. コマンドとして入れる** — どこからでも `samplegen` で呼び出せます。

```sh
python3 -m pip install git+https://github.com/monou-jp/samplegen
# または pipx install git+https://github.com/monou-jp/samplegen
samplegen --version
```

以下の例では `samplegen` と書きます。ファイルを置いた場合は `python3 samplegen.py` に読み替えてください。

## 使い方

流れは「選ぶ → 見る → 出す」の3段階です。`-o` や `--write` を付けるまでは、画面に見本を表示するだけで何も書き換えません。

![使い方の流れ](docs/img/flow.svg)

### 用意された型で作る（--preset）

```sh
samplegen --preset staff -n 1000 -o staff.csv
samplegen --preset patients --encoding cp932 -o patients.csv   # Excel 向けの Shift_JIS
samplegen --preset orders -n 50 --format json                  # ファイルにせず画面へ
```

| 型 | 列 |
|---|---|
| `patients` | 患者番号・氏名・フリガナ・性別・生年月日・年齢・郵便番号・住所・電話番号・病棟 |
| `staff` | 職員番号・氏名・フリガナ・部署・役職・メール・入職日・内線 |
| `customers` | 顧客番号・会社名・担当者・メール・電話番号・郵便番号・住所・登録日 |
| `orders` | 注文番号・注文日時・顧客名・商品・数量・金額・状態 |
| `users` | 利用者ID・ログイン名・氏名・メール・パスワード（ダミー）・権限・有効・登録日時 |
| `products` | 商品コード・商品名・単価・在庫数・区分・登録日 |
| `appointments` | 予約番号・予約日（今日から60日先まで）・時刻・患者名・フリガナ・電話番号・診療科・状態・備考 |

中身は `samplegen --types` で確認できます。

![ファイルに書き出す](docs/img/file.png)

### 列を自分で決める（--columns）

`列名:種類` をカンマでつなぎます。種類を省くと、列名から推測します（`氏名` → name、`メール` → email など）。

```sh
samplegen --columns "番号:id,氏名,フリガナ,状態:choice(受付|対応中|完了),受付日:date(-30..today)" -n 20
```

![列を自分で決める](docs/img/columns.png)

便利な書き方:

| 書き方 | 意味 |
|---|---|
| `備考:memo?` | 末尾の `?` で、ときどき空にする（既定 20%。`--empty 50` で変えられる） |
| `担当医:name#2` | `#2` で、同じ行の「別の人」にする（患者と担当医など）。`email#2` なら担当医のメール |
| `date(-30..+30)` / `date(today..+1y)` | 今日を基準にした日付の範囲（日数、または `y` で年数） |
| `time(09:00..17:30)` | 時刻の範囲（5分刻み） |
| `@columns.txt` | 列の定義をファイルから読む（1行に1列、`#` で始まる行はコメント）。例: [examples/columns.txt](examples/columns.txt) |

### SQLite の DB に入れる（--db）

DB の表の定義（列名・型・外部キー・UNIQUE・CHECK）を読んで、合う値を作ります。

```sh
samplegen --db app.db -n 50                  # 見本を表示（作ってみて取り消す）
samplegen --db app.db -n 50 --write          # 実際に入れる
samplegen --db app.db --table orders --set "status=choice(受付|完了)" --write
samplegen --db app.db -n 50 -o seed.sql      # DB は変えずに INSERT 文だけ作る
```

![DB の定義から作る](docs/img/db.png)

- **対象はデータの入っていない表だけです。** データのある表は、`--table` で指定して `--append` を付けない限り触りません。
- 外部キーの参照先を先に作り、参照先にある値から選びます。複数列の外部キーや、自分の表を参照する列（親子関係）にも対応しています。
- `CHECK (status IN ('受付','完了'))` の候補から選び、UNIQUE の列は重ならないようにします。
- 列の種類が合わないときは `--set 列=種類`（表を絞るなら `--set 表.列=種類`）で指定します。
- 途中で失敗したときは、すべて取り消します。DB が中途半端な状態になることはありません。

### CREATE TABLE 文から INSERT 文を作る（--schema）

MySQL や PostgreSQL の DB に直接つなぐ代わりに、CREATE TABLE 文（`mysqldump --no-data` や `pg_dump --schema-only` の出力）を読んで、INSERT 文を作ります。

```sh
mysqldump --no-data mydb > schema.sql
samplegen --schema schema.sql -n 100 -o seed.sql
mysql mydb < seed.sql
```

![CREATE TABLE 文から作る](docs/img/schema.png)

- `AUTO_INCREMENT`・`ENUM`・`UNSIGNED`・`COMMENT`・`ENGINE=…`（MySQL）、`SERIAL`・`::text` などの型変換・`= ANY (ARRAY[…])`・`ALTER TABLE … ADD CONSTRAINT`（PostgreSQL）を読めます。
- 自動で付く番号（`id`）も INSERT 文に入れるので、外部キーのつながりが崩れません。PostgreSQL で入れたあとは、必要に応じて `SELECT setval('表_id_seq', (SELECT max(id) FROM 表));` で番号を進めてください。
- 読めない書き方があったときは、どの文で止まったかを表示します。[examples/](examples/) に MySQL と PostgreSQL の例があります。

## 種類の一覧

| 種類 | 内容 | 例 |
|---|---|---|
| `id(桁)` / `seq(開始)` | 0埋めの連番 / 数値の連番 | `00001` / `1` |
| `name` / `sei` / `mei` / `romaji` | 氏名 / 姓 / 名 / ローマ字 | `佐藤 花子` / `Hanako Sato` |
| `kana` / `sei_kana` / `mei_kana` / `hira` / `halfkana` | フリガナ | `サトウ ハナコ` / `さとう はなこ` / `ｻﾄｳ ﾊﾅｺ` |
| `sex(男\|女)` | 性別（名前と合う） | `女` |
| `birth` / `birth(%Y/%m/%d)` / `wareki` / `wareki(short)` / `age` | 生年月日 / 和暦 / 年齢（今日の時点） | `1985-04-12` / `昭和60年4月12日` / `S60.4.12` / `41` |
| `zip` / `pref` / `city` / `address` | 郵便番号 / 都道府県 / 市区町村 / 住所 | `000-1234` / `京都府京都市中京区見本町1-2-3` |
| `mobile` / `tel` | 携帯 / 固定電話 | `090-0000-1234` / `03-0000-5678` |
| `email(ドメイン)` / `login` / `url` | メール / ログイン名 / URL | `sato.hanako1@example.com` |
| `company` / `dept` / `job` | 会社 / 部署 / 役職 | `株式会社見本商事` / `総務部` / `課長` |
| `ward` / `med_dept` | 病棟 / 診療科 | `3階東病棟` / `内科` |
| `item` / `title` / `memo` | 品名 / 件名 / 文章 | `コピー用紙` / `設備点検について` |
| `int(1..100)` / `float(0..1)` / `price(100..5000)` | 整数 / 小数 / 金額（10円単位） | `42` / `0.7` / `3280` |
| `date(開始..終了)` / `datetime(開始..終了)` / `time(09:00..17:30)` | 日付 / 日時 / 時刻。範囲は `2026-01-01`・`today`・`-30`・`+1y` で書ける | `2026-05-01` |
| `choice(A\|B\|C)` / `const(値)` / `bool` / `null` | 候補から / 固定値 / 0か1 / 空 | |
| `uuid` / `dummyhash` | UUID / どのパスワードとも一致しない値 | `DUMMY-3f2a…` |

`choice(一般|一般|一般|管理者)` のように同じ候補を重ねると、出やすさを変えられます。

## オプションの一覧

| オプション | 内容 |
|---|---|
| `--preset 型` / `--columns 定義` / `--db FILE` / `--schema FILE.sql` | 何から作るか（どれか1つ） |
| `-n, --rows N` | 行数（既定 10、最大 100万。`--db` では表ごと） |
| `-o, --output FILE` | 書き出すファイル。拡張子で形式が決まる（`.csv` `.tsv` `.json` `.jsonl` `.sql` `.md`） |
| `--format 形式` | 形式を指定。`-o` なしなら画面に出す（パイプでほかのコマンドに渡せる） |
| `--encoding 文字コード` | 既定は CSV・TSV が `utf-8-sig`（Excel でそのまま開ける）、ほかは `utf-8`。Shift_JIS は `cp932` |
| `--name 表名` | `--preset` / `--columns` を SQL にするときの表の名前（既定 `sample`） |
| `--no-header` | CSV・TSV の見出し行を出さない |
| `--no-csv-guard` | `=` `+` `-` `@` で始まる値の前に `'` を付けない（下の「安全のための仕組み」参照） |
| `--table 表` | `--db` / `--schema` の対象の表（何度でも指定できる） |
| `--set 列=種類` | `--db` / `--schema` の列の種類を指定する |
| `--write` | `--db` に実際に入れる |
| `--append` | データのある表にも追加する |
| `--seed N` / `--today 日付` | 同じデータを再現する |
| `--mark [文字]` | 名前の後ろに「（見本）」などを付ける |
| `--empty %` | 空にする割合（`?` を付けた列は既定 20、`--db` / `--schema` の NULL を許す列は既定 0） |
| `--types` | 種類と用意された型の一覧 |

終了コード: `0` = 成功 / `1` = 失敗 / `2` = 指定の間違い / `130` = Ctrl+C で中断

## 安全のための仕組み

- **見本表示が既定です。** `--db` は `--write` を付けるまで DB を変えません（実際に入れてみて、最後に取り消しています）。
- **データのある表は守ります。** `--table` と `--append` を両方指定しない限り、すでに行のある表には入れません。
- **すべてか、何もしないか。** 1つのトランザクションで入れるので、途中で失敗しても DB は元のままです。
- **DB ファイルは上書きしません。** `-o` の書き出し先が SQLite の DB や入力のファイルなら止めます。書き出しは一時ファイルを経由するので、失敗しても元のファイルは壊れません。
- **DB ファイルを新しく作りません。** `--db` のファイル名を打ち間違えたときは、空の DB を作らずに止めます。
- **CSV インジェクション対策。** `=` `+` `-` `@` で始まる文字列は、表計算ソフトで数式として動かないよう先頭に `'` を付けます（`-5` のような数値はそのまま）。
- **実在と重なりにくい値。** メールは `example.com`（実在しないことが決まっているドメイン）、電話番号は `0000` 局、郵便番号は `000` 番台、町名は「見本町」「例示町」などの架空の名前です。パスワードの列には、どのパスワードとも一致しない `DUMMY-…` を入れます。
- SQL の表名・列名はすべて引用符で囲み、値はプレースホルダーで渡しています。

詳しくは [SECURITY.md](SECURITY.md) を見てください。

## 注意点・できないこと

- 氏名は、よくある姓と名の組み合わせです。**実在の人と偶然同じになることはあります。** 気になる場面では `--mark` で「（見本）」を付けてください。
- 都道府県と市区町村は実在の名前で、その先の町名は架空です。郵便番号は住所検索では見つかりません。
- 1行は1人の人物です。同じ行の `name` と `email` は同じ人を指します。別の人にしたい列は `name#2` のように書いてください。`--db` では `--set doctor_name=name#2` のように指定します。
- 直接つなげる DB は SQLite だけです。MySQL・PostgreSQL などは `--schema` で INSERT 文を作ってください。
- `--schema` は MySQL・PostgreSQL の主な書き方に対応していますが、すべての方言は読めません（ストアドプロシージャ、パーティションなどは読み飛ばします）。
- CHECK 制約は `列 IN (…)` の形だけを読みます。`length(x) > 3` のような条件は、合わないと入れられずに止まります。その列は `--set` で指定してください。

## 開発に参加する

不具合の報告や提案は [Issues](https://github.com/monou-jp/samplegen/issues) へどうぞ。開発の進め方は [CONTRIBUTING.md](CONTRIBUTING.md)、変更の履歴は [CHANGELOG.md](CHANGELOG.md) にあります。

```sh
python3 -m unittest discover -s tests -v     # テスト
python3 scripts/make_screenshots.py          # docs/img の画像を作り直す（Chrome が必要）
```

```
samplegen/
├── samplegen.py            本体（この1ファイルで動く）
├── tests/                  テスト（unittest）
├── examples/               試すための表の定義と、列の定義ファイル
├── docs/                   紹介ページ（GitHub Pages）と画像
├── scripts/                スクリーンショットを作るスクリプト
└── .github/                CI・Issue のひな形
```

## ライセンス

[BSD 3-Clause License](LICENSE)

制作: [門王](https://monou.jp)
