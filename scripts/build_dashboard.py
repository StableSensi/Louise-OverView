#!/usr/bin/env python3
"""Build Louise's dashboard - her full 387-row list with priority on top 30.
Mobile-first responsive design with Firebase Firestore backend."""
import csv
import json
import re
from pathlib import Path
from collections import defaultdict
from datetime import date

LOUISE = Path("../data/louise-operator-list.csv")
LOUISE_MATCH = Path("../data/next-malta-matches.csv")
TRACK_B = Path("../data/outreach-tracker.xlsx")
OUT_HTML = Path("../index.html")


FIREBASE_CONFIG = {
    "apiKey": "AIzaSyBIinR0u_3A6onF6-jqoXKhROM9GfS89sc",
    "authDomain": "louisesoverlist.firebaseapp.com",
    "projectId": "louisesoverlist",
    "storageBucket": "louisesoverlist.firebasestorage.app",
    "messagingSenderId": "432000381919",
    "appId": "1:432000381919:web:21842f00dcb405374eca6a"
}


def normalize_co(s):
    if not s:
        return ""
    s = s.lower().strip()
    for _ in range(3):
        s2 = re.sub(r"\s+(ltd|limited|gmbh|group|holdings|inc|corp|llc|s\.r\.l|sa|ag|bv|plc)\.?$", "", s, flags=re.I)
        if s2 == s:
            break
        s = s2
    s = re.sub(r"[^a-z0-9\s\.]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def title_rank(title):
    t = title.lower()
    if re.search(r"\b(ceo|chairman|president|founder)\b", t):
        return 0
    if re.search(r"\b(cco|coo|cfo|cmo|cpo|cto|cio|clo|cbdo|cro)\b", t):
        return 1
    if re.search(r"managing director|md\b", t):
        return 1
    if re.search(r"deputy ceo|vice chairman|chief", t):
        return 1
    if re.search(r"director", t):
        return 2
    if re.search(r"head of|vp\b|vice president|senior", t):
        return 3
    return 5


PRIORITY_COMPANIES_LC = {
    "allwyn entertainment", "betsson", "betclic", "bet365", "betfair",
    "betvictor", "betfred", "casumo", "comeon group", "danske spil",
    "entain", "evoke", "flutter", "flutter entertainment", "flutter international",
    "gaming1", "kaizen gaming", "leovegas", "lottomatica", "novibet",
    "opap", "rank group", "rank interactive", "sky betting & gaming",
    "stoiximan", "superbet", "superbet group", "suprnation", "tipico",
    "betclic group", "888 holdings", "888 / evoke", "888starz",
    "fanduel", "fdj", "fortuna poland", "lottoland",
    "lottoland group", "norsk tipping", "veikkaus", "winamax",
    "rhino entertainment", "pressenter group", "intralot", "tipsport.net a.s",
    "interwetten", "betsson group italy", "betssen", "betr",
    "boylesports", "broadway gaming", "ggpoker (nsus limited)",
    "hippodrome casino", "hero gaming", "mansion group", "metropolitan gaming",
    "netbet", "olympic entertainment", "paf", "smarkets",
    "yolo investments", "zeal (tipp24)", "winmasters", "winbet online ltd",
    "sisal", "kindred group",
}


def co_priority_score(company):
    return 0 if normalize_co(company) in PRIORITY_COMPANIES_LC else 1


def select_priority_30(rows):
    """Replicate Track B selection: UK/EU + C-level + iGaming, dedup per company, top 30."""
    KEEP_REGIONS = {"EU", "Global"}
    scored = []
    for r in rows:
        if r["Region"] not in KEEP_REGIONS:
            continue
        co_lower = r["Company"].lower()
        if any(k in co_lower for k in ["loto", "lottery", "loteri", "tote", "lotteries",
                                       "casinos austria", "national lottery"]):
            if not any(k in co_lower for k in ["allwyn", "fdj", "veikkaus", "norsk tipping",
                                              "lottomatica", "danske spil"]):
                continue
        scored.append({
            "company": r["Company"],
            "title": r["Job Title"],
            "region": r["Region"],
            "co_priority": co_priority_score(r["Company"]),
            "title_rank": title_rank(r["Job Title"]),
        })
    scored.sort(key=lambda x: (x["co_priority"], x["title_rank"], x["company"].lower(), x["title"]))
    seen = set()
    top30 = []
    for r in scored:
        n = normalize_co(r["company"])
        if n in seen:
            continue
        seen.add(n)
        top30.append(r)
        if len(top30) >= 30:
            break
    # Return a key (company + title) for each priority row
    return {(r["company"], r["title"]) for r in top30}


def load_next_context():
    """Map normalized company -> list of NEXT attendees."""
    ctx = defaultdict(list)
    if not LOUISE_MATCH.exists():
        return ctx
    with LOUISE_MATCH.open(encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            ctx[normalize_co(row["louise_company"])].append({
                "name": row["next_name"],
                "title": row["next_title"],
                "tier": row["tier"],
            })
    return ctx


def build_data():
    # Load Louise list
    rows = []
    with LOUISE.open(encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append(row)
    print(f"Louise rows: {len(rows)}")

    # Determine priority set
    priority_set = select_priority_30(rows)
    print(f"Priority 30 selected: {len(priority_set)}")

    next_ctx = load_next_context()

    # Sort all rows by priority score (lower = better)
    region_rank = {"EU": 0, "Global": 1, "LATAM": 5, "Africa": 5, "US": 5, "APAC": 5}

    def compute_score(row):
        # Composite score: lower = higher priority
        co_pri = co_priority_score(row["Company"])  # 0 or 1
        title_pri = title_rank(row["Job Title"])    # 0-5
        region_pri = region_rank.get(row["Region"], 5)  # 0-5
        # Skip pure lotteries (different motion) - bump score
        co_lower = row["Company"].lower()
        is_lottery = any(k in co_lower for k in ["loto", "lottery", "loteri", "tote", "lotteries",
                                                  "casinos austria", "national lottery"])
        if is_lottery and not any(k in co_lower for k in ["allwyn", "fdj", "veikkaus", "norsk tipping",
                                                          "lottomatica", "danske spil"]):
            return 100  # de-prioritize
        # Drop region severely if outside EU/Global
        if row["Region"] not in {"EU", "Global"}:
            return 50 + co_pri * 5 + title_pri
        return co_pri * 10 + region_pri * 3 + title_pri

    # Build data
    out = []
    for i, r in enumerate(rows, start=1):
        co_norm = normalize_co(r["Company"])
        next_atts = next_ctx.get(co_norm, [])
        is_priority = (r["Company"], r["Job Title"]) in priority_set
        score = compute_score(r)
        out.append({
            "id": f"louise-{i:04d}",
            "rank": i,
            "company": r["Company"].strip(),
            "title": r["Job Title"].strip(),
            "region": r["Region"].strip(),
            "priority": is_priority,  # historical seed flag (do not use for filter)
            "inTop30": is_priority,    # manual pin/star - the source of truth for Top 30 view
            "priorityScore": score,
            "nextPresence": len(next_atts) > 0,
            "nextAttendees": [f"{a['name']} ({a['title']})" for a in next_atts[:5]],
            # Fields Louise fills:
            "personName": "",
            "phone": "",
            "email": "",
            "linkedin": "",
            # Status tracking:
            "status": "Not started",
            "owner": "Louise",
            "dateContacted": "",
            "meetingDate": "",
            "nextStep": "",
            "notes": "",
        })

    # Sort: priorityScore ascending, then company alpha
    out.sort(key=lambda x: (x["priorityScore"], x["company"].lower(), x["title"]))
    return out


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="da">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#001E2B">
<title>Aryze · Outreach</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
  /* ============================================================
     Aryze brand tokens — Brand Guide v1.0 (Cool Technical theme)
     ============================================================ */
  :root {
    /* Primary palette */
    --paper: #F7F9FA;        /* warm off-white background */
    --surface: #FFFFFF;       /* card surface */
    --ink: #001E2B;           /* deep ink — text + headers */
    --ink-mid: #4D6068;
    --ink-soft: #8294A0;
    --rule: #E3E8EB;          /* hairline separators */
    --separator: #B8C1C7;

    /* Accent + states */
    --accent: #007599;        /* Aryze teal — primary action */
    --accent-dark: #006282;
    --accent-soft: #BFD9EF;
    --accent-bg: #DCEFF7;

    /* Success — meetings, wins */
    --success: #007F4F;       /* deeper for legibility on white */
    --success-bg: #D9F5EA;
    --success-mid: #6FCF97;

    /* Amber — approached / pending */
    --amber: #8C5A00;
    --amber-bg: #FBEFD5;

    /* Red — closed-lost / not interested */
    --red: #8B2820;
    --red-bg: #F8E3E1;

    /* Star/priority — Aryze teal (on-brand, no gold) */
    --priority: #007599;
    --priority-bg: #DCEFF7;
    --priority-strong: #006282;

    /* Geist font stack */
    --font: 'Geist', ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    --font-mono: 'Geist Mono', ui-monospace, 'SF Mono', Menlo, monospace;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: var(--font);
    color: var(--ink);
    background: var(--paper);
    line-height: 1.45;
    font-size: 15px;
    font-feature-settings: "ss01", "ss02", "cv01";
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
    padding-bottom: env(safe-area-inset-bottom);
  }

  .topbar {
    position: sticky;
    top: 0;
    z-index: 50;
    background: rgba(247, 249, 250, 0.96);
    backdrop-filter: saturate(180%) blur(12px);
    -webkit-backdrop-filter: saturate(180%) blur(12px);
    border-bottom: 1px solid var(--rule);
    padding: 14px 16px 12px;
    padding-top: max(14px, env(safe-area-inset-top));
  }
  .topbar-row {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
  }
  .brand-block { display: flex; align-items: center; gap: 10px; }
  .brand-logo {
    width: 28px;
    height: 28px;
    flex-shrink: 0;
  }
  .brand-text { display: flex; flex-direction: column; line-height: 1.1; }
  .topbar h1 {
    font-size: 17px;
    font-weight: 600;
    margin: 0;
    letter-spacing: -0.015em;
    color: var(--ink);
  }
  .topbar .sub {
    font-size: 11px;
    color: var(--ink-soft);
    margin: 2px 0 0;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 500;
  }

  .stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
    margin-top: 14px;
  }
  .stat-mini {
    background: var(--surface);
    border: 1px solid var(--rule);
    border-radius: 10px;
    padding: 10px 12px;
  }
  .stat-mini.priority { background: var(--priority-bg); border-color: var(--priority-soft, var(--accent-soft)); }
  .stat-mini.meeting { background: var(--success-bg); border-color: var(--success-mid); }
  .stat-mini .n {
    font-size: 22px;
    font-weight: 600;
    line-height: 1;
    letter-spacing: -0.02em;
    color: var(--ink);
  }
  .stat-mini .l {
    font-size: 10px;
    color: var(--ink-soft);
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-top: 4px;
    font-weight: 500;
  }
  .stat-mini.priority .n { color: var(--priority-strong); }
  .stat-mini.meeting .n { color: var(--success); }
  .stat-mini.priority .l { color: var(--priority-strong); }

  .toolbar {
    display: flex;
    gap: 8px;
    margin-top: 10px;
    flex-wrap: wrap;
  }
  .search-input {
    flex: 1;
    min-width: 0;
    padding: 11px 14px;
    border: 1px solid var(--rule);
    border-radius: 10px;
    font-size: 15px;
    font-family: inherit;
    background: var(--surface);
    color: var(--ink);
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .search-input:focus {
    outline: none;
    border-color: var(--accent);
    box-shadow: 0 0 0 3px var(--accent-bg);
  }
  .search-input::placeholder { color: var(--ink-soft); }

  /* Settings toggle for auto-refill */
  .auto-toggle {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    background: var(--surface);
    border: 1px solid var(--rule);
    border-radius: 999px;
    font-size: 11px;
    font-weight: 500;
    color: var(--ink-mid);
    cursor: pointer;
    font-family: inherit;
    white-space: nowrap;
    transition: all 0.15s;
    -webkit-tap-highlight-color: transparent;
  }
  .auto-toggle:active { transform: scale(0.97); }
  .auto-toggle.on {
    background: var(--accent-bg);
    border-color: var(--accent-soft);
    color: var(--accent-dark);
  }
  .auto-toggle .toggle-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--ink-soft);
    transition: background 0.15s;
  }
  .auto-toggle.on .toggle-dot {
    background: var(--accent);
    box-shadow: 0 0 0 3px var(--accent-bg);
  }

  .filter-row {
    display: flex;
    gap: 6px;
    overflow-x: auto;
    margin-top: 8px;
    padding-bottom: 4px;
    scrollbar-width: none;
  }
  .filter-row::-webkit-scrollbar { display: none; }
  .chip {
    padding: 7px 13px;
    border: 1px solid var(--rule);
    background: var(--surface);
    border-radius: 999px;
    font-size: 13px;
    font-weight: 500;
    color: var(--ink-mid);
    cursor: pointer;
    white-space: nowrap;
    font-family: inherit;
    flex-shrink: 0;
    transition: background 0.15s, color 0.15s, border-color 0.15s, transform 0.1s;
  }
  .chip:hover { color: var(--ink); border-color: var(--separator); }
  .chip:active { transform: scale(0.96); }
  .chip.active {
    background: var(--ink);
    color: var(--paper);
    border-color: var(--ink);
  }
  .chip.priority {
    background: var(--accent-bg);
    border-color: var(--accent-soft);
    color: var(--accent-dark);
  }
  .chip.priority.active {
    background: var(--accent);
    color: white;
    border-color: var(--accent);
  }

  .mode-indicator {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    background: var(--amber-bg);
    color: var(--amber);
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    flex-shrink: 0;
  }
  .mode-indicator.firebase { background: var(--success-bg); color: var(--success); }
  .mode-indicator .dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
    animation: pulse 2s ease-in-out infinite;
  }
  @keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
  }

  .list {
    padding: 12px 12px 80px;
  }

  /* === Card layout (mobile-first) === */
  .card {
    background: var(--surface);
    border: 1px solid var(--rule);
    border-radius: 12px;
    margin-bottom: 10px;
    overflow: hidden;
    transition: border-color 0.15s, box-shadow 0.2s, background 0.3s;
  }
  .card:hover { border-color: var(--separator); }
  .card.priority {
    background: var(--surface);
    border-color: var(--accent-soft);
    box-shadow: inset 3px 0 0 var(--accent);
  }
  .card.priority:hover { border-color: var(--accent); }
  .card-header {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 14px 16px;
    cursor: pointer;
    -webkit-user-select: none;
    user-select: none;
  }
  .star-btn {
    flex-shrink: 0;
    width: 44px;
    height: 44px;
    border-radius: 10px;
    border: 1.5px solid var(--rule);
    background: var(--surface);
    color: var(--ink-soft);
    font-size: 22px;
    line-height: 1;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.15s, background 0.2s, border-color 0.2s, color 0.2s;
    -webkit-tap-highlight-color: transparent;
    padding: 0;
    touch-action: manipulation;
  }
  .star-btn:active { transform: scale(0.86); }
  .star-btn.starred {
    background: var(--accent);
    color: white;
    border-color: var(--accent);
    animation: starPop 0.35s ease-out;
  }
  .star-btn:hover { border-color: var(--accent); color: var(--accent); }
  .star-btn.starred:hover { background: var(--accent-dark); }
  @keyframes starPop {
    0% { transform: scale(1); }
    40% { transform: scale(1.22) rotate(-6deg); }
    70% { transform: scale(0.95) rotate(3deg); }
    100% { transform: scale(1) rotate(0); }
  }

  /* Highlight cards just added via refill */
  .card.just-added {
    animation: justAdded 2.6s cubic-bezier(0.16, 1, 0.3, 1);
  }
  @keyframes justAdded {
    0% {
      background: var(--accent-bg);
      box-shadow: 0 0 0 2px var(--accent), 0 4px 18px rgba(0, 117, 153, 0.15);
      transform: translateY(-4px);
    }
    20% { transform: translateY(0); }
    100% {
      background: var(--surface);
      box-shadow: inset 3px 0 0 var(--accent);
      transform: translateY(0);
    }
  }

  /* Status pill — distinct active vs closed */
  .card-status.is-active {
    box-shadow: 0 0 0 1.5px currentColor;
  }
  .card-status.is-closed {
    opacity: 0.7;
    font-weight: 500;
  }

  .refill-banner {
    margin: 14px 0 0;
    padding: 14px 16px;
    background: var(--accent-bg);
    border: 1px solid var(--accent-soft);
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }
  .refill-banner.hidden { display: none; }
  .refill-text {
    font-size: 13px;
    color: var(--accent-dark);
    font-weight: 500;
  }
  .refill-text strong { color: var(--accent-dark); font-weight: 700; }
  .refill-btn {
    background: var(--accent);
    color: white;
    border: none;
    padding: 9px 16px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    font-family: inherit;
    -webkit-tap-highlight-color: transparent;
    transition: background 0.15s, transform 0.1s;
  }
  .refill-btn:active { transform: scale(0.96); }
  .refill-btn:hover { background: var(--accent-dark); }
  .card-header:active { background: rgba(0,0,0,0.02); }
  .card-main {
    flex: 1;
    min-width: 0;
  }
  .card-co {
    font-size: 16px;
    font-weight: 600;
    margin: 0 0 2px;
    color: var(--ink);
    word-break: break-word;
    letter-spacing: -0.01em;
    line-height: 1.25;
  }
  .card-title {
    font-size: 13px;
    color: var(--ink-mid);
    margin: 0;
    line-height: 1.4;
  }
  .card-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin-top: 6px;
  }
  .pill {
    display: inline-block;
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
  .pill-region { background: var(--rule); color: var(--ink-mid); }
  .pill-priority { background: var(--accent); color: white; }
  .pill-next { background: var(--success-bg); color: var(--success); }
  .pill-filled { background: var(--accent-bg); color: var(--accent-dark); }

  .card-status {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
    flex-shrink: 0;
    letter-spacing: 0.01em;
  }
  .status-not-started { background: var(--rule); color: var(--ink-mid); }
  .status-approached { background: var(--amber-bg); color: var(--amber); }
  .status-replied { background: var(--accent-bg); color: var(--accent-dark); }
  .status-meeting-booked { background: var(--success-bg); color: var(--success); }
  .status-met { background: var(--success); color: white; }
  .status-not-interested { background: var(--rule); color: var(--ink-soft); }
  .status-closed-won { background: var(--success); color: white; }
  .status-closed-lost { background: var(--red-bg); color: var(--red); }
  .status-doesnt-know { background: var(--red-bg); color: var(--red); }

  .card-body {
    display: none;
    padding: 0 16px 16px;
    border-top: 1px solid var(--rule);
  }
  .card.open .card-body { display: block; }
  .card.open .chev { transform: rotate(180deg); }

  .chev {
    width: 20px;
    height: 20px;
    flex-shrink: 0;
    margin-top: 4px;
    color: var(--ink-soft);
    transition: transform 0.2s;
  }

  .field-row { margin-top: 14px; }
  .field-label {
    display: block;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--ink-soft);
    margin-bottom: 6px;
  }
  .field-input, .field-select, .field-textarea {
    width: 100%;
    padding: 11px 14px;
    border: 1px solid var(--rule);
    border-radius: 10px;
    font-size: 15px;
    font-family: inherit;
    background: var(--paper);
    color: var(--ink);
    -webkit-appearance: none;
    appearance: none;
    transition: border-color 0.15s, box-shadow 0.15s, background 0.15s;
  }
  .field-select {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath fill='%238294A0' d='M6 8L0 0h12z'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right 14px center;
    padding-right: 36px;
  }
  .field-input:focus, .field-select:focus, .field-textarea:focus {
    outline: none;
    border-color: var(--accent);
    background: var(--surface);
    box-shadow: 0 0 0 3px var(--accent-bg);
  }
  .field-input::placeholder, .field-textarea::placeholder { color: var(--ink-soft); }
  .field-textarea { resize: vertical; min-height: 76px; line-height: 1.5; }

  .field-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }
  .field-grid > .field-row { margin-top: 0; }

  .next-context {
    background: var(--success-bg);
    border-left: 3px solid var(--success);
    padding: 10px 14px;
    border-radius: 8px;
    margin-top: 14px;
    font-size: 13px;
    color: var(--success);
    line-height: 1.5;
  }
  .next-context strong { color: var(--success); font-weight: 600; }

  .btn-row {
    display: flex;
    gap: 8px;
    margin-top: 16px;
  }
  .btn {
    flex: 1;
    padding: 12px 16px;
    border: 1px solid var(--rule);
    border-radius: 10px;
    background: var(--surface);
    color: var(--ink);
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    font-family: inherit;
    -webkit-tap-highlight-color: transparent;
    text-align: center;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.1s, background 0.15s;
  }
  .btn:hover { background: var(--paper); }
  .btn:active { transform: scale(0.98); }
  .btn-primary {
    background: var(--ink);
    color: var(--paper);
    border-color: var(--ink);
  }
  .btn-primary:hover { background: #103040; }
  .btn-call { background: var(--success); color: white; border-color: var(--success); }
  .btn-call:hover { background: #006e44; }
  .btn-email { background: var(--accent); color: white; border-color: var(--accent); }
  .btn-email:hover { background: var(--accent-dark); }

  .empty-state {
    text-align: center;
    padding: 60px 20px;
    color: var(--ink-soft);
  }

  .saved-indicator {
    position: fixed;
    bottom: 24px;
    left: 50%;
    transform: translate(-50%, 12px);
    background: var(--ink);
    color: var(--paper);
    padding: 10px 18px;
    border-radius: 999px;
    font-size: 14px;
    font-weight: 500;
    opacity: 0;
    transition: opacity 0.2s, transform 0.2s;
    pointer-events: none;
    z-index: 100;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 8px 24px rgba(0, 30, 43, 0.2);
    max-width: calc(100vw - 32px);
  }
  .saved-indicator.show {
    opacity: 1;
    transform: translate(-50%, 0);
  }
  .saved-indicator.success { background: var(--success); }
  .saved-indicator.error { background: var(--red); }
  .saved-indicator.warn { background: var(--amber); }
  .saved-indicator::before {
    content: "✓";
    font-size: 14px;
    font-weight: 700;
  }
  .saved-indicator.error::before { content: "⚠"; }
  .saved-indicator.warn::before { content: "⚠"; }
  .saved-indicator.info::before { content: ""; }

  /* Active card highlight while expanded */
  .card.open {
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
  }

  /* Empty state for filtered views */
  .empty-state-rich {
    text-align: center;
    padding: 56px 24px;
    background: var(--surface);
    border: 1.5px dashed var(--rule);
    border-radius: 12px;
    margin: 16px 0;
  }
  .empty-state-rich .icon {
    font-size: 36px;
    margin-bottom: 12px;
    opacity: 0.6;
    line-height: 1;
  }
  .empty-state-rich h3 {
    font-size: 17px;
    font-weight: 600;
    margin: 0 0 6px;
    color: var(--ink);
    letter-spacing: -0.01em;
  }
  .empty-state-rich p {
    font-size: 14px;
    color: var(--ink-mid);
    margin: 0 0 18px;
    max-width: 360px;
    margin-left: auto;
    margin-right: auto;
    line-height: 1.5;
  }
  .empty-state-rich .empty-actions {
    display: flex;
    gap: 8px;
    justify-content: center;
    flex-wrap: wrap;
  }
  .empty-state-rich .empty-actions .btn,
  .empty-state-rich .empty-actions .refill-btn {
    flex: 0 1 auto;
  }

  /* Mobile-larger touch targets for chips */
  @media (max-width: 760px) {
    .chip {
      min-height: 36px;
      padding: 8px 14px;
    }
    .field-input, .field-select, .field-textarea {
      font-size: 16px; /* prevents iOS zoom-on-focus */
    }
  }

  /* === Desktop adjustments === */
  @media (min-width: 760px) {
    body { font-size: 14px; }
    .topbar { padding: 20px 32px 16px; }
    .topbar h1 { font-size: 20px; }
    .topbar .sub { font-size: 12px; }
    .brand-logo { width: 32px; height: 32px; }
    .stats { grid-template-columns: repeat(6, 1fr); max-width: 900px; }
    .toolbar { max-width: 900px; }
    .filter-row { max-width: 900px; }
    .list {
      padding: 24px 32px 80px;
      max-width: 1100px;
      margin: 0 auto;
    }
    .card-header { padding: 18px 22px; }
    .card-body { padding: 0 22px 22px; }
    .card-co { font-size: 17px; }
    #refill-banner { max-width: 900px; margin-left: auto !important; margin-right: auto !important; }
  }
</style>
</head>
<body>
<div class="topbar">
  <div class="topbar-row">
    <div class="brand-block">
      <svg class="brand-logo" viewBox="0 0 1080 1220" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <path d="M139.877 894.547L507.9 229.572C521.705 204.63 560.464 204.739 574.101 229.76L1075.95 1150.49C1090.68 1177.51 1062.8 1207.52 1031.51 1198.32L161.64 942.56C139.853 936.155 129.496 913.304 139.877 894.547Z" fill="#001E2B"/>
        <path d="M3.7568 1159.94L71.3618 1030.74C79.4969 1015.19 98.9582 1007.68 116.71 1013.23L342.06 1083.7C377.648 1094.83 374.746 1142.02 338.021 1149.38L45.0661 1208.11C14.8716 1214.16 -9.65196 1185.57 3.7568 1159.94Z" fill="#007599"/>
      </svg>
      <div class="brand-text">
        <h1>Outreach</h1>
        <p class="sub">Aryze · Louise</p>
      </div>
    </div>
    <span id="mode-indicator" class="mode-indicator"><span class="dot"></span><span id="mode-text">Lokal</span></span>
  </div>
  <div class="stats" id="stats"></div>
  <div class="toolbar">
    <input type="search" id="search" class="search-input" placeholder="Søg firma, person, titel ...">
    <button id="auto-toggle" class="auto-toggle on" title="Når en sag lukkes, fyldes næste-bedste automatisk ind">
      <span class="toggle-dot"></span>
      <span>Auto-fyld</span>
    </button>
  </div>
  <div class="filter-row">
    <button class="chip priority active" data-filter="priority30">Top 30</button>
    <button class="chip" data-filter="all">Alle</button>
    <button class="chip" data-filter="next">På NEXT</button>
    <button class="chip" data-filter="EU">EU</button>
    <button class="chip" data-filter="status:Approached">Sendt</button>
    <button class="chip" data-filter="status:Replied">Svaret</button>
    <button class="chip" data-filter="status:Meeting booked">Møder</button>
    <button class="chip" data-filter="closed">Afsluttet</button>
  </div>
</div>

<div id="refill-banner" class="refill-banner hidden" style="margin: 14px 16px 0;">
  <div class="refill-text"><strong id="refill-count">Plads</strong> i Top 30 — vil du fylde op?</div>
  <button class="refill-btn" onclick="window._refillTop30()">Fyld op</button>
</div>

<div class="list" id="list"></div>

<div id="saved" class="saved-indicator success">Gemt</div>

<script type="module">
  const FIREBASE_CONFIG = {firebase_config};

  const INITIAL_DATA = {data_placeholder};

  const COLLECTION = 'louise_prospects';
  const STORAGE_KEY = 'louise_dashboard_v1';

  let prospects = [];
  let storageMode = 'local';
  let firestoreDb = null;
  let firestoreCollection = null;
  let firestoreDoc = null;
  let firestoreSetDoc = null;
  let activeFilter = 'priority30';
  let searchQ = '';
  let openCardIds = new Set();

  // Statuses considered "active" — items in these states still count toward Top 30
  const ACTIVE_STATUSES = new Set(['Not started', 'Approached', 'Replied']);
  // Items in these statuses are considered closed/done and drop out of Top 30
  const CLOSED_STATUSES = new Set(['Meeting booked', 'Met', 'Not interested', 'Closed - won', 'Closed - lost', "Doesn't know"]);

  // Initial render with embedded data — before Firebase loads — so screen is never blank
  function bootstrapWithInitialData() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      try { prospects = JSON.parse(saved); } catch { prospects = [...INITIAL_DATA]; }
    } else {
      prospects = [...INITIAL_DATA];
      saveLocal();
    }
    sortProspects();
    render();
  }

  async function initStorage() {
    // Always render local data first so page is never blank
    bootstrapWithInitialData();

    if (!FIREBASE_CONFIG || !FIREBASE_CONFIG.projectId) {
      return; // No Firebase config, stay in local mode
    }
    try {
      const { initializeApp } = await import('https://www.gstatic.com/firebasejs/10.13.0/firebase-app.js');
      const { getFirestore, collection, doc, setDoc, onSnapshot } =
        await import('https://www.gstatic.com/firebasejs/10.13.0/firebase-firestore.js');
      const app = initializeApp(FIREBASE_CONFIG);
      firestoreDb = getFirestore(app);
      firestoreCollection = collection(firestoreDb, COLLECTION);
      firestoreDoc = doc;
      firestoreSetDoc = setDoc;
      storageMode = 'firebase';
      document.getElementById('mode-indicator').classList.add('firebase');
      document.getElementById('mode-text').textContent = 'Synkroniseret';

      onSnapshot(firestoreCollection, async (snapshot) => {
        if (snapshot.empty) {
          // Seed initial data into Firestore
          for (const p of INITIAL_DATA) {
            try { await setDoc(doc(firestoreCollection, p.id), p); }
            catch (err) { console.error('Seed write failed for', p.id, err); }
          }
          prospects = [...INITIAL_DATA];
        } else {
          // Merge Firestore data with INITIAL_DATA - keep computed fields like priorityScore that may not be in Firestore yet
          const fbData = snapshot.docs.map(d => d.data());
          prospects = fbData.map(fb => {
            const init = INITIAL_DATA.find(x => x.id === fb.id);
            if (init && fb.priorityScore === undefined) {
              return { ...init, ...fb, priorityScore: init.priorityScore };
            }
            return fb;
          });
          // Add any INITIAL_DATA entries not in Firestore (e.g. new entries added later)
          INITIAL_DATA.forEach(init => {
            if (!prospects.find(p => p.id === init.id)) {
              prospects.push(init);
              setDoc(doc(firestoreCollection, init.id), init).catch(e => console.error('Add new failed', e));
            }
          });
        }
        sortProspects();
        render();
      }, (err) => {
        console.error('Firestore listen error, staying in local mode', err);
      });
    } catch (e) {
      console.warn('Firebase init failed, staying in local mode', e);
    }
  }

  // Global error handler so any unhandled error surfaces to the user
  window.addEventListener('error', (e) => {
    console.error('Unhandled error:', e.error || e.message);
  });
  window.addEventListener('unhandledrejection', (e) => {
    console.error('Unhandled promise rejection:', e.reason);
  });

  function saveLocal() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(prospects));
      return true;
    } catch (e) {
      console.error('LocalStorage save failed', e);
      showSaved('error', 'Kunne ikke gemme lokalt');
      return false;
    }
  }

  async function saveProspect(p) {
    // ALWAYS save locally first (synchronous, fast) so refresh is safe even if Firebase is slow/offline.
    const localOk = saveLocal();
    if (!localOk && storageMode !== 'firebase') {
      showSaved('error', 'Kunne ikke gemme');
      return false;
    }
    if (storageMode === 'firebase' && firestoreCollection && firestoreSetDoc && firestoreDoc) {
      try {
        await firestoreSetDoc(firestoreDoc(firestoreCollection, p.id), p);
        showSaved();
        return true;
      } catch (e) {
        console.error('Firestore save failed, kept local copy', e);
        showSaved('warn', localOk ? 'Gemt lokalt (offline)' : 'Kunne ikke gemme');
        return localOk;
      }
    }
    if (localOk) showSaved();
    return localOk;
  }

  // Flush any pending debounced saves immediately (e.g. before page unloads)
  function flushPendingSaves() {
    debounceTimers.forEach((timer, id) => {
      clearTimeout(timer);
      const p = prospects.find(x => x.id === id);
      if (p) saveProspect(p); // best-effort; localStorage write is synchronous
    });
    debounceTimers.clear();
  }
  window.addEventListener('beforeunload', flushPendingSaves);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') flushPendingSaves();
  });

  let savedTimer;
  function showSaved(kind, msg) {
    const el = document.getElementById('saved');
    el.classList.remove('error', 'warn', 'success', 'info');
    const tone = kind === 'error' ? 'error'
               : kind === 'warn' ? 'warn'
               : kind === 'info' ? 'info'
               : 'success';
    el.classList.add(tone);
    el.textContent = msg || 'Gemt';
    el.classList.add('show');
    clearTimeout(savedTimer);
    const duration = kind === 'info' ? 1800 : 1400;
    savedTimer = setTimeout(() => el.classList.remove('show'), duration);
  }

  // Debounced save for text inputs / textareas — saves while typing
  const debounceTimers = new Map();
  function debouncedSave(p, delay = 600) {
    if (debounceTimers.has(p.id)) clearTimeout(debounceTimers.get(p.id));
    debounceTimers.set(p.id, setTimeout(() => {
      saveProspect(p);
      debounceTimers.delete(p.id);
    }, delay));
  }

  function sortProspects() {
    // Sort by priorityScore (lower = better), then alpha
    prospects.sort((a, b) => {
      const sa = a.priorityScore ?? 99;
      const sb = b.priorityScore ?? 99;
      if (sa !== sb) return sa - sb;
      return (a.company || '').localeCompare(b.company || '');
    });
  }

  function statusClass(s) {
    return 'status-' + (s || 'Not started').toLowerCase().replace(/\W+/g, '-');
  }

  function statusLabel(s) {
    const labels = {
      'Not started': 'Ikke startet',
      'Approached': 'Kontaktet',
      'Replied': 'Svaret',
      'Meeting booked': 'Møde booket',
      'Met': 'Mødt',
      'Not interested': 'Ikke interesseret',
      'Closed - won': 'Vundet',
      'Closed - lost': 'Tabt',
      "Doesn't know": 'Kender ikke',
    };
    return labels[s] || s;
  }

  function applyFilters(rows) {
    let r = rows;
    if (activeFilter === 'priority30') {
      // Top 30 active = manually starred AND status is still active.
      // Star is set via the ★ button on each card. Auto-fill button tops up.
      r = r.filter(p => p.inTop30 && ACTIVE_STATUSES.has(p.status || 'Not started'));
    }
    else if (activeFilter === 'next') r = r.filter(p => p.nextPresence);
    else if (activeFilter === 'EU') r = r.filter(p => p.region === 'EU');
    else if (activeFilter === 'Global') r = r.filter(p => p.region === 'Global');
    else if (activeFilter === 'closed') r = r.filter(p => CLOSED_STATUSES.has(p.status));
    else if (activeFilter.startsWith('status:')) {
      const s = activeFilter.split(':')[1];
      r = r.filter(p => p.status === s);
    }
    if (searchQ) {
      const q = searchQ.toLowerCase();
      r = r.filter(p =>
        (p.company || '').toLowerCase().includes(q) ||
        (p.title || '').toLowerCase().includes(q) ||
        (p.personName || '').toLowerCase().includes(q) ||
        (p.notes || '').toLowerCase().includes(q) ||
        (p.email || '').toLowerCase().includes(q)
      );
    }
    return r;
  }

  function renderStats() {
    const total = prospects.length;
    const activeTop30 = prospects.filter(p => p.inTop30 && ACTIVE_STATUSES.has(p.status || 'Not started')).length;
    const filled = prospects.filter(p => p.personName).length;
    const approached = prospects.filter(p => p.status === 'Approached').length;
    const replied = prospects.filter(p => p.status === 'Replied').length;
    const meeting = prospects.filter(p => p.status === 'Meeting booked' || p.status === 'Met').length;
    const slots = Math.max(0, 30 - activeTop30);
    document.getElementById('stats').innerHTML = `
      <div class="stat-mini priority"><div class="n">${activeTop30}<span style="font-size:13px;color:var(--ink-soft);font-weight:500"> / 30</span></div><div class="l">Top 30 aktive</div></div>
      <div class="stat-mini"><div class="n">${total}</div><div class="l">I alt</div></div>
      <div class="stat-mini"><div class="n">${filled}</div><div class="l">Med person</div></div>
      <div class="stat-mini"><div class="n">${approached}</div><div class="l">Sendt</div></div>
      <div class="stat-mini"><div class="n">${replied}</div><div class="l">Svaret</div></div>
      <div class="stat-mini meeting"><div class="n">${meeting}</div><div class="l">Møder</div></div>
    `;
    // Refill banner — only relevant when on Top 30 view AND auto-refill is OFF (otherwise auto handles it)
    const banner = document.getElementById('refill-banner');
    if (banner) {
      const showBanner = slots > 0 && activeFilter === 'priority30' && !autoRefillEnabled;
      banner.classList.toggle('hidden', !showBanner);
      if (showBanner) {
        const txt = banner.querySelector('.refill-text');
        if (txt) txt.innerHTML = `<strong>${slots} pladser ledige</strong> i Top 30`;
      }
    }
  }

  // Per-id just-added markers — independent timers so staggered adds animate properly
  const justAddedTimers = new Map(); // id -> timeout handle
  function markJustAdded(id) {
    if (justAddedTimers.has(id)) clearTimeout(justAddedTimers.get(id));
    justAddedTimers.set(id, setTimeout(() => {
      justAddedTimers.delete(id);
      const card = document.querySelector(`.card[data-id="${id}"]`);
      if (card) card.classList.remove('just-added');
    }, 2600));
  }
  // Expose as a "set-like" via has() for renderList
  const justAddedIds = {
    has(id) { return justAddedTimers.has(id); },
    clear() {
      justAddedTimers.forEach(t => clearTimeout(t));
      justAddedTimers.clear();
    }
  };

  // Auto-refill toggle - default ON, persisted
  let autoRefillEnabled = true;
  try {
    const saved = localStorage.getItem('louise_autorefill');
    if (saved !== null) autoRefillEnabled = saved === '1';
  } catch (e) {}

  function setAutoRefill(enabled) {
    autoRefillEnabled = enabled;
    try { localStorage.setItem('louise_autorefill', enabled ? '1' : '0'); } catch (e) {}
    const btn = document.getElementById('auto-toggle');
    if (btn) btn.classList.toggle('on', enabled);
  }

  // Find the single best non-starred active candidate to promote
  function findNextCandidate() {
    let best = null;
    for (const p of prospects) {
      if (p.inTop30) continue;
      if (!ACTIVE_STATUSES.has(p.status || 'Not started')) continue;
      if (!best || (p.priorityScore ?? 99) < (best.priorityScore ?? 99)) {
        best = p;
      }
    }
    return best;
  }

  // Auto-refill ONE slot — triggered when a card leaves Top 30 due to status change
  async function autoRefillOne() {
    if (!autoRefillEnabled) return;
    const activeStarred = prospects.filter(p => p.inTop30 && ACTIVE_STATUSES.has(p.status || 'Not started')).length;
    if (activeStarred >= 30) return; // already full
    const next = findNextCandidate();
    if (!next) return;
    next.inTop30 = true;
    markJustAdded(next.id);
    await saveProspect(next);
    sortProspects();
    if (activeFilter === 'priority30') renderList();
    renderStats();
    // Use the displayed company name for clarity
    showSaved('info', `${next.company} tilføjet`);
  }

  async function refillTop30() {
    const activeStarred = prospects.filter(p => p.inTop30 && ACTIVE_STATUSES.has(p.status || 'Not started')).length;
    const slots = 30 - activeStarred;
    if (slots <= 0) {
      showSaved('info', 'Top 30 er fuld');
      return;
    }
    const candidates = prospects
      .filter(p => !p.inTop30 && ACTIVE_STATUSES.has(p.status || 'Not started'))
      .sort((a, b) => (a.priorityScore ?? 99) - (b.priorityScore ?? 99))
      .slice(0, slots);
    if (candidates.length === 0) {
      showSaved('warn', 'Ingen flere aktive kandidater');
      return;
    }
    for (const p of candidates) {
      p.inTop30 = true;
      markJustAdded(p.id);
    }
    await Promise.all(candidates.map(p => saveProspect(p)));
    sortProspects();
    render();
    showSaved('success', `${candidates.length} tilføjet til Top 30`);
  }

  async function toggleStar(id) {
    const p = prospects.find(x => x.id === id);
    if (!p) return;
    p.inTop30 = !p.inTop30;
    await saveProspect(p);
    renderStats();
    // Re-render the specific card star UI; if we're in Top30 view, may also need to re-render list
    if (activeFilter === 'priority30') {
      renderList();
    } else {
      // Just update the star icon in place
      const card = document.querySelector(`.card[data-id="${id}"]`);
      if (card) {
        const star = card.querySelector('.star-btn');
        if (star) {
          star.classList.toggle('starred', p.inTop30);
          star.innerHTML = p.inTop30 ? '★' : '☆';
        }
      }
    }
  }
  window._toggleStar = toggleStar;
  window._refillTop30 = refillTop30;

  function escapeHtml(s) {
    return String(s || '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function escapeAttr(s) { return escapeHtml(s); }

  function renderList() {
    const filtered = applyFilters(prospects);
    const list = document.getElementById('list');
    if (filtered.length === 0) {
      list.innerHTML = renderEmptyState();
      // Bind any actions in empty state
      const action = list.querySelector('[data-empty-action]');
      if (action) {
        action.addEventListener('click', () => {
          const act = action.dataset.emptyAction;
          if (act === 'refill') refillTop30();
          else if (act === 'all') {
            document.querySelectorAll('.chip').forEach(x => x.classList.remove('active'));
            const allChip = document.querySelector('.chip[data-filter="all"]');
            if (allChip) allChip.classList.add('active');
            activeFilter = 'all';
            renderList();
          }
        });
      }
      return;
    }
    list.innerHTML = filtered.map(p => {
      const isOpen = openCardIds.has(p.id);
      const isJustAdded = justAddedIds.has(p.id);
      const cardClass = 'card'
        + (p.inTop30 ? ' priority' : '')
        + (isOpen ? ' open' : '')
        + (isJustAdded ? ' just-added' : '');
      const starBtn = `<button class="star-btn ${p.inTop30 ? 'starred' : ''}" onclick="event.stopPropagation();window._toggleStar('${p.id}')" aria-label="${p.inTop30 ? 'Fjern fra Top 30' : 'Tilføj til Top 30'}" title="${p.inTop30 ? 'Fjern fra Top 30' : 'Tilføj til Top 30'}">${p.inTop30 ? '★' : '☆'}</button>`;
      const top30Pill = p.inTop30 ? '<span class="pill pill-priority">Top 30</span>' : '';
      const nextPill = p.nextPresence ? '<span class="pill pill-next">På NEXT</span>' : '';
      const regionPill = p.region ? `<span class="pill pill-region">${escapeHtml(p.region)}</span>` : '';
      const filledPill = p.personName ? '<span class="pill pill-filled">Person</span>' : '';
      const personDisplay = p.personName ? `<div style="color:var(--ink-mid);font-size:13px;margin-top:3px;font-weight:500">${escapeHtml(p.personName)}</div>` : '';

      const nextContext = p.nextAttendees && p.nextAttendees.length > 0
        ? `<div class="next-context"><strong>På NEXT Malta:</strong> ${p.nextAttendees.map(escapeHtml).join(' · ')}</div>`
        : '';

      const phoneAction = p.phone ? `<a class="btn btn-call" href="tel:${escapeAttr(p.phone)}">Ring</a>` : '';
      const emailAction = p.email ? `<a class="btn btn-email" href="mailto:${escapeAttr(p.email)}">Email</a>` : '';
      const linkedinAction = p.linkedin ? `<a class="btn" href="${escapeAttr(p.linkedin)}" target="_blank" rel="noopener">LinkedIn</a>` : '';
      const actionButtons = (phoneAction || emailAction || linkedinAction)
        ? `<div class="btn-row">${phoneAction}${emailAction}${linkedinAction}</div>` : '';

      return `
        <div class="${cardClass}" data-id="${p.id}">
          <div class="card-header" data-toggle="${p.id}">
            ${starBtn}
            <div class="card-main">
              <p class="card-co">${escapeHtml(p.company)}${personDisplay}</p>
              <p class="card-title">${escapeHtml(p.title)}</p>
              <div class="card-meta">
                ${top30Pill}
                ${regionPill}
                ${nextPill}
                ${filledPill}
              </div>
            </div>
            <span class="card-status ${statusClass(p.status)} ${statusActiveClass(p.status)}">${escapeHtml(statusLabel(p.status))}</span>
            <svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          </div>
          <div class="card-body">
            ${nextContext}
            <div class="field-row">
              <label class="field-label">Person</label>
              <input class="field-input" type="text" data-field="personName" data-id="${p.id}" value="${escapeAttr(p.personName)}" placeholder="Navn på den du kender" autocomplete="off">
            </div>
            <div class="field-grid">
              <div class="field-row">
                <label class="field-label">Telefon</label>
                <input class="field-input" type="tel" data-field="phone" data-id="${p.id}" value="${escapeAttr(p.phone)}" placeholder="+45" autocomplete="off" inputmode="tel">
              </div>
              <div class="field-row">
                <label class="field-label">Email</label>
                <input class="field-input" type="email" data-field="email" data-id="${p.id}" value="${escapeAttr(p.email)}" placeholder="navn@firma.com" autocomplete="off" inputmode="email">
              </div>
            </div>
            <div class="field-row">
              <label class="field-label">LinkedIn</label>
              <input class="field-input" type="url" data-field="linkedin" data-id="${p.id}" value="${escapeAttr(p.linkedin)}" placeholder="linkedin.com/in/..." autocomplete="off" inputmode="url">
            </div>
            ${actionButtons}
            <div class="field-row">
              <label class="field-label">Status</label>
              <select class="field-select" data-field="status" data-id="${p.id}">
                <option value="Not started" ${p.status === 'Not started' ? 'selected' : ''}>Ikke startet</option>
                <option value="Approached" ${p.status === 'Approached' ? 'selected' : ''}>Kontaktet</option>
                <option value="Replied" ${p.status === 'Replied' ? 'selected' : ''}>Svaret</option>
                <option value="Meeting booked" ${p.status === 'Meeting booked' ? 'selected' : ''}>Møde booket</option>
                <option value="Met" ${p.status === 'Met' ? 'selected' : ''}>Mødt</option>
                <option value="Not interested" ${p.status === 'Not interested' ? 'selected' : ''}>Ikke interesseret</option>
                <option value="Closed - won" ${p.status === 'Closed - won' ? 'selected' : ''}>Vundet</option>
                <option value="Closed - lost" ${p.status === 'Closed - lost' ? 'selected' : ''}>Tabt</option>
                <option value="Doesn't know" ${p.status === "Doesn't know" ? 'selected' : ''}>Kender ikke</option>
              </select>
            </div>
            <div class="field-grid">
              <div class="field-row">
                <label class="field-label">Sidst kontaktet</label>
                <input class="field-input" type="date" data-field="dateContacted" data-id="${p.id}" value="${escapeAttr(p.dateContacted)}">
              </div>
              <div class="field-row">
                <label class="field-label">Møde</label>
                <input class="field-input" type="date" data-field="meetingDate" data-id="${p.id}" value="${escapeAttr(p.meetingDate)}">
              </div>
            </div>
            <div class="field-row">
              <label class="field-label">Næste skridt</label>
              <input class="field-input" type="text" data-field="nextStep" data-id="${p.id}" value="${escapeAttr(p.nextStep)}" placeholder="Hvad skal der ske nu?">
            </div>
            <div class="field-row">
              <label class="field-label">Noter</label>
              <textarea class="field-textarea" data-field="notes" data-id="${p.id}" placeholder="Hvordan kender du dem? Hvad blev der sagt? Næste skridt?">${escapeHtml(p.notes)}</textarea>
            </div>
          </div>
        </div>
      `;
    }).join('');

    // Bind interactions
    list.querySelectorAll('.card-header').forEach(h => {
      h.addEventListener('click', (e) => {
        // Don't toggle when clicking star button
        if (e.target.closest('.star-btn')) return;
        const id = h.dataset.toggle;
        if (openCardIds.has(id)) openCardIds.delete(id);
        else openCardIds.add(id);
        const card = h.closest('.card');
        card.classList.toggle('open');
      });
    });
    // Wire up auto-save:
    // - select / date inputs: save on `change` (immediate)
    // - text / tel / email / url / textarea: live-save with debounce on `input`
    list.querySelectorAll('[data-field]').forEach(el => {
      const tag = el.tagName;
      const type = (el.type || '').toLowerCase();
      const isText = tag === 'TEXTAREA' || ['text','tel','email','url','search'].includes(type);
      if (isText) {
        el.addEventListener('input', onFieldChangeDebounced);
        el.addEventListener('change', onFieldChange); // ensure final commit on blur
      } else {
        el.addEventListener('change', onFieldChange);
      }
    });
    // Highlight cards just added via refill — remove after animation
    list.querySelectorAll('.card.just-added').forEach(card => {
      setTimeout(() => card.classList.remove('just-added'), 2500);
    });
  }

  function render() {
    renderStats();
    renderList();
  }

  function onFieldChange(e) {
    const id = e.target.dataset.id;
    const field = e.target.dataset.field;
    const val = e.target.value;
    const p = prospects.find(x => x.id === id);
    if (!p || p[field] === val) return;
    const prevStatus = p.status;
    p[field] = val;
    // Cancel any pending debounced save for this prospect (we're committing now)
    if (debounceTimers.has(p.id)) { clearTimeout(debounceTimers.get(p.id)); debounceTimers.delete(p.id); }
    saveProspect(p);
    // Update visible card chrome without full re-render
    const card = document.querySelector(`.card[data-id="${id}"]`);
    if (card) {
      if (field === 'status') {
        const statusPill = card.querySelector('.card-status');
        if (statusPill) {
          statusPill.className = 'card-status ' + statusClass(p.status) + ' ' + statusActiveClass(p.status);
          statusPill.textContent = statusLabel(p.status);
        }
      }
      if (field === 'personName') {
        const meta = card.querySelector('.card-meta');
        if (meta) {
          const has = !!val.trim();
          let filledPill = meta.querySelector('.pill-filled');
          if (has && !filledPill) {
            const span = document.createElement('span');
            span.className = 'pill pill-filled';
            span.textContent = 'Person';
            meta.appendChild(span);
          } else if (!has && filledPill) {
            filledPill.remove();
          }
        }
      }
    }

    // === CONTINUOUS AUTO-REFILL ===
    // When a starred prospect moves from active → closed, promote the next-best candidate.
    if (field === 'status') {
      const wasActive = ACTIVE_STATUSES.has(prevStatus || 'Not started');
      const nowActive = ACTIVE_STATUSES.has(p.status || 'Not started');
      const movedToClosed = p.inTop30 && wasActive && !nowActive;
      if (movedToClosed) {
        // Schedule auto-refill on next tick so the status change toast lands first
        setTimeout(() => autoRefillOne(), 350);
      }
      // If card moved between active/closed AND we're on Top 30 view, refresh list
      if (activeFilter === 'priority30' && wasActive !== nowActive) {
        setTimeout(() => renderList(), 80);
      }
    }
    renderStats();
  }

  function onFieldChangeDebounced(e) {
    const id = e.target.dataset.id;
    const field = e.target.dataset.field;
    const val = e.target.value;
    const p = prospects.find(x => x.id === id);
    if (!p || p[field] === val) return;
    p[field] = val;
    debouncedSave(p);
  }

  function statusActiveClass(s) {
    return CLOSED_STATUSES.has(s) ? 'is-closed' : 'is-active';
  }

  function renderEmptyState() {
    if (activeFilter === 'priority30') {
      const total = prospects.length;
      const availableCandidates = prospects.filter(p => !p.inTop30 && ACTIVE_STATUSES.has(p.status || 'Not started')).length;
      if (availableCandidates > 0) {
        return `
          <div class="empty-state-rich">
            <div class="icon">✓</div>
            <h3>Top 30 er tom</h3>
            <p>Du har afsluttet alle dine prioriterede. ${availableCandidates} kandidater venter.</p>
            <div class="empty-actions">
              <button class="refill-btn" data-empty-action="refill">Fyld op</button>
              <button class="btn" data-empty-action="all">Se alle</button>
            </div>
          </div>
        `;
      }
      return `
        <div class="empty-state-rich">
          <div class="icon">✓</div>
          <h3>Alle ${total} er afsluttet</h3>
          <p>Du er igennem hele listen.</p>
          <div class="empty-actions">
            <button class="btn" data-empty-action="all">Se hele listen</button>
          </div>
        </div>
      `;
    }
    if (searchQ) {
      return `<div class="empty-state-rich"><div class="icon">·</div><h3>Ingen match på "${escapeHtml(searchQ)}"</h3><p>Prøv andre søgeord.</p></div>`;
    }
    return `<div class="empty-state-rich"><div class="icon">·</div><h3>Ingen i denne visning</h3><p>Skift filter eller ryd søgning.</p></div>`;
  }

  // Filter chips
  document.querySelectorAll('.chip').forEach(c => {
    c.addEventListener('click', () => {
      document.querySelectorAll('.chip').forEach(x => x.classList.remove('active'));
      c.classList.add('active');
      activeFilter = c.dataset.filter;
      renderList();
      renderStats();
    });
  });
  document.getElementById('search').addEventListener('input', (e) => {
    searchQ = e.target.value;
    renderList();
  });

  // Auto-refill toggle binding
  const autoToggleBtn = document.getElementById('auto-toggle');
  if (autoToggleBtn) {
    autoToggleBtn.classList.toggle('on', autoRefillEnabled);
    autoToggleBtn.addEventListener('click', () => {
      setAutoRefill(!autoRefillEnabled);
      showSaved('info', autoRefillEnabled ? 'Auto-fyld er aktiveret' : 'Auto-fyld er slået fra');
    });
  }

  initStorage();
</script>
</body>
</html>
"""


def build():
    data = build_data()
    data_json = json.dumps(data, ensure_ascii=False, indent=2)
    fb_json = json.dumps(FIREBASE_CONFIG, indent=4)
    html = (HTML_TEMPLATE
            .replace("{firebase_config}", fb_json)
            .replace("{data_placeholder}", data_json))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote: {OUT_HTML}")
    print(f"Total prospects: {len(data)}")
    print(f"Priority: {sum(1 for r in data if r['priority'])}")
    print(f"With NEXT presence: {sum(1 for r in data if r['nextPresence'])}")


if __name__ == "__main__":
    build()
