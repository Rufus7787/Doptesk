"""AI-koppeling: embeddings via een lokale llama-server.

Start het embedding-model als tweede llama-server, bijvoorbeeld:

    llama-server -m Qwen3-Embedding-0.6B-Q8_0.gguf --embedding --pooling last --port 8081 -ngl 0

Elke melding wordt omgezet in een vector (een rij getallen). Meldingen die over
hetzelfde probleem gaan, krijgen vectoren die op elkaar lijken. Zo vinden we
"vergelijkbare meldingen", ook als er heel andere woorden in staan.

Er zijn geen extra Python-pakketten nodig: de vectoren staan als bytes in SQLite
en de vergelijking (cosinus-gelijkenis) doen we met gewone Python.
"""
import hashlib
import json
import math
import os
import sqlite3
import urllib.error
import urllib.request
from array import array

EMBED_URL = os.environ.get("EMBED_URL", "http://127.0.0.1:8081/v1/embeddings")
TIMEOUT = 60

# Qwen3-Embedding werkt het best als de zoekvraag een korte (Engelse) instructie meekrijgt.
# De opgeslagen meldingen (de "documenten") krijgen die instructie niet.
ZOEK_INSTRUCTIE = "Given a new IT service desk ticket, retrieve earlier tickets about the same problem"

SCHEMA = """
CREATE TABLE IF NOT EXISTS embeddings (
    melding_id  INTEGER PRIMARY KEY REFERENCES meldingen(id) ON DELETE CASCADE,
    tekst_hash  TEXT NOT NULL,
    vector      BLOB NOT NULL
);
"""


class EmbeddingFout(Exception):
    """Het embedding-model is niet bereikbaar of gaf een fout."""


def maak_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


# ------------------------------------------------------------------
# Tekst van een melding
# ------------------------------------------------------------------
def melding_tekst(conn: sqlite3.Connection, melding_id: int) -> str:
    """De tekst die we van een melding embedden.

    Omschrijving, verzoek, categorie, oplossing en de inhoudelijke acties
    (geen systeemregels). Bij slordige meldingen ("werkt niet") staat de echte
    informatie namelijk vaak pas in het logboek.
    """
    m = conn.execute(
        """SELECT korte_omschrijving, verzoek, categorie, subcategorie, oplossing
           FROM meldingen WHERE id = ?""", (melding_id,)).fetchone()
    if not m:
        return ""
    delen = [m["korte_omschrijving"] or ""]
    if m["categorie"]:
        delen.append(f"Categorie: {m['categorie']} / {m['subcategorie'] or '-'}")
    if m["verzoek"]:
        delen.append(m["verzoek"])
    acties = conn.execute(
        "SELECT tekst FROM acties WHERE melding_id = ? AND soort != 'systeem' ORDER BY tijdstip, id",
        (melding_id,)).fetchall()
    for a in acties:
        delen.append(a["tekst"])
    if m["oplossing"]:
        delen.append("Oplossing: " + m["oplossing"])
    tekst = "\n".join(d.strip() for d in delen if d and d.strip())
    return tekst[:2000]  # ruim genoeg; houdt het model snel


def _hash(tekst: str) -> str:
    return hashlib.sha1(tekst.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------
# Praten met llama-server
# ------------------------------------------------------------------
def embed(teksten: list[str]) -> list[list[float]]:
    """Stuur teksten naar llama-server en krijg genormaliseerde vectoren terug."""
    body = json.dumps({"input": teksten}).encode("utf-8")
    req = urllib.request.Request(EMBED_URL, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            data = json.loads(res.read())
    except urllib.error.HTTPError as e:
        raise EmbeddingFout(f"llama-server gaf fout {e.code}: {e.read()[:200]!r}") from e
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise EmbeddingFout(f"Embedding-model niet bereikbaar op {EMBED_URL}") from e

    items = sorted(data["data"], key=lambda d: d["index"])
    return [_normaliseer(d["embedding"]) for d in items]


def _normaliseer(v: list[float]) -> list[float]:
    lengte = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / lengte for x in v]


def is_bereikbaar() -> bool:
    try:
        embed(["test"])
        return True
    except EmbeddingFout:
        return False


def zoekvraag(tekst: str) -> str:
    return f"Instruct: {ZOEK_INSTRUCTIE}\nQuery: {tekst}"


# ------------------------------------------------------------------
# Opslaan en ophalen
# ------------------------------------------------------------------
def _naar_bytes(v: list[float]) -> bytes:
    return array("f", v).tobytes()


def _uit_bytes(b: bytes) -> array:
    a = array("f")
    a.frombytes(b)
    return a


def indexeer(conn: sqlite3.Connection, batch: int = 16, voortgang=None) -> int:
    """Maak embeddings voor alle meldingen die nieuw of gewijzigd zijn.

    Geeft het aantal bijgewerkte meldingen terug.
    """
    maak_schema(conn)
    bekend = {r["melding_id"]: r["tekst_hash"] for r in conn.execute("SELECT melding_id, tekst_hash FROM embeddings")}
    te_doen = []
    for (mid,) in conn.execute("SELECT id FROM meldingen ORDER BY id").fetchall():
        tekst = melding_tekst(conn, mid)
        h = _hash(tekst)
        if bekend.get(mid) != h:
            te_doen.append((mid, tekst, h))

    for i in range(0, len(te_doen), batch):
        stuk = te_doen[i:i + batch]
        vectoren = embed([t for _, t, _ in stuk])
        conn.executemany(
            "INSERT OR REPLACE INTO embeddings (melding_id, tekst_hash, vector) VALUES (?,?,?)",
            [(mid, h, _naar_bytes(v)) for (mid, _, h), v in zip(stuk, vectoren)],
        )
        conn.commit()
        if voortgang:
            voortgang(min(i + batch, len(te_doen)), len(te_doen))
    return len(te_doen)


def indexeer_een(conn: sqlite3.Connection, melding_id: int) -> None:
    """Werk de embedding van één melding bij als de tekst veranderd is."""
    tekst = melding_tekst(conn, melding_id)
    h = _hash(tekst)
    rij = conn.execute("SELECT tekst_hash FROM embeddings WHERE melding_id = ?", (melding_id,)).fetchone()
    if rij and rij["tekst_hash"] == h:
        return
    [v] = embed([tekst])
    conn.execute("INSERT OR REPLACE INTO embeddings (melding_id, tekst_hash, vector) VALUES (?,?,?)",
                 (melding_id, h, _naar_bytes(v)))
    conn.commit()


def _gelijkenis(a, b) -> float:
    # Vectoren zijn genormaliseerd, dus het inproduct is de cosinus-gelijkenis.
    return sum(x * y for x, y in zip(a, b))


def vergelijkbaar(conn: sqlite3.Connection, melding_id: int, aantal: int = 5) -> list[tuple[int, float]]:
    """Geef (melding_id, score) van de meldingen die het meest op deze lijken.

    Voor de zoekvraag gebruiken we alleen wat de behandelaar op dat moment weet:
    omschrijving, verzoek en logboek, maar níet de eigen oplossing. Zo werkt het
    ook voor een melding die net binnenkomt.
    """
    m = conn.execute("SELECT id, hoofdmelding_id, oplossing FROM meldingen WHERE id = ?", (melding_id,)).fetchone()
    tekst = melding_tekst(conn, melding_id)
    if m["oplossing"]:
        tekst = tekst.split("\nOplossing: ")[0]
    [q] = embed([zoekvraag(tekst)])

    # Meldingen van dezelfde storing tonen we al als "gekoppeld"; die slaan we over.
    overslaan = {melding_id}
    storing = m["hoofdmelding_id"] or melding_id
    overslaan.add(storing)
    overslaan.update(r[0] for r in conn.execute("SELECT id FROM meldingen WHERE hoofdmelding_id = ?", (storing,)))

    scores = []
    for rij in conn.execute("SELECT melding_id, vector FROM embeddings"):
        if rij["melding_id"] in overslaan:
            continue
        scores.append((rij["melding_id"], _gelijkenis(q, _uit_bytes(rij["vector"]))))
    scores.sort(key=lambda s: s[1], reverse=True)
    return scores[:aantal]


def aantal_geindexeerd(conn: sqlite3.Connection) -> int:
    maak_schema(conn)
    return conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]
