# Firebase Setup — Aryze Outreach Dashboard

Step-by-step. ~15 minutter total. Når det er gjort, kan både Rae og Louise se og redigere samme data live fra deres browser.

## Hvorfor Firebase?

Dashboard'et (`Outreach-Dashboard.html`) virker som det er — det gemmer data i din browsers LocalStorage. **Men data deles ikke mellem dig og Louise.** Skal I begge se og opdatere samme prospects live, har vi brug for en delt backend.

Firebase Firestore er gratis op til et niveau der er FAR over hvad vi behøver (50K reads/dag, 20K writes/dag), og kræver ingen server-opsætning.

## Trin 1 — Opret Firebase-projekt (3 min)

1. Gå til [console.firebase.google.com](https://console.firebase.google.com/)
2. Log ind med din Google-konto (gerne aryze.io)
3. Klik **"Create a project"** (eller "Add project")
4. Navngiv projektet: `aryze-outreach` (eller hvad du vil)
5. Skip Google Analytics (vi har ikke brug for det) → klik "Create project"
6. Vent på opsætning → klik "Continue"

## Trin 2 — Aktivér Firestore Database (2 min)

1. I venstre menu klik **"Build" → "Firestore Database"**
2. Klik **"Create database"**
3. Vælg **"Start in production mode"** (sikrere — vi tilpasser rules nedenfor)
4. Vælg en region — **"eur3 (europe-west)"** er bedst for jer
5. Klik "Enable"

## Trin 3 — Tilpas security rules (2 min)

Som default lukker production mode for al adgang. Vi åbner kun for vores collection.

1. I Firestore Database, klik fanen **"Rules"** øverst
2. Erstat alt med:

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /prospects/{doc} {
      allow read, write: if true;
    }
  }
}
```

3. Klik **"Publish"**

**Bemærk:** Det her gør alle prospects læse- og skrivbare for enhver der har linket. Det er OK for nu, men hvis I vil have sikkerhed senere, kan vi tilføje simpel auth (email + password). Sig til.

## Trin 4 — Få fat i Firebase config (3 min)

1. Klik tandhjul (⚙️) øverst til venstre → **"Project settings"**
2. Scroll ned til **"Your apps"**
3. Klik **web-ikonet "</>"** for at registrere en web-app
4. Giv den et nickname: `aryze-outreach-web`
5. Klik **"Register app"** (skip Firebase Hosting for nu)
6. Du får nu vist et kodestykke der ser sådan ud:

```javascript
const firebaseConfig = {
  apiKey: "AIzaSy...lang-string...",
  authDomain: "aryze-outreach.firebaseapp.com",
  projectId: "aryze-outreach",
  storageBucket: "aryze-outreach.appspot.com",
  messagingSenderId: "123456789",
  appId: "1:123456789:web:abc123def"
};
```

**Kopiér hele objektet.**

## Trin 5 — Indsæt config i dashboard'et (1 min)

1. Åbn `Outreach-Dashboard.html` i en teksteditor (VS Code, TextEdit, eller hvad du har)
2. Find linjen øverst i `<script type="module">`:

```javascript
const FIREBASE_CONFIG = null;
```

3. Erstat den med dit objekt:

```javascript
const FIREBASE_CONFIG = {
  apiKey: "AIzaSy...",
  authDomain: "aryze-outreach.firebaseapp.com",
  projectId: "aryze-outreach",
  storageBucket: "aryze-outreach.appspot.com",
  messagingSenderId: "123456789",
  appId: "1:123456789:web:abc123def"
};
```

4. Gem filen

## Trin 6 — Test og del (2 min)

1. Åbn `Outreach-Dashboard.html` i din browser igen
2. Øverst til højre skal indikatoren nu vise **"Firebase (live shared)"** i grønt
3. Gør en ændring (skift en Status fra dropdown'en)
4. Tjek Firebase Console → Firestore Database → der bør være en `prospects` collection nu med 60 dokumenter
5. Åbn samme HTML-fil på en anden enhed (Louises laptop) — ændringen bør være synlig der

**For at dele med Louise:**
- Send hende `Outreach-Dashboard.html` (med dit config indsat) via Slack/email
- Hun gemmer filen lokalt og dobbeltklikker for at åbne
- Hun ser samme data som dig — og hendes ændringer ses hos dig live

## Hvor er data gemt?

Alle 60 prospects gemmes som dokumenter i din `prospects` collection i Firestore. Du kan se dem direkte i Firebase Console → Firestore Database → prospects.

## Hvis noget går galt

- **"Firebase (live shared)" vises ikke** → check du har gemt filen efter at have indsat config. Refresh browseren.
- **Console-fejl om "permissions"** → tjek dine security rules igen (Trin 3).
- **Data forsvinder** → tjek Firestore Console — er den der? Hvis ja, det er bare browseren der ikke har fået fat i den. Refresh.
- **Vil tilbage til LocalStorage** → sæt `FIREBASE_CONFIG = null` igen. Data i Firestore forbliver, men dashboard'et bruger igen lokal lagring.

## Sikkerhed senere

Hvis I vil have rigtig auth (email-login så kun Aryze-folk kan se data):

1. Firebase Console → Authentication → Sign-in method → Enable Email/Password
2. Opret jeres egne brugere
3. Opdater rules til:

```javascript
match /prospects/{doc} {
  allow read, write: if request.auth != null;
}
```

4. Tilføj auth UI til dashboard'et (kan vi gøre senere)

## Hvad næste?

Når Firebase kører:

- Dashboard er live shared mellem alle der har filen
- Begge kan opdatere Status / Owner / Notes / Dates samtidig
- Ingen Excel-versions-rod, ingen tabt feedback
- I kan også hoste HTML'en på Firebase Hosting (1 kommando) hvis I vil have en URL i stedet for at sende fil rundt — sig til hvis I vil have det opsat
