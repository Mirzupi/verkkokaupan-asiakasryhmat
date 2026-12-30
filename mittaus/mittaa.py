"""Mittaa, kuinka usein tekoäly vastaa oikein. Jokainen ajo maksaa tekoälyn käytöstä.

Käyttö: python -m mittaus.mittaa [--malli claude-haiku-5-5] [--kysymykset 1,8,26]
        python -m mittaus.mittaa --oikeat    (vain oikeat vastaukset, ilman tekoälyä)
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from kysy.moottori import MALLI, kysy
from kysy.tietokanta import aja, avaa

from .arvioi import oikein
from .kysymykset import KYSYMYKSET

# Dollaria miljoonalta tokenilta: syöte, välimuistin kirjoitus, välimuistin luku, tuotos.
HINNAT = {
    "claude-opus-5-6": (4, 5, 0.2, 20),
    "claude-sonnet-5-6": (2, 2.5, 0.1, 10),
    "claude-haiku-5-5": (0.1, 0.125, 0.01, 0.5),
}


def hinta(malli, kaytto):
    s, k, l, t = HINNAT[malli]
    return sum(u.input_tokens * s + (u.cache_creation_input_tokens or 0) * k
               + (u.cache_read_input_tokens or 0) * l + u.output_tokens * t for u in kaytto) / 1e6


def mittaa(con, client, malli, kysymykset):
    def yksi(k):
        nro, teksti, tapa, sql = k
        v = kysy(teksti, con.cursor(), client, malli)
        ok = (v.tyyppi == "vastaus" and oikein(tapa, aja(con.cursor(), sql)[1], v.rivit)) if sql else v.tyyppi == tapa
        return {"nro": nro, "kysymys": teksti, "oikein": ok, "tyyppi": v.tyyppi, "teksti": v.teksti,
                "huomautus": v.huomautus, "sql": v.sql, "yrityksia": len(v.kaytto), "hinta": hinta(malli, v.kaytto)}

    # Ensimmäinen kysymys yksin, jotta ohje ehtii välimuistiin ennen muita.
    with ThreadPoolExecutor(4) as pool:
        return [yksi(kysymykset[0])] + list(pool.map(yksi, kysymykset[1:]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--malli", default=MALLI, choices=HINNAT)
    p.add_argument("--kysymykset", default="")
    p.add_argument("--oikeat", action="store_true")
    a = p.parse_args()
    valitut = {int(n) for n in a.kysymykset.split(",") if n}
    kysymykset = [k for k in KYSYMYKSET if not valitut or k[0] in valitut]
    con = avaa("data/myynti.duckdb")
    if a.oikeat:
        for nro, teksti, tapa, sql in kysymykset:
            print(nro, teksti, "->", aja(con, sql)[1] if sql else tapa)
    else:
        import anthropic

        tulokset = mittaa(con, anthropic.Anthropic(), a.malli, kysymykset)
        for t in tulokset:
            print("OK   " if t["oikein"] else "VÄÄRIN", t["nro"], t["kysymys"], "->", t["teksti"])
        n = sum(t["oikein"] for t in tulokset)
        print(f"\n{a.malli}: {n}/{len(tulokset)} oikein, {sum(t['hinta'] for t in tulokset):.3f} dollaria")
        Path("mittaus/tulokset").mkdir(exist_ok=True)
        Path(f"mittaus/tulokset/{a.malli}.json").write_text(json.dumps(tulokset, ensure_ascii=False, indent=1), encoding="utf-8")
