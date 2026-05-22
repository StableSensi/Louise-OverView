# Changelog

## 2026-05-22 — v1.0

Initial release for NEXT Malta 2026.

### Features
- 387 operator C-level contacts from Louise's network embedded
- Top 30 prioritization with manual star + auto-refill on closed status
- Aryze Brand Guide v1.0 visual identity (Cool Technical theme)
- Geist typography via Google Fonts
- Aryze logo in header (SVG inline)
- Firebase Firestore live sync + LocalStorage fallback
- Mobile-first responsive layout (44×44 tap targets, no iOS zoom)
- Inline editing of contact info, status, dates, notes — all auto-saved
- Continuous auto-refill: drop one card, next-best glides in with glow
- Auto-fyld toggle (default ON, persisted)
- 9 status states with active/closed visual distinction
- Filter chips: Top 30 / Alle / På NEXT / EU / Sendt / Svaret / Møder / Afsluttet
- Tap-to-call, tap-to-email, LinkedIn deep-link
- Empty states with contextual actions

### Data sources
- Louise's 387-row operator list (regions, titles, companies)
- NEXT Malta 2026 attendee extraction (504 names, 76% coverage from in-app screen recording)
- Cross-reference report (51 NEXT attendees confirmed at Louise companies)

### Known limitations
- ~24% of NEXT attendees not captured by OCR (fast-scroll edge clipping)
- Some titles have minor OCR artefacts (cosmetic only, content is correct)
- Smaller / unverified operators flagged for manual verification
