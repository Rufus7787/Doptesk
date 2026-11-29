"""AI-chat: "Vraag het Doptesk".

Een vraag in gewone taal krijgt een echt antwoord, alsof je het een ervaren collega vraagt
("Ruben Smit heeft dit op 4 september opgelost door ..."). Dit heet RAG:
Retrieval-Augmented Generation.

1. Zoeken (retrieval): dezelfde stappen als zoeken.py. Het taalmodel haalt de filters uit
   de vraag (met de eerdere vragen erbij, voor vervolgvragen) en de embeddings vinden de
   best passende meldingen.
2. Antwoorden (generation): de gevonden meldingen, met logboek en oplossing, gaan samen
   met de vraag naar het taalmodel. Dat schrijft een antwoord en mag alleen gebruiken wat
   in die meldingen staat. Het antwoord komt woord voor woord binnen (streaming).
"""
import json
import sqlite3
import urllib.error
import urllib.request
from datetime import date, datetime

import zoeken

MAX_BRONNEN = 6          # zoveel meldingen krijgt het model mee als bron
MAX_TEKST_PER_BRON = 1800
MAX_GESCHIEDENIS = 6     # zoveel eerdere berichten (vraag + antwoord) gaan mee

MAANDEN = zoeken.MAANDEN


def _datum(iso: str | None) -> str:
    if not iso:
        return "-"
    d = datetime.fromisoformat(iso)
    return f"{d.day} {MAANDEN[d.month - 1]} {d.year}"


# ------------------------------------------------------------------
# Bronnen ophalen
# ------------------------------------------------------------------
def bron_tekst(conn: sqlite3.Connection, melding_id: int) -> str:
    """Eén melding als leesbare tekst voor het taalmodel."""
    m = conn.execute(
        """SELECT m.*, COALESCE(p.naam, m.melder_naam) AS melder, p.afdeling,
                  k.naam AS klant, v.naam AS vestiging, b.naam AS behandelaar, o.code AS object_code
           FROM meldingen m
           LEFT JOIN personen p ON p.id = m.melder_id
           LEFT JOIN klanten k ON k.id = m.klant_id
           LEFT JOIN vestigingen v ON v.id = m.vestiging_id
           LEFT JOIN behandelaars b ON b.id = m.behandelaar_id
           LEFT JOIN objecten o ON o.id = m.object_id
           WHERE m.id = ?""", (melding_id,)).fetchone()
    regels = [
        f"Melding {m['nummer']} — {m['korte_omschrijving']}",
        f"Aangemeld: {_datum(m['aangemeld_op'])} · Klant: {m['klant'] or '-'}"
        + (f" ({m['vestiging']})" if m["vestiging"] else ""),
        f"Melder: {m['melder'] or '-'}" + (f", afdeling {m['afdeling']}" if m["afdeling"] else ""),
        f"Behandelaar: {m['behandelaar'] or '-'} ({m['behandelaarsgroep'] or '-'}) · Status: {m['status']}"
        + (f" · Afgemeld: {_datum(m['afgemeld_op'])}" if m["afgemeld_op"] else ""),
        f"Categorie: {m['categorie'] or '-'} / {m['subcategorie'] or '-'}"
        + (f" · Object: {m['object_code']}" if m["object_code"] else ""),
    ]
    if m["verzoek"]:
        regels.append(f"Verzoek: {m['verzoek']}")
    for a in conn.execute(
            "SELECT auteur, tekst, tijdstip, soort FROM acties WHERE melding_id = ? AND soort != 'systeem' "
            "ORDER BY tijdstip, id", (melding_id,)):
        if m["oplossing"] and a["tekst"].startswith("Oplossing:"):
            continue   # staat hieronder al als oplossing
        soort = {"intern": "interne notitie", "melder": "reactie melder"}.get(a["soort"], "actie")
        regels.append(f"- {_datum(a['tijdstip'])}, {a['auteur'] or '-'} ({soort}): {a['tekst']}")
    if m["oplossing"]:
        regels.append(f"Oplossing: {m['oplossing']}")
    tekst = "\n".join(regels)
    return tekst if len(tekst) <= MAX_TEKST_PER_BRON else tekst[:MAX_TEKST_PER_BRON] + " …"


# ------------------------------------------------------------------
# Het antwoord
# ------------------------------------------------------------------
def _systeemprompt(vandaag: date) -> str:
    return f"""Je bent de AI-assistent van een IT-servicedesk en helpt behandelaars met hun vragen.
Je antwoordt op basis van eerdere meldingen (tickets) die bij elke vraag worden meegestuurd.
Vandaag is het {vandaag.day} {MAANDEN[vandaag.month - 1]} {vandaag.year}.

Regels:
- Gebruik alleen informatie uit de meegestuurde meldingen. Verzin niets. Staat het antwoord er niet in,
  zeg dat dan eerlijk en kort.
- Antwoord als een behulpzame, ervaren collega: concreet en praktisch. Noem wie wat heeft gedaan, wanneer,
  bij welke klant, en wat de oplossing of workaround was.
- Verwijs naar meldingen met hun nummer tussen vierkante haken, precies zoals ze geschreven staan,
  bijvoorbeeld [M2611 077]. Verwijs alleen naar meldingen die je hebt gekregen.
- Zie je een patroon (een probleem dat vaker terugkomt, een vaste oplossing, een contract of leverancier),
  benoem dat dan: dat is het nuttigste voor de behandelaar.
- Houd het kort: meestal 2 tot 6 zinnen. Gebruik alleen een opsomming (regels die beginnen met "- ")
  als je meerdere losse dingen opnoemt. Je mag **vet** gebruiken voor het belangrijkste.
- Antwoord in het Nederlands."""


MELDING_INSTRUCTIE = """
De behandelaar werkt nu aan een specifieke melding (de "huidige melding"). Help bij precies die melding:
- Vergelijk de huidige melding met de eerdere meldingen. Lijkt het een bekend of terugkerend probleem,
  zeg dat dan, en noem wat er toen werkte.
- Stel concrete volgende stappen voor, in een logische volgorde, gebaseerd op hoe eerdere meldingen zijn opgelost.
- Benoem het als iets in de huidige melding al geprobeerd is, of als er een contract, leverancier
  of tweedelijnsgroep bij hoort.
- Verwijs naar de huidige melding niet met haar nummer, maar als "deze melding"."""


def bouw_berichten(conn: sqlite3.Connection, vraag: str, geschiedenis: list[dict],
                   bron_ids: list[int], context: dict, huidige_id: int | None = None) -> list[dict]:
    systeem = _systeemprompt(date.today()) + (MELDING_INSTRUCTIE if huidige_id else "")
    berichten = [{"role": "system", "content": systeem}]
    for b in geschiedenis[-MAX_GESCHIEDENIS:]:
        berichten.append({"role": "assistant" if b["rol"] == "assistent" else "user", "content": b["tekst"]})

    if bron_ids:
        bronnen = "\n\n".join(bron_tekst(conn, mid) for mid in bron_ids)
        kop = "Dit zijn de meldingen die het best bij de vraag passen"
        if context.get("zonder_onderwerp"):
            kop = "Dit zijn de nieuwste meldingen die aan de filters voldoen"
        if context.get("meer"):
            kop += f" (de beste {len(bron_ids)} van {context['meer']})"
        inhoud = f"{kop}:\n\n{bronnen}\n\nVraag: {vraag}"
        if huidige_id:
            inhoud = (f"De huidige melding (waar de behandelaar nu aan werkt):\n\n{bron_tekst(conn, huidige_id)}\n\n"
                      f"Eerdere meldingen die er het meest op lijken:\n\n{bronnen}\n\nVraag: {vraag}")
    else:
        inhoud = f"Er zijn geen meldingen gevonden die bij deze vraag passen ({context.get('gezocht', '')})."
        if context.get("suggestie"):
            inhoud += f" Zonder {context['suggestie']} zouden er wel meldingen zijn."
        inhoud += f"\n\nVraag: {vraag}\n\nZeg kort en eerlijk dat je niets hebt gevonden."
    berichten.append({"role": "user", "content": inhoud})
    return berichten


def stream_antwoord(berichten: list[dict]):
    """Vraag het taalmodel om een antwoord en geef de tekst stukje voor stukje terug."""
    body = {
        "messages": berichten,
        "temperature": 0.3,
        "max_tokens": 900,
        "stream": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(zoeken.LLM_URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        res = urllib.request.urlopen(req, timeout=zoeken.LLM_TIMEOUT)
    except urllib.error.HTTPError as e:
        raise zoeken.TaalmodelFout(f"llama-server gaf fout {e.code}: {e.read()[:200]!r}") from e
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise zoeken.TaalmodelFout(f"Taalmodel niet bereikbaar op {zoeken.LLM_URL}") from e

    with res:
        for regel in res:   # llama-server stuurt "data: {...}"-regels (server-sent events)
            regel = regel.decode("utf-8").strip()
            if not regel.startswith("data:"):
                continue
            data = regel[5:].strip()
            if data == "[DONE]":
                break
            try:
                stukje = json.loads(data)["choices"][0]["delta"].get("content")
            except (ValueError, KeyError, IndexError):
                continue
            if stukje:
                yield stukje
