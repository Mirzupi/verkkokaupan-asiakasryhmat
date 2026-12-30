"""Asiakastietojen laskennan testit pienellä käsin tarkistetulla aineistolla."""
from datetime import date
from pathlib import Path

import duckdb

KYSELY = (Path(__file__).parent.parent / "asiakasryhmat" / "asiakkaat.sql").read_text(encoding="utf-8")

RIVIT = [  # lasku, asiakas, tuote, päivä, määrä, hinta, tyyppi
    ("1", 1, "A", "2011-01-01", 10, 2, "myynti"),
    ("2", 1, "B", "2011-01-05", 5, 4, "myynti"),
    ("C3", 1, "B", "2011-01-06", -5, 4, "peruutus"),   # osto 2 peruttu kokonaan
    ("4", 1, "A", "2011-01-08", 1, 2, "myynti"),
    ("C5", 1, "A", "2011-01-09", -3, 2, "peruutus"),   # osapalautus: osto jää voimaan
    ("6", 1, "POST", "2011-01-09", 1, 9, "muu"),       # postikulu ei ole myyntiä
    ("7", 2, "A", "2011-01-02", 3, 2, "myynti"),
    ("C8", 2, "A", "2011-01-03", -3, 2, "peruutus"),   # kaikki peruttu: ei asiakas
    ("9", 1, "A", "2011-01-11", 1, 2, "myynti"),       # rajapäivä ei ole mukana
    ("10", None, "A", "2011-01-02", 1, 2, "myynti"),
]


def test_asiakkaan_luvut():
    con = duckdb.connect()
    con.execute("""CREATE TABLE rivit (rivi_id INTEGER, lasku_id VARCHAR, asiakas_id BIGINT,
        tuotekoodi VARCHAR, paiva DATE, myyntiaika TIMESTAMP, maara INTEGER,
        yksikkohinta DECIMAL(12,3), summa DECIMAL(14,2), rivityyppi VARCHAR)""")
    for i, (l, a, t, p, m, h, r) in enumerate(RIVIT):
        con.execute("INSERT INTO rivit VALUES (?,?,?,?,?,?,?,?,?,?)", [i, l, a, t, p, p, m, h, m * h, r])
    tulos = con.execute(KYSELY, {"raja": date(2011, 1, 11)}).fetchall()
    # asiakas, ostopäiviä, myynti 20+20-20+2-6, päiviä viimeisestä ja ensimmäisestä ostosta
    assert tulos == [(1, 2, 16.0, 3, 10)]
