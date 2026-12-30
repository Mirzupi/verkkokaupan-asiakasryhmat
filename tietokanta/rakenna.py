"""Rakentaa Kysy datalta -tietokannan Online Retail II -aineistosta.

Käyttö: python tietokanta/rakenna.py data/online_retail_II.xlsx data/myynti.duckdb
Lähde: Chen, D. (2012). Online Retail II. UCI. doi.org/10.24432/C5CG6D (CC BY 4.0)
"""
import io
import os
import sys
import urllib.request
import zipfile

import duckdb
import pandas as pd

SARAKKEET = ["lasku", "tuotekoodi", "kuvaus", "maara", "aika", "hinta", "asiakas", "maa"]


OSOITE = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"


def hae_aineisto(polku):
    """Lataa aineiston viralliselta sivulta, jos sitä ei ole vielä."""
    if os.path.exists(polku):
        return
    os.makedirs(os.path.dirname(polku) or ".", exist_ok=True)
    with urllib.request.urlopen(OSOITE, timeout=300) as vastaus:
        paketti = zipfile.ZipFile(io.BytesIO(vastaus.read()))
    sisalto = paketti.read("online_retail_II.xlsx")
    with open(polku, "wb") as f:
        f.write(sisalto)


def lue_excel(polku):
    """Lukee kaikki välilehdet ja yhdistää ne; valilehti kertoo järjestyksen."""
    osat = []
    for i, df in enumerate(pd.read_excel(polku, sheet_name=None, dtype={0: str, 1: str}).values()):
        df.columns = SARAKKEET
        df["valilehti"] = i
        osat.append(df)
    df = pd.concat(osat, ignore_index=True)
    for s in ("lasku", "tuotekoodi", "kuvaus", "maa"):
        df[s] = df[s].astype("string").str.strip()
    df["aika"] = pd.to_datetime(df["aika"])
    df["asiakas"] = pd.to_numeric(df["asiakas"]).astype("Int64")
    return df


def poista_paallekkaisyys(df):
    """Välilehdet menevät osin päällekkäin: pidetään päällekkäiseltä ajalta vain uudempi."""
    for i in sorted(df["valilehti"].unique())[1:]:
        alku = df.loc[df["valilehti"] == i, "aika"].min().normalize()
        df = df[~((df["valilehti"] < i) & (df["aika"] >= alku))]
    return df.reset_index(drop=True)


SQL = r"""
CREATE TABLE rivit AS
SELECT row_number() OVER (ORDER BY aika, lasku, nro) AS rivi_id,
       lasku AS lasku_id, upper(tuotekoodi) AS tuotekoodi, asiakas AS asiakas_id,
       aika AS myyntiaika, CAST(aika AS DATE) AS paiva, maa,
       CAST(maara AS INTEGER) AS maara, CAST(hinta AS DECIMAL(12,3)) AS yksikkohinta,
       CAST(maara * CAST(hinta AS DECIMAL(12,3)) AS DECIMAL(14,2)) AS summa,
       CASE WHEN NOT regexp_matches(upper(tuotekoodi), '^([0-9]{5}|DCGS|SP1002|PADS)') THEN 'muu'
            WHEN upper(lasku) LIKE 'C%' THEN 'peruutus'
            WHEN maara > 0 AND hinta > 0 THEN 'myynti'
            ELSE 'varastokorjaus' END AS rivityyppi
FROM (SELECT *, row_number() OVER () AS nro FROM lahde);

-- Tuotteen nimi vaihtelee riveittäin: käytetään myyntirivien yleisintä nimeä.
CREATE TABLE tuotteet AS
SELECT tuotekoodi, arg_max(kuvaus, (n, kuvaus)) AS nimi
FROM (SELECT upper(tuotekoodi) AS tuotekoodi, kuvaus,
             count(*) FILTER (WHERE hinta > 0) AS n
      FROM lahde GROUP BY ALL)
GROUP BY tuotekoodi;

-- Asiakkaan maa: viimeisimmän laskun maa.
CREATE TABLE asiakkaat AS
SELECT asiakas_id, arg_max(maa, (myyntiaika, maa)) AS maa,
       min(paiva) FILTER (WHERE rivityyppi = 'myynti') AS ensimmainen_ostopaiva
FROM rivit WHERE asiakas_id IS NOT NULL GROUP BY asiakas_id;

-- Valmis näkymä: vain rivit, jotka lasketaan myyntiin. Peruutuksissa määrä ja summa ovat negatiivisia.
CREATE VIEW myynti AS
SELECT lasku_id, rivityyppi, tuotekoodi, nimi AS tuote, asiakas_id, myyntiaika, paiva, maa,
       maara, yksikkohinta, summa
FROM rivit LEFT JOIN tuotteet USING (tuotekoodi)
WHERE rivityyppi IN ('myynti', 'peruutus');
"""


def rakenna(df, kohde):
    df = poista_paallekkaisyys(df)
    if kohde != ":memory:" and os.path.exists(kohde):
        os.remove(kohde)
    con = duckdb.connect(kohde)
    con.register("lahde", df)
    con.execute(SQL)
    con.unregister("lahde")
    if con.execute("SELECT count(*) FROM rivit").fetchone()[0] != len(df):
        raise ValueError("Rivejä katosi latauksessa")
    return con


if __name__ == "__main__":
    hae_aineisto(sys.argv[1])
    con = rakenna(lue_excel(sys.argv[1]), sys.argv[2])
    for r in con.execute("SELECT rivityyppi, count(*), sum(summa) FROM rivit GROUP BY 1 ORDER BY 1").fetchall():
        print(*r)
    con.close()
