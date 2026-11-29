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
  zoeken.py             zoeken in gewone taal (taalmodel + embeddings)
  chat.py               chat "Vraag het Doptesk" (RAG: zoeken + antwoord schrijven)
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
| GET | `/api/ai/status` | draaien embedding-model en taalmodel, hoeveel meldingen zijn geïndexeerd |
| GET | `/api/ai/zoek?vraag=...` | zoeken in gewone taal (AI) |
| POST | `/api/ai/chat` | chat: antwoord op een vraag, als stroom JSON-regels (AI) |

Automatische documentatie: http://127.0.0.1:8000/docs

## AI: zoeken in gewone taal

Klik in de zoekbalk op **✨ AI** (of druk Ctrl+K) en typ een vraag, bijvoorbeeld *"printerproblemen bij de zorggroep vorige maand"* of *"alle open meldingen van de gemeente"*. Druk op Enter.

1. Je gewone taalmodel (llama-server, bijv. Qwen 27B) haalt de filters uit de vraag: klant, periode, status, behandelaar(sgroep), prioriteit en het onderwerp. Boven de resultaten zie je hoe de AI de vraag heeft opgevat.
2. De meldingen die door de filters komen, worden met het embedding-model gesorteerd op hoe goed ze bij het onderwerp passen.

Op categorie wordt bewust niet gefilterd: slordige meldingen staan vaak in de verkeerde categorie, en via de betekenis vind je ze toch.

Nodig: het embedding-model (zie hierboven) én een taalmodel op `http://127.0.0.1:8080`. Daarvoor is er `start-llm.bat` (Qwen 27B op de GPU, zonder beeldherkenning en met een kleinere context, zodat er VRAM overblijft). Pas bovenin het pad naar je model aan. Ander adres? Zet de omgevingsvariabele `LLM_URL` (standaard `http://127.0.0.1:8080/v1/chat/completions`). Draait het taalmodel niet, dan zoekt Doptesk alleen op betekenis, zonder filters.

Komen er te veel of te weinig resultaten, stel dan `MARGE` en `MIN_SCORE` bij in `app/zoeken.py`.

## AI: Vraag het Doptesk (chat)

Rechtsboven zit de knop **✨ Vraag Doptesk**. Die opent een chatpaneel waarin je vragen stelt over eerdere meldingen, bijvoorbeeld *"Hoe hebben we de storing aan lade 2 bij de zorggroep opgelost?"*. Je krijgt een echt antwoord: wie wat deed, wanneer, bij welke klant en wat de oplossing was. Meldingnummers in het antwoord zijn klikbaar, en onder het antwoord staan de gebruikte bronnen. Je kunt doorvragen ("en bij de gemeente?").

Dit heet RAG (Retrieval-Augmented Generation): eerst zoeken met dezelfde stappen als het AI-zoeken, daarna krijgt het taalmodel de beste meldingen (met logboek en oplossing) mee en schrijft het een antwoord op basis van alleen die meldingen. Het antwoord verschijnt woord voor woord. Nodig: het taalmodel én het embedding-model.

## Volgende stappen

1. ~~Vergelijkbare meldingen in het detailscherm~~ (klaar)
2. ~~Zoeken in gewone taal in de zoekbalk~~ (klaar), plus de chat "Vraag het Doptesk"
3. Velden automatisch invullen vanuit vrije tekst via llama-server (JSON-uitvoer).
4. Spraak naar ticket: Whisper lokaal, het transcript vult het formulier "Nieuwe melding".
