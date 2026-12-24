import csv
import datetime as dt
import io
import json
import random
import re
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import samplegen as S  # noqa: E402

TODAY = dt.date(2026, 12, 23)


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)

    def tearDown(self):
        self.t.cleanup()

    def go(self, *args):
        """samplegen を呼び、(終了コード, stdout, stderr) を返す"""
        o, e = io.StringIO(), io.StringIO()
        with redirect_stdout(o), redirect_stderr(e):
            try:
                code = S.main([str(x) for x in args])
            except SystemExit as x:
                code = x.code
        return code, o.getvalue(), e.getvalue()

    def make_db(self, sql):
        p = self.d / "a.db"
        with closing(sqlite3.connect(str(p))) as c:
            c.executescript(sql)
            c.commit()
        return p

    def query(self, p, sql):
        with closing(sqlite3.connect(str(p))) as c:
            return c.execute(sql).fetchall()


class Columns(Base):
    def test_presets_and_formats(self):
        for p in S.PRESETS:
            for f in S.FORMATS:
                code, o, e = self.go("--preset", p, "-n", 30, "-o", self.d / (p + "." + f))
                self.assertEqual(code, 0, e)
        self.assertEqual(len(json.loads((self.d / "staff.json").read_text(encoding="utf-8"))), 30)
        self.assertEqual(len((self.d / "staff.jsonl").read_text(encoding="utf-8").splitlines()), 30)
        self.assertEqual(len((self.d / "staff.md").read_text(encoding="utf-8").splitlines()), 32)
        with closing(sqlite3.connect(":memory:")) as con:
            con.execute("create table sample(%s)" % ",".join('"%s"' % c[0] for c in S.parse_columns(S.PRESETS["orders"])))
            con.executescript((self.d / "orders.sql").read_text(encoding="utf-8"))
            self.assertEqual(con.execute("select count(*) from sample").fetchone()[0], 30)

    def test_cp932(self):
        self.assertEqual(self.go("--preset", "patients", "--encoding", "cp932", "-n", 2000, "-o", self.d / "s.csv")[0], 0)
        self.assertTrue((self.d / "s.csv").read_bytes().decode("cp932").startswith("患者番号"))

    def test_unencodable_keeps_old_file(self):
        out = self.d / "s.csv"
        out.write_text("元のまま", encoding="utf-8")
        code, _, e = self.go("--columns", "x:const(😀)", "--encoding", "cp932", "-o", out)
        self.assertEqual(code, 1)
        self.assertIn("表せない文字", e)
        self.assertEqual(out.read_text(encoding="utf-8"), "元のまま")
        self.assertEqual([x.name for x in self.d.iterdir()], ["s.csv"])

    def test_same_person(self):
        kana = {s[0]: s[1] for s in S.SEI}
        for i in range(500):
            r = S.Row(random.Random(i), i, TODAY)
            name, k = r.k_name(""), r.k_kana("")
            self.assertEqual(kana[name.split()[0]], k.split()[0])
            self.assertTrue(r.k_address("").startswith(r.k_pref("") + r.k_city("")))
            self.assertIn("-0000-", r.k_mobile(""))
            self.assertTrue(0 <= r.k_age("") <= 95)
            self.assertTrue(re.fullmatch(r"[ぁ-ゖー ]+", r.k_hira("")))
            self.assertTrue(re.fullmatch(r"[ｦ-ﾟ ]+", r.k_halfkana("")), r.k_halfkana(""))
            self.assertTrue(re.fullmatch(r"[A-Z][a-z]+ [A-Z][a-z]+", r.k_romaji("")))
        self.assertEqual({m[0] for m in S.MEI_M} & {m[0] for m in S.MEI_F}, set())

    def test_seed(self):
        a = ["--preset", "patients", "--seed", 5, "--today", "2026-12-23", "--format", "csv"]
        self.assertEqual(self.go(*a), self.go(*a))
        self.assertNotEqual(self.go(*a)[1], self.go(*a[:3], 6, *a[4:])[1])

    def test_wareki(self):
        days = ((2019, 4, 30), (2019, 5, 1), (1989, 1, 7), (1989, 1, 8))
        self.assertEqual([S.wareki(dt.date(*d)) for d in days], ["平成31年4月30日", "令和元年5月1日", "昭和64年1月7日", "平成元年1月8日"])
        self.assertEqual(S.wareki(dt.date(2019, 5, 1), True), "R1.5.1")

    def test_columns(self):
        code, o, e = self.go("--columns", "x:choice(甲|乙),y:int(3..3),氏名,d:date(2026-01-01..2026-01-01)", "--format", "csv", "-n", 5, "--mark")
        rows = list(csv.DictReader(io.StringIO(o)))
        self.assertEqual(len(rows), 5)
        for x in rows:
            self.assertIn(x["x"], "甲乙")
            self.assertEqual(x["y"], "3")
            self.assertTrue(x["氏名"].endswith("（見本）"))
            self.assertEqual(x["d"], "2026-01-01")

    def test_bad_kinds_are_errors_not_tracebacks(self):
        for bad in ("x:nai", "x:int(9..1)", "zzz", "a:name,a:kana", "x:date(b)", "x:sex(男)", "x:float(a..b)", "x:id(abc)",
                    "x:time(25:00..26:00)", "x:time(9時)", "x:date(+5..-5)", ":id", "x:choice"):
            code, _, e = self.go("--columns", bad)
            self.assertEqual(code, 1, bad)
            self.assertIn("[ NG ]", e, bad)
            self.assertNotIn("Traceback", e, bad)

    def test_stdout_line_endings(self):
        o = io.StringIO(newline=None)
        with redirect_stdout(o):
            S.main(["--preset", "staff", "-n", "3", "--format", "csv"])
        self.assertNotIn("\r", o.getvalue())

    def test_relative_dates_and_time_range(self):
        code, o, _ = self.go("--columns", "d:date(-7..+7),t:time(09:00..09:30),y:date(-1y..today)", "--today", "2026-12-23", "--format", "jsonl", "-n", 200)
        for line in o.splitlines():
            r = json.loads(line)
            self.assertTrue("2026-12-16" <= r["d"] <= "2026-12-30")
            self.assertIn(r["t"], {"09:00", "09:05", "09:10", "09:15", "09:20", "09:25", "09:30"})
            self.assertTrue("2025-12-22" <= r["y"] <= "2026-12-23")

    def test_optional_and_empty(self):
        rows = [json.loads(x) for x in self.go("--columns", "a:name?,b:name", "--format", "jsonl", "-n", 400, "--seed", 1)[1].splitlines()]
        nulls = sum(r["a"] is None for r in rows)
        self.assertTrue(40 < nulls < 130, nulls)
        self.assertTrue(all(r["b"] for r in rows))
        rows = [json.loads(x) for x in self.go("--columns", "a:name?", "--format", "jsonl", "-n", 50, "--empty", 100)[1].splitlines()]
        self.assertTrue(all(r["a"] is None for r in rows))

    def test_second_person(self):
        rows = [json.loads(x) for x in self.go("--columns", "患者:name,医師:name#2,医師メール:email#2", "--format", "jsonl", "-n", 200, "--seed", 3)[1].splitlines()]
        self.assertTrue(sum(r["患者"] != r["医師"] for r in rows) > 190)
        for r in rows:
            self.assertTrue(r["医師メール"].startswith({s[0]: s[2] for s in S.SEI}[r["医師"].split()[0]]))

    def test_columns_file(self):
        f = self.d / "cols.txt"
        f.write_text("# コメント\n番号:id\n\n氏名\n状態:choice(A|B)\n", encoding="utf-8")
        code, o, _ = self.go("--columns", "@%s" % f, "--format", "csv", "-n", 2)
        self.assertEqual(code, 0)
        self.assertTrue(o.startswith("番号,氏名,状態\n"))
        self.assertEqual(self.go("--columns", "@" + str(self.d / "nai.txt"))[0], 1)
        self.assertEqual(self.go("--columns", "@examples/columns.txt".replace("examples", str(ROOT / "examples")), "-n", 3)[0], 0)

    def test_csv_guard(self):
        cols = "a:const(=1+2),b:const(-5),c:const(@x),d:const(-x),e:int(-9..-1)"
        r = next(csv.reader(io.StringIO(self.go("--columns", cols, "--format", "csv", "--no-header", "-n", 1)[1])))
        self.assertEqual(r[:4], ["'=1+2", "-5", "'@x", "'-x"])
        self.assertTrue(r[4].startswith("-"))
        r = next(csv.reader(io.StringIO(self.go("--columns", cols, "--format", "csv", "--no-header", "--no-csv-guard", "-n", 1)[1])))
        self.assertEqual(r[0], "=1+2")

    def test_guess(self):
        expect = {"account": "login", "deleted_at": "datetime", "cancelled_at": "datetime", "hotel_name": "name", "preference": None,
                  "forward": None, "updated_by": None, "product_code": "id", "customer_no": "id", "zip_code": "zip", "phone_number": "tel",
                  "item_count": "int(1..20)", "is_deleted": "bool", "prefecture": "pref", "start_date": "date", "email_address": "email"}
        for name, kind in expect.items():
            self.assertEqual(S.guess(name), kind, name)

    def test_types_and_arg_errors(self):
        code, o, _ = self.go("--types")
        self.assertEqual(code, 0)
        self.assertIn("appointments", o)
        self.assertEqual(self.go("--preset", "staff", "--write")[0], 2)
        self.assertEqual(self.go("--preset", "staff", "--columns", "a:id")[0], 2)
        self.assertEqual(self.go("--preset", "staff", "-o", self.d / "x.txt")[0], 1)
        self.assertEqual(self.go("--preset", "staff", "-n", 0)[0], 1)


class Database(Base):
    SCHEMA = """create table orders(id integer primary key, staff_id integer not null references staff(id), parent_id integer references orders(id),
                    status text check(status in ('受付','完了')), code varchar(3) unique, amount integer);
                create table staff(id integer primary key, name text not null, email text unique, created_at datetime, memo text);
                create table filled(x text); insert into filled values('本物');"""

    def count(self, p, t):
        return self.query(p, "select count(*) from " + t)[0][0]

    def test_db(self):
        p = self.make_db(self.SCHEMA)
        code, o, e = self.go("--db", p, "-n", 20)
        self.assertEqual(code, 0, e)
        self.assertIn("--write", o)
        self.assertEqual((self.count(p, "staff"), self.count(p, "orders")), (0, 0))
        code, o, e = self.go("--db", p, "-n", 20, "--write")
        self.assertEqual(code, 0, e)
        self.assertEqual((self.count(p, "staff"), self.count(p, "orders"), self.count(p, "filled")), (20, 20, 1))
        self.assertEqual(self.query(p, "pragma foreign_key_check"), [])
        self.assertEqual({r[0] for r in self.query(p, "select status from orders")} - {"受付", "完了"}, set())
        self.assertGreater(self.count(p, "orders where parent_id is not null"), 0)          # 自分の表を参照する列にも入る
        self.assertEqual(self.go("--db", p, "--table", "staff", "--write")[0], 1)            # データのある表は守る
        self.assertEqual(self.go("--db", p, "--table", "staff", "--write", "--append", "--set", "memo=const(固定)", "-n", 3)[0], 0)
        self.assertEqual(self.count(p, "staff"), 23)
        self.assertEqual(self.count(p, "staff where memo='固定'"), 3)

    def test_db_rolls_back(self):
        p = self.make_db(self.SCHEMA + "create table zz(a text check(length(a)>999));")
        code, _, e = self.go("--db", p, "--write")
        self.assertEqual(code, 1)
        self.assertEqual(self.count(p, "staff"), 0)
        self.assertEqual(self.go("--db", self.d / "nai.db")[0], 1)
        self.assertFalse((self.d / "nai.db").exists())

    def test_set_errors(self):
        p = self.make_db(self.SCHEMA)
        for s in ("nai=name", "staff.nai=name", "memo", "memo=fk", "memo=???"):
            code, _, e = self.go("--db", p, "--table", "staff", "--set", s)
            self.assertEqual(code, 1, s)
            self.assertNotIn("Traceback", e)
        self.assertEqual(self.go("--db", p, "--table", "staff", "--set", "staff.memo=const(x)")[0], 0)

    def test_hard_schemas(self):
        p = self.make_db("""
            create table people(id integer primary key, name text, sex text check (sex in ('女','男')), kana text);
            create table pair(a integer, b integer, label text unique, primary key(a, b)) without rowid;
            create table child(id integer primary key, a integer not null, b integer not null, foreign key(a, b) references pair(a, b));
            create table num(n integer unique not null, dept text unique);
            create virtual table docs using fts5(body);""")
        before = self.query(p, "select * from docs_data")
        code, o, e = self.go("--db", p, "-n", 60, "--write", "--seed", 1)
        self.assertEqual(code, 0, e)
        self.assertNotIn("docs", o)                                                         # 全文検索の表と裏の表には触らない
        self.assertEqual(self.query(p, "select * from docs_data"), before)
        self.assertEqual(self.query(p, "pragma foreign_key_check"), [])
        self.assertEqual(self.count(p, "child c join pair p on c.a = p.a and c.b = p.b"), 60)
        self.assertEqual(self.count(p, "num"), 60)
        female = {m[0] for m in S.MEI_F}
        for name, sex in self.query(p, "select name, sex from people"):
            self.assertEqual(sex, "女" if name.split()[1] in female else "男", name)

    def test_db_to_file(self):
        p = self.make_db(self.SCHEMA)
        out = self.d / "seed.sql"
        self.assertEqual(self.go("--db", p, "-n", 5, "-o", out)[0], 0)
        self.assertEqual(self.count(p, "staff"), 0)
        with closing(sqlite3.connect(":memory:")) as c:
            c.executescript(self.SCHEMA.replace("insert into filled values('本物');", ""))
            c.execute("pragma foreign_keys=on")
            c.executescript(out.read_text(encoding="utf-8"))
            self.assertEqual(c.execute("select count(*) from orders").fetchone()[0], 5)
            self.assertEqual(c.execute("pragma foreign_key_check").fetchall(), [])
        self.assertEqual(self.go("--db", p, "-n", 5, "-o", self.d / "x.csv")[0], 1)            # 複数の表は CSV にできない
        self.assertEqual(self.go("--db", p, "-n", 5, "--table", "staff", "-o", self.d / "x.csv")[0], 0)
        code, o, e = self.go("--db", p, "-n", 2, "--table", "staff", "--format", "sql")
        self.assertTrue(o.startswith("INSERT INTO"), o)
        self.assertIn("■ staff", e)

    def test_never_overwrite_db(self):
        p = self.make_db(self.SCHEMA)
        before = p.read_bytes()
        self.assertEqual(self.go("--db", p, "--table", "staff", "--format", "csv", "-o", p)[0], 1)
        self.assertEqual(self.go("--preset", "staff", "--format", "csv", "-o", p)[0], 1)
        self.assertEqual(p.read_bytes(), before)


class Schema(Base):
    def load(self, sql_text):
        with closing(sqlite3.connect(":memory:")) as c:
            c.executescript(sql_text)
            return c.execute("select count(*) from sqlite_master").fetchone()[0]

    def test_examples(self):
        for name in ("clinic", "mysql", "postgres"):
            out = self.d / (name + ".sql")
            code, o, e = self.go("--schema", ROOT / "examples" / (name + ".sql"), "-n", 30, "-o", out, "--seed", 1)
            self.assertEqual(code, 0, e)
            con = S.load_schema(ROOT / "examples" / (name + ".sql"))
            try:
                con.execute("pragma foreign_keys=on")
                con.executescript(out.read_text(encoding="utf-8"))
                self.assertEqual(con.execute("pragma foreign_key_check").fetchall(), [])
            finally:
                con.close()

    def test_mysql_and_postgres_details(self):
        con = S.load_schema(ROOT / "examples" / "mysql.sql")
        try:
            tabs = S.read_schema(con)
        finally:
            con.close()
        self.assertEqual(tabs["customers"]["checks"]["rank"], ["A", "B", "C"])
        self.assertIn("customer_code", tabs["customers"]["uniq"])
        self.assertIn("customer_id", tabs["orders"]["fks"])
        con = S.load_schema(ROOT / "examples" / "postgres.sql")
        try:
            tabs = S.read_schema(con)
        finally:
            con.close()
        self.assertEqual(tabs["members"]["auto"], "id")
        self.assertEqual(tabs["members"]["checks"]["plan"], ["free", "standard", "premium"])
        self.assertIn("member_no", tabs["members"]["uniq"])
        self.assertIn("member_id", tabs["visits"]["fks"])

    def test_schema_errors(self):
        f = self.d / "s.sql"
        f.write_text("select 1;", encoding="utf-8")
        self.assertEqual(self.go("--schema", f)[0], 1)
        f.write_text("create table t(a int references);", encoding="utf-8")
        code, _, e = self.go("--schema", f)
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", e)
        self.assertEqual(self.go("--schema", f, "--write")[0], 2)

    def test_split_sql(self):
        s = S.split_sql("create table a(x text default ';'); -- ; \n /* ; */ create function f() as $$ select 1; $$; select 'it''s;'")
        self.assertEqual(len(s), 3)
        self.assertTrue(s[1].startswith("create function"))


if __name__ == "__main__":
    unittest.main()
