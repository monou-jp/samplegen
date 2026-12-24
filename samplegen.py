#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""samplegen - テーブル定義から、日本語のダミーデータを作るツール

使い方:
    python3 samplegen.py --preset patients -n 20 -o patients.csv      用意された型で CSV を作る
    python3 samplegen.py --columns "番号:id,氏名:name,生年月日:birth"   列を自分で決める
    python3 samplegen.py --db app.db                                  SQLite の空の表を見て、作る内容を表示する
    python3 samplegen.py --db app.db -n 50 --write                    実際に DB へ入れる
    python3 samplegen.py --schema schema.sql -n 50 -o seed.sql        CREATE TABLE 文から INSERT 文を作る

出てくる人・会社・住所・電話番号は、すべて機械的に組み合わせた架空のものです。
"""
import argparse
import codecs
import csv
import datetime as dt
import io
import itertools
import json
import os
import random
import re
import sqlite3
import sys
import unicodedata
import uuid
from pathlib import Path

__version__ = "1.1.0"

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
    "users": "利用者ID:id(6),ログイン名:login,氏名:name,メール:email,パスワード:dummyhash,権限:choice(一般|一般|一般|管理者),有効:bool,登録日時:datetime",
    "products": "商品コード:id(6),商品名:item,単価:price(100..20000),在庫数:int(0..500),区分:choice(文具|日用品|衛生用品),登録日:date",
    "appointments": "予約番号:id(8),予約日:date(today..+60),時刻:time(09:00..17:00),患者名:name,フリガナ:kana,電話番号:mobile,診療科:med_dept,状態:choice(予約|来院|キャンセル),備考:memo?",
}

# 列名から種類を推測する。上から順に見て、最初に当たったもの
GUESS = [
    (r"(sei|last|family).*kana|セイ$|姓.*カナ", "sei_kana"), (r"(mei|first|given).*kana|メイ$|名.*カナ", "mei_kana"),
    (r"e?-?mail|メール", "email"), (r"mobile|(^|_)cell|携帯", "mobile"), (r"(^|_)(tel|fax)|phone|電話|連絡先", "tel"), (r"zip|postal|post_?code|郵便", "zip"),
    (r"(^|_)(code|no|number)$|_?(cd)$|番号$|コード$|^id$", "id"),
    (r"company|corp|client_name|会社|企業|法人名|取引先", "company"),
    (r"hiragana|ふりがな", "hira"), (r"kana|フリガナ|カナ", "kana"), (r"romaji|ローマ字", "romaji"),
    (r"^(last|family)_?name$|^sei$|^姓$|^氏$", "sei"), (r"^(first|given)_?name$|^mei$|^名$", "mei"),
    (r"wareki|和暦", "wareki"), (r"birth|dob|生年月日|誕生", "birth"), (r"(^|_)age$|年齢", "age"), (r"(^|_)(sex|gender)|性別", "sex"),
    (r"(^|_)pref(ecture)?($|_)|都道府県", "pref"), (r"(^|_)city|市区町村", "city"), (r"addr|住所", "address"), (r"(^|_)ward|病棟", "ward"), (r"診療科", "med_dept"),
    (r"dept|department|section|部署|所属", "dept"), (r"position|(^|_)job|役職|職種", "job"),
    (r"price|amount|total|cost|(^|_)fee|金額|価格|料金|単価|合計", "price"), (r"(^|_)(qty|quantity|count|cnt|num)($|_)|数量|個数|件数", "int(1..20)"),
    (r"password|passwd|token|secret|hash|パスワード", "dummyhash"), (r"uuid|guid", "uuid"), (r"url|link|website|サイト", "url"),
    (r"_at$|datetime|timestamp|日時", "datetime"), (r"^(is|has|can)_|_?flag$|enabled|active|deleted|フラグ|有無", "bool"),
    (r"(^|_)(date|day)($|_)|date$|_on$|日付|日$", "date"), (r"time|時刻|時間", "time"),
    (r"item|product|goods|商品|品名|備品", "item"), (r"title|subject|件名|表題|タイトル", "title"), (r"memo|note|comment|remark|body|content|description|detail|text|備考|メモ|内容|本文|詳細|説明", "memo"),
    (r"login|account|user_?id$|user_?name$|ユーザー", "login"), (r"_name$|^name$|氏名|名前|患者|担当者|職員名|利用者", "name"), (r"number|番号|コード", "id"),
]
# UNIQUE の列で、候補が少なく重なりやすい種類。末尾に番号を付けて重ならないようにする
SMALL = {"dept", "job", "ward", "med_dept", "item", "title", "memo", "pref", "city", "company"}
FORMATS = ("csv", "tsv", "json", "jsonl", "sql", "md")
FEMALE = {"女", "女性", "f", "female", "w", "woman", "2"}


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


def num(a, kind, cast=int):
    try:
        return cast(a)
    except ValueError:
        raise Fail("%s の指定を読めません: %s(%s)" % (kind, kind, a))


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
        r = self.r
        if "#" in kind:                                 # name#2 は、同じ行の「2人目」（担当者と患者など）
            kind, i = kind.split("#")
            if int(i) > 1:
                others = self.__dict__.setdefault("others", {})
                if i not in others:
                    others[i] = Row(r, self.no, self.today, self.mark)
                return others[i].make(kind, arg)
        f = getattr(self, "k_" + kind, None)
        if f:
            return f(arg)
        simple = {"dept": DEPT, "job": JOB, "ward": WARD, "med_dept": MED_DEPT, "item": ITEM, "title": TITLE}
        if kind in simple:
            return r.choice(simple[kind])
        raise Fail("対応していない種類です: %s（--types で一覧を出せます）" % kind)

    def k_id(self, a):
        w = num(a or 5, "id")
        if not 1 <= w <= 30:
            raise Fail("id の桁数は 1〜30 で指定してください: id(%s)" % a)
        return str(self.no).zfill(w)
    def k_seq(self, a): return self.no + (num(a, "seq") - 1 if a else 0)
    def k_name(self, a): return self.sei[0] + (a or " ") + self.mei[0] + self.mark
    def k_sei(self, a): return self.sei[0]
    def k_mei(self, a): return self.mei[0] + self.mark
    def k_kana(self, a): return self.sei[1] + (a or " ") + self.mei[1]
    def k_sei_kana(self, a): return self.sei[1]
    def k_mei_kana(self, a): return self.mei[1]
    def k_hira(self, a): return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in self.k_kana(a))
    def k_halfkana(self, a): return "".join(unicodedata.normalize("NFD", c) for c in self.k_kana(a)).translate(HALF)
    def k_romaji(self, a): return "%s%s%s" % (self.mei[2].capitalize(), a or " ", self.sei[2].capitalize())
    def k_sex(self, a):
        pair = a.split("|") if a else ["男", "女"]
        if len(pair) != 2:
            raise Fail("sex は sex(男|女) のように2つ書いてください: sex(%s)" % a)
        return pair[self.female]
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
        m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*\.\.\s*(-?\d+(?:\.\d+)?)\s*$", a) if a else None
        if a and (not m or float(m.group(1)) > float(m.group(2))):
            raise Fail("範囲は float(0..1) のように書いてください: " + a)
        lo, hi = (float(m.group(1)), float(m.group(2))) if m else (0.0, 100.0)
        return round(self.r.uniform(lo, hi), 1)
    def k_bool(self, a): return self.r.randint(0, 1)
    def k_choice(self, a):
        if not a:
            raise Fail("choice は choice(受付|完了) のように候補を書いてください")
        return self.r.choice(a.split("|"))
    def k_const(self, a): return a
    def _date(self, s, default):
        s = s.strip()
        if not s:
            return default
        if s == "today":
            return self.today
        m = re.match(r"^([+-]\d+)([dy]?)$", s)
        if m:
            d = int(m.group(1))
            return self.today + dt.timedelta(days=int(d * 365.25) if m.group(2) == "y" else d)
        return dt.date.fromisoformat(s)
    def _day(self, a):
        lo, hi = (a.split("..") + [""])[:2] if a else ("", "")
        try:
            lo = self._date(lo, self.today - dt.timedelta(days=730))
            hi = self._date(hi, self.today)
        except (ValueError, OverflowError):
            raise Fail("日付の範囲は date(2026-01-01..2026-12-31) や date(-30..+30) のように書いてください: " + a)
        if hi < lo:
            raise Fail("日付の範囲が逆です: " + a)
        return lo + dt.timedelta(days=self.r.randint(0, (hi - lo).days))
    def k_date(self, a): return self._day(a).isoformat()
    def k_time(self, a):
        if not a:
            return "%02d:%02d" % (self.r.randint(8, 18), self.r.choice(range(0, 60, 5)))
        m = re.match(r"^(\d{1,2}):(\d{2})\.\.(\d{1,2}):(\d{2})$", a.strip())
        lo, hi = (int(m.group(1)) * 60 + int(m.group(2)), int(m.group(3)) * 60 + int(m.group(4))) if m else (0, -1)
        if not m or hi < lo or hi >= 24 * 60:
            raise Fail("時刻の範囲は time(09:00..17:30) のように書いてください: " + a)
        t = lo + 5 * self.r.randint(0, (hi - lo) // 5)
        return "%02d:%02d" % divmod(t, 60)
    def k_datetime(self, a): return "%s %s:%02d" % (self._day(a).isoformat(), self.k_time(""), self.r.randrange(60))
    def k_memo(self, a): return "".join(self.r.sample(MEMO, self.r.randint(1, 3)))
    def k_url(self, a): return "https://example.com/%s/%d" % (self.sei[2], self.no)
    def k_uuid(self, a): return str(uuid.UUID(int=self.r.getrandbits(128), version=4))
    def k_dummyhash(self, a): return "DUMMY-%032x" % self.r.getrandbits(128)          # どのパスワードとも一致しない値
    def k_null(self, a): return None


HALF = {ord(f): h for f, h in zip("ァアィイゥウェエォオカキクケコサシスセソタチッツテトナニヌネノハヒフヘホマミムメモャヤュユョヨラリルレロワヲンー\u3099\u309a", "ｧｱｨｲｩｳｪｴｫｵｶｷｸｹｺｻｼｽｾｿﾀﾁｯﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓｬﾔｭﾕｮﾖﾗﾘﾙﾚﾛﾜｦﾝｰﾞﾟ")}
TYPES = [("id(桁) / seq(開始)", "0埋めの連番 / 連番（数値）"), ("name / sei / mei / romaji", "氏名 / 姓 / 名 / ローマ字（Taro Sato）"), ("kana / sei_kana / mei_kana / hira / halfkana", "フリガナ"), ("sex(男|女)", "性別"), ("birth / wareki / wareki(short) / age", "生年月日 / 和暦 / 年齢"),
         ("mobile / tel / zip", "携帯 / 固定電話 / 郵便番号（0000 局・000 番台）"), ("address / pref / city", "住所"), ("email / login / url", "メール / ログイン名 / URL"), ("company / dept / job", "会社 / 部署 / 役職"), ("ward / med_dept", "病棟 / 診療科"),
         ("item / title / memo", "品名 / 件名 / 文章"), ("int(1..100) / float(0..1) / price(100..5000)", "数値"), ("date(2026-01-01..2026-12-31) / date(-30..+30) / datetime", "日付・日時（today、±日数、±年数y も使える）"), ("time / time(09:00..17:30)", "時刻（5分刻み）"),
         ("choice(A|B|C) / const(値) / bool / null", "候補から選ぶ / 固定値 / 0か1 / 空"), ("uuid / dummyhash", "UUID / どのパスワードとも一致しない値"), ("種類#2（例: name#2 / email#2）", "同じ行の別の人（担当者と顧客など）"), ("種類の後ろに ?（例: memo?）", "ときどき空にする（割合は --empty）")]


def span(a, lo, hi):
    if not a:
        return lo, hi
    m = re.match(r"^\s*(-?\d+)\s*\.\.\s*(-?\d+)\s*$", a)
    if not m or int(m.group(1)) > int(m.group(2)):
        raise Fail("範囲は int(1..100) のように書いてください: " + a)
    return int(m.group(1)), int(m.group(2))


def guess(name):
    for pat, kind in GUESS:
        if re.search(pat, name, re.I):
            return kind
    return None


def split_kind(s):
    m = re.match(r"^(\w+(?:#\d{1,2})?)(?:\((.*)\))?$", s.strip(), re.S)
    if not m:
        raise Fail("種類の書き方を読めません: " + s)
    return m.group(1), m.group(2) or ""


def read_columns(text):
    """--columns の値。@ファイル名 なら、ファイルから読む（1行に1列、# で始まる行は飛ばす）"""
    if not text.startswith("@"):
        return text
    p = Path(text[1:])
    if not p.is_file():
        raise Fail("列の定義ファイルがありません: %s" % p)
    lines = [x.strip() for x in p.read_text(encoding="utf-8-sig").splitlines()]
    return ",".join(x for x in lines if x and not x.startswith("#"))


def parse_columns(text):
    """'名前:種類(引数)?,…' を [(名前, 種類, 引数, ときどき空にするか)] にする"""
    out = []
    for part in re.findall(r"(?:[^,(]|\([^)]*\))+", text):
        part = part.strip()
        if not part:
            continue
        opt = part.endswith("?")
        name, _, kind = part.rstrip("?").partition(":")
        name, kind = name.strip(), kind.strip()
        if not name:
            raise Fail("列名がありません: " + part)
        kind = kind or guess(name)
        if not kind:
            raise Fail("「%s」の種類がわかりません。「%s:memo」のように指定してください" % (name, name))
        out.append((name,) + split_kind(kind) + (opt,))
    if not out:
        raise Fail("列がありません")
    if len({c[0] for c in out}) != len(out):
        raise Fail("同じ列名が2回あります")
    return out


# ---------------------------------------------------------------- DB
def q(n):
    return '"%s"' % n.replace('"', '""')


def read_schema(con):
    hidden = set()
    try:                                                # SQLite 3.37 以降: 全文検索などの裏の表を見分けられる
        hidden = {r[1] for r in con.execute("PRAGMA table_list") if r[0] == "main" and r[2] in ("shadow", "virtual")}
    except sqlite3.DatabaseError:
        pass
    found = con.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY rowid").fetchall()
    virt = [n for n, s in found if re.match(r"(?i)\s*create\s+virtual", s or "")]
    tabs = {}
    for name, sql in found:
        if name.lower().startswith("sqlite_") or name in hidden or name in virt or any(name.startswith(v + "_") for v in virt):
            continue
        cols = [{"name": c[1], "type": (c[2] or "").upper(), "notnull": bool(c[3]), "default": c[4], "pk": c[5]} for c in con.execute("PRAGMA table_info(%s)" % q(name))]
        fks, fkg = {}, {}
        for f in con.execute("PRAGMA foreign_key_list(%s)" % q(name)).fetchall():
            g = fkg.setdefault(f[0], {"ref": f[2], "pairs": []})
            g["pairs"].append((f[3], f[4]))
            fks[f[3].lower()] = f[0]
        uniq = set()
        for ix in con.execute("PRAGMA index_list(%s)" % q(name)).fetchall():
            if ix[2]:
                c = [x[2] for x in con.execute("PRAGMA index_info(%s)" % q(ix[1]))]
                if len(c) == 1 and c[0]:
                    uniq.add(c[0].lower())
        checks, lower = {}, {c["name"].lower() for c in cols}
        for m in re.finditer(r"(?i)(\bnot\s+)?[\"`\[]?(\w+)[\"`\]]?\s+in\s*\(([^)]*)\)", sql or ""):
            if m.group(1) or m.group(2).lower() not in lower:
                continue
            vals = [x.group(1).replace("''", "'") if x.group(1) is not None else x.group(2) for x in re.finditer(r"'((?:[^']|'')*)'|(-?\d+(?:\.\d+)?)", m.group(3))]
            if vals:
                checks[m.group(2).lower()] = vals
        pks = [c for c in cols if c["pk"]]
        norowid = bool(re.search(r"(?i)without\s+rowid", (sql or "")[(sql or "").rfind(")"):]))
        auto = pks[0]["name"] if len(pks) == 1 and pks[0]["type"] == "INTEGER" and not norowid else None   # rowid の別名。自動で番号が付く
        tabs[name] = {"cols": cols, "fks": fks, "fkg": fkg, "uniq": uniq, "checks": checks, "auto": auto}
    return tabs


def order(tabs, names):
    """外部キーの参照先を先に作る"""
    done, out = set(), []
    low = {t.lower(): t for t in tabs}
    def go(t, path):
        if t in done or t in path:
            return
        for g in tabs[t]["fkg"].values():
            r = low.get(g["ref"].lower())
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
    ln = n.lower()
    if ln in override:
        k = split_kind(override[ln])
        if k[0] == "fk" and ln not in t["fks"]:
            raise Fail("%s は外部キーではないため fk にできません" % n)
        return k
    if ln in t["fks"]:
        return "fk", ""
    if n == t["auto"]:
        return None                                    # 自動で付く番号
    if ln in t["checks"]:
        vals = t["checks"][ln]
        if len(vals) == 2 and guess(n) == "sex":       # 性別の選択肢なら、氏名と合うように選ぶ
            return "sex", "|".join(vals[::-1] if vals[0].lower() in FEMALE else vals)
        return "choice", "|".join(vals)
    g = guess(n)
    k, a = split_kind(g) if g else ("", "")
    numeric = {"id": "seq", "price": "price", "age": "age", "bool": "bool", "int": "int", "seq": "seq"}
    if re.search("INT|BOOL", ty):
        if (col["pk"] or ln in t["uniq"]) and k not in ("id", "seq"):
            return "seq", ""                           # 重なってはいけない数値は連番にする
        if k in numeric:
            return numeric[k], a if k == "int" else ""
        return ("bool", "") if "BOOL" in ty else ("int", "0..100")
    if re.search("REAL|FLOA|DOUB|NUMERIC|DECIMAL", ty):
        return (k, a) if k in ("price", "age", "int") else ("float", "")
    if "BLOB" in ty:
        return ("null", "") if not col["notnull"] else ("const", "")
    if "UUID" in ty:
        return "uuid", ""
    if "JSON" in ty:
        return "const", "{}"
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


def fill_db(con, tabs, names, n, rnd, today, mark, override, empty=0.0, keep=3):
    """表ごとに行を作って入れる。呼び出し側で取り消せるよう、確定はしない。
    戻り値: {表: (列名, 種類, 先頭 keep 行, 入れた行数)}"""
    made, low = {}, {t.lower(): t for t in tabs}
    for name in order(tabs, names):
        t = tabs[name]
        ov = {k.split(".", 1)[-1].lower(): v for k, v in override.items() if "." not in k or k.split(".", 1)[0].lower() == name.lower()}
        plan = [(c, kind_for(c, t, ov)) for c in t["cols"]]
        plan = [(c, k) for c, k in plan if k]
        auto = t["auto"] if t["auto"] and all(c["name"] != t["auto"] for c, _ in plan) else None
        # 外部キーの候補。複数列のキーは、参照先の1行を組で選ぶ
        groups, pools = {}, {}
        for c, k in plan:
            fid = t["fks"].get(c["name"].lower())
            if k[0] != "fk" or fid in groups:
                continue
            g = t["fkg"][fid]
            ref = low.get(g["ref"].lower(), g["ref"])
            to = [b for _, b in g["pairs"]]
            if not all(to):
                pk = [x["name"] for x in sorted(tabs.get(ref, {"cols": []})["cols"], key=lambda x: x["pk"]) if x["pk"]]
                to = pk if len(pk) == len(to) else ["rowid"] if len(to) == 1 else None
                if not to:
                    raise Fail("%s.%s の参照先の列がわかりません" % (name, c["name"]))
            groups[fid] = (ref, to, [x.lower() for x, _ in g["pairs"]])
            try:
                pools[fid] = [tuple(r) for r in con.execute("SELECT %s FROM %s LIMIT 10000" % (",".join(q(x) for x in to), q(ref)))]
            except sqlite3.OperationalError:
                raise Fail("%s.%s の参照先（%s）がありません" % (name, c["name"], g["ref"]))
        head = ([auto] if auto else []) + [c["name"] for c, _ in plan]
        where = {h.lower(): i for i, h in enumerate(head)}
        sql = "INSERT INTO %s (%s) VALUES (%s)" % (q(name), ",".join(q(c["name"]) for c, _ in plan), ",".join("?" * len(plan))) if plan else "INSERT INTO %s DEFAULT VALUES" % q(name)
        start = con.execute("SELECT count(*) FROM %s" % q(name)).fetchone()[0]
        rows, done, tries = [], 0, 0
        while done < n:
            row = Row(rnd, start + done + 1 + tries, today, mark)
            pick, vals = {}, []
            for c, (k, a) in plan:
                lc = c["name"].lower()
                m = re.search(r"CHAR\w*\s*\((\d+)\)", c["type"])
                if k == "fk":
                    fid = t["fks"][lc]
                    if fid not in pick:
                        pool = pools[fid]
                        if not pool and c["notnull"] and groups[fid][0].lower() != name.lower():
                            raise Fail("%s.%s の参照先が空です。先に参照先の表を作るか、--table に加えてください" % (name, c["name"]))
                        pick[fid] = rnd.choice(pool) if pool else None
                    v = pick[fid][groups[fid][2].index(lc)] if pick[fid] else None
                else:
                    if k == "id" and m and not a:       # 切り詰めると同じ番号だらけになるため、桁数を合わせる
                        a = str(min(5, int(m.group(1))))
                    v = row.make(k, a)
                    if lc in t["uniq"] and k in SMALL and v is not None:
                        v = "%s%d" % (v, row.no)
                if m and isinstance(v, str):
                    v = v[:int(m.group(1))]
                if empty and not c["notnull"] and not c["pk"] and rnd.random() < empty:
                    v = None
                vals.append(v)
            try:
                cur = con.execute(sql, vals)
            except sqlite3.IntegrityError as e:
                tries += 1                              # 重複などは別の値でやり直す
                if tries > n * 5 + 50:
                    raise Fail("%s に入れられる値を作れませんでした（%s）。--set 列名=種類 で指定してください" % (name, e))
                continue
            done += 1
            full = ([cur.lastrowid] if auto else []) + vals
            if len(rows) < keep:
                rows.append(full)
            for fid, (ref, to, _) in groups.items():    # 自分の表を参照する列（親子など）は、入れた行も候補にする
                if ref.lower() == name.lower() and len(pools[fid]) < 10000:
                    tup = tuple(cur.lastrowid if x.lower() in ("rowid", (t["auto"] or "").lower()) else full[where[x.lower()]] if x.lower() in where else None for x in to)
                    if None not in tup:
                        pools[fid].append(tup)
        kinds = (["auto"] if auto else []) + ["%s%s" % (k, "(%s)" % a if a else "") for _, (k, a) in plan]
        made[name] = (head, kinds, rows, done)
    return made


# ---------------------------------------------------------------- CREATE TABLE 文を読む
def split_sql(text):
    """文ごとに分ける。文字列・コメント・$$ の中の ; では切らない"""
    out, buf, i, n = [], [], 0, len(text)
    while i < n:
        c = text[i]
        if c in "'\"`":
            j = i + 1
            while j < n:
                if text[j] == c:
                    if j + 1 < n and text[j + 1] == c:     # '' のように重ねた引用符
                        j += 2
                        continue
                    break
                j += 2 if text[j] == "\\" and c == "'" else 1
            buf.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("--", i) or (c == "#" and (i == 0 or text[i - 1] == "\n")):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            buf.append(" ")
        elif c == "$" and re.match(r"\$\w*\$", text[i:]):
            tag = re.match(r"\$\w*\$", text[i:]).group(0)
            j = text.find(tag, i + len(tag))
            j = n if j < 0 else j + len(tag)
            buf.append(text[i:j])
            i = j
        elif c == ";":
            out.append("".join(buf).strip())
            buf, i = [], i + 1
        else:
            buf.append(c)
            i += 1
    out.append("".join(buf).strip())
    return [s for s in out if s]


def split_top(body):
    """括弧と文字列の外にある , で分ける"""
    out, buf, depth, quote = [], [], 0, ""
    for c in body:
        if quote:
            if c == quote:
                quote = ""
        elif c in "'\"`":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == "," and depth == 0:
            out.append("".join(buf).strip())
            buf = []
            continue
        buf.append(c)
    out.append("".join(buf).strip())
    return [x for x in out if x]


def unq(name):
    return re.split(r"\.(?=[^.]*$)", name.strip())[-1].strip("`\"[]")


ID = r"(?:`[^`]+`|\"[^\"]+\"|\[[^\]]+\]|\w+)"
CLEAN = [  # MySQL・PostgreSQL の書き方を、SQLite が読める形に寄せる
    (r"::\s*[A-Za-z_]\w*(\s+(varying|precision))?(\s*\(\d+\))?(\[\])?", ""),
    (r"(?i)\bAUTO_?INCREMENT\b(\s*=\s*\d+)?", ""), (r"(?i)\b(UNSIGNED|ZEROFILL|VISIBLE|INVISIBLE)\b", ""),
    (r"(?i)\bCOMMENT\s+'(?:[^']|'')*'", ""), (r"(?i)\b(CHARACTER\s+SET|CHARSET)\s*=?\s*\w+", ""), (r"(?i)\bCOLLATE\s*=?\s*(\"[^\"]*\"|\w+)", ""),
    (r"(?i)\bON\s+UPDATE\s+(CURRENT_TIMESTAMP|NOW)\s*(\(\s*\d*\s*\))?", ""), (r"(?i)\bGENERATED\s+(ALWAYS|BY\s+DEFAULT)\s+AS\s+IDENTITY(\s*\([^)]*\))?", ""),
    (r"(?i)\b(BIG|SMALL)?SERIAL\b", "INTEGER"), (r"(?i)\s+with(out)?\s+time\s+zone\b", ""), (r"(?i)\b(\w+)\s*\[\]", r"\1"),
    (r"(?i)\bDEFAULT\s+(now|current_timestamp|localtimestamp)\s*\(\s*\d*\s*\)", "DEFAULT CURRENT_TIMESTAMP"),
    (r"(?i)\bDEFAULT\s+[A-Za-z_][\w.]*\s*\((?:[^()]|\([^()]*\))*\)", ""), (r"(?i)\bDEFAULT\s+b'([01])'", r"DEFAULT \1"),
    (r"(?i)\bUSING\s+(BTREE|HASH)\b", ""), (r"(?i)\bSET\s*\((?:'(?:[^']|'')*'\s*,?\s*)+\)", "TEXT"),
    (r"(?i)(REFERENCES\s+)%s\." % ID, r"\1"),
]


def any_array(p):
    """PostgreSQL の col = ANY (ARRAY['a', 'b']) を col IN ('a', 'b') にする。開いた括弧の数だけ閉じ括弧を取る"""
    while True:
        m = re.search(r"(?i)(?:\(\s*(%s)\s*\)|(%s))\s*=\s*ANY\s*((?:\(\s*)+)ARRAY\s*\[([^\]]*)\]" % (ID, ID), p)
        if not m:
            return p
        rest = p[m.end():]
        close = re.match(r"(?:\s*\)){%d}" % m.group(3).count("("), rest)
        if not close:
            return p
        p = p[:m.start()] + "%s IN (%s)" % (m.group(1) or m.group(2), m.group(4)) + rest[close.end():]


def clean_part(p):
    m = re.match(r"(?is)^(%s)\s+ENUM\s*\(((?:\s*'(?:[^']|'')*'\s*,?)+)\)(.*)$" % ID, p)
    if m:
        p = "%s TEXT CHECK(%s IN (%s))%s" % (m.group(1), m.group(1), m.group(2), m.group(3))
    for pat, rep in CLEAN:
        p = re.sub(pat, rep, p)
    return any_array(p).strip()


def clean_constraint(p):
    """表の制約（列の定義ではないもの）を SQLite の形にする。使わないものは None"""
    p = re.sub(r"(?is)^CONSTRAINT\s+%s\s+" % ID, "", p.strip())
    if re.match(r"(?i)(FULLTEXT\s+|SPATIAL\s+)?(KEY|INDEX)\b", p):
        return None
    m = re.match(r"(?is)UNIQUE\s+(?:KEY|INDEX)?\s*(?:%s\s*)?(\(.*\))" % ID, p)
    if m:
        p = "UNIQUE " + re.sub(r"\(\d+\)", "", m.group(1))
    return clean_part(p) if re.match(r"(?i)(PRIMARY\s+KEY|UNIQUE|FOREIGN\s+KEY|CHECK)\b", p) else False


def load_schema(path):
    """CREATE TABLE 文を、メモリ上の SQLite に作る"""
    p = Path(path)
    if not p.is_file():
        raise Fail("スキーマのファイルがありません: %s" % p)
    raw = p.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp932", errors="replace")
    stmts = split_sql(text)
    adds, creates, indexes = {}, [], []
    for s in stmts:
        m = re.match(r"(?is)ALTER\s+TABLE\s+(?:ONLY\s+)?(?:IF\s+EXISTS\s+)?(%s(?:\.%s)?)\s+(ADD\s+.*)$" % (ID, ID), s)
        if m:
            for part in re.split(r"(?i),\s*ADD\s+", m.group(2)[3:].strip()):
                c = clean_constraint(re.sub(r"(?i)^CONSTRAINT\s+%s\s+" % ID, "", part.strip()))
                if c:
                    adds.setdefault(unq(m.group(1)).lower(), []).append(c)
        elif re.match(r"(?is)CREATE\s+(?:TEMP\w*\s+|UNLOGGED\s+)?TABLE\b", s) and not re.search(r"(?is)\)\s*AS\s+SELECT\b|^[^(]*\bAS\s+SELECT\b", s):
            creates.append(s)
        elif re.match(r"(?is)CREATE\s+(?:UNIQUE\s+)?INDEX\b", s):
            indexes.append(s)
    if not creates:
        raise Fail("CREATE TABLE 文が見つかりません: %s" % p)
    con = sqlite3.connect(":memory:", isolation_level=None)
    for s in creates:
        m = re.match(r"(?is)CREATE\s+(?:TEMP\w*\s+|UNLOGGED\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(%s(?:\.%s)?)\s*\((.*)\)([^)]*)$" % (ID, ID), s)
        if not m:
            con.close()
            raise Fail("CREATE TABLE 文を読めません:\n  %s" % s[:200])
        name, parts = unq(m.group(1)), []
        for part in split_top(m.group(2)):
            c = clean_constraint(part)
            if c is False:
                parts.append(clean_part(part))
            elif c:
                parts.append(c)
        parts += adds.get(name.lower(), [])
        tail = " WITHOUT ROWID" if re.search(r"(?i)without\s+rowid", m.group(3)) else ""
        sql = "CREATE TABLE %s (\n  %s\n)%s" % (q(name), ",\n  ".join(parts), tail)
        try:
            con.execute(sql)
        except sqlite3.Error as e:
            con.close()
            raise Fail("CREATE TABLE 文を読めませんでした（%s）:\n%s" % (e, sql[:600]))
    for s in indexes:                                   # UNIQUE を知るために作る。読めないものは飛ばす
        s = re.sub(r"(?i)\bON\s+(?:ONLY\s+)?%s\." % ID, "ON ", s)
        s = re.sub(r"(?i)\bUSING\s+\w+\s*(?=\()", "", s)
        try:
            con.execute(re.sub(r"(?i)\b(CONCURRENTLY|IF\s+NOT\s+EXISTS)\b", "", s))
        except sqlite3.Error:
            pass
    return con


# ---------------------------------------------------------------- 出力
def show(head, rows, limit=5, file=None):
    w = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
    def cut(v):
        s, out = "" if v is None else str(v).replace("\n", " "), ""
        if w(s) <= 24:
            return s
        for c in s:                                     # 「…」は端末によって幅が変わるため、半角の ... にする
            if w(out + c) > 21:
                return out + "..."
            out += c
        return out
    data = [[cut(h) for h in head]] + [[cut(v) for v in r] for r in rows[:limit]]
    ws = [max(w(r[i]) for r in data) for i in range(len(head))]
    for k, r in enumerate(data):
        print("  " + "  ".join(v + " " * (ws[i] - w(v)) for i, v in enumerate(r)).rstrip(), file=file)
        if not k:
            print("  " + "  ".join("-" * x for x in ws), file=file)


def guard(v):
    """表計算ソフトで開いたときに数式として動かないよう、= + - @ で始まる文字列の前に ' を付ける"""
    if isinstance(v, str) and v and (v[0] in "=+@\t\r" or (v[0] == "-" and len(v) > 1 and not re.match(r"^-\d+(\.\d+)?$", v))):
        return "'" + v
    return v


def sql_lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, (int, float)):
        return repr(v)
    return "'%s'" % str(v).replace("'", "''")


def dump(fmt, head, rows, name, header=True, csv_guard=True, nl="\r\n"):
    """形式ごとの文字列を、少しずつ返す（行が多くてもメモリを使いすぎない）"""
    if fmt == "json":
        first = True
        yield "["
        for r in rows:
            yield ("\n  " if first else ",\n  ") + json.dumps(dict(zip(head, r)), ensure_ascii=False, indent=2).replace("\n", "\n  ")
            first = False
        yield "]\n" if first else "\n]\n"
    elif fmt == "jsonl":
        for r in rows:
            yield json.dumps(dict(zip(head, r)), ensure_ascii=False) + "\n"
    elif fmt == "sql":
        pre = "INSERT INTO %s (%s) VALUES (" % (q(name), ", ".join(q(h) for h in head))
        for r in rows:
            yield pre + ", ".join(sql_lit(v) for v in r) + ");\n"
    elif fmt == "md":
        cell = lambda v: "" if v is None else str(v).replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ")
        yield "| %s |\n|%s\n" % (" | ".join(cell(h) for h in head), "---|" * len(head))
        for r in rows:
            yield "| %s |\n" % " | ".join(cell(v) for v in r)
    else:
        f = io.StringIO()
        w = csv.writer(f, delimiter="\t" if fmt == "tsv" else ",", lineterminator=nl)
        if header:
            w.writerow(head)
        for r in rows:
            w.writerow(["" if v is None else guard(v) if csv_guard else v for v in r])
            if f.tell() > 1 << 16:
                yield f.getvalue()
                f.seek(0)
                f.truncate()
        yield f.getvalue()


def same_file(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def check_target(path, protect=()):
    """出力先が DB や入力のファイルなら止める（うっかり上書きして壊さないため）"""
    p = Path(path)
    if p.is_dir():
        raise Fail("出力先がフォルダーです: %s" % p)
    if p.exists():
        with open(p, "rb") as f:
            sqlite_file = f.read(16) == b"SQLite format 3\x00"
        if sqlite_file or any(same_file(p, x) for x in protect if x):
            raise Fail("DB や入力のファイルには上書きできません: %s" % p)
    return p


def write_out(path, enc, chunks, protect=()):
    """一時ファイルに書いてから置き換える。途中で失敗しても、元のファイルは壊さない"""
    p = check_target(path, protect)
    tmp = p.with_name("." + p.name + ".samplegen-tmp")
    try:
        with open(tmp, "w", encoding=enc, newline="") as f:
            for c in chunks:
                f.write(c)
        os.replace(str(tmp), str(p))
    except UnicodeEncodeError as e:
        raise Fail("文字コード %s では表せない文字があります: %s" % (enc, e.object[e.start:e.end]))
    finally:
        if tmp.exists():
            tmp.unlink()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="samplegen", description="テーブル定義から、日本語のダミーデータを作ります。出てくる人・会社・住所はすべて架空です。",
                                 epilog="例: samplegen --preset patients -n 100 -o patients.csv / samplegen --db app.db -n 50 --write / samplegen --schema schema.sql -o seed.sql")
    src = ap.add_argument_group("何から作るか（どれか1つ）")
    src.add_argument("--preset", choices=sorted(PRESETS), help="用意された型を使う")
    src.add_argument("--columns", metavar="列:種類,…", help="列を自分で決める。種類を省くと列名から推測する。@ファイル名 でファイルから読む")
    src.add_argument("--db", metavar="FILE", help="SQLite の DB。テーブル定義を見て作る")
    src.add_argument("--schema", metavar="FILE.sql", help="CREATE TABLE 文のファイル（SQLite・MySQL・PostgreSQL）。-o seed.sql で INSERT 文にする")
    dbo = ap.add_argument_group("--db / --schema のとき")
    dbo.add_argument("--table", action="append", metavar="名前", help="対象の表（既定: 空の表すべて）。何度でも指定できる")
    dbo.add_argument("--set", action="append", default=[], metavar="列=種類", help="列の種類を指定する（例: status=choice(受付|完了)、表.列=種類 も可）")
    dbo.add_argument("--write", action="store_true", help="--db に実際に入れる（付けなければ見本を表示するだけ）")
    dbo.add_argument("--append", action="store_true", help="すでにデータのある表にも追加する")
    out = ap.add_argument_group("出力")
    out.add_argument("-n", "--rows", type=int, default=10, help="行数（既定 10。--db では表ごとの行数）")
    out.add_argument("-o", "--output", metavar="FILE", help="書き出すファイル（.csv .tsv .json .jsonl .sql .md）")
    out.add_argument("--format", choices=FORMATS, help="形式（既定: 出力ファイルの拡張子）。-o なしで指定すると画面に出す")
    out.add_argument("--encoding", help="文字コード（既定: CSV・TSV は utf-8-sig、ほかは utf-8。Shift_JIS なら cp932）")
    out.add_argument("--name", default="sample", help="SQL にしたときの表の名前（--preset / --columns のとき）")
    out.add_argument("--no-header", action="store_true", help="CSV・TSV の見出し行を出さない")
    out.add_argument("--no-csv-guard", action="store_true", help="= + - @ で始まる値の前に ' を付けない（既定では、表計算ソフトの数式として動かないよう付ける）")
    gen = ap.add_argument_group("中身")
    gen.add_argument("--seed", type=int, help="同じ番号なら毎回同じデータになる")
    gen.add_argument("--today", help="「今日」とみなす日（例: 2026-12-23）。--seed と合わせると、完全に同じ結果になる")
    gen.add_argument("--mark", nargs="?", const="（見本）", default="", metavar="文字", help="名前の後ろに「（見本）」を付ける")
    gen.add_argument("--empty", type=float, metavar="%", help="空（NULL）にする割合。? を付けた列（既定 20）と、--db では NULL を許す列（既定 0）に効く")
    ap.add_argument("--types", action="store_true", help="使える種類と、用意された型の一覧を出す")
    ap.add_argument("--version", action="version", version="samplegen " + __version__)
    a = ap.parse_args(argv)
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    if a.types:
        print("種類:")
        for k, v in TYPES:
            pad = 58 - sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in k)
            print("  %s%s %s" % (k, " " * max(pad, 1), v))
        print("\n用意された型（--preset）:")
        for k in sorted(PRESETS):
            print("  %-14s %s" % (k, PRESETS[k]))
        return 0
    if sum(map(bool, (a.preset, a.columns, a.db, a.schema))) != 1:
        ap.error("--preset、--columns、--db、--schema のどれか1つを指定してください")
    if not (a.db or a.schema) and (a.table or a.set or a.write or a.append):
        ap.error("--table、--set、--write、--append は --db か --schema と一緒に使います")
    if a.schema and (a.write or a.append):
        ap.error("--schema では DB に入れません。-o seed.sql で INSERT 文にしてください")
    if a.empty is not None and not 0 <= a.empty <= 100:
        ap.error("--empty は 0〜100 で指定してください")
    try:
        return run(a)
    except Fail as e:
        print("[ NG ] %s" % e, file=sys.stderr)
        return 1
    except (sqlite3.Error, OSError) as e:
        print("[ NG ] %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n[中断] 止めました。DB は変わっていません。" if a.db else "\n[中断] 止めました。", file=sys.stderr)
        return 130


def out_format(a):
    fmt = a.format or (Path(a.output).suffix.lstrip(".").lower() if a.output else "")
    if a.output and fmt not in FORMATS:
        raise Fail("出力ファイルの拡張子は %s にするか、--format で指定してください" % " ".join("." + x for x in FORMATS))
    enc = a.encoding or ("utf-8-sig" if fmt in ("csv", "tsv") else "utf-8")
    if fmt in ("json", "jsonl") and a.encoding and codecs.lookup(a.encoding).name not in ("utf-8", "utf-8-sig"):
        raise Fail("JSON は UTF-8 で出します（--encoding は CSV・TSV・SQL・md で使えます）")
    if fmt in ("json", "jsonl"):
        enc = "utf-8"
    try:
        codecs.lookup(enc)
    except LookupError:
        raise Fail("知らない文字コードです: " + enc)
    return fmt, enc


def run(a):
    if not 1 <= a.rows <= 1000000:
        raise Fail("行数は 1〜1000000 で指定してください")
    try:
        today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    except ValueError:
        raise Fail("--today は 2026-12-23 の形で指定してください")
    fmt, enc = out_format(a)
    if a.output:
        check_target(a.output, (a.db, a.schema, a.columns[1:] if a.columns and a.columns.startswith("@") else None))
    rnd = random.Random(a.seed)
    if a.db or a.schema:
        return run_db(a, rnd, today, fmt, enc)
    cols = parse_columns(read_columns(a.columns) if a.columns else PRESETS[a.preset])
    probe = Row(random.Random(0), 1, today, a.mark)      # 書き始める前に、種類の書き間違いを見つける
    for _, k, x, _ in cols:
        probe.make(k, x)
    rate = (20.0 if a.empty is None else a.empty) / 100
    def rows():
        for i in range(1, a.rows + 1):
            r = Row(rnd, i, today, a.mark)
            vals = []
            for _, k, x, opt in cols:
                v = r.make(k, x)
                vals.append(None if opt and rnd.random() < rate else v)
            yield vals
    head = [c[0] for c in cols]
    if not fmt:
        show(head, list(itertools.islice(rows(), a.rows if a.rows <= 20 else 10)), 20)
        print("\nファイルにするときは -o sample.csv を付けてください。")
        return 0
    opts = dict(header=not a.no_header, csv_guard=not a.no_csv_guard)
    if not a.output:
        for chunk in dump(fmt, head, rows(), a.name, nl="\n", **opts):
            sys.stdout.write(chunk)
        return 0
    first = []
    def keep(it):
        for r in it:
            if len(first) < 3:
                first.append(r)
            yield r
    write_out(a.output, enc, dump(fmt, head, keep(rows()), a.name, **opts))
    print("[ OK ] %d 行を書き出しました: %s\n" % (a.rows, a.output))
    show(head, first, 3)
    return 0


def run_db(a, rnd, today, fmt, enc):
    if a.schema:
        con, label = load_schema(a.schema), a.schema
    else:
        p = Path(a.db)
        if not p.is_file():
            raise Fail("DB がありません: %s" % p)
        con, label = sqlite3.connect(p.resolve().as_uri() + "?mode=rw", uri=True, timeout=10, isolation_level=None), str(p)
    try:
        con.execute("PRAGMA foreign_keys=ON")
        tabs = read_schema(con)
        if not tabs:
            raise Fail("表がありません: %s" % label)
        low = {t.lower(): t for t in tabs}
        names = []
        for t in a.table or []:
            if t.lower() not in low:
                raise Fail("表がありません: %s（ある表: %s）" % (t, "、".join(tabs)))
            if low[t.lower()] not in names:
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
            raise Fail("対象になる空の表がありません。追加してよければ --append を付けてください")
        override = {}
        for s in a.set:
            k, _, v = s.partition("=")
            k, v = k.strip(), v.strip()
            if not k or not v:
                raise Fail("--set は 列=種類 の形で指定してください: " + s)
            tn, _, cn = k.rpartition(".")
            scope = [t for t in names if not tn or t.lower() == tn.lower()]
            if not any(c["name"].lower() == cn.lower() for t in scope for c in tabs[t]["cols"]):
                raise Fail("--set の列が、対象の表に見つかりません: " + k)
            split_kind(v)
            override[k] = v
        empty = (a.empty or 0) / 100
        keep = a.rows if fmt else 3
        con.execute("BEGIN IMMEDIATE")
        try:
            made = fill_db(con, tabs, names, a.rows, rnd, today, a.mark, override, empty, keep)
        except BaseException:
            con.execute("ROLLBACK")
            raise
        con.execute("COMMIT" if a.write else "ROLLBACK")      # 見本表示のときは、作ってみた上で取り消す
    finally:
        con.close()
    info = sys.stderr if fmt and not a.output else sys.stdout      # データを画面に出すときは、説明を混ぜない
    for t, (head, kinds, rows, done) in made.items():
        print("■ %s（%d 行）" % (t, done), file=info)
        print("  " + "、".join("%s=%s" % x for x in zip(head, kinds)), file=info)
        if head:
            show(head, rows, 3, info)
        print("", file=info)
    if fmt:
        if fmt == "sql":
            chunks = (c for t, (head, _, rows, _) in made.items() for c in dump("sql", head, rows, t))
        elif fmt == "json":
            chunks = iter([json.dumps({t: [dict(zip(h, r)) for r in rows] for t, (h, _, rows, _) in made.items()}, ensure_ascii=False, indent=2) + "\n"])
        elif len(made) == 1:
            t, (head, _, rows, _) = next(iter(made.items()))
            chunks = dump(fmt, head, rows, t, header=not a.no_header, csv_guard=not a.no_csv_guard, nl="\r\n" if a.output else "\n")
        else:
            raise Fail("複数の表は .sql か .json で出してください（--table で1つに絞れば、ほかの形式でも出せます）")
        if a.output:
            write_out(a.output, enc, chunks, (a.db, a.schema))
            print("[ OK ] 書き出しました: %s" % a.output, file=info)
        else:
            for c in chunks:
                sys.stdout.write(c)
    if a.write:
        print("[ OK ] DB に入れました: %s" % label, file=info)
    elif a.db:
        print("まだ入れていません。この内容でよければ --write を付けてください。", file=info)
    elif not fmt:
        print("ファイルにするときは -o seed.sql を付けてください。", file=info)
    return 0


if __name__ == "__main__":
    sys.exit(main())
