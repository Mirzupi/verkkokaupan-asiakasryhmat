"""Käyttö: python -m kysy "Paljonko myynti oli vuonna 2010?\""""
import sys

import anthropic

from .moottori import kysy, muotoile
from .tietokanta import avaa

v = kysy(" ".join(sys.argv[1:]), avaa("data/myynti.duckdb"), anthropic.Anthropic())
print(v.teksti)
if v.huomautus:
    print("Huom:", v.huomautus)
if len(v.rivit) > 1:
    print(" | ".join(v.sarakkeet))
    for rivi in v.rivit[:20]:
        print(" | ".join(muotoile(a) for a in rivi))
if v.sql:
    print("\n" + v.sql)
