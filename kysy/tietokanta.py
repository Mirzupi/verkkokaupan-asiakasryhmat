"""Ajaa tekoälyn kirjoittaman SQL:n turvallisesti: vain luku, vain yksi SELECT, rajattu aika ja koko."""
import threading

import duckdb

AIKARAJA_S = 10
RIVIRAJA = 200


class KyselyVirhe(Exception):
    pass


def avaa(polku):
    return duckdb.connect(
        polku,
        read_only=True,
        config={
            "enable_external_access": "false",  # ei tiedostoja eikä verkkoa
            "autoinstall_known_extensions": "false",
            "memory_limit": "512MB",
            "threads": "2",
            "lock_configuration": "true",
        },
    )


def aja(con, sql, aikaraja=AIKARAJA_S):
    """Palauttaa (sarakkeet, rivit, katkaistu)."""
    try:
        lauseet = con.extract_statements(sql)
    except duckdb.Error as e:
        raise KyselyVirhe(str(e)) from e
    if len(lauseet) != 1 or lauseet[0].type != duckdb.StatementType.SELECT:
        raise KyselyVirhe("Sallittu on vain yksi SELECT-kysely.")
    kursori = con.cursor()
    ajastin = threading.Timer(aikaraja, kursori.interrupt)
    ajastin.start()
    try:
        tulos = kursori.execute(lauseet[0])
        sarakkeet = [d[0] for d in tulos.description]
        rivit = tulos.fetchmany(RIVIRAJA + 1)
    except duckdb.InterruptException as e:
        raise KyselyVirhe(f"Kysely kesti yli {aikaraja} sekuntia.") from e
    except duckdb.Error as e:
        raise KyselyVirhe(str(e)) from e
    finally:
        ajastin.cancel()
        kursori.close()
    return sarakkeet, rivit[:RIVIRAJA], len(rivit) > RIVIRAJA
