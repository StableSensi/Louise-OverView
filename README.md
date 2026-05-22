# Aryze Outreach Dashboard

A self-contained web dashboard for Aryze's Pay by Bank outreach to iGaming operators, built around Louise's C-level operator network.

**Live mode:** open `index.html` in a browser. Persistence via Firebase Firestore (live shared) with LocalStorage fallback.

---

## What's in this repo

```
Aryze-Outreach-Dashboard/
├── README.md                          ← you are here
├── index.html                         ← the dashboard (open in browser)
├── docs/
│   ├── manual.md                      ← user manual (Danish, for Louise)
│   └── firebase-setup.md              ← Firebase setup walkthrough
├── scripts/
│   └── build_dashboard.py             ← regenerates index.html from CSV data
├── data/
│   ├── louise-operator-list.csv       ← 387 operator C-level contacts (Louise's list)
│   ├── next-malta-matches.csv         ← NEXT Malta 2026 attendees matched to Louise list
│   └── next-malta-attendees.csv       ← full NEXT Malta 504-attendee extract
└── .gitignore
```

---

## Quick start

### Use the dashboard

1. Open `index.html` in any modern browser (Chrome, Safari, Firefox, Edge).
2. The page works immediately in LocalStorage mode (data saves to your browser).
3. To share state across users (Louise + Rae), follow `docs/firebase-setup.md` to point at your own Firebase project. The current `index.html` is configured for the `louisesoverlist` Firebase project — replace with your own config in the `FIREBASE_CONFIG` block of the HTML.

### Add to home screen on mobile

- **iPhone (Safari):** Share → "Add to Home Screen"
- **Android (Chrome):** Menu (⋮) → "Add to Home Screen"

---

## Features

### Continuous auto-refill of the Top 30

Mark a contact as `Meeting booked`, `Met`, `Won`, `Lost`, `Not interested`, or `Doesn't know` — they drop out of the active Top 30 view and the next-best candidate is promoted automatically with a glow animation. The list keeps a steady ~30 active prospects without manual refilling.

A toggle at the top lets you switch auto-refill off; in that mode a manual "Fyld op" (top up) banner appears instead.

### Live shared state via Firebase

Both Louise and Rae work on the same data simultaneously. Status changes, contact info edits, and stars all sync in seconds. Falls back to LocalStorage gracefully when offline.

### Mobile-first, Aryze-branded

Designed for mobile use (44×44 tap targets, no zoom on focus, safe-area-aware). Visual identity matches Aryze Brand Guide v1.0 — Cool Technical palette (`#001E2B`, `#007599`, `#F7F9FA`), Geist typography, Aryze logo in header.

### Edit inline

- Personal name, phone, email, LinkedIn URL
- Status (9 states from "Not started" to "Won/Lost")
- Dates (last contacted, meeting)
- Next step
- Notes
- Star to promote/remove from Top 30

All auto-saved with visual confirmation.

---

## How the data flows

```
Louise's operator CSV  ┐
NEXT Malta extract     ┤
Cross-reference        ├──→  scripts/build_dashboard.py  ──→  index.html
Firebase config        ┘                                       (with 387 prospects
                                                                 embedded + live
                                                                 Firestore sync)
```

`index.html` is the rendered output. To regenerate after data changes, run:

```bash
python3 scripts/build_dashboard.py
```

Requires Python 3.8+, no extra dependencies (uses only stdlib).

---

## Firebase configuration

The HTML currently has Firebase config baked in for the `louisesoverlist` project. To use your own:

1. Create a Firebase project (see `docs/firebase-setup.md`)
2. Enable Firestore
3. Replace the `FIREBASE_CONFIG` block in `index.html` (around line 380) with your config object
4. Set Firestore rules to allow read/write on the `louise_prospects` collection

The Firebase web API key is intentionally embedded in the HTML — that's how client-side Firebase works. Security is enforced via Firestore rules, not by hiding the key. See [Firebase docs](https://firebase.google.com/docs/projects/api-keys) for context.

---

## Tech stack

- **Frontend:** Plain HTML + CSS + vanilla JavaScript (ES modules). No build step. No bundler. No framework.
- **Storage:** Firebase Firestore (real-time listener) with LocalStorage fallback.
- **Font:** Geist via Google Fonts CDN.
- **Build script:** Python 3 stdlib only (csv, json, re, pathlib, collections).

Single-file HTML — drop it anywhere and it works.

---

## Status

- Built: May 2026 for the NEXT Malta 2026 conference cycle
- Owner: Aryze (Sales — Pay by Bank)
- Users: Louise + Rae

---

## License

Internal Aryze tool. Not for external distribution.
