import csv, io, json, re, sqlite3, sys, tempfile, unittest, datetime as dt, random
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import samplegen as S
class T(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name)
    def tearDown(self): self.t.cleanup()
    def go(self, *a):
        o = io.StringIO()
        with redirect_stdout(o), redirect_stderr(o): c = S.main([str(x) for x in a])
        return c, o.getvalue()
    def test_presets_and_formats(self):
        for p in S.PRESETS:
            for f in ("csv", "tsv", "json", "sql"): c, o = self.go("--preset", p, "-n", 30, "-o", self.d / (p + "." + f)); self.assertEqual(c, 0, o)
        self.assertEqual(len(json.loads((self.d / "staff.json").read_text(encoding="utf-8"))), 30); con = sqlite3.connect(":memory:"); con.execute('create table sample(%s)' % ",".join('"%s"' % c[0] for c in S.parse_columns(S.PRESETS["orders"]))); con.executescript((self.d / "orders.sql").read_text(encoding="utf-8")); self.assertEqual(con.execute("select count(*) from sample").fetchone()[0], 30)
        self.assertEqual(self.go("--preset", "patients", "--encoding", "cp932", "-n", 2000, "-o", self.d / "s.csv")[0], 0); self.assertTrue((self.d / "s.csv").read_bytes().decode("cp932").startswith("患者番号"))
    def test_same_person(self):
        k = {s[0]: s[1] for s in S.SEI}
        for i in range(500):
            r = S.Row(random.Random(i), i, dt.date(2026, 12, 23)); n, y = r.k_name(""), r.k_kana(""); self.assertEqual(k[n.split()[0]], y.split()[0]); self.assertTrue(r.k_address("").startswith(r.k_pref("") + r.k_city(""))); self.assertIn("-0000-", r.k_mobile("")); a = r.k_age(""); self.assertTrue(0 <= a <= 95); self.assertTrue(re.fullmatch(r"[ぁ-ゖー ]+", r.k_hira(""))); self.assertTrue(re.fullmatch(r"[ｦ-ﾟ ]+", r.k_halfkana("")), r.k_halfkana(""))
        self.assertEqual({m[0] for m in S.MEI_M} & {m[0] for m in S.MEI_F}, set())
    def test_seed(self): a = ["--preset", "patients", "--seed", 5, "--today", "2026-12-23", "--format", "csv"]; self.assertEqual(self.go(*a), self.go(*a)); self.assertNotEqual(self.go(*a)[1], self.go(*a[:3], 6, *a[4:])[1])
    def test_wareki(self): self.assertEqual([S.wareki(dt.date(*d)) for d in ((2019, 4, 30), (2019, 5, 1), (1989, 1, 7), (1989, 1, 8))], ["平成31年4月30日", "令和元年5月1日", "昭和64年1月7日", "平成元年1月8日"])
    def test_columns(self):
        c, o = self.go("--columns", "x:choice(甲|乙),y:int(3..3),氏名,d:date(2026-01-01..2026-01-01)", "--format", "csv", "-n", 5, "--mark"); r = list(csv.DictReader(io.StringIO(o))); self.assertTrue(all(x["x"] in "甲乙" and x["y"] == "3" and x["氏名"].endswith("（見本）") and x["d"] == "2026-01-01" for x in r)); self.assertEqual(len(r), 5)
        for bad in ("x:nai", "x:int(9..1)", "zzz", "a:name,a:kana", "x:date(b)"): self.assertEqual(self.go("--columns", bad)[0], 1, bad)
    def db(self):
        p = self.d / "a.db"; c = sqlite3.connect(str(p)); c.executescript("""create table orders(id integer primary key, staff_id integer not null references staff(id), parent_id integer references orders(id), status text check(status in ('受付','完了')), code varchar(3) unique, amount integer);
        create table staff(id integer primary key, name text not null, email text unique, created_at datetime, memo text); create table filled(x text); insert into filled values('本物');"""); c.commit(); return p, c
    def test_db(self):
        p, c = self.db(); n = lambda t: c.execute("select count(*) from " + t).fetchone()[0]; code, o = self.go("--db", p, "-n", 20); self.assertEqual(code, 0, o); self.assertEqual((n("staff"), n("orders")), (0, 0))
        code, o = self.go("--db", p, "-n", 20, "--write"); self.assertEqual(code, 0, o); self.assertEqual((n("staff"), n("orders"), n("filled")), (20, 20, 1)); self.assertEqual(c.execute("pragma foreign_key_check").fetchall(), []); self.assertEqual({r[0] for r in c.execute("select status from orders")} - {"受付", "完了"}, set())
        self.assertEqual(self.go("--db", p, "--table", "staff", "--write")[0], 1); self.assertEqual(self.go("--db", p, "--table", "staff", "--write", "--append", "--set", "memo=const(固定)", "-n", 3)[0], 0); self.assertEqual(n("staff"), 23); self.assertEqual(n("staff where memo='固定'"), 3); c.close()
    def test_db_rolls_back(self):
        p, c = self.db(); c.execute("create table zz(a text check(length(a)>999))"); c.commit(); code, o = self.go("--db", p, "--write"); self.assertEqual(code, 1); self.assertEqual(c.execute("select count(*) from staff").fetchone()[0], 0); c.close(); self.assertEqual(self.go("--db", self.d / "nai.db")[0], 1); self.assertFalse((self.d / "nai.db").exists())
if __name__ == "__main__": unittest.main()
