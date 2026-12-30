from types import SimpleNamespace

import duckdb
import pytest

from kysy.moottori import Ehdotus, kysy, tayta
from kysy.tietokanta import KyselyVirhe, aja, avaa
from mittaus.arvioi import oikein
from mittaus.kysymykset import KYSYMYKSET


@pytest.fixture
def con(tmp_path):
    polku = str(tmp_path / "k.duckdb")
    c = duckdb.connect(polku)
    c.execute("CREATE TABLE t AS SELECT range AS n, 12345.6 AS summa FROM range(300)")
    c.close()
    return avaa(polku)


class Tekoaly:
    """Antaa ennalta kirjoitetut vastaukset oikean tekoälyn sijaan."""

    def __init__(self, *vastaukset):
        self.vastaukset, self.pyynnot = list(vastaukset), []
        self.messages = SimpleNamespace(parse=self.parse)

    def parse(self, **kw):
        self.pyynnot.append(kw)
        return SimpleNamespace(usage=None, stop_reason="end_turn", parsed_output=self.vastaukset.pop(0))


def ehdotus(sql="", viesti="", tyyppi="vastaus"):
    return Ehdotus(tyyppi=tyyppi, sql=sql, viesti=viesti, huomautus="", kaavio="ei")


@pytest.mark.parametrize("sql", [
    "DELETE FROM t",
    "SELECT 1; DROP TABLE t",
    "CREATE TABLE x AS SELECT 1",
    "COPY t TO '/tmp/vuoto.csv'",
    "ATTACH '/tmp/x.duckdb'",
    "SET memory_limit='8GB'",
    "SELECT * FROM read_csv('/etc/passwd')",
    "SELECT * FROM read_text('/etc/passwd')",
    "SELECT * FROM '/etc/passwd'",
    "tämä ei ole kysely",
])
def test_vaaralliset_estetaan(con, sql):
    with pytest.raises(KyselyVirhe):
        aja(con, sql)


def test_rajat(con):
    _, rivit, katkaistu = aja(con, "SELECT * FROM t")
    assert len(rivit) == 200 and katkaistu
    with pytest.raises(KyselyVirhe, match="kesti yli"):
        aja(con, "SELECT count(*) FROM range(10000000) a, range(10000000) b WHERE a.range % 7 = b.range % 5", 0.5)
    assert aja(con, "SELECT 1")[1] == [(1,)]


def test_luku_tulee_tietokannasta(con):
    v = kysy("Paljonko?", con, Tekoaly(ehdotus("SELECT summa FROM t LIMIT 1", "Myynti oli {summa} puntaa.")))
    assert v.teksti == "Myynti oli 12\u00a0346 puntaa."


def test_virheellinen_kysely_korjataan_kerran(con):
    ai = Tekoaly(ehdotus("SELECT puuttuu FROM t", "{n}"), ehdotus("SELECT 5 AS n", "{n}"))
    assert kysy("Paljonko?", con, ai).teksti == "5"
    assert "puuttuu" in ai.pyynnot[1]["messages"][0]["content"]
    ai = Tekoaly(ehdotus("DELETE FROM t", "x"), ehdotus("DELETE FROM t", "x"))
    assert kysy("Poista", con, ai).tyyppi == "virhe"


def test_ei_vastausta_ei_aja_kyselya(con):
    v = kysy("Voitto?", con, Tekoaly(ehdotus("SELECT 1", "Kuluja ei ole.", "ei_vastausta")))
    assert (v.tyyppi, v.sql) == ("ei_vastausta", "")
    assert kysy("x" * 301, con, Tekoaly()).tyyppi == "virhe"


def test_tuntematon_paikkamerkki():
    with pytest.raises(KyselyVirhe):
        tayta("{puuttuu}", ["n"], (1,))


def test_arviointi():
    assert oikein("arvot", [(100.0,)], [("x", 100.05)])
    assert not oikein("arvot", [(100.0,)], [(101.0,)])
    assert oikein("lista", [("A",), ("B",)], [(1, "B"), (2, "A")])
    assert not oikein("lista", [("A",), ("B",)], [("A",), ("A",)])
    assert not oikein("lista", [("A",)], [("A",), ("B",)])
    assert not oikein("jokin", [("A",)], [("A",), ("B",)])
    assert [k[0] for k in KYSYMYKSET] == list(range(1, 31))
