"""Vult de database met fictieve klanten, personen en ~600 neptickets.

Gebruik:
    python genereer_data.py              # maakt servicedesk.db aan (overschrijft niet)
    python genereer_data.py --opnieuw    # gooit de database weg en genereert alles opnieuw
    python genereer_data.py --opnieuw --maanden 3 --seed 7

De tickets worden gegenereerd rond de huidige datum, zodat de wachtrij er altijd
"vers" uitziet. Draai het script dus gerust opnieuw vlak voor een demo.
"""
import argparse
import random
import unicodedata
from collections import defaultdict
from datetime import datetime, timedelta

import db
from scenarios import (ACHTERNAMEN, BEHANDELAARS, FUNCTIES, KLANTEN, OBJECT_SOORTEN, SCENARIOS,
                       SLORDIGE_ONDERWERPEN, SLORDIGE_VERZOEKEN, STORINGEN, VOORNAMEN)

WERKDAG_START = 8.0   # 08:00
WERKDAG_EIND = 17.5   # 17:30


# ------------------------------------------------------------------
# Tijd-hulpjes
# ------------------------------------------------------------------
def is_werkdag(d: datetime) -> bool:
    return d.weekday() < 5


def naar_werktijd(d: datetime) -> datetime:
    """Schuif een moment op naar de eerstvolgende werktijd."""
    while True:
        uur = d.hour + d.minute / 60
        if not is_werkdag(d):
            d = (d + timedelta(days=1)).replace(hour=8, minute=0, second=0)
            continue
        if uur < WERKDAG_START:
            return d.replace(hour=8, minute=random.randint(0, 20), second=0)
        if uur >= WERKDAG_EIND:
            d = (d + timedelta(days=1)).replace(hour=8, minute=0, second=0)
            continue
        return d


def plus_werkuren(d: datetime, uren: float) -> datetime:
    """Tel werkuren op (sla avonden en weekenden over)."""
    d = naar_werktijd(d)
    resterend = uren
    while resterend > 0:
        einde_dag = d.replace(hour=17, minute=30, second=0)
        beschikbaar = (einde_dag - d).total_seconds() / 3600
        if resterend <= beschikbaar:
            return d + timedelta(hours=resterend)
        resterend -= beschikbaar
        d = naar_werktijd(einde_dag + timedelta(minutes=1))
    return d


def willekeurig_werkmoment(van: datetime, tot: datetime) -> datetime:
    for _ in range(200):
        t = van + (tot - van) * random.random()
        if not is_werkdag(t):
            continue
        # Meer meldingen 's ochtends dan 's middags
        uur = random.choices(range(8, 18), weights=[10, 14, 12, 10, 6, 8, 8, 6, 5, 2])[0]
        t = t.replace(hour=uur, minute=random.randint(0, 59), second=random.randint(0, 59), microsecond=0)
        if van <= t <= tot:
            return t
    return naar_werktijd(tot - timedelta(hours=1))


# ------------------------------------------------------------------
# Tekst-hulpjes
# ------------------------------------------------------------------
class Vulling(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def vul(tekst: str, **waarden) -> str:
    return tekst.format_map(Vulling(waarden))


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return s.lower().replace(" ", "").replace("-", "")


# ------------------------------------------------------------------
# Stamgegevens
# ------------------------------------------------------------------
def maak_stamgegevens(conn):
    klant_info = {}
    gebruikte_namen = set()
    for k in KLANTEN:
        cur = conn.execute("INSERT INTO klanten (naam, sector, domein) VALUES (?,?,?)",
                           (k["naam"], k["sector"], k["domein"]))
        kid = cur.lastrowid
        vest = []
        for naam, plaats in k["vestigingen"]:
            vid = conn.execute("INSERT INTO vestigingen (klant_id, naam, plaats) VALUES (?,?,?)",
                               (kid, naam, plaats)).lastrowid
            vest.append({"id": vid, "naam": naam})

        personen = []
        for _ in range(k["personen"]):
            while True:
                voornaam, achternaam = random.choice(VOORNAMEN), random.choice(ACHTERNAMEN)
                if (voornaam, achternaam, kid) not in gebruikte_namen:
                    gebruikte_namen.add((voornaam, achternaam, kid))
                    break
            naam = f"{voornaam} {achternaam}"
            v = random.choice(vest)
            afd = random.choice(k["afdelingen"])
            email = f"{slug(voornaam)}.{slug(achternaam)}@{k['domein']}"
            tel = f"06-{random.randint(10000000, 99999999)}"
            pid = conn.execute(
                """INSERT INTO personen (klant_id, vestiging_id, naam, email, telefoon, afdeling, functie)
                   VALUES (?,?,?,?,?,?,?)""",
                (kid, v["id"], naam, email, tel, afd, random.choice(FUNCTIES))).lastrowid
            personen.append({"id": pid, "naam": naam, "voornaam": voornaam, "vestiging": v, "afdeling": afd})

        objecten = defaultdict(list)
        teller = defaultdict(int)
        for v in vest:
            for soort, prefix, omschrijvingen, aantal in OBJECT_SOORTEN:
                for _ in range(aantal):
                    teller[prefix] += 1
                    code = f"{prefix}-{kid:02d}{teller[prefix]:03d}"
                    oid = conn.execute(
                        "INSERT INTO objecten (klant_id, vestiging_id, code, soort, omschrijving) VALUES (?,?,?,?,?)",
                        (kid, v["id"], code, soort, random.choice(omschrijvingen))).lastrowid
                    objecten[soort].append({"id": oid, "code": code, "vestiging_id": v["id"]})

        klant_info[k["key"]] = {"id": kid, "def": k, "vestigingen": vest, "personen": personen, "objecten": objecten}

    behandelaars = defaultdict(list)
    for naam, groep in BEHANDELAARS:
        bid = conn.execute("INSERT INTO behandelaars (naam, groep) VALUES (?,?)", (naam, groep)).lastrowid
        behandelaars[groep].append({"id": bid, "naam": naam})
    conn.commit()
    return klant_info, behandelaars


# ------------------------------------------------------------------
# Eén melding opbouwen uit een scenario
# ------------------------------------------------------------------
def kies_binnenkomst(scenario):
    if "binnenkomst" in scenario:
        return random.choice(scenario["binnenkomst"])
    return random.choices(db.BINNENKOMST, weights=[50, 25, 15, 7, 3])[0]


def bouw_melding(scenario, klant, behandelaars, moment, nu, slordig=False):
    k = klant["def"]
    melder = random.choice(klant["personen"])
    obj = None
    if scenario.get("object"):
        kandidaten = klant["objecten"].get(scenario["object"], [])
        dichtbij = [o for o in kandidaten if o["vestiging_id"] == melder["vestiging"]["id"]] or kandidaten
        if dichtbij:
            obj = random.choice(dichtbij)

    waarden = dict(app=k["app"], object=obj["code"] if obj else "", afdeling=melder["afdeling"],
                   vestiging=melder["vestiging"]["naam"], klant=k["naam"], voornaam=melder["voornaam"])
    onderwerp = vul(random.choice(scenario["onderwerpen"]), **waarden)
    onderwerp = onderwerp[0].upper() + onderwerp[1:]
    verzoek = vul(random.choice(scenario["verzoeken"]), **waarden)
    oplossing = vul(random.choice(scenario["oplossingen"]), **waarden)

    binnenkomst = kies_binnenkomst(scenario)
    impact = random.choice(scenario["impact"])
    urgentie = random.choice(scenario["urgentie"])
    prio = db.bereken_prioriteit(impact, urgentie)
    lijn1 = scenario.get("lijn1", False)
    eerste_lijn = random.choice(behandelaars["1e lijn Servicedesk"])
    doelgroep = scenario["groep"]
    tweede = random.choice(behandelaars[doelgroep])

    echte_verzoek = verzoek
    if slordig:
        onderwerp = random.choice(SLORDIGE_ONDERWERPEN)
        verzoek = random.choice(SLORDIGE_VERZOEKEN)
        binnenkomst = random.choice(["Telefoon", "E-mail"])
        lijn1 = False

    events = []   # (tijd, soort, auteur, tekst, status_na)
    t = moment
    if binnenkomst in ("Telefoon", "Balie", "Chat"):
        events.append((t, "systeem", "Systeem", f"Melding aangemaakt ({binnenkomst.lower()}) door {eerste_lijn['naam']}.", None))
    elif binnenkomst == "Selfservice portal":
        events.append((t, "systeem", "Systeem", f"Melding aangemaakt via de selfservice portal door {melder['naam']}.", None))
    else:
        events.append((t, "systeem", "Systeem", f"Melding aangemaakt uit e-mail van {melder['naam']}.", None))

    afhandelaar = eerste_lijn

    if slordig:
        t = plus_werkuren(t, random.uniform(0.3, 2))
        events.append((t, "publiek", eerste_lijn["naam"],
                       f"Hoi {melder['voornaam']}, ik heb je geprobeerd te bellen maar kreeg je niet te pakken. "
                       "Kun je wat preciezer omschrijven wat er niet werkt en sinds wanneer?", "Wacht op gebruiker"))
        t = plus_werkuren(t, random.uniform(0.5, 6))
        events.append((t, "melder", melder["naam"], echte_verzoek, "In behandeling"))
        events.append((t + timedelta(minutes=random.randint(5, 40)), "intern", eerste_lijn["naam"],
                       f"Omschrijving aangevuld na reactie melder. Onderwerp was eigenlijk: {vul(random.choice(scenario['onderwerpen']), **waarden)}.",
                       None))
        t = t + timedelta(minutes=45)

    if lijn1:
        # 1e lijn lost het (meestal tijdens het gesprek) zelf op
        t_sys = t + timedelta(minutes=1)
        events.append((t_sys, "systeem", "Systeem", f"Behandelaar gewijzigd naar {eerste_lijn['naam']}.", "In behandeling"))
        if random.random() < 0.6:
            events.append((t + timedelta(minutes=random.randint(3, 12)), "intern", eerste_lijn["naam"],
                           vul(random.choice(scenario["intern"]), **waarden), None))
        t = plus_werkuren(t, random.uniform(0.1, 0.8) if binnenkomst == "Telefoon" else random.uniform(0.5, 4))
        groep_eind = "1e lijn Servicedesk"
    else:
        # Doorzetten naar 2e lijn
        t = t + timedelta(minutes=random.randint(3, 15))
        events.append((t, "intern", eerste_lijn["naam"],
                       f"Doorgezet naar {doelgroep}. Melder is op de hoogte gebracht.", None))
        events.append((t, "systeem", "Systeem",
                       f"Behandelaarsgroep gewijzigd van '1e lijn Servicedesk' naar '{doelgroep}'.", "Aangemeld"))
        wacht = {"P1": 0.2, "P2": 0.5, "P3": 2.5, "P4": 6}[prio]
        t = plus_werkuren(t, random.uniform(0.1, wacht))
        events.append((t, "systeem", "Systeem", f"Behandelaar gewijzigd naar {tweede['naam']}.", "In behandeling"))
        afhandelaar = tweede
        if scenario.get("vragen") and random.random() < 0.7:
            t = plus_werkuren(t, random.uniform(0.1, 1.5))
            events.append((t, "publiek", tweede["naam"], vul(random.choice(scenario["vragen"]), **waarden), "Wacht op gebruiker"))
            t = plus_werkuren(t, random.uniform(0.3, 8) if random.random() < 0.7 else random.uniform(8, 30))
            events.append((t, "melder", melder["naam"], vul(random.choice(scenario["antwoorden"]), **waarden), "In behandeling"))
        n_notities = min(len(scenario["intern"]), random.randint(1, 2))
        gekozen = sorted(random.sample(range(len(scenario["intern"])), k=n_notities))
        for notitie in [scenario["intern"][i] for i in gekozen]:
            t = plus_werkuren(t, random.uniform(0.2, 3))
            events.append((t, "intern", tweede["naam"], vul(notitie, **waarden), None))
        if scenario.get("leverancier"):
            t = plus_werkuren(t, 0.3)
            events.append((t, "intern", tweede["naam"], "Leverancier ingeschakeld, wachten op terugkoppeling.", "Wacht op leverancier"))
            t = plus_werkuren(t, random.uniform(4, 30))
        t = plus_werkuren(t, random.uniform(0.3, {"P1": 1, "P2": 3, "P3": 24, "P4": 40}[prio]))
        groep_eind = doelgroep

    t_opgelost = t
    events.append((t_opgelost, "publiek", afhandelaar["naam"], "Oplossing: " + oplossing, None))
    events.append((t_opgelost, "systeem", "Systeem", f"Status gewijzigd naar 'Afgemeld' door {afhandelaar['naam']}.", "Afgemeld"))

    # Alleen de gebeurtenissen die al 'gebeurd' zijn
    zichtbaar = [e for e in events if e[0] <= nu]
    status = "Aangemeld"
    behandelaar = None
    groep = "1e lijn Servicedesk"
    for tijd, soort, auteur, tekst, status_na in zichtbaar:
        if status_na:
            status = status_na
        if tekst.startswith("Behandelaar gewijzigd naar"):
            behandelaar = afhandelaar if not lijn1 else eerste_lijn
        if tekst.startswith("Behandelaarsgroep gewijzigd"):
            groep = doelgroep
    afgemeld_op = None
    if status == "Afgemeld":
        afgemeld_op = t_opgelost
        groep = groep_eind
        behandelaar = afhandelaar
        if nu - t_opgelost > timedelta(days=5):
            status = "Gesloten"
    else:
        oplossing = None

    return {
        "aangemeld_op": moment, "melder_id": melder["id"], "klant_id": klant["id"],
        "vestiging_id": melder["vestiging"]["id"], "soort": scenario.get("soort", "Incident"),
        "binnenkomst": binnenkomst, "categorie": scenario["cat"][0], "subcategorie": scenario["cat"][1],
        "korte_omschrijving": onderwerp, "verzoek": verzoek, "impact": impact, "urgentie": urgentie,
        "prioriteit": prio, "status": status, "behandelaarsgroep": groep,
        "behandelaar_id": behandelaar["id"] if behandelaar else None, "object_id": obj["id"] if obj else None,
        "afgemeld_op": afgemeld_op, "oplossing": oplossing,
        "acties": [(tijd, soort, auteur, tekst) for tijd, soort, auteur, tekst, _ in zichtbaar],
        "scenario": scenario["id"] + (" (slordig)" if slordig else ""),
    }


# ------------------------------------------------------------------
# Storingen
# ------------------------------------------------------------------
def bouw_storing(storing, klant_info, behandelaars, nu):
    dag = naar_werktijd((nu - timedelta(days=storing["dagen_geleden"])).replace(hour=9))
    start = dag.replace(hour=int(storing["start_uur"]), minute=int((storing["start_uur"] % 1) * 60), second=0)
    netwerker = random.choice(behandelaars[storing["groep"]])
    eerste = random.choice(behandelaars["1e lijn Servicedesk"])
    eind_uur = storing["eind_uur"]
    eind = start.replace(hour=int(eind_uur), minute=int((eind_uur % 1) * 60))

    if storing["klant"]:
        klanten = [klant_info[storing["klant"]]]
    else:
        klanten = random.sample(list(klant_info.values()), k=4)
    hoofdklant = klanten[0]
    vest = next((v for v in hoofdklant["vestigingen"] if v["naam"] == storing["vestiging"]), hoofdklant["vestigingen"][0])
    hoofd_t = start + timedelta(minutes=12)

    hoofd = {
        "aangemeld_op": hoofd_t, "melder_id": None, "melder_naam": "Servicedesk (storingsmelding)",
        "klant_id": hoofdklant["id"] if storing["klant"] else None,
        "vestiging_id": vest["id"] if storing["klant"] else None,
        "soort": "Incident", "binnenkomst": "Telefoon",
        "categorie": storing["cat"][0], "subcategorie": storing["cat"][1],
        "korte_omschrijving": storing["hoofd_onderwerp"], "verzoek": storing["hoofd_verzoek"],
        "impact": "Vestiging" if storing["klant"] else "Organisatie", "urgentie": "Kritiek", "prioriteit": "P1",
        "status": "Gesloten", "behandelaarsgroep": storing["groep"], "behandelaar_id": netwerker["id"],
        "object_id": None, "afgemeld_op": eind, "oplossing": storing["oplossing"],
        "acties": [
            (hoofd_t, "systeem", "Systeem", f"Melding aangemaakt (telefoon) door {eerste['naam']}.") ,
            (hoofd_t + timedelta(minutes=2), "systeem", "Systeem", f"Behandelaar gewijzigd naar {netwerker['naam']}."),
            (hoofd_t + timedelta(minutes=20), "intern", netwerker["naam"], storing["intern"][0]),
            (hoofd_t + timedelta(minutes=50), "intern", netwerker["naam"], storing["intern"][-1]),
            (eind, "publiek", netwerker["naam"], "Oplossing: " + storing["oplossing"]),
            (eind, "systeem", "Systeem", f"Status gewijzigd naar 'Afgemeld' door {netwerker['naam']}."),
        ],
        "scenario": "storing (hoofdmelding)", "is_hoofd": True,
    }
    gekoppeld = []
    for i in range(storing["aantal"]):
        klant = random.choice(klanten)
        kandidaten = [p for p in klant["personen"] if not storing["klant"] or p["vestiging"]["id"] == vest["id"]]
        melder = random.choice(kandidaten or klant["personen"])
        t = start + timedelta(minutes=random.randint(0, 70))
        gekoppeld.append({
            "aangemeld_op": t, "melder_id": melder["id"], "klant_id": klant["id"],
            "vestiging_id": melder["vestiging"]["id"], "soort": "Incident",
            "binnenkomst": random.choices(["Telefoon", "E-mail", "Chat"], weights=[6, 2, 1])[0],
            "categorie": storing["cat"][0], "subcategorie": storing["cat"][1],
            "korte_omschrijving": random.choice(storing["onderwerpen"]),
            "verzoek": random.choice(storing["verzoeken"]), "impact": "Persoon", "urgentie": "Hoog", "prioriteit": "P3",
            "status": "Gesloten", "behandelaarsgroep": "1e lijn Servicedesk", "behandelaar_id": eerste["id"],
            "object_id": None, "afgemeld_op": eind, "oplossing": "__GEKOPPELD__",
            "acties": [
                (t, "systeem", "Systeem", f"Melding aangemaakt door {eerste['naam']}."),
                (max(t, hoofd_t) + timedelta(minutes=1), "systeem", "Systeem", "Gekoppeld aan hoofdmelding __HOOFD__."),
                (eind, "publiek", eerste["naam"], "Oplossing: __GEKOPPELD__"),
                (eind, "systeem", "Systeem", f"Status gewijzigd naar 'Afgemeld' door {eerste['naam']}."),
            ],
            "scenario": "storing (gekoppeld)", "hoort_bij": hoofd, "gekoppeld_tekst": storing["gekoppeld_oplossing"],
        })
    return [hoofd] + gekoppeld


# ------------------------------------------------------------------
# Hoofdprogramma
# ------------------------------------------------------------------
def genereer(maanden: int = 6, seed: int = 42, opnieuw: bool = False, drukte: float = 1.5):
    random.seed(seed)
    if db.DB_PAD.exists():
        if not opnieuw:
            print(f"{db.DB_PAD.name} bestaat al. Gebruik --opnieuw om alles opnieuw te genereren.")
            return
        db.DB_PAD.unlink()
    conn = db.verbind()
    db.maak_schema(conn)
    klant_info, behandelaars = maak_stamgegevens(conn)

    nu = datetime.now().replace(microsecond=0)
    begin = nu - timedelta(days=30 * maanden)
    schaal = maanden / 6 * drukte

    specs = []
    alle_klanten = list(klant_info.values())
    gewichten = [k["def"]["personen"] for k in alle_klanten]
    for sc in SCENARIOS:
        aantal = max(1, round(sc["aantal"] * schaal))
        for _ in range(aantal):
            if sc.get("klanten"):
                klant = klant_info[random.choice(sc["klanten"])]
            else:
                klant = random.choices(alle_klanten, weights=gewichten)[0]
            if sc.get("periode"):
                van = max(begin, nu - timedelta(days=sc["periode"][0]))
                tot = nu - timedelta(days=sc["periode"][1])
            elif random.random() < 0.25:
                van, tot = nu - timedelta(days=8), nu   # extra drukte recent, zodat de wachtrij gevuld is
            else:
                van, tot = begin, nu
            moment = willekeurig_werkmoment(van, tot)
            slordig = sc.get("soort", "Incident") == "Incident" and random.random() < 0.08
            specs.append(bouw_melding(sc, klant, behandelaars, moment, nu, slordig))

    for st in STORINGEN:
        if st["dagen_geleden"] <= 30 * maanden:
            specs += bouw_storing(st, klant_info, behandelaars, nu)

    specs.sort(key=lambda s: s["aangemeld_op"])
    # Eerst alle nummers uitdelen (chronologisch, per maand), want een gekoppelde melding
    # kan eerder binnenkomen dan de hoofdmelding waar hij later aan gehangen wordt.
    per_maand = defaultdict(int)
    for s in specs:
        prefix = f"M{s['aangemeld_op']:%y%m}"
        per_maand[prefix] += 1
        s["nummer"] = f"{prefix} {per_maand[prefix]:03d}"
    for s in specs:
        nummer = s["nummer"]
        hoofd_id = None  # wordt hieronder ingevuld zodra alle meldingen bestaan
        if s.get("oplossing") == "__GEKOPPELD__":
            s["oplossing"] = vul(s["gekoppeld_tekst"], hoofd=s["hoort_bij"]["nummer"])
        cur = conn.execute(
            """INSERT INTO meldingen (nummer, aangemeld_op, melder_id, melder_naam, klant_id, vestiging_id, soort,
                   binnenkomst, categorie, subcategorie, korte_omschrijving, verzoek, impact, urgentie, prioriteit,
                   status, behandelaarsgroep, behandelaar_id, object_id, hoofdmelding_id, streefdatum, afgemeld_op,
                   oplossing)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (nummer, s["aangemeld_op"].isoformat(), s.get("melder_id"), s.get("melder_naam"), s["klant_id"],
             s["vestiging_id"], s["soort"], s["binnenkomst"], s["categorie"], s["subcategorie"],
             s["korte_omschrijving"], s["verzoek"], s["impact"], s["urgentie"], s["prioriteit"], s["status"],
             s["behandelaarsgroep"], s["behandelaar_id"], s["object_id"], hoofd_id,
             db.bereken_streefdatum(s["aangemeld_op"], s["prioriteit"]).isoformat(),
             s["afgemeld_op"].isoformat() if s["afgemeld_op"] else None, s["oplossing"]))
        s["id"] = cur.lastrowid
        for tijd, soort, auteur, tekst in sorted(s["acties"], key=lambda a: a[0]):
            if s.get("hoort_bij"):
                tekst = tekst.replace("__HOOFD__", s["hoort_bij"]["nummer"]).replace("__GEKOPPELD__", s["oplossing"])
            conn.execute("INSERT INTO acties (melding_id, soort, auteur, tekst, tijdstip) VALUES (?,?,?,?,?)",
                         (s["id"], soort, auteur, tekst, tijd.replace(microsecond=0).isoformat()))
    for s in specs:
        if s.get("hoort_bij"):
            conn.execute("UPDATE meldingen SET hoofdmelding_id = ? WHERE id = ?", (s["hoort_bij"]["id"], s["id"]))
    conn.commit()

    # Overzicht
    print(f"Database aangemaakt: {db.DB_PAD}")
    print(f"  Klanten:   {len(klant_info)}")
    print(f"  Personen:  {conn.execute('SELECT COUNT(*) FROM personen').fetchone()[0]}")
    print(f"  Meldingen: {len(specs)}")
    for status, n in conn.execute("SELECT status, COUNT(*) FROM meldingen GROUP BY status ORDER BY COUNT(*) DESC"):
        print(f"    {status:<22}{n}")
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Genereer neptickets voor de servicedesk-demo")
    parser.add_argument("--opnieuw", action="store_true", help="bestaande database weggooien")
    parser.add_argument("--maanden", type=int, default=6, help="periode in maanden (standaard 6)")
    parser.add_argument("--drukte", type=float, default=1.5, help="meer of minder tickets (1.0 = ~400 per half jaar)")
    parser.add_argument("--seed", type=int, default=42, help="willekeurig zaadje; andere waarde = andere tickets")
    args = parser.parse_args()
    genereer(args.maanden, args.seed, args.opnieuw, args.drukte)
