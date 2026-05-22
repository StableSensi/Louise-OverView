# Louises Dashboard — Manual

Velkommen. Dette er din arbejdsfil til at få aftalt møder med C-level på de operatører du kender. Manualen forklarer alt, så du kan bruge dashboard'et med det samme uden at spørge nogen.

---

## Sådan åbner du det

1. Dobbeltklik på filen `Louises-Dashboard.html`. Den åbner i din browser.
2. **Tilføj til hjemmeskærm på mobil** (anbefalet):
   - **iPhone (Safari):** Tryk del-knappen (firkant med pil op) → "Føj til hjemmeskærm". Nu har du dashboardet som app-ikon.
   - **Android (Chrome):** Tryk menu (⋮) → "Tilføj til startside".
3. Øverst til højre står der "Firebase (live)" i grønt — det betyder at du og Rae ser samme data live. Hvis det står "Local mode" i orange, så virker filen stadig, men du er ikke synkroniseret med Rae.

---

## Sådan er dashboardet bygget op

### Toppen
- **Titel og status-indikator**
- **Statistik-bokse** der opdateres live:
  - **Top 30 aktive** (fx "23 / 30") — hvor mange du aktivt arbejder med
  - **I alt** — hele din liste (387 personer)
  - **Udfyldt** — hvor mange du har skrevet navn på
  - **Sendt** — outreach sendt, afventer svar
  - **Svaret** — de har svaret tilbage
  - **Møder** — booket eller afholdt

### Søgefelt
Skriv hvad som helst — firma, titel, person-navn, noter, email. Listen filtreres mens du skriver.

### Filter-chips
- **⭐ Top 30 aktive** — dem du arbejder med lige nu (default-visning)
- **Alle** — hele din liste
- **På NEXT Malta** — kun firmaer hvor vi så folk på NEXT 27-28 maj
- **EU / Global** — efter region
- **Sendt / Svaret / Møder / Lukket** — efter status

### Hver person er et kort
- **Stjerne ★/☆** øverst — om personen er i din Top 30
- **Firmanavn** stort
- **Titel** under
- **Pills** med region, Top 30, NEXT-presence, Person-udfyldt
- **Status-pille** til højre (Ikke startet, Kontaktet, Svaret osv.)
- **Pil ned** — tap kortet for at åbne og redigere

---

## De fire grundlæggende handlinger

### 1) Tilføj kontaktinfo på en person

1. Tap kortet — det åbner sig
2. Skriv navn, telefon, email, LinkedIn URL
3. **Du behøver ikke trykke på en Gem-knap** — alt gemmes automatisk når du skriver
4. Lille grøn "Gemt"-pille popper op nederst som bekræftelse
5. Når du har skrevet telefon eller email, dukker der **Ring/Email/LinkedIn-knapper** op nederst i kortet — tap dem for hurtig handling fra mobilen

### 2) Sæt status på en samtale

1. Tap kortet → åbn
2. Vælg status fra dropdown'en:
   - **Ikke startet** — ikke kontaktet endnu
   - **Kontaktet** — du har sendt intro (afventer svar)
   - **Svaret** — de har svaret
   - **Møde booket** — der er kalender-aftale
   - **Mødt** — mødet er afholdt
   - **Ikke interesseret** — de afviste eller passer for nu
   - **Vundet** — der er en aftale (deal lukket)
   - **Tabt** — endeligt nej
   - **Kender ikke** — du har ingen personlig relation til dem
3. Gemt automatisk

### 3) Flytte folk ind og ud af Top 30

Top 30 er din arbejdsbænk — listen over dem du aktivt prøver at få samtaler med.

- **Tap ★ (gylden stjerne)** → personen fjernes fra Top 30
- **Tap ☆ (grå stjerne)** → personen tilføjes til Top 30 og bliver gylden ★

Stjernen er den vigtigste knap i hele dashboardet. Stort, gyldent og altid synligt øverst til venstre på hvert kort.

### 4) Skriv noter om samtalen

1. Tap kortet → åbn
2. Skriv i Noter-feltet — fx "Talte med ham 22/5, han skal lige tjekke med sin team, vender tilbage tirsdag"
3. Gemt automatisk
4. Du kan skrive alt — opkalds-resumeer, næste skridt, hvem hans assistent er, hvad han mente om Aryze osv.

---

## Det automatiske flow — hvad sker af sig selv

### Top 30 tømmer sig selv som du booker møder

Når du sætter en persons status til en af de **lukkede statuser**:
- Møde booket
- Mødt
- Ikke interesseret
- Vundet
- Tabt
- Kender ikke

→ Personen **forsvinder fra Top 30-visningen** automatisk. Stjernen forbliver (så personen er stadig "i" Top 30 ifølge data), men de skjules fra visningen indtil status kommer tilbage til en aktiv tilstand.

**Hvorfor det er smart:** Du ser kun de personer du faktisk arbejder med lige nu — ingen rod med folk der allerede har sagt nej eller er booket.

### Auto-fyld — listen fylder sig selv

**Auto-fyld er slået til som default** (lille teal-prik på knappen øverst).

Det virker sådan her: Hver gang du sætter en person til en lukket status (Møde booket, Mødt, Ikke interesseret, Vundet, Tabt, Kender ikke), forsvinder kortet fra Top 30 — og **0.4 sekunder senere glider den næste-bedste kandidat ind** med en kort blå glød-animation. En lille toast nederst siger "[Firma] tilføjet".

Du behøver ikke gøre noget. Listen vedligeholder sig selv.

**De nye kandidater er valgt efter samme prioriterings-logik som de originale 30:**

1. EU først, så Global
2. CEO/Chairman/Founder først, så CCO/COO/CFO, så Director, så Head of
3. Kendte top-brands først (Betsson, Casumo, Flutter osv.)
4. Pure lotterier skubbes til bunden

### Auto-fyld kan slås fra

Tap **Auto-fyld**-knappen øverst for at slå det fra (prik bliver grå). Toast siger "Auto-fyld er slået fra". Nu fylder listen sig ikke selv — i stedet dukker en blå banner op øverst: **"X pladser ledige i Top 30"** med en "Fyld op"-knap. Tap den når du selv vil fylde op.

Tap knappen igen for at slå auto-fyld til.

### Auto-save — alt gemmes mens du arbejder

- **Status-dropdown:** gemmer øjeblikkeligt når du vælger
- **Dato-felter:** gemmer øjeblikkeligt
- **Tekst-felter (navn, telefon, email, noter):** gemmer 0.6 sekund efter du holder pause med at skrive (debounce — sparer Firebase-skrivninger)
- **Stjerne ★:** gemmer øjeblikkeligt
- Hvis du lukker browser-fanen mens du skriver, gemmes alt der ligger og venter inden vinduet lukkes

### Live-synk med Rae

Hvis status-indikatoren øverst er grøn ("Firebase (live)"), så ser du og Rae **samme data i realtid**. Når Rae opdaterer en kontakt, ser du det med det samme — uden at refreshe siden. Når du opdaterer noget, ser Rae det.

### Hvis Firebase er nede eller du er offline

- Dashboard'et bliver i **Local mode** (data gemmes kun i din browser)
- Toast siger "Gemt lokalt (offline)" hvis Firebase fejler men din browser stadig kan gemme
- Når du kommer online igen, opdaterer den automatisk Firebase med dine lokale ændringer

---

## Edge cases — hvad der sker i grænsetilfælde

### Du har 30/30 og booker et møde
→ Tæller bliver 29/30. Refill-banner dukker op. Den booked person forsvinder fra Top 30-visningen. Tap "Fyld op til 30" for at få næste-bedste kandidat ind.

### Du booker møder med ALLE 30 samtidigt
→ Top 30-visningen er tom. Du ser en stor besked:
> **"Ingen aktive i Top 30 lige nu"**
> Tryk for at fylde op med næste-bedste kandidater.

Tap "Fyld op til 30 →" så får du 30 nye stjerner på de næste 30 bedste kandidater.

### Du tapper stjerne på en der allerede har status "Møde booket"
→ Stjernen toggler (gylden → grå eller omvendt), men personen er allerede skjult fra Top 30-visningen på grund af status. Hvis du senere ændrer status tilbage til "Ikke startet" eller "Svaret", kommer personen tilbage i visningen — med den stjerne du har sat.

### Du browser "Alle" og tapper en stjerne
→ Personen får gylden ★. Du har lige flyttet dem til Top 30. Tap igen og de er tilbage til grå ☆.

### Du har 0 personer i Top 30 og 0 aktive kandidater (alle 387 er afsluttet)
→ Du ser:
> **🎉 Alle kontakter er afsluttet**
> Du har enten kontaktet eller lukket alle 387 kontakter.

Tap "Se alle kontakter" for at få overblik over hele listen.

### Du søger og får ingen match
→ "Ingen match på 'xyz'" — ryd søgningen for at få listen tilbage.

### LocalStorage er fuld eller blokeret af browseren
→ Toast siger "Kunne ikke gemme lokalt". Hvis Firebase er live, gemmes det stadig der. Hvis ikke, prøv en anden browser eller hard-refresh (Cmd+Shift+R).

### Refresh midt i en redigering
→ Alle ændringer der er gemt (auto-save eller den 0.6s debounce har fyret) overlever refresh. Hvis du lige har skrevet de sidste tegn og lukker fanen indenfor 0.6 sekunder, fyrer der en flush-save lige før vinduet lukker — så også det reddes.

---

## Hvor gemmes alt

**To lag — samme data:**
1. **Firebase Firestore** (primær) — projektet `louisesoverlist`, collection `louise_prospects`
   - Live synkronisering mellem Louise og Rae
   - Tilgængelig fra enhver enhed med samme HTML-fil
2. **LocalStorage** (backup) — din browsers eget lager
   - Spejler altid dine ændringer
   - Bruges hvis Firebase er nede

**Hvad der gemmes per kontakt:**
- Firma, titel, region (vi har sat fra start)
- Person-navn, telefon, email, LinkedIn URL (du fylder ind)
- Status, dato sidst kontaktet, møde-dato, næste skridt, noter (du opdaterer)
- ⭐ Stjerne / Top 30-flag

**Hvad overlever refresh:** Alt af det ovenstående.

---

## Hvis noget ser forkert ud

1. **Hard refresh** — `Cmd + Shift + R` (Mac) eller `Ctrl + Shift + R` (Windows). Tvinger browseren til at hente filen igen.
2. **Tjek status-indikator** — den øverst til højre. Grøn = synkroniseret med Firebase. Orange = kun lokal.
3. **Tjek browser-konsol** — `Cmd + Option + I` (Mac), klik fanen "Console". Eventuelle fejl står der.
4. **Spørg Rae** — han kan se samme data og kan teste fra sin side.

---

## Hurtige tips

- **Søg på "ceo casumo"** for hurtigt at finde Casumo CEO.
- **Tap "På NEXT Malta"** for kun at se firmaer hvor vi ved nogen er på konferencen — perfekt at nævne i din intro.
- **Tap "Sendt"** for at se hvem du venter svar fra — så ved du hvem der skal nudges efter en uge.
- **Skriv noter med datoer** — "22/5: sendt intro" — så har du historik. Auto-save tager sig af resten.
- **Brug Top 30 som arbejdskø** — 30 ad gangen er overkommeligt. Når du booker møder forsvinder de, og refill-banner foreslår nye.

---

## To-takters arbejdsrytme (forslag)

**Mandag morgen (15 min):**
1. Åbn dashboard
2. Filter: Top 30 aktive
3. Send 3-5 nye intros — sæt deres status til "Kontaktet"
4. Tjek dem der står "Sendt" siden sidst — har de svaret? Skift til "Svaret" eller send nudge

**Onsdag (10 min):**
1. Tjek "Svaret" — book møder, sæt til "Møde booket"
2. Top 30 vil tabe nogle — refill-banner dukker op
3. Tap "Fyld op til 30" for at få nye kandidater

**Fredag (5 min):**
1. Tjek "Møder" — opdater "Mødt" på dem der er afholdt
2. Skriv kort note om hvert møde

---

**Spørgsmål?** Skriv til Rae (rae@aryze.io) eller via Slack. Eller bare prøv dig frem — alt kan undoes ved at tappe stjernen igen eller ændre status tilbage. Du kan ikke ødelægge noget.
