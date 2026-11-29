"""Servicedesk-demo: kleine REST API boven op SQLite.

Starten:  uvicorn server:app --reload   (vanuit de map app/)
Daarna:   http://127.0.0.1:8000
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import ai
import chat
import db
import zoeken

HIER = Path(__file__).resolve().parent
app = FastAPI(title="Servicedesk demo")
conn = db.verbind()
db.maak_schema(conn)
ai.maak_schema(conn)


# ------------------------------------------------------------------
# Hulpfuncties
# ------------------------------------------------------------------
MELDING_SELECT = """
SELECT m.*,
       COALESCE(p.naam, m.melder_naam) AS melder,
       p.email      AS melder_email,
       p.telefoon   AS melder_telefoon,
       p.afdeling   AS melder_afdeling,
       p.functie    AS melder_functie,
       k.naam       AS klant,
       v.naam       AS vestiging,
       v.plaats     AS vestiging_plaats,
       b.naam       AS behandelaar,
       o.code       AS object_code,
       o.omschrijving AS object_omschrijving,
       h.nummer     AS hoofdmelding_nummer
FROM meldingen m
LEFT JOIN personen p     ON p.id = m.melder_id
LEFT JOIN klanten k      ON k.id = m.klant_id
LEFT JOIN vestigingen v  ON v.id = m.vestiging_id
LEFT JOIN behandelaars b ON b.id = m.behandelaar_id
LEFT JOIN objecten o     ON o.id = m.object_id
LEFT JOIN meldingen h    ON h.id = m.hoofdmelding_id
"""


def rij_naar_dict(rij):
    return dict(rij) if rij else None


def haal_melding(nummer: str) -> dict:
    rij = conn.execute(MELDING_SELECT + " WHERE m.nummer = ?", (nummer,)).fetchone()
    if not rij:
        raise HTTPException(404, f"Melding {nummer} niet gevonden")
    return dict(rij)


def log_actie(melding_id: int, soort: str, auteur: str, tekst: str, tijdstip: Optional[str] = None):
    conn.execute(
        "INSERT INTO acties (melding_id, soort, auteur, tekst, tijdstip) VALUES (?,?,?,?,?)",
        (melding_id, soort, auteur, tekst, tijdstip or db.nu_iso()),
    )


# ------------------------------------------------------------------
# Keuzelijsten
# ------------------------------------------------------------------
@app.get("/api/meta")
def meta():
    return {
        "statussen": db.STATUSSEN,
        "open_statussen": db.OPEN_STATUSSEN,
        "impacts": db.IMPACTS,
        "urgenties": db.URGENTIES,
        "prioriteiten": db.PRIORITEITEN,
        "prioriteit_label": db.PRIORITEIT_LABEL,
        "soorten": db.SOORTEN,
        "binnenkomst": db.BINNENKOMST,
        "groepen": db.BEHANDELAARSGROEPEN,
        "categorieen": db.CATEGORIEEN,
        "behandelaars": [dict(r) for r in conn.execute("SELECT * FROM behandelaars ORDER BY naam")],
        "klanten": [dict(r) for r in conn.execute("SELECT * FROM klanten ORDER BY naam")],
    }


@app.get("/api/prioriteit")
def prioriteit(impact: str, urgentie: str):
    return {"prioriteit": db.bereken_prioriteit(impact, urgentie)}


@app.get("/api/klanten/{klant_id}")
def klant_details(klant_id: int):
    klant = rij_naar_dict(conn.execute("SELECT * FROM klanten WHERE id = ?", (klant_id,)).fetchone())
    if not klant:
        raise HTTPException(404, "Klant niet gevonden")
    klant["vestigingen"] = [dict(r) for r in conn.execute(
        "SELECT * FROM vestigingen WHERE klant_id = ? ORDER BY naam", (klant_id,))]
    klant["personen"] = [dict(r) for r in conn.execute(
        "SELECT * FROM personen WHERE klant_id = ? ORDER BY naam", (klant_id,))]
    klant["objecten"] = [dict(r) for r in conn.execute(
        "SELECT * FROM objecten WHERE klant_id = ? ORDER BY code", (klant_id,))]
    return klant


@app.get("/api/personen")
def zoek_personen(q: str = "", limit: int = 20):
    like = f"%{q}%"
    rijen = conn.execute(
        """SELECT p.*, k.naam AS klant, v.naam AS vestiging FROM personen p
           JOIN klanten k ON k.id = p.klant_id LEFT JOIN vestigingen v ON v.id = p.vestiging_id
           WHERE p.naam LIKE ? OR p.email LIKE ? OR p.telefoon LIKE ?
           ORDER BY p.naam LIMIT ?""",
        (like, like, like, limit),
    )
    return [dict(r) for r in rijen]


# ------------------------------------------------------------------
# Meldingen
# ------------------------------------------------------------------
SORTEERBAAR = {
    "datum": "m.aangemeld_op",
    "prioriteit": "m.prioriteit",
    "nummer": "m.nummer",
    "streefdatum": "m.streefdatum",
}


@app.get("/api/meldingen")
def lijst_meldingen(
    status: str = "Alle",           # 'Alle', 'Open' of een status
    prioriteit: str = "Alle",
    groep: str = "Alle",
    klant_id: Optional[int] = None,
    behandelaar_id: Optional[int] = None,
    q: str = "",
    sorteer: str = "datum",
    richting: str = "desc",
    limit: int = Query(50, le=500),
    offset: int = 0,
):
    waar, args = [], []
    if status == "Open":
        waar.append(f"m.status IN ({','.join('?' * len(db.OPEN_STATUSSEN))})")
        args += db.OPEN_STATUSSEN
    elif status != "Alle":
        waar.append("m.status = ?"); args.append(status)
    if prioriteit != "Alle":
        waar.append("m.prioriteit = ?"); args.append(prioriteit)
    if groep != "Alle":
        waar.append("m.behandelaarsgroep = ?"); args.append(groep)
    if klant_id:
        waar.append("m.klant_id = ?"); args.append(klant_id)
    if behandelaar_id:
        waar.append("m.behandelaar_id = ?"); args.append(behandelaar_id)
    if q.strip():
        # Simpel zoeken op tekst. Later vervangen/aanvullen met AI-zoeken.
        for woord in q.split():
            like = f"%{woord}%"
            waar.append("""(m.nummer LIKE ? OR m.korte_omschrijving LIKE ? OR m.verzoek LIKE ?
                            OR COALESCE(p.naam, m.melder_naam) LIKE ? OR k.naam LIKE ? OR m.oplossing LIKE ?)""")
            args += [like] * 6

    waar_sql = (" WHERE " + " AND ".join(waar)) if waar else ""
    kolom = SORTEERBAAR.get(sorteer, "m.aangemeld_op")
    richt = "ASC" if richting.lower() == "asc" else "DESC"
    # Bij prioriteit betekent 'desc' "belangrijkste eerst" (P1 boven).
    if sorteer == "prioriteit":
        richt = "ASC" if richt == "DESC" else "DESC"

    basis = """FROM meldingen m
               LEFT JOIN personen p ON p.id = m.melder_id
               LEFT JOIN klanten k ON k.id = m.klant_id"""
    totaal = conn.execute(f"SELECT COUNT(*) {basis}{waar_sql}", args).fetchone()[0]
    rijen = conn.execute(
        MELDING_SELECT + waar_sql + f" ORDER BY {kolom} {richt}, m.aangemeld_op DESC LIMIT ? OFFSET ?",
        args + [limit, offset],
    ).fetchall()

    # Tellers voor de zijbalk (los van de filters, behalve klant/groep)
    tel_waar, tel_args = [], []
    if klant_id:
        tel_waar.append("klant_id = ?"); tel_args.append(klant_id)
    if groep != "Alle":
        tel_waar.append("behandelaarsgroep = ?"); tel_args.append(groep)
    tw = (" WHERE " + " AND ".join(tel_waar)) if tel_waar else ""
    per_status = {r[0]: r[1] for r in conn.execute(
        f"SELECT status, COUNT(*) FROM meldingen{tw} GROUP BY status", tel_args)}
    open_waar = tw + (" AND " if tw else " WHERE ") + f"status IN ({','.join('?' * len(db.OPEN_STATUSSEN))})"
    per_prio = {r[0]: r[1] for r in conn.execute(
        f"SELECT prioriteit, COUNT(*) FROM meldingen{open_waar} GROUP BY prioriteit",
        tel_args + db.OPEN_STATUSSEN)}

    return {
        "totaal": totaal,
        "meldingen": [dict(r) for r in rijen],
        "tellers": {"status": per_status, "prioriteit_open": per_prio},
    }


@app.get("/api/meldingen/{nummer}")
def melding_detail(nummer: str):
    m = haal_melding(nummer)
    m["acties"] = [dict(r) for r in conn.execute(
        "SELECT * FROM acties WHERE melding_id = ? ORDER BY tijdstip, id", (m["id"],))]
    m["gekoppeld"] = [dict(r) for r in conn.execute(
        "SELECT nummer, korte_omschrijving, status FROM meldingen WHERE hoofdmelding_id = ? ORDER BY nummer",
        (m["id"],))]
    return m


class NieuweMelding(BaseModel):
    klant_id: Optional[int] = None
    vestiging_id: Optional[int] = None
    melder_id: Optional[int] = None
    melder_naam: Optional[str] = None
    soort: str = "Incident"
    binnenkomst: str = "Telefoon"
    categorie: Optional[str] = None
    subcategorie: Optional[str] = None
    korte_omschrijving: str = Field(..., min_length=3, max_length=120)
    verzoek: str = ""
    impact: str = "Persoon"
    urgentie: str = "Normaal"
    behandelaarsgroep: str = "1e lijn Servicedesk"
    behandelaar_id: Optional[int] = None
    object_id: Optional[int] = None
    aangemaakt_door: str = "Servicedesk"


@app.post("/api/meldingen", status_code=201)
def maak_melding(data: NieuweMelding):
    if not data.melder_id and not (data.melder_naam or "").strip():
        raise HTTPException(422, "Kies een melder of vul een naam in")
    nu = datetime.now().replace(microsecond=0)
    prio = db.bereken_prioriteit(data.impact, data.urgentie)
    nummer = db.volgend_nummer(conn, nu)

    # Vestiging/klant van de melder overnemen als die niet is opgegeven
    if data.melder_id and not (data.klant_id and data.vestiging_id):
        p = conn.execute("SELECT klant_id, vestiging_id FROM personen WHERE id = ?", (data.melder_id,)).fetchone()
        if p:
            data.klant_id = data.klant_id or p["klant_id"]
            data.vestiging_id = data.vestiging_id or p["vestiging_id"]

    status = "In behandeling" if data.behandelaar_id else "Aangemeld"
    cur = conn.execute(
        """INSERT INTO meldingen (nummer, aangemeld_op, melder_id, melder_naam, klant_id, vestiging_id, soort,
               binnenkomst, categorie, subcategorie, korte_omschrijving, verzoek, impact, urgentie, prioriteit,
               status, behandelaarsgroep, behandelaar_id, object_id, streefdatum)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (nummer, nu.isoformat(), data.melder_id, data.melder_naam, data.klant_id, data.vestiging_id, data.soort,
         data.binnenkomst, data.categorie, data.subcategorie, data.korte_omschrijving.strip(), data.verzoek.strip(),
         data.impact, data.urgentie, prio, status, data.behandelaarsgroep, data.behandelaar_id, data.object_id,
         db.bereken_streefdatum(nu, prio).isoformat()),
    )
    log_actie(cur.lastrowid, "systeem", "Systeem",
              f"Melding aangemaakt ({data.binnenkomst.lower()}) door {data.aangemaakt_door}.", nu.isoformat())
    conn.commit()
    return melding_detail(nummer)


class Wijziging(BaseModel):
    status: Optional[str] = None
    impact: Optional[str] = None
    urgentie: Optional[str] = None
    behandelaarsgroep: Optional[str] = None
    behandelaar_id: Optional[int] = None
    categorie: Optional[str] = None
    subcategorie: Optional[str] = None
    korte_omschrijving: Optional[str] = None
    oplossing: Optional[str] = None
    door: str = "Servicedesk"


@app.patch("/api/meldingen/{nummer}")
def wijzig_melding(nummer: str, w: Wijziging):
    m = haal_melding(nummer)
    wijzigingen = w.model_dump(exclude_unset=True, exclude={"door"})
    if not wijzigingen:
        return melding_detail(nummer)

    teksten = []
    sets, args = [], []
    labels = {"status": "Status", "impact": "Impact", "urgentie": "Urgentie",
              "behandelaarsgroep": "Behandelaarsgroep", "categorie": "Categorie",
              "subcategorie": "Subcategorie", "korte_omschrijving": "Korte omschrijving"}

    for veld, waarde in wijzigingen.items():
        if veld == "oplossing":
            continue
        if veld == "behandelaar_id":
            oud = m["behandelaar"] or "niemand"
            nieuw = "niemand"
            if waarde:
                r = conn.execute("SELECT naam FROM behandelaars WHERE id = ?", (waarde,)).fetchone()
                nieuw = r["naam"] if r else "?"
            if m["behandelaar_id"] != waarde:
                teksten.append(f"Behandelaar gewijzigd van {oud} naar {nieuw}")
                sets.append("behandelaar_id = ?"); args.append(waarde)
                # Iemand pakt de melding op: 'Aangemeld' wordt 'In behandeling'
                if waarde and m["status"] == "Aangemeld" and "status" not in wijzigingen:
                    teksten.append("Status gewijzigd van 'Aangemeld' naar 'In behandeling'")
                    sets.append("status = ?"); args.append("In behandeling")
            continue
        if m.get(veld) != waarde:
            teksten.append(f"{labels.get(veld, veld)} gewijzigd van '{m.get(veld) or '-'}' naar '{waarde}'")
            sets.append(f"{veld} = ?"); args.append(waarde)

    # Prioriteit opnieuw berekenen bij impact/urgentie
    impact = wijzigingen.get("impact", m["impact"])
    urgentie = wijzigingen.get("urgentie", m["urgentie"])
    nieuwe_prio = db.bereken_prioriteit(impact, urgentie)
    if nieuwe_prio != m["prioriteit"]:
        teksten.append(f"Prioriteit herberekend: {m['prioriteit']} → {nieuwe_prio}")
        sets.append("prioriteit = ?"); args.append(nieuwe_prio)
        sets.append("streefdatum = ?")
        args.append(db.bereken_streefdatum(datetime.fromisoformat(m["aangemeld_op"]), nieuwe_prio).isoformat())

    nieuwe_status = wijzigingen.get("status", m["status"])
    if nieuwe_status in ("Afgemeld", "Gesloten") and m["status"] not in ("Afgemeld", "Gesloten"):
        sets.append("afgemeld_op = ?"); args.append(db.nu_iso())
    if nieuwe_status in db.OPEN_STATUSSEN and m["status"] not in db.OPEN_STATUSSEN:
        sets.append("afgemeld_op = NULL")
    if "oplossing" in wijzigingen and (wijzigingen["oplossing"] or "").strip():
        sets.append("oplossing = ?"); args.append(wijzigingen["oplossing"].strip())
        log_actie(m["id"], "publiek", w.door, "Oplossing: " + wijzigingen["oplossing"].strip())

    if sets:
        conn.execute(f"UPDATE meldingen SET {', '.join(sets)} WHERE id = ?", args + [m["id"]])
    for t in teksten:
        log_actie(m["id"], "systeem", "Systeem", f"{t} door {w.door}.")
    conn.commit()
    return melding_detail(nummer)


class NieuweActie(BaseModel):
    soort: str = Field("publiek", pattern="^(publiek|intern|melder)$")
    auteur: str = "Servicedesk"
    tekst: str = Field(..., min_length=1)


@app.post("/api/meldingen/{nummer}/acties", status_code=201)
def voeg_actie_toe(nummer: str, a: NieuweActie):
    m = haal_melding(nummer)
    log_actie(m["id"], a.soort, a.auteur, a.tekst.strip())
    # Een reactie van de melder zet 'wacht op gebruiker' terug naar 'in behandeling'
    if a.soort == "melder" and m["status"] == "Wacht op gebruiker":
        conn.execute("UPDATE meldingen SET status = 'In behandeling' WHERE id = ?", (m["id"],))
        log_actie(m["id"], "systeem", "Systeem", "Status gewijzigd naar 'In behandeling' na reactie melder.")
    conn.commit()
    return melding_detail(nummer)


@app.get("/api/statistiek")
def statistiek():
    """Kleine cijfers voor het dashboard-kopje."""
    open_ = conn.execute(
        f"SELECT COUNT(*) FROM meldingen WHERE status IN ({','.join('?' * len(db.OPEN_STATUSSEN))})",
        db.OPEN_STATUSSEN).fetchone()[0]
    vandaag = datetime.now().date().isoformat()
    vandaag_n = conn.execute("SELECT COUNT(*) FROM meldingen WHERE aangemeld_op >= ?", (vandaag,)).fetchone()[0]
    te_laat = conn.execute(
        f"""SELECT COUNT(*) FROM meldingen WHERE status IN ({','.join('?' * len(db.OPEN_STATUSSEN))})
            AND streefdatum < ?""", db.OPEN_STATUSSEN + [db.nu_iso()]).fetchone()[0]
    return {"open": open_, "vandaag": vandaag_n, "over_streeftijd": te_laat,
            "totaal": conn.execute("SELECT COUNT(*) FROM meldingen").fetchone()[0]}


# ------------------------------------------------------------------
# AI: vergelijkbare meldingen (embeddings via llama-server, zie ai.py)
# ------------------------------------------------------------------
@app.get("/api/ai/status")
def ai_status():
    return {
        "embeddings": ai.is_bereikbaar(),
        "embed_url": ai.EMBED_URL,
        "taalmodel": zoeken.is_bereikbaar(),
        "llm_url": zoeken.LLM_URL,
        "geindexeerd": ai.aantal_geindexeerd(conn),
        "totaal": conn.execute("SELECT COUNT(*) FROM meldingen").fetchone()[0],
    }


@app.get("/api/meldingen/{nummer}/vergelijkbaar")
def vergelijkbare_meldingen(nummer: str, aantal: int = Query(5, ge=1, le=20)):
    m = haal_melding(nummer)
    try:
        ai.indexeer_een(conn, m["id"])  # nieuwe of gewijzigde melding meteen bijwerken
        resultaten = ai.vergelijkbaar(conn, m["id"], aantal)
    except ai.EmbeddingFout as e:
        raise HTTPException(503, str(e))
    if not resultaten:
        return {"meldingen": [], "geindexeerd": ai.aantal_geindexeerd(conn)}

    scores = dict(resultaten)
    plekken = ",".join("?" * len(scores))
    rijen = {r["id"]: dict(r) for r in conn.execute(
        MELDING_SELECT + f" WHERE m.id IN ({plekken})", list(scores))}
    uit = []
    for mid, score in resultaten:
        r = rijen[mid]
        uit.append({
            "nummer": r["nummer"],
            "korte_omschrijving": r["korte_omschrijving"],
            "status": r["status"],
            "klant": r["klant"],
            "aangemeld_op": r["aangemeld_op"],
            "behandelaar": r["behandelaar"],
            "oplossing": r["oplossing"],
            "score": round(score, 3),
        })
    return {"meldingen": uit, "geindexeerd": ai.aantal_geindexeerd(conn)}


# ------------------------------------------------------------------
# AI: zoeken in gewone taal (taalmodel + embeddings, zie zoeken.py)
# ------------------------------------------------------------------
@app.get("/api/ai/zoek")
def ai_zoek(vraag: str = Query(..., min_length=2, max_length=300), filters: Optional[str] = None):
    """Zoek in gewone taal. Met `filters` (JSON) slaan we het taalmodel over:
    dat gebruikt de frontend als je een filter weghaalt."""
    waarschuwing = None
    if filters:
        try:
            filters = zoeken._schoon(json.loads(filters))
        except (ValueError, AttributeError):
            raise HTTPException(422, "Ongeldige filters")
    else:
        try:
            filters = zoeken.begrijp_vraag(conn, vraag)
        except zoeken.TaalmodelFout as e:
            # Zonder taalmodel: geen filters, alleen zoeken op betekenis met de hele vraag.
            filters = zoeken._schoon({"onderwerp": vraag})
            waarschuwing = f"{e}. Alleen gezocht op betekenis, zonder filters."
    try:
        resultaten, na_filters = zoeken.zoek(conn, filters)
        tip = zoeken.suggestie(conn, filters) if not resultaten else None
    except ai.EmbeddingFout as e:
        raise HTTPException(503, str(e))

    totaal = len(resultaten)
    resultaten = resultaten[:200]
    scores = dict(resultaten)
    rijen = {}
    if scores:
        plekken = ",".join("?" * len(scores))
        rijen = {r["id"]: dict(r) for r in conn.execute(MELDING_SELECT + f" WHERE m.id IN ({plekken})", list(scores))}
    meldingen = []
    for mid, score in resultaten:
        r = rijen[mid]
        r["score"] = round(score, 3) if score is not None else None
        meldingen.append(r)
    return {"vraag": vraag, "filters": filters, "waarschuwing": waarschuwing,
            "meldingen": meldingen, "totaal": totaal, "na_filters": na_filters, "suggestie": tip}


# ------------------------------------------------------------------
# AI: chat "Vraag het Doptesk" (zoeken + antwoord schrijven, zie chat.py)
# ------------------------------------------------------------------
class ChatBericht(BaseModel):
    rol: str = Field(..., pattern="^(gebruiker|assistent)$")
    tekst: str = Field(..., max_length=6000)


class ChatVraag(BaseModel):
    vraag: str = Field(..., min_length=2, max_length=500)
    geschiedenis: list[ChatBericht] = []
    melding: Optional[str] = None   # nummer van de melding waar de chat over gaat


def _beschrijf_filters(f: dict) -> str:
    delen = []
    if f.get("onderwerp"):
        delen.append(f"onderwerp '{f['onderwerp']}'")
    if f.get("klant"):
        delen.append(f"klant {f['klant']}")
    if f.get("van") or f.get("tot"):
        delen.append(f"periode {f.get('van') or '...'} t/m {f.get('tot') or '...'}")
    if (f.get("status") or "alle") != "alle":
        delen.append(f"status {f['status']}")
    for k in ("behandelaarsgroep", "behandelaar", "prioriteit"):
        if f.get(k):
            delen.append(f"{k} {f[k]}")
    return ", ".join(delen) or "geen filters"


@app.post("/api/ai/chat")
def ai_chat(v: ChatVraag):
    """Antwoord als een stroom JSON-regels: eerst de bronnen, dan de tekst stukje voor stukje."""
    huidige = haal_melding(v.melding) if v.melding else None
    if huidige:
        # Chat over één melding: de bronnen zijn de meldingen die er het meest op lijken
        # (net als het paneel "vergelijkbare meldingen"). Het taalmodel hoeft dan niet te zoeken.
        filters = zoeken._schoon({"onderwerp": f"vergelijkbaar met {huidige['nummer']}"})
        tip = None
        try:
            ai.indexeer_een(conn, huidige["id"])
            resultaten = ai.vergelijkbaar(conn, huidige["id"], chat.MAX_BRONNEN)
        except ai.EmbeddingFout as e:
            raise HTTPException(503, f"{e}. Start eerst start-embedding.bat.")
    else:
        eerder = [b.tekst for b in v.geschiedenis if b.rol == "gebruiker"]
        try:
            filters = zoeken.begrijp_vraag(conn, v.vraag, eerder=eerder)
        except zoeken.TaalmodelFout as e:
            raise HTTPException(503, f"{e}. Start eerst start-llm.bat.")
        try:
            resultaten, _ = zoeken.zoek(conn, filters)
            tip = zoeken.suggestie(conn, filters) if not resultaten else None
        except ai.EmbeddingFout as e:
            raise HTTPException(503, f"{e}. Start eerst start-embedding.bat.")

    bron_ids = [mid for mid, _ in resultaten[:chat.MAX_BRONNEN]]
    context = {
        "zonder_onderwerp": not filters.get("onderwerp"),
        "meer": len(resultaten) if len(resultaten) > len(bron_ids) else 0,
        "gezocht": _beschrijf_filters(filters),
        "suggestie": tip["zonder"] if tip else None,
    }
    berichten = chat.bouw_berichten(conn, v.vraag, [b.model_dump() for b in v.geschiedenis], bron_ids, context,
                                    huidige["id"] if huidige else None)

    scores = dict(resultaten)
    bronnen = []
    for mid in bron_ids:
        r = conn.execute("""SELECT m.nummer, m.korte_omschrijving, m.status, m.aangemeld_op, k.naam AS klant
                            FROM meldingen m LEFT JOIN klanten k ON k.id = m.klant_id WHERE m.id = ?""",
                         (mid,)).fetchone()
        bronnen.append({**dict(r), "score": round(scores[mid], 3) if scores[mid] is not None else None})

    def regel(obj) -> str:
        return json.dumps(obj, ensure_ascii=False) + "\n"

    def stroom():
        yield regel({"type": "bronnen", "filters": filters, "bronnen": bronnen, "totaal": len(resultaten)})
        try:
            for stukje in chat.stream_antwoord(berichten):
                yield regel({"type": "tekst", "tekst": stukje})
        except zoeken.TaalmodelFout as e:
            yield regel({"type": "fout", "fout": str(e)})
        yield regel({"type": "klaar"})

    return StreamingResponse(stroom(), media_type="application/x-ndjson")


# ------------------------------------------------------------------
# Frontend
# ------------------------------------------------------------------
app.mount("/static", StaticFiles(directory=HIER / "static"), name="static")


@app.get("/")
def index():
    return FileResponse(HIER / "static" / "index.html")
