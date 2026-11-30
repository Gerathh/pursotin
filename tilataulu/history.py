"""Persistent job transitions and isolated example inventory."""
import os
import sqlite3
import time
from contextlib import contextmanager

DAY = 86400
PROFILES = [
    ("1", "Säde", "Kide M2", "PLA", 340, "tulostaa"),
    ("2", "Havu", "Pihka Mini", "PETG", 65, "vapaa"),
    ("3", "Loimu", "Kajo Duo", "ASA", 480, "valmis"),
    ("4", "Usva", "Sumu Core", "PLA", 180, "hairio"),
]

def example_pickup(end, epoch, printer):
    day = (epoch - end) // DAY
    minutes = 3 + (day * 13 + int(printer) * 7) % 54
    return end + minutes * 60


@contextmanager
def connection():
    db = sqlite3.connect(os.environ.get("PURSOTIN_DB", "pursotin.sqlite3"), timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()

def initialize(now=None):
    now = int(time.time()) if now is None else now
    with connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS jobs(
            id INTEGER PRIMARY KEY, printer TEXT NOT NULL, file TEXT, start INTEGER,
            end INTEGER, result TEXT, picked INTEGER, sample INTEGER NOT NULL DEFAULT 0);
        CREATE UNIQUE INDEX IF NOT EXISTS active ON jobs(printer) WHERE end IS NULL;
        CREATE INDEX IF NOT EXISTS recent ON jobs(sample,end);
        CREATE TABLE IF NOT EXISTS inventory(
            printer TEXT PRIMARY KEY, name TEXT, model TEXT, material TEXT,
            grams INTEGER, state TEXT);
        CREATE TABLE IF NOT EXISTS example_fields(printer TEXT,field TEXT,value TEXT,PRIMARY KEY(printer,field));
        CREATE TABLE IF NOT EXISTS profiles(printer TEXT PRIMARY KEY, nimi TEXT, malli TEXT);
        CREATE TABLE IF NOT EXISTS faults(printer TEXT PRIMARY KEY, token TEXT NOT NULL,
            active INTEGER NOT NULL, acknowledged INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value INTEGER);
        """)
        db.executemany("INSERT OR IGNORE INTO example_fields VALUES(?,?,?)", [
            ("1","tiedosto","Anturikotelo.stl"), ("1","edistyminen","62"), ("1","jaljella","480"),
            ("1","omistaja","Opiskelija 04"), ("1","suutin","215"), ("1","alusta","60"),
            ("2","suutin","24"), ("2","alusta","23"), ("3","tiedosto","Sovitin.stl"),
            ("3","omistaja","Opiskelija 02"), ("4","tiedosto","Nuppi.stl")
        ])
        saved = db.execute("SELECT value FROM meta WHERE key='example_epoch'").fetchone()
        if saved:
            if db.execute("INSERT OR IGNORE INTO meta VALUES ('varied_pickups',1)").rowcount:
                rows = db.execute("""SELECT id,printer,end FROM jobs WHERE sample=1
                                     AND result='valmis' AND picked=end+900""").fetchall()
                db.executemany("UPDATE jobs SET picked=? WHERE id=?",
                               [(example_pickup(r["end"], saved[0], r["printer"]), r["id"]) for r in rows])
            return
        db.execute("INSERT INTO meta VALUES ('varied_pickups',1)")
        db.execute("INSERT INTO meta VALUES ('example_epoch',?)", (now,))
        db.executemany("INSERT INTO inventory VALUES (?,?,?,?,?,?)", PROFILES)
        for day in range(7):
            for i, profile in enumerate(PROFILES):
                if (day + i) % 4 == 3:
                    continue
                end = now - day * DAY - (i + 1) * 3600
                duration = (48 + i * 21 + day * 8) * 60
                failed = (day + i) % 5 == 0
                db.execute("INSERT INTO jobs(printer,file,start,end,result,picked,sample) VALUES(?,?,?,?,?,?,1)",
                           (profile[0], ["Kotelo.stl","Pidike.stl","Sovitin.stl","Nuppi.stl"][i],
                            end-duration, end, "hairio" if failed else "valmis",
                            None if failed else example_pickup(end, now, profile[0])))

def update_fault(printer, state):
    with connection() as db:
        if state == "hairio":
            db.execute("""INSERT INTO faults(printer,token,active) VALUES(?,hex(randomblob(16)),1)
                          ON CONFLICT(printer) DO UPDATE SET token=excluded.token,active=1,acknowledged=0
                          WHERE faults.active=0""", (printer,))
        else:
            db.execute("UPDATE faults SET active=0 WHERE printer=? AND active=1", (printer,))

def visible_faults():
    with connection() as db:
        return db.execute("SELECT * FROM faults WHERE active=1 OR acknowledged=0").fetchall()

def acknowledge_fault(printer, token):
    with connection() as db:
        return db.execute("UPDATE faults SET acknowledged=1 WHERE printer=? AND token=?",
                          (printer, token)).rowcount == 1

def record(printer, state, filename, now):
    with connection() as db:
        if state == "tulostaa":
            db.execute("INSERT OR IGNORE INTO jobs(printer,file,start) VALUES(?,?,?)", (printer, filename, now))
        else:
            result = state if state in ("valmis", "hairio") else "keskeytynyt"
            changed = db.execute("UPDATE jobs SET end=?,result=?,file=COALESCE(?,file) WHERE printer=? AND end IS NULL",
                                 (now, result, filename, printer)).rowcount
            if not changed and state == "vapaa":
                db.execute("""UPDATE jobs SET picked=? WHERE id=(
                    SELECT id FROM jobs WHERE printer=? AND sample=0 ORDER BY id DESC LIMIT 1)
                    AND result='valmis' AND picked IS NULL""", (now, printer))

def demo():
    with connection() as db:
        epoch = db.execute("SELECT value FROM meta WHERE key='example_epoch'").fetchone()[0]
        printers = {r["printer"]: dict(nimi=r["name"], malli=r["model"], filamentti=r["material"],
                    grammat=r["grams"], tila=r["state"], seen=epoch)
                    for r in db.execute("SELECT * FROM inventory")}
        for row in db.execute("SELECT * FROM example_fields"):
            printers[row["printer"]][row["field"]] = row["value"]
        for printer in printers.values():
            if "jaljella" in printer:
                printer["eta_updated"] = epoch
        return printers

def report(sample=False, printer=None):
    with connection() as db:
        end = db.execute("SELECT value FROM meta WHERE key='example_epoch'").fetchone()[0] if sample else int(time.time())
        args = [int(sample), end-7*DAY, end]
        where = "sample=? AND end BETWEEN ? AND ?"
        if printer:
            where += " AND printer=?"
            args.append(printer)
        rows = db.execute("SELECT printer,file,start,end,result,picked FROM jobs WHERE "+where+
                          " ORDER BY end DESC LIMIT 20", args)
        recent = [dict(row) for row in rows]
        totals = db.execute("""SELECT printer,count(*) jobs,sum(result='valmis') success,
            sum(result='hairio') failed,sum(end-max(start,?)) seconds FROM jobs WHERE """+
            where+" GROUP BY printer ORDER BY seconds DESC,printer", [end-7*DAY,*args])
        return dict(recent=recent, printers=[dict(row) for row in totals], end=end)

def save_profile(printer, field, value):
    if field not in ("nimi", "malli"):
        raise ValueError("Invalid profile field")
    with connection() as db:
        db.execute(f"INSERT INTO profiles(printer,{field}) VALUES(?,?) ON CONFLICT(printer) DO UPDATE SET {field}=excluded.{field}",
                   (printer,value))

def profile(printer):
    with connection() as db:
        row = db.execute("SELECT nimi,malli FROM profiles WHERE printer=?", (printer,)).fetchone()
        return {k:v for k,v in dict(row).items() if v} if row else {}
