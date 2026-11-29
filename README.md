# Servicedesk-demo

Een nagebouwde servicedesk-omgeving (in de stijl van een ITSM-pakket zoals TOPdesk) met fictieve klanten en ongeveer 600 neptickets. Hij is bedoeld als basis om AI-hulpmiddelen op te demonstreren: zoeken in oude meldingen, velden automatisch invullen en spraak omzetten naar een ingevuld ticket.

Alle bedrijven, personen, e-mailadressen en meldingen zijn verzonnen.

## Starten (Windows)

Dubbelklik op `start.bat`. De eerste keer gebeurt dit:
1. er wordt een virtuele Python-omgeving (`.venv`) aangemaakt,
2. FastAPI en uvicorn worden geïnstalleerd,
3. de database wordt gevuld met neptickets.

Daarna opent de browser op http://127.0.0.1:8000.

Je hebt Python 3.11 of nieuwer nodig.

## Neptickets opnieuw genereren

De tickets worden rond de huidige datum gemaakt. Draai dit vlak voor een demo, dan ziet de wachtrij er vers uit:

```
.venv\Scripts\python.exe app\genereer_data.py --opnieuw
```

Opties:
- `--maanden 6` hoeveel maanden terug
- `--drukte 1.5` meer of minder tickets
- `--seed 42` ander getal = andere tickets

## Wat zit er in de data

- **8 fictieve klanten** (gemeente, zorggroep, bouwbedrijf, accountants, school, transport, advocaten, woningcorporatie) met vestigingen, ~235 medewerkers en objecten (laptops, printers, telefoons).
- **13 behandelaars** verdeeld over 1e lijn en vier 2e-lijnsgroepen.
- **27 terugkerende problemen** (`app/scenarios.py`), elk met een diagnose en een oplossing in het logboek. Voorbeelden:
  - printer bij Zorggroep Meerzicht met steeds "papierstoring lade 2" (servicecontract SC-4471),
  - Outlook dat vastloopt na een update door een invoegtoepassing,
  - "Sessie verlopen" in het branchepakket na Windows-updates.
- **2 storingen** met een hoofdmelding en gekoppelde meldingen (core switch op het Stadhuis van Gemeente Lindewaard; een storing bij Microsoft).
- **Slordige meldingen** ("werkt niet", "pc doet raar, graag bellen") waarbij de echte informatie pas later in het logboek staat.

## AI: vergelijkbare meldingen

In het detailscherm van een melding staat rechts een paneel **Vergelijkbare meldingen**. Dat zoekt op betekenis in plaats van op losse woorden, met een lokaal embedding-model. Er gaat geen data naar de cloud.

1. Start het embedding-model als tweede llama-server, naast je gewone model:
   ```
   llama-server -m C:\pad\naar\Qwen3-Embedding-0.6B-Q8_0.gguf --embedding --pooling last --port 8081 -ngl 0
   ```
   `-ngl 0` laat het op de CPU draaien, zodat je GPU vrij blijft voor het grote model.
2. Maak eenmalig de embeddings van alle meldingen:
   ```
   .venv\Scripts\python.exe app\indexeer.py
   ```
   Dit kun je altijd opnieuw draaien; alleen nieuwe of gewijzigde meldingen worden opnieuw berekend. Een nieuwe melding die je opent, wordt ook meteen bijgewerkt.
3. Start de servicedesk zoals altijd. Draait het embedding-model niet, dan werkt alles gewoon, maar zonder het AI-paneel.

Draait het model op een ander adres, zet dan de omgevingsvariabele `EMBED_URL` (standaard `http://127.0.0.1:8081/v1/embeddings`).

Na `genereer_data.py --opnieuw` moet je `indexeer.py` ook opnieuw draaien.

## Opbouw

```
start.bat               start alles
requirements.txt
app/
  server.py             REST API (FastAPI)
  db.py                 database-schema en keuzelijsten
  scenarios.py          klanten, behandelaars en probleemscenario's
  genereer_data.py      vult de database
  ai.py                 koppeling met het embedding-model (llama-server)
  indexeer.py           maakt de embeddings van alle meldingen
  servicedesk.db        SQLite-database (wordt gegenereerd)
  static/index.html     de webinterface
```

### API (voor de AI-koppeling straks)

| Methode | Pad | Wat |
|---|---|---|
| GET | `/api/meta` | keuzelijsten (statussen, categorieën, groepen, klanten…) |
| GET | `/api/meldingen?q=&status=&klant_id=…` | lijst met filters |
| GET | `/api/meldingen/{nummer}` | één melding met logboek |
| POST | `/api/meldingen` | nieuwe melding |
| PATCH | `/api/meldingen/{nummer}` | velden wijzigen / afmelden met oplossing |
| POST | `/api/meldingen/{nummer}/acties` | actie toevoegen |
| GET | `/api/klanten/{id}` | vestigingen, personen en objecten van een klant |
| GET | `/api/personen?q=` | personen zoeken |
| GET | `/api/meldingen/{nummer}/vergelijkbaar` | meest vergelijkbare meldingen (AI) |
| GET | `/api/ai/status` | draait het embedding-model, hoeveel meldingen zijn geïndexeerd |

Automatische documentatie: http://127.0.0.1:8000/docs

## Volgende stappen

1. ~~Vergelijkbare meldingen in het detailscherm~~ (klaar)
2. Zoeken in gewone taal in de zoekbalk, met dezelfde embeddings.
3. Velden automatisch invullen vanuit vrije tekst via llama-server (JSON-uitvoer).
4. Spraak naar ticket: Whisper lokaal, het transcript vult het formulier "Nieuwe melding".
