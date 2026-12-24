# 変更履歴

書き方は [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) にならい、版の番号は [セマンティック バージョニング](https://semver.org/lang/ja/) に従います。

## [未公開]

## [1.1.0] - 2026-12-24

### 追加

- `--schema FILE.sql`: CREATE TABLE 文（SQLite・MySQL・PostgreSQL）から、外部キーの順番を考えた INSERT 文を作る
- `--db` で `-o seed.sql` / `seed.json` を付けると、DB を変えずに INSERT 文や JSON を書き出す
- 出力形式に `jsonl`（1行1件の JSON）と `md`（Markdown の表）を追加
- 用意された型に `users`・`products`・`appointments` を追加
- 種類 `romaji`（ローマ字の氏名）を追加
- `name#2` のように書くと、同じ行の「別の人」になる（患者と担当医など）
- 列の後ろに `?` を付けると、ときどき空にする。割合は `--empty`。`--db` では NULL を許す列に効く
- 日付の範囲に `today`・`-30`・`+1y` のような今日からの相対指定を追加。時刻の範囲 `time(09:00..17:30)` を追加
- `--columns @ファイル名` で、列の定義をファイルから読む
- `--no-header`（CSV・TSV の見出しなし）、`--no-csv-guard` を追加
- `--types` に用意された型の一覧も出す
- `--db` の改善: 複数列の外部キー、自分の表を参照する列（親子関係）、`WITHOUT ROWID` の表、UNIQUE の数値・文字の列に対応
- GitHub Actions のテスト、Issue / PR のひな形、紹介ページ（GitHub Pages）の作り直し、スクリーンショットの作成スクリプト

### 変更

- 対応する Python を 3.8 以上にした（3.7 はサポートが終わっており、テストもできないため）
- 画面の表で長い値を切るときの記号を「…」から「...」にした（端末によって幅が変わり、列がずれていたため）
- CSV・TSV で `=` `+` `-` `@` で始まる文字列の先頭に `'` を付ける（CSV インジェクション対策）
- 大量の行をファイルに書き出すとき、少しずつ書いてメモリを使いすぎないようにした
- ファイルへの書き出しは一時ファイルを経由し、失敗したときに元のファイルを壊さないようにした

### 修正

- Windows で `--format csv` を画面に出すと、改行が `\r\r\n` になっていた
- `sex(男)`・`float(a..b)`・`id(abc)` など引数の間違いで、エラーの説明ではなく Python のトレースバックが出ていた
- 列名からの推測の誤り: `account` が数量に、`cancelled_at` が携帯番号に、`deleted_at` が 0/1 に、`hotel_name` が電話番号に、`updated_by` が日付に、`product_code` が商品名になっていた
- `--db` で、性別の列に `CHECK (sex IN ('男','女'))` があると、氏名と性別が食い違っていた
- `--db` で、全文検索（FTS）の裏の表にまで行を入れてしまい、索引を壊すおそれがあった
- `--db` で、UNIQUE の整数の列に 0〜100 の値を入れようとして、行数が多いと失敗していた
- `--set` で、存在しない表の列や外部キーでない列に `fk` を指定すると、トレースバックが出ていた
- `--encoding cp932` で表せない文字があると、トレースバックが出て、書きかけのファイルが残っていた
- `-o` に DB ファイルを指定すると、DB を上書きして壊してしまうおそれがあった
- `--types` の一覧で、全角文字があると桁がずれていた

## [1.0.0] - 2026-12-23

- 最初の公開

[1.1.0]: https://github.com/monou-jp/samplegen/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/monou-jp/samplegen/releases/tag/v1.0.0
