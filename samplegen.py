#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""samplegen - テーブル定義から、日本語のダミーデータを作るツール

使い方:
    python3 samplegen.py --preset patients -n 20 -o patients.csv     用意された型で CSV を作る
    python3 samplegen.py --columns "番号:id,氏名:name,生年月日:birth"  列を自分で決める
    python3 samplegen.py --db app.db                                 DB の全テーブルを見て、作る内容を表示する
    python3 samplegen.py --db app.db -n 50 --write                   実際に DB へ入れる

出てくる人・会社・住所・電話番号は、すべて機械的に組み合わせた架空のものです。
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import random
import re
import sqlite3
import sys
import unicodedata
import uuid
from pathlib import Path

__version__ = "1.0.0"

SEI = "佐藤:サトウ:sato 鈴木:スズキ:suzuki 高橋:タカハシ:takahashi 田中:タナカ:tanaka 伊藤:イトウ:ito 渡辺:ワタナベ:watanabe 山本:ヤマモト:yamamoto 中村:ナカムラ:nakamura 小林:コバヤシ:kobayashi 加藤:カトウ:kato 吉田:ヨシダ:yoshida 山田:ヤマダ:yamada 佐々木:ササキ:sasaki 松本:マツモト:matsumoto 井上:イノウエ:inoue 木村:キムラ:kimura 林:ハヤシ:hayashi 清水:シミズ:shimizu 山崎:ヤマザキ:yamazaki 森:モリ:mori 池田:イケダ:ikeda 橋本:ハシモト:hashimoto 石川:イシカワ:ishikawa 前田:マエダ:maeda 藤田:フジタ:fujita 岡田:オカダ:okada 長谷川:ハセガワ:hasegawa 村上:ムラカミ:murakami 近藤:コンドウ:kondo 石井:イシイ:ishii 髙橋:タカハシ:takahashi 五十嵐:イガラシ:igarashi"
MEI_M = "太郎:タロウ:taro 健一:ケンイチ:kenichi 大輔:ダイスケ:daisuke 誠:マコト:makoto 翔太:ショウタ:shota 浩:ヒロシ:hiroshi 直樹:ナオキ:naoki 拓也:タクヤ:takuya 蓮:レン:ren 陽斗:ハルト:haruto 正雄:マサオ:masao 茂:シゲル:shigeru 和也:カズヤ:kazuya 亮:リョウ:ryo 学:マナブ:manabu 隆:タカシ:takashi"
MEI_F = "花子:ハナコ:hanako 美咲:ミサキ:misaki 陽子:ヨウコ:yoko 由美:ユミ:yumi 恵:メグミ:megumi 結衣:ユイ:yui 葵:アオイ:aoi 智子:トモコ:tomoko 真由美:マユミ:mayumi 和子:カズコ:kazuko 節子:セツコ:setsuko さくら:サクラ:sakura 愛:アイ:ai 直美:ナオミ:naomi 千尋:チヒロ:chihiro 久美子:クミコ:kumiko"
CITY = [("北海道", "札幌市中央区"), ("宮城県", "仙台市青葉区"), ("東京都", "千代田区"), ("東京都", "八王子市"), ("神奈川県", "横浜市西区"), ("新潟県", "長岡市"), ("長野県", "松本市"), ("静岡県", "浜松市中央区"), ("愛知県", "名古屋市中区"), ("京都府", "京都市中京区"),
        ("京都府", "福知山市"), ("大阪府", "大阪市北区"), ("大阪府", "堺市堺区"), ("兵庫県", "神戸市中央区"), ("兵庫県", "姫路市"), ("兵庫県", "三田市"), ("岡山県", "倉敷市"), ("広島県", "広島市中区"), ("福岡県", "福岡市博多区"), ("沖縄県", "那覇市")]
TOWN = ["見本町", "例示町", "架空町", "試験台", "仮名町"]
BUILD = ["", "", "", "サンプルハイツ{}号室", "見本マンション{}", "例示ビル{}F"]
CORP = ["見本", "例示", "サンプル", "架空", "テスト", "仮名", "ひながた", "デモ"]
BIZ = ["商事", "工業", "建設", "印刷", "運輸", "設備", "食品", "システム", "製作所", "不動産"]
DEPT = ["総務部", "経理部", "人事部", "営業部", "開発部", "企画部", "品質管理部", "情報システム課"]
JOB = ["部長", "課長", "係長", "主任", "一般", "一般", "一般", "パート"]
WARD = ["3階東病棟", "3階西病棟", "4階東病棟", "4階西病棟", "外来", "救急外来"]
MED_DEPT = ["内科", "外科", "小児科", "整形外科", "眼科", "皮膚科", "耳鼻咽喉科", "リハビリテーション科"]
ITEM = ["ボールペン", "コピー用紙", "ノート", "封筒", "クリアファイル", "電池", "付箋", "ホチキス", "消毒液", "手袋"]
TITLE = ["定例会議のお知らせ", "設備点検について", "年末年始の対応", "研修の日程", "手順書の見直し", "備品の発注", "システム更新のご案内", "アンケートのお願い"]
MEMO = ["特記事項なし。", "担当者に確認済みです。", "次回までに資料を用意します。", "電話で連絡しました。", "日程を調整しています。", "内容を見直して再提出します。", "予定どおり完了しました。", "対応方法を検討しています。"]
ERAS = [("令和", "R", dt.date(2019, 5, 1)), ("平成", "H", dt.date(1989, 1, 8)), ("昭和", "S", dt.date(1926, 12, 25)), ("大正", "T", dt.date(1912, 7, 30))]

PRESETS = {
    "patients": "患者番号:id,氏名:name,フリガナ:kana,性別:sex,生年月日:birth,年齢:age,郵便番号:zip,住所:address,電話番号:mobile,病棟:ward",
    "staff": "職員番号:id,氏名:name,フリガナ:kana,部署:dept,役職:job,メール:email,入職日:date(2005-04-01..),内線:int(200..499)",
    "customers": "顧客番号:id,会社名:company,担当者:name,メール:email,電話番号:tel,郵便番号:zip,住所:address,登録日:date",
    "orders": "注文番号:id(8),注文日時:datetime,顧客名:name,商品:item,数量:int(1..20),金額:price,状態:choice(受付|発送済|完了|取消)",
}

# 列名から種類を推測する。上から順に見て、最初に当たったもの
GUESS = [
    (r"(sei|last|family).*kana|セイ$|姓.*カナ", "sei_kana"), (r"(mei|first|given).*kana|メイ$|名.*カナ", "mei_kana"),
    (r"company|corp|client_name|会社|企業|法人名|取引先", "company"),
    (r"hiragana|ふりがな", "hira"), (r"kana|フリガナ|カナ", "kana"),
    (r"^(last|family)_?name$|^sei$|^姓$|^氏$", "sei"), (r"^(first|given)_?name$|^mei$|^名$", "mei"),
    (r"e?-?mail|メール", "email"), (r"mobile|cell|携帯", "mobile"), (r"tel|phone|fax|電話|連絡先", "tel"), (r"zip|postal|post_?code|郵便", "zip"),
    (r"wareki|和暦", "wareki"), (r"birth|dob|生年月日|誕生", "birth"), (r"(^|_)age$|年齢", "age"), (r"sex|gender|性別", "sex"),
    (r"pref|都道府県", "pref"), (r"(^|_)city|市区町村", "city"), (r"addr|住所", "address"), (r"ward|病棟", "ward"), (r"診療科", "med_dept"),
    (r"dept|department|section|部署|所属", "dept"), (r"position|job|役職|職種", "job"),
    (r"price|amount|total|cost|fee|金額|価格|料金|単価|合計", "price"), (r"qty|quantity|count|num$|数量|個数|件数", "int(1..20)"),
    (r"password|passwd|token|secret|hash|パスワード", "dummyhash"), (r"uuid|guid", "uuid"), (r"url|link|website|サイト", "url"),
    (r"^(is|has|can)_|_?flag$|enabled|active|deleted|フラグ|有無", "bool"), (r"_at$|datetime|timestamp|日時", "datetime"), (r"date|_on$|日付|日$", "date"), (r"time|時刻|時間", "time"),
    (r"item|product|goods|商品|品名|備品", "item"), (r"title|subject|件名|表題|タイトル", "title"), (r"memo|note|comment|remark|body|content|description|detail|text|備考|メモ|内容|本文|詳細|説明", "memo"),
    (r"login|account|user_?id$|user_?name$|ユーザー", "login"), (r"_name$|^name$|氏名|名前|患者|担当者|職員名|利用者", "name"), (r"code|no$|number|番号|コード|^id$", "id"),
]


class Fail(Exception):
    pass


def table(s):
    return [tuple(x.split(":")) for x in s.split()]


SEI, MEI_M, MEI_F = table(SEI), table(MEI_M), table(MEI_F)


def wareki(d, short=False):
    for name, key, start in ERAS:
        if d >= start:
            y = d.year - start.year + 1
            return "%s%d.%d.%d" % (key, y, d.month, d.day) if short else "%s%s年%d月%d日" % (name, "元" if y == 1 else y, d.month, d.day)
    return d.isoformat()


class Row:
    """1行ぶんの架空の人物。氏名・カナ・性別・メール・住所などが互いに食い違わないようにする"""

    def __init__(self, rnd, no, today, mark=""):
        self.r, self.no, self.today = rnd, no, today
        self.female = rnd.random() < 0.5
        self.sei, self.mei = rnd.choice(SEI), rnd.choice(MEI_F if self.female else MEI_M)
        self.mark = mark
        self.pref, self.city = rnd.choice(CITY)
        days = int(rnd.triangular(0, 95, 55) * 365.25)
        self.birth = today - dt.timedelta(days=days)

    def make(self, kind, arg=""):
        r, no = self.r, self.no
        f = getattr(self, "k_" + kind, None)
        if f:
            return f(arg)
        simple = {"dept": DEPT, "job": JOB, "ward": WARD, "med_dept": MED_DEPT, "item": ITEM, "title": TITLE}
        if kind in simple:
            return r.choice(simple[kind])
        raise Fail("対応していない種類です: %s（--types で一覧を出せます）" % kind)

    def k_id(self, a): return str(self.no).zfill(int(a or 5))
    def k_seq(self, a): return self.no
    def k_name(self, a): return self.sei[0] + (a or " ") + self.mei[0] + self.mark
    def k_sei(self, a): return self.sei[0]
    def k_mei(self, a): return self.mei[0] + self.mark
    def k_kana(self, a): return self.sei[1] + (a or " ") + self.mei[1]
    def k_sei_kana(self, a): return self.sei[1]
    def k_mei_kana(self, a): return self.mei[1]
    def k_hira(self, a): return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in self.k_kana(a))
    def k_halfkana(self, a): return "".join(unicodedata.normalize("NFD", c) for c in self.k_kana(a)).translate(HALF)
    def k_sex(self, a): return (a.split("|") if a else ["男", "女"])[self.female]
    def k_birth(self, a): return self.birth.strftime(a) if a else self.birth.isoformat()
    def k_wareki(self, a): return wareki(self.birth, a == "short")
    def k_age(self, a): return self.today.year - self.birth.year - ((self.today.month, self.today.day) < (self.birth.month, self.birth.day))
    def k_login(self, a): return "%s.%s%d" % (self.sei[2], self.mei[2], self.no)
    def k_email(self, a): return "%s@%s" % (self.k_login(""), a or "example.com")            # 実在しないことが決まっているドメイン
    # ふつうは割り当てられない 0000 局の番号だけを使い、本物の電話番号と重なりにくくする
    def k_mobile(self, a): return "0%d0-0000-%04d" % (self.r.choice([7, 8, 9]), self.r.randrange(10000))
    def k_tel(self, a): return "0%d-0000-%04d" % (self.r.choice([3, 6]), self.r.randrange(10000))
    def k_zip(self, a): return "000-%04d" % self.r.randrange(10000)
    def k_pref(self, a): return self.pref
    def k_city(self, a): return self.city
    def k_address(self, a):
        b = self.r.choice(BUILD)
        return "%s%s%s%d-%d-%d%s" % (self.pref, self.city, self.r.choice(TOWN), self.r.randint(1, 9), self.r.randint(1, 30), self.r.randint(1, 20), " " + b.format(self.r.randint(1, 9) * 100 + self.r.randint(1, 12) if "F" not in b else self.r.randint(2, 9)) if b else "")
    def k_company(self, a):
        n = self.r.choice(CORP) + self.r.choice(BIZ)
        return "株式会社" + n if self.r.random() < 0.6 else n + self.r.choice(["株式会社", "有限会社", "合同会社"])
    def k_price(self, a):
        lo, hi = span(a, 100, 50000)
        return self.r.randint(lo // 10, hi // 10) * 10
    def k_int(self, a): return self.r.randint(*span(a, 0, 100))
    def k_float(self, a):
        lo, hi = (float(x) for x in a.split("..")) if a else (0.0, 100.0)
        return round(self.r.uniform(lo, hi), 1)
    def k_bool(self, a): return self.r.randint(0, 1)
    def k_choice(self, a):
        if not a:
            raise Fail("choice は choice(受付|完了) のように候補を書いてください")
        return self.r.choice(a.split("|"))
    def k_const(self, a): return a
    def _day(self, a):
        lo, hi = (a.split("..") + [""])[:2] if a else ("", "")
        try:
            lo = dt.date.fromisoformat(lo) if lo else self.today - dt.timedelta(days=730)
            hi = dt.date.fromisoformat(hi) if hi else self.today
        except ValueError:
            raise Fail("日付の範囲は date(2026-01-01..2026-12-31) のように書いてください: " + a)
        if hi < lo:
            raise Fail("日付の範囲が逆です: " + a)
        return lo + dt.timedelta(days=self.r.randint(0, (hi - lo).days))
    def k_date(self, a): return self._day(a).isoformat()
    def k_time(self, a): return "%02d:%02d" % (self.r.randint(8, 18), self.r.choice(range(0, 60, 5)))
    def k_datetime(self, a): return "%s %s:%02d" % (self._day(a).isoformat(), self.k_time(""), self.r.randrange(60))
    def k_memo(self, a): return "".join(self.r.sample(MEMO, self.r.randint(1, 3)))
    def k_url(self, a): return "https://example.com/%s/%d" % (self.sei[2], self.no)
    def k_uuid(self, a): return str(uuid.UUID(int=self.r.getrandbits(128), version=4))
    def k_dummyhash(self, a): return "DUMMY-%032x" % self.r.getrandbits(128)          # どのパスワードとも一致しない値
    def k_null(self, a): return None


HALF = {ord(f): h for f, h in zip("ァアィイゥウェエォオカキクケコサシスセソタチッツテトナニヌネノハヒフヘホマミムメモャヤュユョヨラリルレロワヲンー\u3099\u309a", "ｧｱｨｲｩｳｪｴｫｵｶｷｸｹｺｻｼｽｾｿﾀﾁｯﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓｬﾔｭﾕｮﾖﾗﾘﾙﾚﾛﾜｦﾝｰﾞﾟ")}
TYPES = [("id(桁)", "0埋めの連番"), ("seq", "連番（数値）"), ("name / sei / mei", "氏名 / 姓 / 名"), ("kana / sei_kana / mei_kana / hira / halfkana", "フリガナ"), ("sex(男|女)", "性別"), ("birth / wareki / wareki(short) / age", "生年月日 / 和暦 / 年齢"),
         ("mobile / tel / zip", "携帯 / 固定電話 / 郵便番号（0000 局・000 番台）"), ("address / pref / city", "住所"), ("email / login / url", "メール / ログイン名 / URL"), ("company / dept / job", "会社 / 部署 / 役職"), ("ward / med_dept", "病棟 / 診療科"),
         ("item / title / memo", "品名 / 件名 / 文章"), ("int(1..100) / float(0..1) / price", "数値"), ("date(2026-01-01..2026-12-31) / datetime / time", "日付・時刻"), ("choice(A|B|C) / const(値) / bool / null", "候補から選ぶ / 固定値 / 0か1 / 空"), ("uuid / dummyhash", "UUID / どのパスワードとも一致しない値")]


def span(a, lo, hi):
    if not a:
        return lo, hi
    m = re.match(r"^(-?\d+)\.\.(-?\d+)$", a)
    if not m or int(m.group(1)) > int(m.group(2)):
        raise Fail("範囲は int(1..100) のように書いてください: " + a)
    return int(m.group(1)), int(m.group(2))


def guess(name):
    for pat, kind in GUESS:
        if re.search(pat, name, re.I):
            return kind
    return None


def split_kind(s):
    m = re.match(r"^(\w+)(?:\((.*)\))?$", s.strip())
    if not m:
        raise Fail("種類の書き方を読めません: " + s)
    return m.group(1), m.group(2) or ""


def parse_columns(text):
    out = []
    for part in re.findall(r"(?:[^,(]|\([^)]*\))+", text):
        name, _, kind = part.strip().partition(":")
        kind = kind or guess(name)
        if not kind:
            raise Fail("「%s」の種類がわかりません。「%s:memo」のように指定してください" % (name, name))
        out.append((name,) + split_kind(kind))
    if len({c[0] for c in out}) != len(out):
        raise Fail("同じ列名が2回あります")
    return out


# ---------------------------------------------------------------- DB
def q(n):
    return '"%s"' % n.replace('"', '""')


def read_schema(con):
    tabs = {}
    for name, sql in con.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid").fetchall():
        if re.match(r"(?i)\s*create\s+virtual", sql or ""):
            continue
        cols = [{"name": c[1], "type": (c[2] or "").upper(), "notnull": bool(c[3]), "default": c[4], "pk": c[5]} for c in con.execute("PRAGMA table_info(%s)" % q(name))]
        fks = {}
        for f in con.execute("PRAGMA foreign_key_list(%s)" % q(name)).fetchall():
            fks[f[3].lower()] = (f[2], f[4])
        uniq = set()
        for ix in con.execute("PRAGMA index_list(%s)" % q(name)).fetchall():
            if ix[2]:
                c = [x[2] for x in con.execute("PRAGMA index_info(%s)" % q(ix[1]))]
                if len(c) == 1 and c[0]:
                    uniq.add(c[0].lower())
        checks = {}
        for m in re.finditer(r"(?i)check\s*\(\s*[\"`\[]?(\w+)[\"`\]]?\s+in\s*\(([^)]*)\)", sql or ""):
            checks[m.group(1).lower()] = [x.strip().strip("'\"") for x in m.group(2).split(",")]
        tabs[name] = {"cols": cols, "fks": fks, "uniq": uniq, "checks": checks}
    return tabs


def order(tabs, names):
    """外部キーの参照先を先に作る"""
    done, out = set(), []
    low = {t.lower(): t for t in tabs}
    def go(t, path):
        if t in done or t in path:
            return
        for ref, _ in tabs[t]["fks"].values():
            r = low.get(ref.lower())
            if r and r != t:
                go(r, path + [t])
        done.add(t)
        if t in names:
            out.append(t)
    for t in names:
        go(t, [])
    return out


def kind_for(col, t, override):
    """列の種類を決める。(種類, 引数) か、入れない場合は None"""
    n, ty = col["name"], col["type"]
    if n.lower() in override:
        return split_kind(override[n.lower()])
    if n.lower() in t["fks"]:
        return "fk", ""
    if col["pk"] and ty == "INTEGER" and sum(1 for c in t["cols"] if c["pk"]) == 1:
        return None                                    # 自動で付く番号
    if n.lower() in t["checks"]:
        return "choice", "|".join(t["checks"][n.lower()])
    g = guess(n)
    k, a = split_kind(g) if g else ("", "")
    numeric = {"id": "seq", "price": "price", "age": "age", "bool": "bool", "int": "int", "seq": "seq"}
    if re.search("INT|BOOL", ty):
        if k in numeric:
            return numeric[k], a if k == "int" else ""
        return ("bool", "") if "BOOL" in ty else ("int", "0..100")
    if re.search("REAL|FLOA|DOUB|NUMERIC|DECIMAL", ty):
        return (k, a) if k in ("price", "age", "int") else ("float", "")
    if "BLOB" in ty:
        return ("null", "") if not col["notnull"] else ("const", "")
    if "DATETIME" in ty or "TIMESTAMP" in ty:
        return "datetime", ""
    if ty.startswith("DATE"):
        return ("birth" if k == "birth" else "date"), ""
    if ty.startswith("TIME"):
        return "time", ""
    if k:
        return k, a
    if col["default"] is not None:
        return None
    return "memo", ""


def fill_db(con, tabs, names, n, rnd, today, mark, override):
    """表ごとに行を作って入れる。呼び出し側で取り消せるよう、確定はしない"""
    made = {}
    for name in order(tabs, names):
        t = tabs[name]
        ov = {k.split(".", 1)[-1].lower(): v for k, v in override.items() if "." not in k or k.split(".", 1)[0].lower() == name.lower()}
        plan = [(c, kind_for(c, t, ov)) for c in t["cols"]]
        plan = [(c, k) for c, k in plan if k]
        refs = {}
        for c, k in plan:
            if k[0] == "fk":
                ref, col = t["fks"][c["name"].lower()]
                if not col:
                    pk = [x["name"] for x in tabs.get(next((x for x in tabs if x.lower() == ref.lower()), ""), {"cols": []})["cols"] if x["pk"]]
                    col = pk[0] if pk else "rowid"
                try:
                    refs[c["name"]] = [r[0] for r in con.execute("SELECT %s FROM %s LIMIT 10000" % (q(col), q(ref)))]
                except sqlite3.OperationalError:
                    raise Fail("%s.%s の参照先（%s）がありません" % (name, c["name"], ref))
        start = con.execute("SELECT count(*) FROM %s" % q(name)).fetchone()[0]
        rows, tries = [], 0
        while len(rows) < n:
            row = Row(rnd, start + len(rows) + 1 + tries, today, mark)
            vals = []
            for c, (k, a) in plan:
                if k == "fk":
                    pool = refs[c["name"]]
                    if not pool and c["notnull"] and tabs[name]["fks"][c["name"].lower()][0].lower() != name.lower():
                        raise Fail("%s.%s の参照先が空です。先に参照先の表を作るか、--table に加えてください" % (name, c["name"]))
                    v = rnd.choice(pool) if pool else None
                m = re.search(r"CHAR\w*\s*\((\d+)\)", c["type"])
                if k != "fk":
                    if k == "id" and m and not a:       # 切り詰めると同じ番号だらけになるため、桁数を合わせる
                        a = str(min(5, int(m.group(1))))
                    v = row.make(k, a)
                if m and isinstance(v, str):
                    v = v[:int(m.group(1))]
                vals.append(v)
            sql = "INSERT INTO %s (%s) VALUES (%s)" % (q(name), ",".join(q(c["name"]) for c, _ in plan), ",".join("?" * len(plan))) if plan else "INSERT INTO %s DEFAULT VALUES" % q(name)
            try:
                con.execute(sql, vals)
                rows.append(vals)
            except sqlite3.IntegrityError as e:
                tries += 1                              # 重複などは別の値でやり直す
                if tries > n * 5 + 50:
                    raise Fail("%s に入れられる値を作れませんでした（%s）。--set 列名=種類 で指定してください" % (name, e))
        made[name] = ([c["name"] for c, _ in plan], ["%s%s" % (k, "(%s)" % a if a else "") for _, (k, a) in plan], rows)
    return made


# ---------------------------------------------------------------- 出力
def show(head, rows, limit=5):
    w = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
    def cut(v):
        s, out = "" if v is None else str(v).replace("\n", " "), ""
        for c in s:
            if w(out + c) > 22:
                return out + "…"
            out += c
        return out
    data = [head] + [[cut(v) for v in r] for r in rows[:limit]]
    ws = [max(w(r[i]) for r in data) for i in range(len(head))]
    for k, r in enumerate(data):
        print("  " + "  ".join(v + " " * (ws[i] - w(v)) for i, v in enumerate(r)).rstrip())
        if not k:
            print("  " + "  ".join("-" * x for x in ws))


def dump(fmt, head, rows, name):
    if fmt == "json":
        return json.dumps([dict(zip(head, r)) for r in rows], ensure_ascii=False, indent=2) + "\n"
    if fmt == "sql":
        lit = lambda v: "NULL" if v is None else str(v) if isinstance(v, (int, float)) else "'%s'" % str(v).replace("'", "''")
        return "".join("INSERT INTO %s (%s) VALUES (%s);\n" % (q(name), ", ".join(q(h) for h in head), ", ".join(lit(v) for v in r)) for r in rows)
    f = io.StringIO()
    w = csv.writer(f, delimiter="\t" if fmt == "tsv" else ",", lineterminator="\r\n")
    w.writerow(head)
    w.writerows([["" if v is None else v for v in r] for r in rows])
    return f.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="samplegen", description="日本語のダミーデータを作ります")
    ap.add_argument("--preset", choices=sorted(PRESETS), help="用意された型を使う")
    ap.add_argument("--columns", metavar="列:種類,…", help="列を自分で決める。種類を省くと列名から推測する")
    ap.add_argument("--db", metavar="FILE", help="SQLite の DB。テーブル定義を見て作る")
    ap.add_argument("--table", action="append", metavar="名前", help="--db の対象の表（既定: 空の表すべて）")
    ap.add_argument("--set", action="append", default=[], metavar="列=種類", help="--db の列の種類を指定する（例: status=choice(受付|完了)、表.列=種類 も可）")
    ap.add_argument("--write", action="store_true", help="--db に実際に入れる（付けなければ見本を表示するだけ）")
    ap.add_argument("--append", action="store_true", help="すでにデータのある表にも追加する")
    ap.add_argument("-n", "--rows", type=int, default=10, help="行数（既定 10）")
    ap.add_argument("-o", "--output", help="書き出すファイル（.csv .tsv .json .sql）")
    ap.add_argument("--format", choices=("csv", "tsv", "json", "sql"), help="形式（既定: 出力ファイルの拡張子）")
    ap.add_argument("--encoding", default="utf-8-sig", help="CSV の文字コード（既定 utf-8-sig。Shift_JIS なら cp932）")
    ap.add_argument("--name", default="sample", help="SQL にしたときの表の名前")
    ap.add_argument("--seed", type=int, help="同じ番号なら毎回同じデータになる")
    ap.add_argument("--today", help="「今日」とみなす日（例: 2026-12-23）。--seed と合わせると、完全に同じ結果になる")
    ap.add_argument("--mark", nargs="?", const="（見本）", default="", metavar="文字", help="名前の後ろに「（見本）」を付ける")
    ap.add_argument("--types", action="store_true", help="使える種類の一覧を出す")
    ap.add_argument("--version", action="version", version="samplegen " + __version__)
    a = ap.parse_args(argv)
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    if a.types:
        for k, v in TYPES:
            print("  %-52s %s" % (k, v))
        return 0
    if sum(map(bool, (a.preset, a.columns, a.db))) != 1:
        ap.error("--preset、--columns、--db のどれか1つを指定してください")
    try:
        return run(a)
    except Fail as e:
        print("[ NG ] %s" % e, file=sys.stderr)
        return 1
    except (sqlite3.Error, OSError) as e:
        print("[ NG ] %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1


def run(a):
    if not 1 <= a.rows <= 1000000:
        raise Fail("行数は 1〜1000000 で指定してください")
    try:
        today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    except ValueError:
        raise Fail("--today は 2026-12-23 の形で指定してください")
    rnd = random.Random(a.seed)
    if a.db:
        return run_db(a, rnd, today)
    cols = parse_columns(a.columns or PRESETS[a.preset])
    head, rows = [c[0] for c in cols], []
    for i in range(1, a.rows + 1):
        r = Row(rnd, i, today, a.mark)
        rows.append([r.make(k, x) for _, k, x in cols])
    fmt = a.format or (Path(a.output).suffix.lstrip(".").lower() if a.output else "")
    if a.output and fmt not in ("csv", "tsv", "json", "sql"):
        raise Fail("出力ファイルの拡張子は .csv .tsv .json .sql にするか、--format で指定してください")
    if not fmt:
        show(head, rows, a.rows if a.rows <= 20 else 10)
        print("\nファイルにするときは -o sample.csv を付けてください。")
        return 0
    text = dump(fmt, head, rows, a.name)
    if not a.output:
        sys.stdout.write(text)
        return 0
    try:
        data = text.encode(a.encoding if fmt in ("csv", "tsv") else "utf-8")
    except LookupError:
        raise Fail("知らない文字コードです: " + a.encoding)
    Path(a.output).write_bytes(data)
    print("[ OK ] %d 行を書き出しました: %s\n" % (len(rows), a.output))
    show(head, rows, 3)
    return 0


def run_db(a, rnd, today):
    p = Path(a.db)
    if not p.is_file():
        raise Fail("DB がありません: %s" % p)
    con = sqlite3.connect(p.resolve().as_uri() + "?mode=rw", uri=True, timeout=10, isolation_level=None)
    try:
        con.execute("PRAGMA foreign_keys=ON")
        tabs = read_schema(con)
        low = {t.lower(): t for t in tabs}
        names = []
        for t in a.table or []:
            if t.lower() not in low:
                raise Fail("表がありません: %s（ある表: %s）" % (t, "、".join(tabs) or "なし"))
            names.append(low[t.lower()])
        count = {t: con.execute("SELECT count(*) FROM %s" % q(t)).fetchone()[0] for t in tabs}
        if names:
            full = [t for t in names if count[t]]
            if full and not a.append:
                raise Fail("すでにデータがあります: %s\n  本番の DB ではないか確認し、追加してよければ --append を付けてください" % "、".join("%s（%d 件）" % (t, count[t]) for t in full))
        else:
            names = [t for t in tabs if not count[t] or a.append]
            for t in tabs:
                if t not in names:
                    print("[情報] %s には %d 件のデータがあるため、触りません" % (t, count[t]))
        if not names:
            raise Fail("対象になる空の表がありません")
        override = {}
        for s in a.set:
            k, _, v = s.partition("=")
            if not v:
                raise Fail("--set は 列=種類 の形で指定してください: " + s)
            if not any(c["name"].lower() == k.split(".")[-1].lower() for t in names for c in tabs[t]["cols"]):
                raise Fail("--set の列が見つかりません: " + k)
            override[k] = v
        con.execute("BEGIN IMMEDIATE")
        try:
            made = fill_db(con, tabs, names, a.rows, rnd, today, a.mark, override)
        except BaseException:
            con.execute("ROLLBACK")
            raise
        con.execute("COMMIT" if a.write else "ROLLBACK")      # 見本表示のときは、作ってみた上で取り消す
    finally:
        con.close()
    for t, (head, kinds, rows) in made.items():
        print("■ %s（%d 行）" % (t, len(rows)))
        print("  " + "、".join("%s=%s" % x for x in zip(head, kinds)))
        if head:
            show(head, rows, 3)
        print("")
    print("[ OK ] DB に入れました: %s" % p if a.write else "まだ入れていません。この内容でよければ --write を付けてください。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
