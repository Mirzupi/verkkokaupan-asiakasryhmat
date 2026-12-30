"""Vertaa tekoälyn tulosta oikeaan vastaukseen."""
import datetime as dt
from decimal import Decimal


def sama(a, b):
    if a is None or b is None:
        return a is b
    if isinstance(a, dt.datetime):
        a = a.date()
    if isinstance(b, dt.datetime):
        b = b.date()
    if isinstance(a, (int, float, Decimal)) and isinstance(b, (int, float, Decimal)):
        return abs(float(a) - float(b)) <= 0.001 * abs(float(b))
    return str(a).strip().lower() == str(b).strip().lower()


def oikein(tapa, oikeat, rivit):
    if tapa == "arvot":
        solut = [s for r in rivit for s in r]
        return 0 < len(rivit) <= 3 and all(any(sama(s, o) for s in solut) for o in oikeat[0])
    if tapa == "jokin":
        return len(rivit) == 1 and any(sama(s, o) for s in rivit[0] for o in oikeat[0])
    if tapa == "lista":
        if len(rivit) != len(oikeat):
            return False
        jaljella = list(rivit)
        for o in oikeat:
            osuma = next((r for r in jaljella if all(any(sama(s, x) for s in r) for x in o)), None)
            if osuma is None:
                return False
            jaljella.remove(osuma)
        return True
    raise ValueError(tapa)
