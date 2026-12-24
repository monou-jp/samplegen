-- samplegen の動作を試すための、小さな診療所アプリの表（SQLite）
--   sqlite3 clinic.db < examples/clinic.sql
--   python3 samplegen.py --db clinic.db -n 30            見本を表示する
--   python3 samplegen.py --db clinic.db -n 30 --write    実際に入れる

CREATE TABLE staff (
  id          INTEGER PRIMARY KEY,
  staff_no    VARCHAR(5) NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  kana        TEXT NOT NULL,
  dept        TEXT,
  email       TEXT UNIQUE,
  joined_date DATE
);

CREATE TABLE patients (
  id          INTEGER PRIMARY KEY,
  patient_no  VARCHAR(8) NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  kana        TEXT NOT NULL,
  sex         TEXT CHECK (sex IN ('男', '女')),
  birth_date  DATE,
  age         INTEGER,
  zip         TEXT,
  address     TEXT,
  mobile      TEXT,
  ward        TEXT,
  note        TEXT,
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE appointments (
  id          INTEGER PRIMARY KEY,
  patient_id  INTEGER NOT NULL REFERENCES patients(id),
  staff_id    INTEGER NOT NULL REFERENCES staff(id),
  visit_date  DATE NOT NULL,
  visit_time  TIME,
  status      TEXT NOT NULL CHECK (status IN ('予約', '来院', 'キャンセル')),
  memo        TEXT
);
