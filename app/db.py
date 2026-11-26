"""Database-laag: schema, verbinding en gedeelde constanten.

Alles staat in één SQLite-bestand (servicedesk.db) naast dit script.
"""
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PAD = Path(__file__).resolve().parent / "servicedesk.db"

# ------------------------------------------------------------------
# Vaste keuzelijsten (zoals de "instellingen" in een ITSM-pakket)
# ------------------------------------------------------------------
STATUSSEN = [
    "Aangemeld",
    "In behandeling",
    "Wacht op gebruiker",
    "Wacht op leverancier",
    "Afgemeld",
    "Gesloten",
]
OPEN_STATUSSEN = STATUSSEN[:4]

IMPACTS = ["Persoon", "Afdeling", "Vestiging", "Organisatie"]
URGENTIES = ["Laag", "Normaal", "Hoog", "Kritiek"]
PRIORITEITEN = ["P1", "P2", "P3", "P4"]
PRIORITEIT_LABEL = {"P1": "P1 · Kritiek", "P2": "P2 · Hoog", "P3": "P3 · Normaal", "P4": "P4 · Laag"}
# Streeftijd per prioriteit (in uren)
STREEFTIJD_UREN = {"P1": 4, "P2": 8, "P3": 24 * 3, "P4": 24 * 5}

SOORTEN = ["Incident", "Verzoek", "Vraag", "Klacht"]
BINNENKOMST = ["Telefoon", "E-mail", "Selfservice portal", "Chat", "Balie"]

BEHANDELAARSGROEPEN = [
    "1e lijn Servicedesk",
    "2e lijn Werkplek",
    "2e lijn Netwerk & Security",
    "2e lijn Microsoft 365",
    "2e lijn Applicaties",
]

CATEGORIEEN = {
    "Werkplek": ["Laptop", "Desktop", "Monitor", "Docking & randapparatuur", "Mobiele telefoon"],
    "Printen & scannen": ["Printer", "Scannen", "Printserver"],
    "Netwerk": ["VPN", "Wifi", "Internet", "Netwerkschijf"],
    "Microsoft 365": ["Outlook", "Teams", "OneDrive & SharePoint", "Licenties"],
    "Accounts & toegang": ["Wachtwoord", "MFA", "Rechten", "Nieuwe medewerker", "Uit dienst"],
    "Applicaties": ["Branchepakket", "Adobe", "Browser", "Overige software"],
}


def bereken_prioriteit(impact: str, urgentie: str) -> str:
    """Impact x urgentie-matrix, zoals in de meeste ITSM-pakketten."""
    i = IMPACTS.index(impact) if impact in IMPACTS else 0
    u = URGENTIES.index(urgentie) if urgentie in URGENTIES else 1
    score = i + u
    if score >= 5:
        return "P1"
    if score == 4 or u == 3:
        return "P2"
    if score >= 2:
        return "P3"
    return "P4"


def bereken_streefdatum(aangemeld: datetime, prioriteit: str) -> datetime:
    return aangemeld + timedelta(hours=STREEFTIJD_UREN.get(prioriteit, 72))


# ------------------------------------------------------------------
# Schema
# ------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS klanten (
    id        INTEGER PRIMARY KEY,
    naam      TEXT NOT NULL,
    sector    TEXT,
    domein    TEXT
);

CREATE TABLE IF NOT EXISTS vestigingen (
    id        INTEGER PRIMARY KEY,
    klant_id  INTEGER NOT NULL REFERENCES klanten(id),
    naam      TEXT NOT NULL,
    plaats    TEXT
);

CREATE TABLE IF NOT EXISTS personen (
    id            INTEGER PRIMARY KEY,
    klant_id      INTEGER NOT NULL REFERENCES klanten(id),
    vestiging_id  INTEGER REFERENCES vestigingen(id),
    naam          TEXT NOT NULL,
    email         TEXT,
    telefoon      TEXT,
    afdeling      TEXT,
    functie       TEXT
);

CREATE TABLE IF NOT EXISTS objecten (
    id            INTEGER PRIMARY KEY,
    klant_id      INTEGER NOT NULL REFERENCES klanten(id),
    vestiging_id  INTEGER REFERENCES vestigingen(id),
    code          TEXT NOT NULL,
    soort         TEXT,
    omschrijving  TEXT
);

CREATE TABLE IF NOT EXISTS behandelaars (
    id     INTEGER PRIMARY KEY,
    naam   TEXT NOT NULL,
    groep  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meldingen (
    id                 INTEGER PRIMARY KEY,
    nummer             TEXT UNIQUE NOT NULL,
    aangemeld_op       TEXT NOT NULL,
    melder_id          INTEGER REFERENCES personen(id),
    melder_naam        TEXT,            -- vrije naam als de melder (nog) niet bekend is
    klant_id           INTEGER REFERENCES klanten(id),
    vestiging_id       INTEGER REFERENCES vestigingen(id),
    soort              TEXT NOT NULL DEFAULT 'Incident',
    binnenkomst        TEXT NOT NULL DEFAULT 'Telefoon',
    categorie          TEXT,
    subcategorie       TEXT,
    korte_omschrijving TEXT NOT NULL,
    verzoek            TEXT,
    impact             TEXT NOT NULL DEFAULT 'Persoon',
    urgentie           TEXT NOT NULL DEFAULT 'Normaal',
    prioriteit         TEXT NOT NULL DEFAULT 'P4',
    status             TEXT NOT NULL DEFAULT 'Aangemeld',
    behandelaarsgroep  TEXT,
    behandelaar_id     INTEGER REFERENCES behandelaars(id),
    object_id          INTEGER REFERENCES objecten(id),
    hoofdmelding_id    INTEGER REFERENCES meldingen(id),  -- koppeling bij een storing
    streefdatum        TEXT,
    afgemeld_op        TEXT,
    oplossing          TEXT
);

CREATE TABLE IF NOT EXISTS acties (
    id           INTEGER PRIMARY KEY,
    melding_id   INTEGER NOT NULL REFERENCES meldingen(id),
    soort        TEXT NOT NULL,   -- 'publiek' | 'intern' | 'systeem' | 'melder'
    auteur       TEXT,
    tekst        TEXT NOT NULL,
    tijdstip     TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_meldingen_status ON meldingen(status);
CREATE INDEX IF NOT EXISTS idx_meldingen_klant ON meldingen(klant_id);
CREATE INDEX IF NOT EXISTS idx_meldingen_aangemeld ON meldingen(aangemeld_op);
CREATE INDEX IF NOT EXISTS idx_acties_melding ON acties(melding_id);
"""


def verbind(pad: Path = DB_PAD) -> sqlite3.Connection:
    conn = sqlite3.connect(pad, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def maak_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def volgend_nummer(conn: sqlite3.Connection, moment: datetime) -> str:
    """Meldingnummer in de vorm M2611 042 (M + jaar + maand + volgnummer)."""
    prefix = f"M{moment:%y%m}"
    rij = conn.execute(
        "SELECT nummer FROM meldingen WHERE nummer LIKE ? ORDER BY nummer DESC LIMIT 1",
        (prefix + " %",),
    ).fetchone()
    volg = int(rij["nummer"].split(" ")[1]) + 1 if rij else 1
    return f"{prefix} {volg:03d}"


def nu_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()
