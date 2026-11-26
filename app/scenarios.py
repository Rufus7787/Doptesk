"""Bouwstenen voor de neptickets: fictieve klanten, behandelaars en terugkerende problemen.

Alle bedrijven, personen en e-mailadressen zijn verzonnen.

Een *scenario* is een type probleem dat in de echte wereld steeds terugkomt. Elk scenario heeft:
  - varianten van de korte omschrijving en de tekst van de melder
  - (optioneel) een vraag van de servicedesk en een antwoord van de melder
  - interne notities (diagnose)
  - een oplossing
Zo staat in oude meldingen echt hoe iets is opgelost, en valt er later iets te "zoeken".

Placeholders in teksten: {app} {object} {afdeling} {vestiging} {klant} {voornaam}
"""

# ------------------------------------------------------------------
# Klanten
# ------------------------------------------------------------------
KLANTEN = [
    {
        "key": "lindewaard", "naam": "Gemeente Lindewaard", "sector": "Overheid", "domein": "lindewaard.nl",
        "app": "het zaaksysteem",
        "vestigingen": [("Stadhuis", "Lindewaard"), ("Gemeentewerf", "Lindewaard"), ("Publiekshal Oost", "Oosterveld")],
        "afdelingen": ["Burgerzaken", "Vergunningen", "Financiën", "Sociaal Domein", "Openbare Ruimte", "Griffie", "HR"],
        "personen": 45,
    },
    {
        "key": "meerzicht", "naam": "Zorggroep Meerzicht", "sector": "Zorg", "domein": "zorggroepmeerzicht.nl",
        "app": "het ECD",
        "vestigingen": [("Locatie De Meerkoet", "Heerhugowaard"), ("Locatie Zonnehof", "Alkmaar"), ("Hoofdkantoor", "Alkmaar")],
        "afdelingen": ["Verpleging", "Planning", "Facilitair", "Administratie", "Behandeldienst", "Receptie"],
        "personen": 40,
    },
    {
        "key": "vandalen", "naam": "Bouwbedrijf Van Dalen & Zn", "sector": "Bouw", "domein": "vandalenbouw.nl",
        "app": "het calculatiepakket",
        "vestigingen": [("Kantoor", "Zwolle"), ("Werkplaats", "Zwolle")],
        "afdelingen": ["Werkvoorbereiding", "Calculatie", "Uitvoering", "Inkoop", "Administratie"],
        "personen": 22,
    },
    {
        "key": "brouwer", "naam": "Brouwer Klaassen Accountants", "sector": "Zakelijke dienstverlening",
        "domein": "brouwerklaassen.nl", "app": "het fiscale pakket",
        "vestigingen": [("Kantoor Amersfoort", "Amersfoort"), ("Kantoor Utrecht", "Utrecht")],
        "afdelingen": ["Audit", "Fiscaal", "Salarisadministratie", "Secretariaat"],
        "personen": 25,
    },
    {
        "key": "baken", "naam": "Scholengemeenschap Het Baken", "sector": "Onderwijs", "domein": "hetbaken-sg.nl",
        "app": "het leerlingvolgsysteem",
        "vestigingen": [("Hoofdgebouw", "Deventer"), ("Dependance Noord", "Deventer")],
        "afdelingen": ["Docenten", "Directie", "Leerlingenadministratie", "Conciërge", "Mediatheek"],
        "personen": 35,
    },
    {
        "key": "kooistra", "naam": "Kooistra Logistiek", "sector": "Transport", "domein": "kooistralogistiek.nl",
        "app": "het planningssysteem",
        "vestigingen": [("Distributiecentrum", "Heerenveen"), ("Kantoor", "Heerenveen")],
        "afdelingen": ["Planning", "Warehouse", "Klantenservice", "Administratie", "Werkplaats"],
        "personen": 25,
    },
    {
        "key": "dewit", "naam": "De Wit & Hendriks Advocaten", "sector": "Juridisch", "domein": "dewithendriks.nl",
        "app": "het dossierpakket",
        "vestigingen": [("Kantoor", "Den Bosch")],
        "afdelingen": ["Advocatuur", "Secretariaat", "Kantoormanagement"],
        "personen": 15,
    },
    {
        "key": "thuisgaard", "naam": "Woningcorporatie Thuisgaard", "sector": "Wonen", "domein": "thuisgaard.nl",
        "app": "het huurdersportaal",
        "vestigingen": [("Hoofdkantoor", "Apeldoorn"), ("Wijkkantoor Zuid", "Apeldoorn")],
        "afdelingen": ["Verhuur", "Onderhoud", "Klantcontact", "Financiën", "Wijkbeheer"],
        "personen": 28,
    },
]

VOORNAMEN = [
    "Anouk", "Bram", "Chantal", "Dennis", "Eline", "Frank", "Gerda", "Hans", "Ilse", "Joost", "Karin", "Lars",
    "Marieke", "Niels", "Oscar", "Petra", "Rik", "Saskia", "Tim", "Ursula", "Vincent", "Wendy", "Yvonne", "Zoë",
    "Ahmed", "Bart", "Cor", "Demi", "Emre", "Femke", "Gijs", "Hanneke", "Ivo", "Jasmijn", "Koen", "Linda", "Maarten",
    "Nadia", "Pieter", "Roos", "Stefan", "Tamara", "Wouter", "Mehmet", "Esmee", "Jeroen", "Ingrid", "Arjen", "Leonie",
    "Sven", "Mila", "Hatice", "Ronald", "Sophie", "Gert-Jan", "Kim", "Mirjam", "Erik", "Noor", "Martijn",
]
ACHTERNAMEN = [
    "de Jong", "Janssen", "de Vries", "van den Berg", "van Dijk", "Bakker", "Visser", "Smit", "Meijer", "de Boer",
    "Mulder", "de Groot", "Bos", "Vos", "Peters", "Hendriks", "van Leeuwen", "Dekker", "Brouwer", "de Wit",
    "Dijkstra", "Smits", "de Graaf", "van der Meer", "van der Linden", "Kok", "Jacobs", "de Haan", "Vermeulen",
    "van den Heuvel", "van der Veen", "van den Broek", "de Bruijn", "Schouten", "van Beek", "Willems", "Hoekstra",
    "Koster", "Prins", "Postma", "Kuipers", "Yilmaz", "El Idrissi", "Huisman", "Veenstra", "Wijnands", "Timmermans",
]
FUNCTIES = ["Medewerker", "Senior medewerker", "Teamleider", "Adviseur", "Coördinator", "Specialist", "Stagiair"]

BEHANDELAARS = [
    ("Sanne de Vries", "1e lijn Servicedesk"),
    ("Daan Jansen", "1e lijn Servicedesk"),
    ("Fatima El Amrani", "1e lijn Servicedesk"),
    ("Thomas Bakker", "1e lijn Servicedesk"),
    ("Lotte Visser", "1e lijn Servicedesk"),
    ("Kevin Mulder", "2e lijn Werkplek"),
    ("Ruben Smit", "2e lijn Werkplek"),
    ("Mark de Boer", "2e lijn Netwerk & Security"),
    ("Yusuf Demir", "2e lijn Netwerk & Security"),
    ("Iris Meijer", "2e lijn Microsoft 365"),
    ("Jeroen de Graaf", "2e lijn Microsoft 365"),
    ("Esther van Leeuwen", "2e lijn Applicaties"),
    ("Bas Hendriks", "2e lijn Applicaties"),
]

# Objecten (assets) per klant: (soort, prefix, omschrijving-varianten, aantal per vestiging)
OBJECT_SOORTEN = [
    ("Laptop", "LT", ["HP EliteBook 840", "Dell Latitude 5440", "Lenovo ThinkPad T14"], 6),
    ("Printer", "PR", ["Multifunctional A3 kleur", "Multifunctional A4 zwart-wit", "Labelprinter"], 2),
    ("Monitor", "MO", ["27 inch monitor", "24 inch monitor"], 3),
    ("Telefoon", "TF", ["Smartphone (zakelijk)"], 3),
]

# ------------------------------------------------------------------
# Scenario's
# ------------------------------------------------------------------
# aantal  = hoeveel meldingen van dit type over de hele periode
# klanten = None (alle klanten) of lijst met klant-keys
# periode = (van, tot) in dagen geleden; None = hele periode
# lijn1   = True als de 1e lijn het meestal direct oplost
SCENARIOS = [
    # ---------------- Accounts & toegang ----------------
    {
        "id": "wachtwoord_verlopen", "cat": ("Accounts & toegang", "Wachtwoord"), "groep": "1e lijn Servicedesk",
        "aantal": 38, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Normaal", "Hoog"],
        "onderwerpen": ["Wachtwoord verlopen, kan niet inloggen", "Account geblokkeerd na te vaak fout wachtwoord",
                        "Kan niet meer inloggen op laptop", "Wachtwoord resetten", "Inloggen lukt niet sinds vanochtend"],
        "verzoeken": [
            "Goedemorgen, ik krijg de melding dat mijn wachtwoord verlopen is maar als ik een nieuwe probeer in te stellen krijg ik een foutmelding. Kunnen jullie helpen?",
            "Ik heb na de vakantie een paar keer mijn wachtwoord verkeerd ingetypt en nu zit mijn account op slot.",
            "Ik kan niet inloggen, er staat 'Uw account is vergrendeld'. Graag z.s.m. want ik heb om 10 uur een overleg.",
            "Hoi, mijn wachtwoord werkt niet meer. Ik heb niks veranderd volgens mij.",
        ],
        "intern": ["Account ontgrendeld in AD. Wachtwoordbeleid uitgelegd (min. 14 tekens).",
                   "Gebruiker geverifieerd via terugbelnummer. Account was gelockt door oude sessie op telefoon."],
        "oplossingen": [
            "Account ontgrendeld en tijdelijk wachtwoord verstrekt na verificatie. Gebruiker heeft zelf een nieuw wachtwoord ingesteld. Werkt weer.",
            "Lockout werd veroorzaakt door een oude wachtwoordsessie in de mail-app op de telefoon. Account ontgrendeld, mailaccount op telefoon opnieuw ingesteld. Opgelost.",
            "Wachtwoord gereset via de beheerportal, gebruiker kan weer inloggen. Gewezen op de selfservice wachtwoordreset.",
        ],
    },
    {
        "id": "mfa_nieuwe_telefoon", "cat": ("Accounts & toegang", "MFA"), "groep": "1e lijn Servicedesk",
        "aantal": 18, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Hoog"],
        "onderwerpen": ["Nieuwe telefoon, Authenticator werkt niet meer", "MFA-code komt niet binnen",
                        "Kan niet inloggen, vraagt om verificatie op oude telefoon"],
        "verzoeken": [
            "Ik heb een nieuwe telefoon gekregen en nu vraagt Microsoft om een code van de Authenticator-app, maar die staat op mijn oude telefoon die ik al heb ingeleverd.",
            "Bij het inloggen moet ik een melding goedkeuren maar ik krijg niks binnen op mijn telefoon.",
            "Mijn telefoon is gestolen en nu kan ik niet meer inloggen want ik heb de app niet meer.",
        ],
        "vragen": ["Hoi {voornaam}, kun je bevestigen op welk nummer we je kunnen terugbellen voor de verificatie?"],
        "antwoorden": ["Ja, op mijn vaste nummer van kantoor, ik zit op mijn plek."],
        "intern": ["Identiteit geverifieerd via leidinggevende. MFA-methodes gereset in Entra ID."],
        "oplossingen": [
            "MFA-registratie gereset in Entra ID na verificatie van de gebruiker. Gebruiker heeft Authenticator op de nieuwe telefoon opnieuw gekoppeld via aka.ms/mfasetup. Inloggen werkt.",
            "Oude MFA-methode verwijderd, gebruiker opnieuw laten registreren. Tip gegeven: bij een nieuwe telefoon eerst de app overzetten vóór het inleveren van de oude.",
        ],
    },
    {
        "id": "nieuwe_medewerker", "cat": ("Accounts & toegang", "Nieuwe medewerker"), "groep": "1e lijn Servicedesk",
        "soort": "Verzoek", "aantal": 22, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "binnenkomst": ["E-mail", "Selfservice portal"],
        "onderwerpen": ["Indienstmelding nieuwe medewerker", "Account en laptop voor nieuwe collega",
                        "Nieuwe medewerker per 1e van de maand"],
        "verzoeken": [
            "Per de 1e start er een nieuwe collega bij {afdeling}. Graag een account, mailbox, laptop en dezelfde rechten als de andere collega's van het team.",
            "Volgende week maandag begint onze nieuwe medewerker. Kunnen jullie zorgen dat er een laptop klaarstaat en dat ze toegang heeft tot {app}?",
            "Graag een account aanmaken voor een nieuwe stagiair op {afdeling}, voor een periode van 5 maanden.",
        ],
        "intern": ["Account aangemaakt, lid gemaakt van groep {afdeling}. Laptop uitgegeven uit voorraad.",
                   "Licentie M365 E3 toegewezen. Toegang tot {app} aangevraagd bij applicatiebeheer klant."],
        "oplossingen": [
            "Account, mailbox en licentie aangemaakt. Laptop is klaargezet bij de receptie met inloggegevens in een gesloten envelop. Rechten conform team {afdeling}.",
            "Indienstmelding verwerkt: account aangemaakt, toegang tot {app} geregeld en laptop geleverd. Medewerker kan op de eerste werkdag aan de slag.",
        ],
    },
    {
        "id": "uit_dienst", "cat": ("Accounts & toegang", "Uit dienst"), "groep": "1e lijn Servicedesk",
        "soort": "Verzoek", "aantal": 10, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Laag", "Normaal"],
        "binnenkomst": ["E-mail", "Selfservice portal"],
        "onderwerpen": ["Uitdienstmelding medewerker", "Account blokkeren i.v.m. vertrek collega"],
        "verzoeken": [
            "Een collega van {afdeling} gaat per vrijdag uit dienst. Graag het account blokkeren en de mailbox doorsturen naar de teamleider.",
            "Wilt u het account van een vertrokken medewerker afsluiten? De laptop wordt deze week ingeleverd.",
        ],
        "intern": ["Account geblokkeerd op einddatum, mailbox omgezet naar gedeelde mailbox."],
        "oplossingen": ["Account geblokkeerd, mailbox omgezet naar gedeelde mailbox met toegang voor de teamleider. Laptop ingenomen en geschoond."],
    },
    {
        "id": "rechten_map", "cat": ("Accounts & toegang", "Rechten"), "groep": "1e lijn Servicedesk",
        "soort": "Verzoek", "aantal": 20, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "onderwerpen": ["Toegang tot map op netwerkschijf", "Rechten aanvragen voor teamsite",
                        "Kan map van {afdeling} niet openen"],
        "verzoeken": [
            "Ik heb toegang nodig tot de map van {afdeling} op de G-schijf. Mijn leidinggevende is akkoord.",
            "Ik krijg 'Toegang geweigerd' als ik de projectmap probeer te openen. Mijn collega's kunnen er wel in.",
            "Kunnen jullie mij toevoegen aan de SharePoint-site van {afdeling}?",
        ],
        "vragen": ["Hoi {voornaam}, kun je je leidinggevende in de cc zetten voor akkoord op deze rechten?"],
        "antwoorden": ["Mijn leidinggevende heeft net akkoord gemaild."],
        "intern": ["Akkoord leidinggevende ontvangen. Gebruiker toegevoegd aan beveiligingsgroep."],
        "oplossingen": [
            "Gebruiker toegevoegd aan de juiste beveiligingsgroep na akkoord van de leidinggevende. Na opnieuw aanmelden is de map zichtbaar.",
            "Rechten toegekend op de SharePoint-site. Gebruiker moet even uit- en inloggen in Teams om de site te zien.",
        ],
    },

    # ---------------- Microsoft 365 ----------------
    {
        "id": "outlook_zoeken", "cat": ("Microsoft 365", "Outlook"), "groep": "2e lijn Microsoft 365",
        "aantal": 14, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "onderwerpen": ["Zoeken in Outlook geeft geen resultaten", "Outlook vindt oude mails niet meer",
                        "Zoekfunctie Outlook werkt niet"],
        "verzoeken": [
            "Als ik in Outlook zoek op een naam krijg ik geen resultaten, terwijl ik zeker weet dat er mails van die persoon zijn.",
            "Sinds een paar dagen vindt Outlook niks meer als ik zoek. Heel lastig, ik moet alles handmatig terugzoeken.",
        ],
        "intern": ["Windows Search-index beschadigd. Index opnieuw opgebouwd via Indexeringsopties.",
                   "Getest in Outlook Web: zoeken werkt daar wel. Ligt dus lokaal aan de index."],
        "oplossingen": [
            "Zoekindex van Windows opnieuw opgebouwd (Configuratiescherm > Indexeringsopties > Geavanceerd > Opnieuw opbouwen). Na enkele uren indexeren werkt zoeken weer. Tip: in Outlook Web werkt zoeken altijd als tijdelijk alternatief.",
        ],
    },
    {
        "id": "outlook_vastlopen", "cat": ("Microsoft 365", "Outlook"), "groep": "2e lijn Microsoft 365",
        "aantal": 16, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Normaal", "Hoog"], "periode": (75, 40),
        "onderwerpen": ["Outlook loopt vast bij opstarten", "Outlook blijft hangen op 'Profiel laden'",
                        "Outlook crasht na update"],
        "verzoeken": [
            "Outlook start niet meer op, hij blijft hangen op 'Profiel laden'. Gisteren werkte het nog prima.",
            "Na de update van gisteren crasht Outlook elke keer na een paar minuten.",
            "Outlook loopt vast zodra ik een mail met bijlage open.",
        ],
        "intern": [
            "Bekend probleem na Office-update van deze maand i.c.m. invoegtoepassing van {app}. Invoegtoepassing uitgeschakeld: Outlook start weer.",
            "Outlook gestart met /safe: werkt. Probleem zit in een invoegtoepassing.",
        ],
        "oplossingen": [
            "Oorzaak: de Outlook-invoegtoepassing van {app} is niet compatibel met de laatste Office-update. Invoegtoepassing uitgeschakeld via Bestand > Opties > Invoegtoepassingen. Leverancier heeft een update aangekondigd.",
            "Outlook-profiel opnieuw aangemaakt en de defecte invoegtoepassing uitgeschakeld. Outlook start weer normaal.",
        ],
    },
    {
        "id": "teams_camera", "cat": ("Microsoft 365", "Teams"), "groep": "1e lijn Servicedesk",
        "aantal": 15, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Normaal", "Hoog"],
        "onderwerpen": ["Camera werkt niet in Teams", "Geen geluid in Teams-vergadering", "Headset wordt niet herkend in Teams"],
        "verzoeken": [
            "Mijn camera doet het niet in Teams, ik zie alleen een zwart beeld. Over een half uur heb ik een sollicitatiegesprek!",
            "Anderen kunnen mij niet horen in Teams. Mijn headset werkt wel bij YouTube.",
            "Sinds ik op de docking zit werkt mijn camera niet meer in Teams.",
        ],
        "intern": ["Privacy-schuifje op de laptopcamera stond dicht.", "Verkeerd audioapparaat geselecteerd in Teams-instellingen."],
        "oplossingen": [
            "Het privacyschuifje boven de camera stond dicht. Opengeschoven, camera werkt.",
            "In Teams > Instellingen > Apparaten stond de laptopmicrofoon geselecteerd in plaats van de headset. Aangepast, geluid werkt.",
            "Camera stond in Windows privacy-instellingen uit voor bureau-apps. Ingeschakeld en Teams herstart. Opgelost.",
        ],
    },
    {
        "id": "onedrive_sync", "cat": ("Microsoft 365", "OneDrive & SharePoint"), "groep": "2e lijn Microsoft 365",
        "aantal": 14, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "onderwerpen": ["OneDrive synchroniseert niet", "Rood kruisje bij bestanden in OneDrive",
                        "Bestanden van SharePoint niet up-to-date"],
        "verzoeken": [
            "Ik zie bij een heleboel bestanden een rood kruisje en mijn collega's zien mijn wijzigingen niet.",
            "OneDrive zegt 'Synchronisatie in behandeling' en dat staat er al twee dagen.",
        ],
        "intern": ["Bestandsnaam met te lang pad (>400 tekens) blokkeerde de sync.",
                   "OneDrive-client reset uitgevoerd (onedrive.exe /reset)."],
        "oplossingen": [
            "Synchronisatie liep vast op bestanden met een te lang pad en een '#' in de naam. Bestanden hernoemd en OneDrive gereset. Sync is weer bij.",
            "OneDrive gereset en account opnieuw gekoppeld. Alle bestanden zijn weer gesynchroniseerd.",
        ],
    },
    {
        "id": "gedeelde_mailbox", "cat": ("Microsoft 365", "Outlook"), "groep": "1e lijn Servicedesk",
        "soort": "Verzoek", "aantal": 10, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Laag", "Normaal"],
        "binnenkomst": ["E-mail", "Selfservice portal"],
        "onderwerpen": ["Toegang tot gedeelde mailbox", "Gedeelde mailbox info@ toevoegen"],
        "verzoeken": [
            "Graag wil ik toegang tot de gedeelde mailbox van {afdeling}, zodat ik de mail kan waarnemen tijdens de vakantie van mijn collega.",
            "Kan ik verzenden namens de algemene mailbox? Nu krijg ik een foutmelding.",
        ],
        "intern": ["Volledige toegang + 'Verzenden als' toegekend in Exchange admin."],
        "oplossingen": ["Volledige toegang en 'Verzenden als' toegekend. De mailbox verschijnt binnen een uur automatisch in Outlook."],
    },

    # ---------------- Netwerk ----------------
    {
        "id": "vpn_verbreekt", "cat": ("Netwerk", "VPN"), "groep": "2e lijn Netwerk & Security",
        "aantal": 16, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Normaal", "Hoog"],
        "onderwerpen": ["VPN verbinding valt steeds weg", "VPN maakt geen verbinding thuis", "Kan thuis niet bij netwerkschijven"],
        "verzoeken": [
            "Als ik thuis werk valt de VPN elke 10 minuten weg. Dan moet ik steeds opnieuw verbinden.",
            "De VPN blijft hangen op 'Verbinden...'. Op kantoor werkt alles wel.",
            "Thuis kan ik niet bij de G-schijf, ik krijg een foutmelding dat het pad niet gevonden is.",
        ],
        "vragen": ["Hoi {voornaam}, werk je thuis via wifi of met een kabel? En welk type router heb je ongeveer?"],
        "antwoorden": ["Via wifi, de router is van de provider. Ik zit vrij ver van de router af.", "Via wifi, op zolder."],
        "intern": ["Logs VPN-gateway: sessie verbreekt door time-out bij instabiele wifi. MTU-probleem bij thuisrouter.",
                   "VPN-client was verouderde versie. Nieuwe versie uitgerold via Intune."],
        "oplossingen": [
            "VPN-client bijgewerkt naar de nieuwste versie en MTU aangepast. Gebruiker geadviseerd dichter bij de router te werken of een kabel te gebruiken. Verbinding blijft nu stabiel.",
            "Oude VPN-client verwijderd en de nieuwe versie geïnstalleerd. Daarna maakte de VPN direct verbinding.",
        ],
    },
    {
        "id": "wifi_vestiging", "cat": ("Netwerk", "Wifi"), "groep": "2e lijn Netwerk & Security",
        "aantal": 10, "lijn1": False, "impact": ["Afdeling"], "urgentie": ["Normaal", "Hoog"],
        "onderwerpen": ["Wifi heel traag op {vestiging}", "Geen wifi in vergaderruimte", "Wifi valt weg op tweede verdieping"],
        "verzoeken": [
            "Op de tweede verdieping valt de wifi steeds weg. Meerdere collega's hebben er last van.",
            "In de grote vergaderzaal is geen wifi, we hebben morgen een presentatie voor externen.",
        ],
        "intern": ["Access point op 2e verdieping offline, PoE-poort op switch gaf fout.",
                   "Access point herstart via controller, firmware bijgewerkt."],
        "oplossingen": [
            "Access point was uitgevallen door een defecte PoE-poort op de switch. AP op een andere poort aangesloten. Wifi is weer stabiel.",
            "Access point herstart en firmware bijgewerkt. Dekking gemeten en in orde.",
        ],
    },
    {
        "id": "netwerkschijf_kwijt", "cat": ("Netwerk", "Netwerkschijf"), "groep": "1e lijn Servicedesk",
        "aantal": 12, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "onderwerpen": ["G-schijf niet zichtbaar", "Netwerkschijf verdwenen in Verkenner", "H-schijf rood kruis"],
        "verzoeken": [
            "Mijn G-schijf is weg uit de Verkenner. Gisteren stond hij er nog.",
            "Er staat een rood kruisje bij de netwerkschijf en ik kan mijn bestanden niet openen.",
        ],
        "intern": ["Schijfkoppeling niet opnieuw gemaakt omdat laptop opstartte zonder netwerk (wifi pas na login)."],
        "oplossingen": [
            "Laptop startte op zonder netwerkverbinding, waardoor het aanmeldscript de schijven niet koppelde. Met gpupdate /force en opnieuw aanmelden zijn de schijven terug.",
            "Netwerkschijf handmatig opnieuw gekoppeld. Gebruiker uitgelegd dat opnieuw opstarten met netwerk aan dit meestal oplost.",
        ],
    },

    # ---------------- Werkplek ----------------
    {
        "id": "laptop_traag", "cat": ("Werkplek", "Laptop"), "groep": "2e lijn Werkplek", "object": "Laptop",
        "aantal": 18, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "onderwerpen": ["Laptop erg traag", "Laptop {object} wordt heel warm en is traag", "Opstarten duurt meer dan 10 minuten"],
        "verzoeken": [
            "Mijn laptop is de laatste tijd super traag. Alles duurt eeuwen, vooral 's ochtends.",
            "Laptop {object} wordt heel heet en de ventilator maakt veel herrie. Programma's reageren traag.",
            "Het opstarten duurt echt heel lang, ik ben elke ochtend 10 minuten kwijt.",
        ],
        "intern": ["Schijf 97% vol door lokale kopie van OneDrive. Bestanden 'alleen online' gezet.",
                   "Laptop was 46 dagen niet herstart, updates stonden open.",
                   "Ventilator vol stof, laptop gereinigd."],
        "oplossingen": [
            "Schijf was bijna vol. OneDrive-bestanden op 'Alleen online beschikbaar' gezet en tijdelijke bestanden opgeschoond. Laptop is weer snel.",
            "Openstaande Windows-updates geïnstalleerd en laptop herstart (stond ruim 6 weken aan). Gebruiker geadviseerd wekelijks opnieuw op te starten.",
            "Ventilator gereinigd en thermische pasta vervangen. Laptop blijft nu koel en presteert normaal.",
        ],
    },
    {
        "id": "docking_scherm", "cat": ("Werkplek", "Docking & randapparatuur"), "groep": "1e lijn Servicedesk",
        "aantal": 16, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "onderwerpen": ["Tweede scherm geeft geen beeld via docking", "Docking station werkt niet", "Monitor flikkert"],
        "verzoeken": [
            "Als ik mijn laptop in het docking station doe krijg ik geen beeld op de schermen. Opladen doet hij wel.",
            "Mijn tweede monitor geeft 'Geen signaal' sinds de flexplek-verhuizing.",
            "Het scherm flikkert steeds, vooral bij een donkere achtergrond.",
        ],
        "intern": ["Docking firmware verouderd. Bijgewerkt via Dell Command Update.", "Displaykabel defect, vervangen."],
        "oplossingen": [
            "Firmware van het docking station en de grafische driver bijgewerkt. Beide schermen werken weer.",
            "Displaykabel was defect. Kabel vervangen, beeld is stabiel.",
            "Docking station gereset (stroom eraf, 30 seconden wachten). Schermen geven weer beeld.",
        ],
    },
    {
        "id": "laptop_defect", "cat": ("Werkplek", "Laptop"), "groep": "2e lijn Werkplek", "object": "Laptop",
        "aantal": 9, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Hoog"],
        "onderwerpen": ["Laptop start niet meer op", "Koffie over toetsenbord", "Scherm laptop gebarsten"],
        "verzoeken": [
            "Mijn laptop gaat niet meer aan. Lampje van de oplader brandt wel.",
            "Er is koffie over mijn toetsenbord gegaan, nu doen een aantal toetsen het niet meer.",
            "Mijn laptop is gevallen en het scherm is gebarsten.",
        ],
        "intern": ["Garantieaanvraag ingediend bij leverancier.", "Vervangende laptop uitgegeven uit voorraad."],
        "oplossingen": [
            "Vervangende laptop uitgegeven, bestanden staan in OneDrive dus niets verloren. Defecte laptop retour leverancier onder garantie.",
            "Moederbord defect. Laptop gerepareerd onder garantie, gebruiker had tijdelijk een leenlaptop.",
        ],
    },

    # ---------------- Printen ----------------
    {
        "id": "printer_lade2", "cat": ("Printen & scannen", "Printer"), "groep": "2e lijn Werkplek", "object": "Printer",
        "klanten": ["meerzicht"], "aantal": 7, "lijn1": False, "impact": ["Afdeling"], "urgentie": ["Normaal", "Hoog"],
        "onderwerpen": ["Printer geeft papierstoring lade 2 terwijl er niks vastzit", "Printer {object} meldt steeds storing lade 2",
                        "Printer op {afdeling} doet het weer niet (lade 2)"],
        "verzoeken": [
            "De printer op {afdeling} zegt 'Papierstoring lade 2' maar er zit echt niks vast. We hebben alles al open gehad.",
            "Printer {object} geeft wéér de foutmelding van lade 2. Dit is al de zoveelste keer. We kunnen geen overdrachten printen.",
            "Storing lade 2 op de printer bij de verpleegpost. Uit- en aanzetten helpt niet.",
        ],
        "intern": [
            "Bekend probleem met dit printermodel: papiersensor lade 2 vervuild door papierstof.",
            "Sensor lade 2 schoongemaakt. Bij herhaling leverancier inschakelen onder servicecontract SC-4471.",
        ],
        "oplossingen": [
            "Papiersensor van lade 2 schoongemaakt met perslucht en firmware bijgewerkt. Printer werkt weer. Bij herhaling: lade 2 tijdelijk uitschakelen via de webinterface (Instellingen > Laden) en de leverancier bellen onder servicecontract SC-4471.",
            "Leverancier is langs geweest onder servicecontract SC-4471 en heeft de sensor van lade 2 vervangen. Printer werkt weer naar behoren.",
            "Lade 2 tijdelijk uitgeschakeld via de webinterface zodat de afdeling via lade 1 kan printen. Monteur van de leverancier ingepland (contract SC-4471), sensor vervangen.",
        ],
    },
    {
        "id": "printer_algemeen", "cat": ("Printen & scannen", "Printer"), "groep": "1e lijn Servicedesk", "object": "Printer",
        "aantal": 18, "lijn1": True, "impact": ["Persoon", "Afdeling"], "urgentie": ["Normaal"],
        "onderwerpen": ["Kan niet printen", "Printopdracht blijft in wachtrij staan", "Printer offline", "Printer niet zichtbaar op nieuwe laptop"],
        "verzoeken": [
            "Als ik print gebeurt er niks. De opdracht blijft in de wachtrij staan.",
            "De printer staat op 'offline' bij mij, bij collega's werkt hij wel.",
            "Op mijn nieuwe laptop kan ik de printer van {afdeling} niet vinden.",
        ],
        "intern": ["Printspooler vastgelopen, herstart.", "Printer niet uitgerold naar deze laptop, handmatig toegevoegd via printserver."],
        "oplossingen": [
            "Printspooler herstart en de wachtrij geleegd. Printen werkt weer.",
            "Printer toegevoegd via de printserver (\\\\printserver\\{afdeling}). Testpagina geprint, in orde.",
        ],
    },
    {
        "id": "scannen_mail", "cat": ("Printen & scannen", "Scannen"), "groep": "2e lijn Werkplek",
        "aantal": 9, "lijn1": False, "impact": ["Afdeling"], "urgentie": ["Normaal"],
        "onderwerpen": ["Scannen naar e-mail werkt niet meer", "Scans komen niet aan in mailbox"],
        "verzoeken": [
            "Als we scannen naar e-mail komt er niks aan. Vorige week werkte het nog.",
            "De scanner geeft 'Fout bij verzenden' als ik naar mijn mail scan.",
        ],
        "intern": ["SMTP-wachtwoord van het scanaccount was verlopen.", "Microsoft heeft basic auth voor SMTP uitgefaseerd; omgezet naar SMTP-relay."],
        "oplossingen": [
            "Het wachtwoord van het scan-serviceaccount was verlopen. Nieuw wachtwoord ingesteld op de printer en ingesteld op 'verloopt niet'. Scannen naar e-mail werkt weer.",
            "Scannen naar e-mail omgezet naar de SMTP-relay omdat de oude aanmeldmethode niet meer ondersteund wordt. Getest, werkt.",
        ],
    },

    # ---------------- Applicaties ----------------
    {
        "id": "app_sessie_verlopen", "cat": ("Applicaties", "Branchepakket"), "groep": "2e lijn Applicaties",
        "aantal": 16, "lijn1": False, "impact": ["Persoon", "Afdeling"], "urgentie": ["Hoog"],
        "onderwerpen": ["{app} geeft 'Sessie verlopen' bij inloggen", "Kan niet inloggen in {app}", "{app} start niet na Windows-update"],
        "verzoeken": [
            "Als ik {app} open krijg ik meteen 'Sessie verlopen, log opnieuw in' en dan begint het weer opnieuw.",
            "Sinds vanochtend kom ik niet meer in {app}. Ik krijg een certificaatfout.",
            "Na de update van Windows doet {app} het niet meer. Collega's op {afdeling} hebben het ook.",
        ],
        "intern": [
            "Clientcertificaat van {app} ontbreekt na Windows-update. Opnieuw geïmporteerd.",
            "Browsercache gewist, opnieuw ingelogd: werkt. Komt vaker voor na de maandelijkse updates.",
        ],
        "oplossingen": [
            "Na de Windows-update was het clientcertificaat voor {app} verdwenen. Cache van de browser gewist en het certificaat opnieuw geïmporteerd vanaf \\\\fileserver\\install\\certificaten. Inloggen werkt weer.",
            "Cache gewist en certificaat opnieuw geïmporteerd. Applicatiebeheer van de klant geïnformeerd zodat dit in de update-procedure wordt opgenomen.",
        ],
    },
    {
        "id": "app_traag", "cat": ("Applicaties", "Branchepakket"), "groep": "2e lijn Applicaties",
        "aantal": 9, "lijn1": False, "impact": ["Afdeling"], "urgentie": ["Normaal", "Hoog"],
        "onderwerpen": ["{app} reageert erg traag", "Rapportages in {app} lopen vast"],
        "verzoeken": [
            "{app} is vandaag ontzettend traag. Het opslaan van een dossier duurt een minuut.",
            "Als ik een rapportage draai in {app} loopt alles vast.",
        ],
        "vragen": ["Hoi {voornaam}, heeft de hele afdeling hier last van of alleen jij?"],
        "antwoorden": ["Volgens mij iedereen, mijn buurvrouw ook.", "Alleen ik denk ik, maar ik weet het niet zeker."],
        "intern": ["Databaseserver had hoge CPU door een vastgelopen nachtelijke taak.", "Leverancier ingeschakeld, ticket bij leverancier aangemaakt."],
        "oplossingen": [
            "Een vastgelopen nachtelijke taak belastte de databaseserver. Taak afgebroken en opnieuw ingepland. {app} reageert weer normaal.",
            "Leverancier heeft een index op de database opnieuw opgebouwd. Snelheid is weer normaal.",
        ],
        "leverancier": True,
    },
    {
        "id": "software_installatie", "cat": ("Applicaties", "Overige software"), "groep": "1e lijn Servicedesk",
        "soort": "Verzoek", "aantal": 16, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Laag"],
        "binnenkomst": ["Selfservice portal", "E-mail"],
        "onderwerpen": ["Verzoek installatie software", "Kan ik Adobe Acrobat Pro krijgen?", "Installatie Visio"],
        "verzoeken": [
            "Voor mijn werk heb ik Adobe Acrobat Pro nodig om formulieren te maken. Kunnen jullie dat installeren?",
            "Graag Visio installeren, ik moet procesplaten tekenen.",
            "Mag ik 7-Zip hebben? Ik krijg zip-bestanden van een leverancier die ik niet kan openen.",
        ],
        "intern": ["Software beschikbaar gemaakt in Bedrijfsportal.", "Licentie aangevraagd, akkoord kostenplaats ontvangen."],
        "oplossingen": [
            "Software toegewezen via Intune; gebruiker kan het installeren vanuit de Bedrijfsportal-app.",
            "Licentie toegewezen en software op afstand geïnstalleerd. Gebruiker heeft getest, werkt.",
        ],
    },
    {
        "id": "pdf_openen", "cat": ("Applicaties", "Adobe"), "groep": "1e lijn Servicedesk",
        "aantal": 8, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Laag", "Normaal"],
        "onderwerpen": ["PDF opent in browser in plaats van Acrobat", "Kan PDF niet ondertekenen"],
        "verzoeken": [
            "PDF's gaan steeds open in Edge, ik wil ze in Acrobat openen zodat ik kan ondertekenen.",
            "Ik krijg een PDF die ik moet ondertekenen maar de handtekeningoptie is grijs.",
        ],
        "intern": ["Standaard-app voor .pdf aangepast."],
        "oplossingen": ["Standaard-app voor .pdf ingesteld op Adobe Acrobat via Windows-instellingen. Ondertekenen werkt."],
    },
    {
        "id": "phishing", "cat": ("Microsoft 365", "Outlook"), "groep": "2e lijn Netwerk & Security",
        "soort": "Vraag", "aantal": 12, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Hoog"],
        "onderwerpen": ["Verdachte mail ontvangen, phishing?", "Op link geklikt in verdachte mail", "Mail van 'directeur' met verzoek om betaling"],
        "verzoeken": [
            "Ik heb een mail gekregen dat mijn mailbox vol is en dat ik moet inloggen via een link. Klopt dat?",
            "Ik heb per ongeluk op een link geklikt in een mail van 'DHL' en mijn gegevens ingevuld. Wat moet ik doen?",
            "Ik kreeg een mail van onze directeur of ik snel cadeaubonnen wil kopen. Dat vind ik raar.",
        ],
        "intern": ["Mail geanalyseerd: phishing. Afzender geblokkeerd tenant-breed, mail uit alle mailboxen verwijderd.",
                   "Gebruiker had gegevens ingevuld: sessies ingetrokken, wachtwoord gereset, inlogpogingen gecontroleerd."],
        "oplossingen": [
            "Het betrof phishing. Afzender en URL geblokkeerd voor de hele organisatie en de mail uit alle mailboxen verwijderd. Gebruiker bedankt voor het melden.",
            "Gebruiker had gegevens ingevuld. Wachtwoord gereset, alle sessies ingetrokken en MFA gecontroleerd. Geen verdachte inlogpogingen gevonden. Afzender geblokkeerd.",
        ],
    },
    {
        "id": "telefoon_mail", "cat": ("Werkplek", "Mobiele telefoon"), "groep": "1e lijn Servicedesk", "object": "Telefoon",
        "aantal": 10, "lijn1": True, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "onderwerpen": ["Mail op telefoon werkt niet meer", "Zakelijke telefoon instellen", "Teams-meldingen komen niet binnen op telefoon"],
        "verzoeken": [
            "Op mijn zakelijke telefoon komt geen mail meer binnen.",
            "Ik heb een nieuwe telefoon gekregen, hoe zet ik daar mijn mail en Teams op?",
        ],
        "intern": ["Toestel niet meer compliant in Intune door verouderde iOS-versie."],
        "oplossingen": [
            "Telefoon voldeed niet meer aan het beleid door een verouderde iOS-versie. Na de update werd het toestel weer compliant en kwam de mail binnen.",
            "Gebruiker telefonisch begeleid bij het inschrijven in de Bedrijfsportal-app; mail en Teams staan erop.",
        ],
    },
    {
        "id": "licentie", "cat": ("Microsoft 365", "Licenties"), "groep": "2e lijn Microsoft 365",
        "soort": "Vraag", "aantal": 6, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Laag"],
        "binnenkomst": ["E-mail"],
        "onderwerpen": ["Melding 'product zonder licentie' in Word", "Office vraagt om activering"],
        "verzoeken": ["In Word staat een gele balk 'Product zonder licentie'. Ik kan niets bewerken."],
        "intern": ["Licentie stond niet meer toegewezen na groepswijziging."],
        "oplossingen": ["Licentie opnieuw toegewezen en Office opnieuw geactiveerd door uit en in te loggen. Werkt weer."],
    },
    {
        "id": "klacht", "cat": ("Werkplek", "Laptop"), "groep": "1e lijn Servicedesk",
        "soort": "Klacht", "aantal": 4, "lijn1": False, "impact": ["Persoon"], "urgentie": ["Normaal"],
        "binnenkomst": ["E-mail"],
        "onderwerpen": ["Klacht over afhandeling eerdere melding", "Al een week wachten op vervangende laptop"],
        "verzoeken": [
            "Ik heb vorige week een melding gedaan over mijn laptop en ik heb nog steeds niks gehoord. Dit is erg vervelend want ik kan zo niet werken.",
        ],
        "intern": ["Teamleider servicedesk geïnformeerd. Eerdere melding was onterecht in 'wacht op leverancier' blijven staan."],
        "oplossingen": ["Excuses aangeboden. De vervangende laptop is dezelfde dag nog geleverd. Interne werkwijze rond 'wacht op leverancier' aangescherpt."],
    },
]

# Slordige meldingen: zo noteert iemand het als het druk is.
SLORDIGE_VERZOEKEN = [
    "werkt niet",
    "pc doet raar, graag bellen",
    "kan niet inloggen?? terugbellen",
    "zie mail",
    "Gebruiker belde, iets met de laptop. Terugbellen na 14:00.",
    "doet het weer niet!!",
    "scherm zwart",
]
SLORDIGE_ONDERWERPEN = ["Probleem", "Werkt niet", "Graag terugbellen", "Storing", "Laptop", "Vraag"]

# ------------------------------------------------------------------
# Storingen (één oorzaak, veel meldingen tegelijk)
# ------------------------------------------------------------------
STORINGEN = [
    {
        "klant": "lindewaard", "vestiging": "Stadhuis", "dagen_geleden": 23, "start_uur": 8.17, "eind_uur": 9.59, "aantal": 15,
        "cat": ("Netwerk", "Netwerkschijf"), "groep": "2e lijn Netwerk & Security",
        "hoofd_onderwerp": "STORING: Netwerkschijven en zaaksysteem niet bereikbaar op het Stadhuis",
        "hoofd_verzoek": "Vanaf ca. 08:10 meerdere meldingen dat de netwerkschijven en het zaaksysteem op het Stadhuis niet bereikbaar zijn. Hoofdmelding aangemaakt, losse meldingen worden hieraan gekoppeld.",
        "onderwerpen": ["G-schijf niet bereikbaar", "Zaaksysteem doet het niet", "Kan niet bij mijn bestanden",
                        "Alles is traag en netwerkschijf weg", "Geen verbinding met server", "Netwerk eruit?"],
        "verzoeken": [
            "Ik kan niet bij de G-schijf en het zaaksysteem geeft een foutmelding.",
            "Hebben jullie een storing? Hier op de afdeling werkt niks meer.",
            "Mijn bestanden op de netwerkschijf openen niet, ik krijg een netwerkfout.",
            "Het zaaksysteem blijft laden en dan komt er een time-out.",
        ],
        "intern": ["Core switch Stadhuis: één van de twee stackmodules defect, stack in foutstatus.",
                   "Defecte module uit de stack gehaald, verkeer loopt via de tweede module. Vervangende module besteld."],
        "oplossing": "Oorzaak: defecte module in de core switch-stack van het Stadhuis, waardoor de verbinding met de servers wegviel. Defecte module uit de stack gehaald (verkeer loopt via de tweede module) en later vervangen. Alle diensten waren om 09:35 weer bereikbaar.",
        "gekoppeld_oplossing": "Opgelost via hoofdmelding {hoofd}: defecte module in de core switch vervangen. Netwerkschijven en zaaksysteem zijn weer bereikbaar.",
    },
    {
        "klant": None, "vestiging": None, "dagen_geleden": 61, "start_uur": 9.5, "eind_uur": 13.34, "aantal": 7,
        "cat": ("Microsoft 365", "Teams"), "groep": "2e lijn Microsoft 365",
        "hoofd_onderwerp": "STORING: Teams en Outlook verstoord (storing bij Microsoft)",
        "hoofd_verzoek": "Meerdere klanten melden dat Teams-berichten niet aankomen en Outlook niet synchroniseert. Microsoft meldt een storing in het Service Health-dashboard (EX/TM-incident).",
        "onderwerpen": ["Teams berichten komen niet aan", "Outlook synchroniseert niet", "Teams vergadering lukt niet"],
        "verzoeken": [
            "Mijn Teams-berichten blijven op 'verzenden' staan.",
            "Outlook zegt 'Verbinding verbroken' terwijl internet wel werkt.",
            "We kunnen niet deelnemen aan een Teams-vergadering, hij blijft laden.",
        ],
        "intern": ["Service Health: storing bij Microsoft in regio Europa. Geen actie aan onze kant mogelijk."],
        "oplossing": "Storing bij Microsoft (Exchange Online en Teams, regio Europa). Microsoft heeft de storing om 13:20 verholpen. Alle diensten werken weer; geen actie nodig bij gebruikers.",
        "gekoppeld_oplossing": "Opgelost via hoofdmelding {hoofd}: de storing lag bij Microsoft en is verholpen.",
    },
]
