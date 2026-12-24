# 開発に参加する

samplegen に興味を持っていただき、ありがとうございます。不具合の報告、種類や型の提案、ドキュメントの直しなど、どれも歓迎します。

## 方針

samplegen は、次のことを大切にしています。変更を考えるときの目安にしてください。

1. **1ファイルで動く。** `samplegen.py` をダウンロードするだけで使えるようにします。ファイルを分けたり、追加のライブラリ（Faker など）に頼ったりはしません。標準ライブラリだけを使います。
2. **本番を守る。** DB を書き換える操作は、利用者がはっきり指示したときだけにします。迷ったら止める側に倒します。
3. **実在と重ならない。** 姓・名の候補以外に、実在の会社名・番地・電話番号・メールアドレスを足さないでください。架空の値は `example.com`、`0000` 局、`000` 番台の郵便番号、「見本」「例示」のような名前にします。
4. **日本の業務で使いやすい。** フリガナ、和暦、Shift_JIS、全角と半角など、日本の現場で必要になることを優先します。
5. **Python 3.8 で動く。** 代入式（`:=`）や `match` 文、3.9 以降の型ヒントの書き方は使いません。

## 手元で動かす

```sh
git clone https://github.com/monou-jp/samplegen.git
cd samplegen
python3 -m unittest discover -s tests -v
```

追加のライブラリは不要です。コードの簡単な確認には pyflakes を使っています（任意）。

```sh
python3 -m pip install pyflakes
python3 -m pyflakes samplegen.py tests scripts
```

## 変更の進め方

1. 大きな変更は、先に Issue で相談してください。
2. ブランチを作って変更し、テストを足してください（`tests/test_samplegen.py`）。
3. 新しい種類やオプションを足したときは、次も直してください。
   - `samplegen.py` の `TYPES`（`--types` の一覧）と、`--help` の説明
   - `README.md` の種類・オプションの表
   - `docs/index.html`（紹介ページ）
   - `CHANGELOG.md` の「未公開」の欄
4. 画面の見た目が変わったときは、`python3 scripts/make_screenshots.py` で画像を作り直してください（Chrome か Edge が必要です）。
5. プルリクエストを送ってください。GitHub Actions でテストが動きます。

## コードの中の場所

| 場所 | 内容 |
|---|---|
| `SEI` `MEI_M` `MEI_F` `CITY` など | 候補の一覧。足すときは、実在と重ならないものにする |
| `PRESETS` | 用意された型 |
| `GUESS` | 列名から種類を推測する正規表現。上から順に見て、最初に当たったもの |
| `class Row` | 1行ぶんの架空の人物。`k_種類名` のメソッドを足すと、新しい種類になる |
| `read_schema` / `kind_for` / `fill_db` | SQLite の表の定義を読み、列ごとの種類を決めて入れる |
| `load_schema` / `CLEAN` | MySQL・PostgreSQL の CREATE TABLE 文を SQLite で読める形にする |
| `dump` / `write_out` | 各形式への書き出し |

## 版を出すとき（メンテナー向け）

1. `samplegen.py` の `__version__` と `pyproject.toml` の `version` を上げる
2. `CHANGELOG.md` に日付と版を書く
3. `git tag vX.Y.Z && git push --tags` のあと、GitHub の Releases で公開する
