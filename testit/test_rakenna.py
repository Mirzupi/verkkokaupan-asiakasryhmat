import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "tietokanta"))
from rakenna import SARAKKEET, lue_excel, rakenna

V1 = [
    ["489434", "85048", "LAMPPU", 12, "2009-12-01 07:45", 6.95, 13085, "United Kingdom"],
    ["C489449", "85048", "LAMPPU", -2, "2009-12-01 10:33", 6.95, 13085, "United Kingdom"],
    ["489500", "POST", "POSTAGE", 1, "2009-12-02 09:00", 18.0, 12682, "France"],
    ["489501", "85123a", "rikki", -5, "2009-12-02 09:10", 0, None, "United Kingdom"],
    ["536365", "85123A", "KYNTTILÄ", 6, "2010-12-01 08:26", 2.55, 17850, "United Kingdom"],
]
V2 = [
    ["536365", "85123A", "KYNTTILÄ", 6, "2010-12-01 08:26", 2.55, 17850, "United Kingdom"],
    ["536366", "85123A", "KYNTTILÄ", 1, "2010-12-02 08:26", 2.55, 13085, "France"],
]


def kanta(tmp_path):
    polku = tmp_path / "a.xlsx"
    with pd.ExcelWriter(polku) as w:
        for nimi, rivit in (("1", V1), ("2", V2)):
            df = pd.DataFrame(rivit, columns=SARAKKEET)
            df["aika"] = pd.to_datetime(df["aika"])
            df.to_excel(w, sheet_name=nimi, index=False)
    return rakenna(lue_excel(polku), ":memory:")


def test_kanta(tmp_path):
    con = kanta(tmp_path)
    q = lambda s: con.execute(s).fetchall()
    # Päällekkäinen lasku 536365 on mukana vain kerran.
    assert q("SELECT count(*) FROM rivit") == [(6,)]
    assert dict(q("SELECT rivityyppi, count(*) FROM rivit GROUP BY 1")) == {
        "myynti": 3, "peruutus": 1, "muu": 1, "varastokorjaus": 1}
    assert float(q("SELECT sum(summa) FROM rivit WHERE rivityyppi='myynti'")[0][0]) == 101.25
    assert float(q("SELECT sum(summa) FROM rivit WHERE rivityyppi='peruutus'")[0][0]) == -13.90
    # Myyntirivin nimi voittaa varastohuomautuksen, koodin kirjainkoko yhtenäistyy.
    assert q("SELECT nimi FROM tuotteet WHERE tuotekoodi='85123A'") == [("KYNTTILÄ",)]
    assert q("SELECT maa FROM asiakkaat WHERE asiakas_id=13085") == [("France",)]
