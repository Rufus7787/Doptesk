"""AI-zoeken: zoeken in gewone taal.

Een vraag als "printerproblemen bij de zorggroep vorige maand" gaat in twee stappen:

1. Het taalmodel (je gewone llama-server, bijv. Qwen 27B) haalt de filters uit de
   vraag: klant, periode, status, behandelaar, ... en het inhoudelijke onderwerp
   ("printerproblemen"). Het antwoord is JSON volgens een vast schema, zodat het
   model alleen bestaande klanten, behandelaars enz. kan kiezen.
   Op categorie filteren we bewust niet: slordige meldingen staan vaak in de
   verkeerde categorie ("Laptop" terwijl het om de printer ging). Het onderwerp
   vindt ze via de betekenis toch.
2. De meldingen die door de filters komen, sorteren we met het embedding-model
   op hoe goed ze bij het onderwerp passen (dezelfde vectoren als bij
   "vergelijkbare meldingen").

Draait het taalmodel niet, dan zoeken we alleen op betekenis, zonder filters.
"""
import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import date, timedelta

import ai
import db

LLM_URL = os.environ.get("LLM_URL", "http://127.0.0.1:8080/v1/chat/completions")
LLM_TIMEOUT = 120

# Instructie voor het embedding-model bij een zoekvraag (Engels werkt het best bij Qwen3-Embedding).
ZOEK_INSTRUCTIE = "Given a search request from an IT service desk agent, retrieve tickets about the described problem"

MAX_RESULTATEN = 30   # meer laten we niet zien bij zoeken op betekenis
MARGE = 0.15          # alleen meldingen die hooguit zoveel lager scoren dan de beste
MIN_SCORE = 0.45      # en nooit lager dan dit: daaronder is het vrijwel altijd rommel

MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
           "augustus", "september", "oktober", "november", "december"]
DAGEN = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]


class TaalmodelFout(Exception):
    """Het taalmodel is niet bereikbaar of gaf geen bruikbaar antwoord."""


# ------------------------------------------------------------------
# Stap 1: de vraag laten begrijpen door het taalmodel
# ------------------------------------------------------------------
def _keuze(opties):
    """JSON-schema: één van de opties, of null."""
    return {"anyOf": [{"type": "string", "enum": list(opties)}, {"type": "null"}]}


def _schema(conn: sqlite3.Connection) -> dict:
    klanten = [r[0] for r in conn.execute("SELECT naam FROM klanten ORDER BY naam")]
    behandelaars = [r[0] for r in conn.execute("SELECT naam FROM behandelaars ORDER BY naam")]
    datum = {"anyOf": [{"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}, {"type": "null"}]}
    return {
        "type": "object",
        "properties": {
            "onderwerp": {"type": "string"},
            "klant": _keuze(klanten),
            "status": {"type": "string", "enum": ["alle", "open", "afgesloten"] + db.STATUSSEN},
            "van": datum,
            "tot": datum,
            "behandelaarsgroep": _keuze(db.BEHANDELAARSGROEPEN),
            "behandelaar": _keuze(behandelaars),
            "prioriteit": _keuze(db.PRIORITEITEN),
            "uitleg": {"type": "string"},
        },
        "required": ["onderwerp", "klant", "status", "van", "tot",
                     "behandelaarsgroep", "behandelaar", "prioriteit", "uitleg"],
    }


def _systeemprompt(conn: sqlite3.Connection, vandaag: date) -> str:
    klanten = "\n".join(
        f"- {r['naam']} ({r['sector'] or '-'})" for r in conn.execute("SELECT naam, sector FROM klanten ORDER BY naam"))
    return f"""Je helpt behandelaars van een IT-servicedesk zoeken in meldingen (tickets).
Zet de zoekvraag om naar filters in JSON. Vandaag is het {DAGEN[vandaag.weekday()]} {vandaag.isoformat()}.

Klanten:
{klanten}

Behandelaarsgroepen: {", ".join(db.BEHANDELAARSGROEPEN)}

Regels:
- "onderwerp": waar de meldingen inhoudelijk over gaan, als korte zoekzin in het Nederlands
  (bijv. "printer geeft papierstoring"). Laat filters zoals klant, periode en status hier weg.
  Leeg ("") als de vraag alleen uit filters bestaat, bijv. "alle open meldingen van de gemeente".
- "klant": alleen als de vraag een klant noemt of duidelijk aanwijst ("de zorggroep", "de school").
- "status": "open" voor openstaande/lopende meldingen, "afgesloten" voor opgeloste/afgehandelde, anders "alle".
- "van" en "tot": een periode als datums (JJJJ-MM-DD, "tot" is de laatste dag die meetelt).
  "vorige maand" is de hele vorige kalendermaand, "deze week" is vanaf maandag. Anders null.
- "behandelaarsgroep", "behandelaar", "prioriteit": alleen als de vraag ze noemt.
- "uitleg": één korte Nederlandse zin over hoe je de vraag hebt opgevat.
- Staan er eerdere vragen bij, dan gaat het om de nieuwe vraag. Bouwt die voort op eerdere vragen
  ("en bij de gemeente?", "wie loste dat op?"), vul dan het onderwerp en de filters aan uit die context."""


def begrijp_vraag(conn: sqlite3.Connection, vraag: str, vandaag: date | None = None,
                  eerder: list[str] | None = None) -> dict:
    """Haal de filters uit een vraag. `eerder` zijn eerdere vragen uit hetzelfde chatgesprek,
    zodat een vervolgvraag als "en bij de gemeente?" ook begrepen wordt."""
    vandaag = vandaag or date.today()
    inhoud = vraag
    if eerder:
        inhoud = ("Eerdere vragen in dit gesprek:\n" + "\n".join(f"- {e}" for e in eerder[-4:])
                  + f"\n\nNieuwe vraag: {vraag}")
    body = {
        "messages": [
            {"role": "system", "content": _systeemprompt(conn, vandaag)},
            {"role": "user", "content": inhoud},
        ],
        "temperature": 0,
        "max_tokens": 400,
        "response_format": {"type": "json_schema", "json_schema": {"name": "zoekfilters", "schema": _schema(conn)}},
        # Qwen3: niet eerst hardop nadenken, dat scheelt veel tijd.
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(LLM_URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as res:
            data = json.loads(res.read())
        tekst = data["choices"][0]["message"]["content"]
        filters = json.loads(tekst)
    except urllib.error.HTTPError as e:
        raise TaalmodelFout(f"llama-server gaf fout {e.code}: {e.read()[:200]!r}") from e
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise TaalmodelFout(f"Taalmodel niet bereikbaar op {LLM_URL}") from e
    except (KeyError, IndexError, ValueError) as e:
        raise TaalmodelFout("Taalmodel gaf geen geldige JSON terug") from e
    return _schoon(filters)


def _schoon(f: dict) -> dict:
    """Ontbrekende of rare waarden rechtzetten."""
    uit = {k: f.get(k) for k in ("klant", "van", "tot",
                                 "behandelaarsgroep", "behandelaar", "prioriteit")}
    uit["onderwerp"] = (f.get("onderwerp") or "").strip()
    uit["status"] = f.get("status") or "alle"
    uit["uitleg"] = (f.get("uitleg") or "").strip()
    for k in ("van", "tot"):
        try:
            if uit[k]:
                date.fromisoformat(uit[k])
        except ValueError:
            uit[k] = None
    return uit


def is_bereikbaar() -> bool:
    """Draait het taalmodel? (llama-server heeft een /health-adres)"""
    basis = LLM_URL.split("/v1/")[0]
    try:
        with urllib.request.urlopen(basis + "/health", timeout=3) as res:
            return res.status == 200
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError):
        return False


# ------------------------------------------------------------------
# Stap 2: filteren en sorteren
# ------------------------------------------------------------------
def _filter_sql(conn: sqlite3.Connection, f: dict) -> tuple[str, list]:
    waar, args = [], []
    if f.get("klant"):
        waar.append("klant_id = (SELECT id FROM klanten WHERE naam = ?)"); args.append(f["klant"])
    status = f.get("status") or "alle"
    if status == "open":
        waar.append(f"status IN ({','.join('?' * len(db.OPEN_STATUSSEN))})"); args += db.OPEN_STATUSSEN
    elif status == "afgesloten":
        waar.append("status IN ('Afgemeld', 'Gesloten')")
    elif status in db.STATUSSEN:
        waar.append("status = ?"); args.append(status)
    if f.get("van"):
        waar.append("aangemeld_op >= ?"); args.append(f["van"])
    if f.get("tot"):
        # "tot" telt mee, dus kleiner dan de dag erna
        dag_erna = date.fromisoformat(f["tot"]) + timedelta(days=1)
        waar.append("aangemeld_op < ?"); args.append(dag_erna.isoformat())
    for veld in ("behandelaarsgroep", "prioriteit"):
        if f.get(veld):
            waar.append(f"{veld} = ?"); args.append(f[veld])
    if f.get("behandelaar"):
        waar.append("behandelaar_id = (SELECT id FROM behandelaars WHERE naam = ?)"); args.append(f["behandelaar"])
    return (" WHERE " + " AND ".join(waar)) if waar else "", args


FILTERS_LOS = {   # filters die je kunt weghalen om alsnog iets te vinden, in deze volgorde
    "van": "periode", "status": "status", "prioriteit": "prioriteit",
    "behandelaar": "behandelaar", "behandelaarsgroep": "behandelaarsgroep", "klant": "klant",
}


def zonder(f: dict, sleutel: str) -> dict:
    """Kopie van de filters zonder één filter (periode = van + tot)."""
    g = dict(f)
    if sleutel == "van":
        g["van"] = g["tot"] = None
    elif sleutel == "status":
        g["status"] = "alle"
    else:
        g[sleutel] = None
    return g


def heeft(f: dict, sleutel: str) -> bool:
    if sleutel == "van":
        return bool(f.get("van") or f.get("tot"))
    if sleutel == "status":
        return (f.get("status") or "alle") != "alle"
    return bool(f.get(sleutel))


def suggestie(conn: sqlite3.Connection, f: dict) -> dict | None:
    """Niets gevonden? Kijk of het lukt als je één filter weglaat."""
    for sleutel, naam in FILTERS_LOS.items():
        if heeft(f, sleutel):
            g = zonder(f, sleutel)
            resultaten, _ = zoek(conn, g)
            if resultaten:
                return {"zonder": naam, "filters": g, "aantal": len(resultaten)}
    return None


def zoek(conn: sqlite3.Connection, f: dict) -> tuple[list[tuple[int, float | None]], int]:
    """Geef ([(melding_id, score)], aantal_na_filters).

    Met een onderwerp: gesorteerd op betekenis (score 0..1).
    Zonder onderwerp: alle meldingen die door de filters komen, nieuwste eerst (score None).
    """
    waar_sql, args = _filter_sql(conn, f)
    kandidaten = [r[0] for r in conn.execute(
        f"SELECT id FROM meldingen{waar_sql} ORDER BY aangemeld_op DESC", args)]
    if not f.get("onderwerp"):
        return [(mid, None) for mid in kandidaten], len(kandidaten)
    if not kandidaten:
        return [], 0

    [q] = ai.embed([f"Instruct: {ZOEK_INSTRUCTIE}\nQuery: {f['onderwerp']}"])
    toegestaan = set(kandidaten)
    scores = []
    for rij in conn.execute("SELECT melding_id, vector FROM embeddings"):
        if rij["melding_id"] in toegestaan:
            scores.append((rij["melding_id"], ai._gelijkenis(q, ai._uit_bytes(rij["vector"]))))
    scores.sort(key=lambda s: s[1], reverse=True)
    if not scores:
        return [], len(kandidaten)
    grens = max(MIN_SCORE, scores[0][1] - MARGE)
    return [s for s in scores if s[1] >= grens][:MAX_RESULTATEN], len(kandidaten)
