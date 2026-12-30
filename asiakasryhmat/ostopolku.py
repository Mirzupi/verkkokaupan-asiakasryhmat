"""Laskee, kuinka nopeasti eri ryhmät ostavat uudelleen ja kuinka usein tuttuja tuotteita.

Ryhmät tehdään ennen testirajaa, ostamista seurataan sen jälkeen.
Käyttö: python asiakasryhmat/ostopolku.py data/myynti.duckdb
"""
import sys

import duckdb

from ryhmittele import NIMET, TESTIRAJA, hae_asiakkaat, ryhmittele

KYSELY = """
WITH m AS (
    SELECT r.*, a.ryhma FROM rivit r JOIN a USING (asiakas_id) WHERE rivityyppi = 'myynti'
),
aiemmat AS (SELECT DISTINCT asiakas_id, tuotekoodi FROM m WHERE paiva < $raja),
uudet AS (
    SELECT m.*, e.tuotekoodi IS NOT NULL AS tuttu
    FROM m LEFT JOIN aiemmat e USING (asiakas_id, tuotekoodi) WHERE paiva >= $raja
),
asiakkaittain AS (
    SELECT asiakas_id, ryhma, min(paiva) - $raja::DATE AS paivia, avg(tuttu::INT) AS tuttuja
    FROM uudet GROUP BY ALL
)
SELECT ryhma, count(*) AS ostajia, median(paivia) AS paivia_ostoon, avg(tuttuja) AS tuttuja
FROM asiakkaittain GROUP BY ryhma
"""

if __name__ == "__main__":
    con = duckdb.connect(sys.argv[1], read_only=True)
    con.register("a", ryhmittele(hae_asiakkaat(con, TESTIRAJA)))
    print(con.execute(KYSELY, {"raja": TESTIRAJA}).df().set_index("ryhma").loc[NIMET].round(3))
