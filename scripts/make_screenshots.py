#!/usr/bin/env python3
"""docs/img のスクリーンショットを作り直す。

samplegen を実際に動かした出力を、ターミナル風の HTML にして、Chrome（または Edge / Chromium）の
headless モードで PNG にする。--seed と --today を固定しているので、何度作っても同じ中身になる。

    python scripts/make_screenshots.py            すべて作る
    python scripts/make_screenshots.py db ogp     名前を指定して作る（preset columns db schema file ogp）
    CHROME=/path/to/chrome python scripts/make_screenshots.py
"""
import html
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img"
WORK = Path(__file__).resolve().parent / ".shots"
FIX = ["--seed", "7", "--today", "2026-12-23"]

DEMO_DB = """
create table staff(id integer primary key, staff_no varchar(5) unique, name text not null, kana text, dept text, joined_date date);
create table reports(id integer primary key, staff_id integer not null references staff(id), title text,
                     status text check(status in ('下書き','提出','確認済')), created_at datetime);
"""
SHOP_SQL = """-- MySQL の CREATE TABLE 文
CREATE TABLE `members` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `member_no` varchar(8) NOT NULL,
  `name` varchar(50) NOT NULL,
  `gender` enum('男','女') DEFAULT NULL,
  `pref` varchar(10) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_member_no` (`member_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE `orders` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `member_id` int unsigned NOT NULL,
  `amount` int NOT NULL,
  `status` enum('受付','発送済','完了') NOT NULL,
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_member` FOREIGN KEY (`member_id`) REFERENCES `members` (`id`)
) ENGINE=InnoDB;
"""

# 名前: [(画面に見せるコマンド, 実際に渡す引数), ...]
SHOTS = {
    "preset": [("samplegen --preset patients -n 8", ["--preset", "patients", "-n", "8"])],
    "columns": [('samplegen --columns "会社:company,担当:name,和暦:wareki,区分:choice(新規|継続)" -n 6',
                 ["--columns", "会社:company,担当:name,和暦:wareki,区分:choice(新規|継続)", "-n", "6"])],
    "db": [("samplegen --db app.db -n 50", ["--db", "app.db", "-n", "50"])],
    "schema": [("samplegen --schema shop.sql -n 100 -o seed.sql", ["--schema", "shop.sql", "-n", "100", "-o", "seed.sql"])],
    "file": [("samplegen --preset staff -n 1000 -o staff.csv", ["--preset", "staff", "-n", "1000", "-o", "staff.csv"])],
}

CSS = """
*{box-sizing:border-box}html,body{margin:0;background:transparent}
.win{margin:0;border-radius:14px;overflow:hidden;background:#16222c;box-shadow:0 0 0 1px #2c3e4c}
.bar{height:44px;background:#22313d;display:flex;align-items:center;gap:9px;padding:0 18px;color:#93a6b4;font:15px/1 "Segoe UI","Noto Sans JP",sans-serif}
.bar i{width:13px;height:13px;border-radius:50%;background:#46596a;display:inline-block}.bar span{margin-left:14px}
pre{margin:0;padding:22px 26px 26px;color:#dfe8ee;font:17px/28px "BIZ UDGothic","Noto Sans Mono CJK JP","Osaka-Mono",monospace;white-space:pre}
.p{color:#6fd39a;font-weight:700}.c{color:#fff;font-weight:700}.ok{color:#6fd39a}.h{color:#8fc8ff}.dim{color:#7f93a2}
"""


def find_chrome():
    cands = [os.environ.get("CHROME"), shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser"), shutil.which("chrome"),
             r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for c in cands:
        if c and Path(c).exists():
            return c
    sys.exit("Chrome が見つかりません。環境変数 CHROME で場所を指定してください")


def run(args, work):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "samplegen.py")] + [a.format(work=work) for a in args] + FIX,
                       capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(work))
    if r.returncode:
        sys.exit(r.stderr)
    return (r.stdout + r.stderr).replace(str(work) + os.sep, "").replace(str(work).replace("\\", "/") + "/", "").rstrip("\n")


def color(line):
    e = html.escape(line)
    if line.startswith("[ OK ]"):
        return '<span class="ok">%s</span>' % e
    if line.startswith("■"):
        return '<span class="h">%s</span>' % e
    if line.strip() and set(line.strip()) <= set("- "):
        return '<span class="dim">%s</span>' % e
    return e


def width(s):
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def shoot(name, steps, work, chrome):
    lines = []
    for shown, args in steps:
        lines.append('<span class="p">$</span> <span class="c">%s</span>' % html.escape(shown))
        lines.append("")
        lines += [color(x) for x in run(args, work).splitlines()]
    plain = [html.unescape(__import__("re").sub("<[^>]+>", "", x)) for x in lines]
    w = max(760, min(1500, 52 + 9 * max(width(x) for x in plain) + 4))   # 17px の等幅フォントで半角 8.5px
    h = 44 + 22 + 26 + 28 * len(lines) + 4
    page = WORK / (name + ".html")
    page.write_text('<!doctype html><meta charset="utf-8"><style>%s</style><div class="win"><div class="bar"><i></i><i></i><i></i><span>samplegen</span></div><pre>%s</pre></div>'
                    % (CSS, "\n".join(lines)), encoding="utf-8")
    png = OUT / (name + ".png")
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2", "--default-background-color=00000000",
                    "--window-size=%d,%d" % (w, h), "--screenshot=%s" % png, page.as_uri()], check=True, capture_output=True)
    print("[ OK ] %s（%dx%d）" % (png.relative_to(ROOT), w, h))


def ogp(chrome):
    """SNS で共有したときの画像（1200x630）。元は scripts/ogp.html"""
    png = OUT / "ogp.png"
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,630", "--screenshot=%s" % png,
                    (Path(__file__).resolve().parent / "ogp.html").as_uri()], check=True, capture_output=True)
    print("[ OK ] %s" % png.relative_to(ROOT))


def main():
    chrome = find_chrome()
    WORK.mkdir(exist_ok=True)
    names = sys.argv[1:] or list(SHOTS) + ["ogp"]
    unknown = [n for n in names if n not in SHOTS and n != "ogp"]
    if unknown:
        sys.exit("知らない名前です: %s（%s ogp）" % (" ".join(unknown), " ".join(SHOTS)))
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        with closing(sqlite3.connect(str(work / "app.db"))) as c:
            c.executescript(DEMO_DB)
        (work / "shop.sql").write_text(SHOP_SQL, encoding="utf-8")
        for n in names:
            if n == "ogp":
                ogp(chrome)
            else:
                shoot(n, SHOTS[n], work, chrome)


if __name__ == "__main__":
    main()
