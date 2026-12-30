"""Kysymyksestä vastaukseen: tekoäly kirjoittaa SQL:n, tietokanta laskee luvut."""
import datetime as dt
import os
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Literal

import pydantic

from .tietokanta import KyselyVirhe, aja

MALLI = os.environ.get("KYSY_MALLI", "claude-opus-5-6")
OHJE = (Path(__file__).parent / "ohje.md").read_text(encoding="utf-8")
KYSYMYKSEN_PITUUS = 300


class Ehdotus(pydantic.BaseModel):
    tyyppi: Literal["vastaus", "tarkennus", "ei_vastausta"]
    sql: str
    viesti: str
    huomautus: str
    kaavio: Literal["ei", "viiva", "pylvas"]


@dataclass
class Vastaus:
    tyyppi: str  # vastaus | tarkennus | ei_vastausta | virhe
    teksti: str
    huomautus: str = ""
    sql: str = ""
    sarakkeet: list = field(default_factory=list)
    rivit: list = field(default_factory=list)
    katkaistu: bool = False
    kaavio: str = "ei"
    kaytto: list = field(default_factory=list)  # yksi usage-olio per tekoälykutsu


def muotoile(arvo):
    if arvo is None:
        return "ei tietoa"
    if isinstance(arvo, dt.datetime):
        if arvo.time() != dt.time():
            return f"{arvo.day}.{arvo.month}.{arvo.year} klo {arvo:%H.%M}"
        arvo = arvo.date()
    if isinstance(arvo, dt.date):
        return f"{arvo.day}.{arvo.month}.{arvo.year}"
    if isinstance(arvo, bool):
        return "kyllä" if arvo else "ei"
    if isinstance(arvo, (float, Decimal)):
        desimaalit = 0 if abs(arvo) >= 1000 or arvo == int(arvo) else 2
        teksti = f"{arvo:,.{desimaalit}f}"
        return teksti.replace(",", "\u00a0").replace(".", ",")
    if isinstance(arvo, int):
        return f"{arvo:,}".replace(",", "\u00a0") if abs(arvo) >= 10000 else str(arvo)
    return str(arvo)


def tayta(pohja, sarakkeet, rivi):
    """Täyttää {sarake}-merkit tietokannan luvuilla. Tuntematon merkki on virhe."""
    arvot = dict(zip(sarakkeet, rivi))

    def korvaa(m):
        if m[1] not in arvot:
            raise KyselyVirhe(f"Viestissä on sarake {{{m[1]}}}, jota tuloksessa ei ole: {sarakkeet}")
        return muotoile(arvot[m[1]])

    return re.sub(r"\{([^{}]+)\}", korvaa, pohja)


def pyyda(client, malli, viestit):
    r = client.messages.parse(
        model=malli,
        max_tokens=16000,
        output_config={"effort": "medium"},
        system=[{"type": "text", "text": OHJE, "cache_control": {"type": "ephemeral"}}],
        messages=viestit,
        output_format=Ehdotus,
    )
    return r


def kysy(kysymys, con, client, malli=MALLI):
    kysymys = kysymys.strip()
    if not kysymys or len(kysymys) > KYSYMYKSEN_PITUUS:
        return Vastaus("virhe", f"Kirjoita kysymys, jossa on enintään {KYSYMYKSEN_PITUUS} merkkiä.")
    sisalto, kaytto = kysymys, []
    # Toinen yritys tehdään vain, jos kysely ei toimi.
    for _ in range(2):
        try:
            r = pyyda(client, malli, [{"role": "user", "content": sisalto}])
        except pydantic.ValidationError:
            continue
        kaytto.append(r.usage)
        e = r.parsed_output
        if r.stop_reason != "end_turn" or e is None:
            continue
        if e.tyyppi != "vastaus":
            return Vastaus(e.tyyppi, e.viesti, e.huomautus, kaytto=kaytto)
        try:
            sarakkeet, rivit, katkaistu = aja(con, e.sql)
            if rivit:
                teksti = tayta(e.viesti, sarakkeet, rivit[0])
            else:
                teksti = "Ehdoilla ei löytynyt yhtään riviä."
            return Vastaus("vastaus", teksti, e.huomautus, e.sql, sarakkeet, rivit, katkaistu, e.kaavio, kaytto)
        except KyselyVirhe as virhe:
            sisalto = f"{kysymys}\n\nEdellinen kyselysi:\n{e.sql}\n\nSe ei toiminut:\n{virhe}\n\nKorjaa se."
    return Vastaus("virhe", "En saanut tähän toimivaa vastausta. Kokeile kysyä toisin.", kaytto=kaytto)
