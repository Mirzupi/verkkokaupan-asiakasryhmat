"""Ryhmittelee verkkokaupan asiakkaat ostokäyttäytymisen mukaan ja testaa ryhmät.

Käyttö: python asiakasryhmat/ryhmittele.py data/myynti.duckdb tulokset
"""
import sys
from datetime import date
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

LOPPU = date(2011, 12, 10)      # aineiston viimeistä päivää seuraava päivä
TESTIRAJA = date(2011, 6, 10)   # testissä ryhmät tehdään ennen tätä, tulos katsotaan tämän jälkeen
PIIRTEET = ["paivia_viime_ostosta", "ostopaivia", "myynti"]
RYHMIA = 5
NIMET = ["Avainasiakkaat", "Vakioasiakkaat", "Uudet ja satunnaiset", "Hiljenneet", "Kerran käyneet"]
KYSELY = (Path(__file__).parent / "asiakkaat.sql").read_text(encoding="utf-8")


def hae_asiakkaat(con, raja):
    return con.execute(KYSELY, {"raja": raja}).df()


def skaalaa(a):
    """Logaritmi tasaa muutaman jättiasiakkaan vaikutusta, skaalaus tekee mitoista yhtä painavia."""
    return StandardScaler().fit_transform(np.log1p(a[PIIRTEET]))


def nimea(a, numerot):
    """Antaa ryhmille nimet mediaanien perusteella, koska k-means antaa vain numeroita."""
    med = a.groupby(numerot)[PIIRTEET].median()
    ostot = med["myynti"].sort_values(ascending=False).index
    avain, vakio = ostot[:2]
    loput = med.loc[ostot[2:]]
    uudet = loput["paivia_viime_ostosta"].idxmin()
    hiljenneet, kerran = loput.drop(uudet).sort_values("myynti", ascending=False).index
    return dict(zip([avain, vakio, uudet, hiljenneet, kerran], NIMET))


def ryhmittele(a):
    numerot = KMeans(RYHMIA, n_init=10, random_state=0).fit_predict(skaalaa(a))
    return a.assign(ryhma=[nimea(a, numerot)[n] for n in numerot])


def vertaa_maaria(a, toistoja=15):
    """Kuinka selviä (siluetti) ja pysyviä (ARI, 1 = täysin samat) ryhmät ovat eri määrillä."""
    x, rng = skaalaa(a), np.random.default_rng(1)
    for k in range(2, 9):
        perus = KMeans(k, n_init=10, random_state=0).fit_predict(x)
        ari = []
        for i in range(toistoja):
            otos = x[rng.choice(len(x), len(x))]
            ari.append(adjusted_rand_score(perus, KMeans(k, n_init=5, random_state=i).fit(otos).predict(x)))
        print(f"{k} ryhmää: siluetti {silhouette_score(x, perus):.2f}, pysyvyys {np.mean(ari):.2f}")


def yhteenveto(a):
    g = a.groupby("ryhma")
    t = g[PIIRTEET].median()
    t.insert(0, "asiakkaita", g.size())
    t["osuus_asiakkaista"] = g.size() / len(a)
    t["osuus_myynnista"] = g["myynti"].sum() / a["myynti"].sum()
    return t.loc[NIMET]


def aikatesti(con):
    """Ryhmittelee kesäkuun 2011 tiedoilla ja katsoo, kuka osti seuraavan puolen vuoden aikana."""
    a = ryhmittele(hae_asiakkaat(con, TESTIRAJA))
    ostaneet = con.execute(
        "SELECT DISTINCT asiakas_id FROM rivit WHERE rivityyppi = 'myynti' AND paiva >= ? "
        "AND asiakas_id IS NOT NULL", [TESTIRAJA]).df()["asiakas_id"]
    a["osti"] = a["asiakas_id"].isin(ostaneet)
    t = a.groupby("ryhma")["osti"].agg(["size", "mean"]).loc[NIMET]
    print(f"\nOsti uudelleen seuraavan puolen vuoden aikana (kaikista {a['osti'].mean():.0%}):\n{t.round(3)}")
    return t["mean"]


def piirra(t, palasi, polku):
    plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]
    osat = [("Osuus asiakkaista", t["osuus_asiakkaista"]), ("Osuus myynnistä", t["osuus_myynnista"]),
            ("Osti uudelleen puolen\nvuoden sisällä (testi)", palasi)]
    fig, akselit = plt.subplots(1, 3, figsize=(10, 4.2), sharey=True)
    for ax, (otsikko, arvot) in zip(akselit, osat):
        ax.barh(NIMET, arvot, height=0.5, color="#0b5a5e")
        for y, v in enumerate(arvot):
            ax.text(v + 0.02, y, f"{v * 100:.0f} %", va="center", color="#14282b", fontsize=11)
        ax.set_title(otsikko, loc="left", fontsize=11, color="#4b6063")
        ax.set_xlim(0, 1.15)
        ax.set_xticks([])
        ax.tick_params(length=0, labelsize=11.5, labelcolor="#14282b")
        ax.spines[["top", "right", "bottom"]].set_visible(False)
        ax.spines["left"].set_color("#c5d3d2")
    akselit[0].invert_yaxis()
    fig.suptitle(f"{t['osuus_asiakkaista'].iloc[0] * 100:.0f} % asiakkaista tuo "
                 f"{t['osuus_myynnista'].iloc[0] * 100:.0f} % myynnistä",
                 x=0.012, ha="left", fontsize=16, fontweight="bold", color="#14282b")
    fig.text(0.012, 0.015, "Aineisto: Online Retail II, UCI (CC BY 4.0), 12/2009–12/2011. Testissä ryhmät "
             "tehtiin 9.6.2011 asti kertyneillä tiedoilla.", fontsize=8.5, color="#4b6063")
    fig.tight_layout(rect=(0, 0.05, 1, 0.98))
    fig.savefig(polku, dpi=200)


if __name__ == "__main__":
    con = duckdb.connect(sys.argv[1], read_only=True)
    ulos = Path(sys.argv[2])
    ulos.mkdir(parents=True, exist_ok=True)
    asiakkaat = ryhmittele(hae_asiakkaat(con, LOPPU))
    print(f"{len(asiakkaat)} asiakasta, myynti {asiakkaat['myynti'].sum():,.0f} puntaa")
    vertaa_maaria(asiakkaat)
    taulu = yhteenveto(asiakkaat)
    print("\n", taulu.round(3).to_string())
    piirra(taulu, aikatesti(con), ulos / "asiakasryhmat.png")
