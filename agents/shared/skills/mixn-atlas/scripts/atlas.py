#!/usr/bin/env python3
"""Atlas — State-Engine fuer das Laender/Hauptstaedte-Quiz.

Das Skript entscheidet, *welche* Karte drankommt und *ob* eine Antwort stimmt.
Claude formuliert und erklaert, urteilt aber nicht selbst.

    atlas.py next   [--n 15] [--mode MODE|mixed] [--region Europa] [--new 7]
    atlas.py grade  --batch '[{"card":"BF:capital","answer":"Wagadugu"}]'
    atlas.py teach  [--n 8] [--region Europa]
    atlas.py stats  [--region Europa] [--weakest 10]
    atlas.py session-log --correct 12 --total 15 [--mode mixed] [--seconds 240]
    atlas.py admin  reset [--region R] | unlock REGION | export | import FILE | state
    atlas.py --selftest

Alle Ausgaben sind JSON auf stdout. Nur Stdlib, kein Netz.
"""

import argparse
import datetime as dt
import json
import os
import random
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data", "countries.json")
STATE_DIR = os.path.join(ROOT, "state")
PROGRESS = os.path.join(STATE_DIR, "progress.json")
PENDING = os.path.join(STATE_DIR, "pending.json")
SESSIONS = os.path.join(STATE_DIR, "sessions.jsonl")

REGION_ORDER = ["Europa", "Amerika", "Asien", "Afrika", "Ozeanien"]
MODES = ["capital", "flag2country", "subregion", "country", "country2flag", "region"]
DEFAULT_MODES = list(MODES)
FREETEXT = {"capital", "country", "flag2country"}

# Ein Modus wird erst freigegeben, wenn der Vorgaenger sitzt: mode -> (vorgaenger, min-box).
# capital ist der Einstieg. "region" kommt erst, wenn zwei Kontinente offen sind --
# solange nur einer freigeschaltet ist, waere die Antwort immer derselbe.
DEPS = {
    "flag2country": ("capital", 2),
    "subregion": ("capital", 2),
    "country": ("capital", 3),
    "country2flag": ("flag2country", 2),
    "region": ("capital", 2),
}

# Souveraene Staaten sind der Hauptpfad. Landesteile wie Wales sind Laender, aber keine
# Staaten -- sie haengen an einem eigenen Schalter, damit die Regionen-Freischaltung
# weiter nur an den 195 haengt.
STATUS_CORE = ("un", "observer")

BOX_DAYS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 21}
MAX_BOX = 5
UNLOCK_RATIO = 0.85
UNLOCK_BOX = 3


# ---------------------------------------------------------------- Grundlagen

def today():
    return dt.date.today()


def load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError):
        return default


def save_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def load_countries():
    if not os.path.exists(DATA):
        die("data/countries.json fehlt — erst 'python3 scripts/build_data.py' laufen lassen.")
    return load_json(DATA, {}).get("countries", [])


def load_progress():
    p = load_json(PROGRESS, None)
    if not p:
        p = {"version": 1, "unlocked": [REGION_ORDER[0]], "cards": {}, "confusions": {}}
    p.setdefault("unlocked", [REGION_ORDER[0]])
    p.setdefault("cards", {})
    p.setdefault("confusions", {})
    return p


def die(msg, **extra):
    out = {"error": msg}
    out.update(extra)
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(1)


def emit(payload):
    print(json.dumps(payload, ensure_ascii=False, indent=1))


# ------------------------------------------------------------ Normalisierung

ARTICLES = ("der ", "die ", "das ", "the ", "el ", "la ")


def fold(s):
    """Vergleichsform: klein, ohne Diakritika, ohne Satzzeichen, ohne Artikel."""
    s = (s or "").strip().lower()
    s = s.replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = "".join(c if c.isalnum() else " " for c in s)
    # Bindewoerter raus: "Bosnien & Herzegowina" == "Bosnien und Herzegowina".
    # Gilt fuer beide Seiten des Vergleichs, erzeugt also keine falschen Treffer.
    s = " ".join(w for w in s.split() if w not in ("und", "and", "et"))
    for a in ARTICLES:
        if s.startswith(a):
            s = s[len(a):]
            break
    return s.strip()


def levenshtein(a, b):
    if a == b:
        return 0
    if not a or not b:
        return max(len(a), len(b))
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def fuzzy_ok(given, target):
    d = levenshtein(given, target)
    return d <= (1 if len(target) <= 8 else 2), d


# ------------------------------------------------------------------- Karten

def card_id(iso, mode):
    return "%s:%s" % (iso, mode)


def split_card(cid):
    iso, _, mode = cid.partition(":")
    return iso, mode


def accepted_answers(entry, mode):
    """Alles, was fuer diese Karte als richtig gilt."""
    if mode == "capital":
        return entry["capitals"] + entry["capital_aliases"]
    if mode in ("country", "flag2country"):
        return [entry["name"]] + entry["name_aliases"]
    if mode == "region":
        return [entry["region"]]
    if mode == "subregion":
        return [entry["subregion"]]
    if mode == "country2flag":
        return [entry["flag"]]
    return []


def reference_answer(entry, mode):
    if mode == "capital":
        return entry["capitals"][0]
    if mode in ("country", "flag2country"):
        return entry["name"]
    if mode == "region":
        return entry["region"]
    if mode == "subregion":
        return entry["subregion"]
    if mode == "country2flag":
        return entry["flag"]
    return ""


def prompt_for(entry, mode):
    """Kurzform ohne Praeposition -- vermeidet den Artikel-Fallstrick (die Ukraine, den Niederlanden)."""
    if mode == "capital":
        return "%s — Hauptstadt?" % entry["name"]
    if mode == "country":
        return "%s — Hauptstadt von welchem Land?" % entry["capitals"][0]
    if mode == "flag2country":
        return "%s — welches Land?" % entry["flag"]
    if mode == "country2flag":
        return "%s — welche Flagge?" % entry["name"]
    if mode == "region":
        return "%s — welcher Kontinent?" % entry["name"]
    if mode == "subregion":
        return "%s — welche Region?" % entry["name"]
    return ""


def choices_for(entry, mode, all_entries, rng):
    """MC-Optionen. Distraktoren kommen aus der gleichen Region, sonst raet es sich zu leicht."""
    correct = reference_answer(entry, mode)
    if mode == "country2flag":
        pool = [e["flag"] for e in all_entries if e["region"] == entry["region"] and e["iso"] != entry["iso"]]
    elif mode == "region":
        pool = [r for r in REGION_ORDER if r != correct]
    elif mode == "subregion":
        pool = sorted({e["subregion"] for e in all_entries if e["region"] == entry["region"]} - {correct})
        if len(pool) < 3:
            pool += sorted({e["subregion"] for e in all_entries} - {correct} - set(pool))
    else:
        return None
    pool = [p for p in dict.fromkeys(pool) if p != correct]
    rng.shuffle(pool)
    opts = [correct] + pool[:3]
    rng.shuffle(opts)
    return opts


def hint_for(entry, mode, opts):
    if mode == "capital":
        c = entry["capitals"][0]
        return "Anfangsbuchstabe %s, %d Zeichen." % (c[0], len(c.replace(" ", "")))
    if mode == "country":
        return "Land in %s." % entry["subregion"]
    if mode == "flag2country":
        return "Das Land liegt in %s." % entry["subregion"]
    if opts:
        correct = reference_answer(entry, mode)
        wrong = [o for o in opts if o != correct]
        if wrong:
            letter = chr(65 + opts.index(wrong[0]))
            return "%s ist es jedenfalls nicht." % letter
    return "Kein Tipp verfügbar."


# ------------------------------------------------------------- Kartenauswahl

def mode_available(iso, mode, cards, unlocked):
    if mode == "region" and len(unlocked) < 2:
        return False
    dep = DEPS.get(mode)
    if not dep:
        return True
    parent, minbox = dep
    st = cards.get(card_id(iso, parent))
    return bool(st and st["box"] >= minbox)


def build_pool(entries, prog, modes, regions, include_extras=False):
    """(entry, mode) fuer alles, was gerade erlaubt ist."""
    cards = prog["cards"]
    pool = []
    for e in entries:
        if e["region"] not in regions:
            continue
        if e.get("status") not in STATUS_CORE and not include_extras:
            continue
        for m in modes:
            if m in ("flag2country", "country2flag") and not e.get("flag"):
                continue
            if mode_available(e["iso"], m, cards, prog["unlocked"]):
                pool.append((e, m))
    return pool


def pick_cards(entries, prog, n, modes, regions, new_limit, rng, include_extras=False):
    cards = prog["cards"]
    pool = build_pool(entries, prog, modes, regions, include_extras)
    t = today().isoformat()

    due, weak, fresh = [], [], []
    for e, m in pool:
        cid = card_id(e["iso"], m)
        st = cards.get(cid)
        if st is None:
            fresh.append((e, m))
        elif st["due"] <= t:
            due.append((e, m, st))
        elif st["box"] <= 2 and st.get("last", "")[:10] != t:
            # Schwache Karten auffuellen -- aber nicht die, die heute schon dran waren.
            weak.append((e, m, st))

    due.sort(key=lambda x: (x[2]["due"], x[2]["box"]))
    weak.sort(key=lambda x: (x[2]["box"], x[2]["due"]))
    region_rank = {r: i for i, r in enumerate(REGION_ORDER)}
    mode_rank = {m: i for i, m in enumerate(MODES)}
    fresh.sort(key=lambda x: (region_rank.get(x[0]["region"], 9), mode_rank[x[1]], x[0]["name"]))

    chosen = [(e, m) for e, m, _ in due][:n]
    room = n - len(chosen)
    if room > 0:
        chosen += [(e, m) for e, m, _ in weak][:room]
    room = n - len(chosen)
    if room > 0:
        chosen += fresh[: min(room, new_limit)]
    rng.shuffle(chosen)
    return chosen


# ------------------------------------------------------------------ Commands

def cmd_next(args):
    entries = load_countries()
    prog = load_progress()
    rng = random.Random()
    by_iso = {e["iso"]: e for e in entries}

    modes = DEFAULT_MODES if args.mode in (None, "mixed") else [args.mode]
    if args.mode == "all":
        modes = MODES
    for m in modes:
        if m not in MODES:
            die("Unbekannter Modus: %s" % m, modes=MODES)

    regions = [args.region] if args.region else prog["unlocked"]
    for r in regions:
        if r not in REGION_ORDER:
            die("Unbekannte Region: %s" % r, regions=REGION_ORDER)

    include_extras = args.include == "extras"
    picks = pick_cards(entries, prog, args.n, modes, regions, args.new, rng, include_extras)
    if not picks:
        emit(
            {
                "cards": [],
                "note": "Nichts faellig. Neue Region freischalten (admin unlock) oder --region setzen.",
                "unlocked": prog["unlocked"],
            }
        )
        return

    pending = {}
    out = []
    for e, m in picks:
        cid = card_id(e["iso"], m)
        opts = choices_for(e, m, entries, rng)
        st = prog["cards"].get(cid)
        item = {
            "card": cid,
            "mode": m,
            "prompt": prompt_for(e, m),
            "box": st["box"] if st else 0,
            "new": st is None,
            "hint": hint_for(e, m, opts),
        }
        if opts:
            item["choices"] = {chr(65 + i): o for i, o in enumerate(opts)}
        out.append(item)
        pending[cid] = {"choices": opts, "correct": reference_answer(e, m)}

    # Bestehende Zuordnungen behalten: wer zweimal 'next' zieht, bevor er gradet,
    # soll die Buchstaben der frueheren Karten nicht verlieren.
    old = load_json(PENDING, {}).get("cards", {})
    merged = dict(old, **pending)
    if len(merged) > 300:
        merged = dict(list(merged.items())[-300:])
    save_json(PENDING, {"served": dt.datetime.now().isoformat(timespec="seconds"), "cards": merged})
    emit({"cards": out, "unlocked": prog["unlocked"], "count": len(out)})
    _ = by_iso  # nur zur Klarheit, dass Lookups ueber ISO laufen


def match_answer(given, entry, mode, entries, pending_entry):
    """Gibt (correct, fuzzy, matched_other) zurueck. Urteil faellt hier, nicht im Modell."""
    g = fold(given)
    if not g:
        return False, False, None

    # Multiple Choice: Buchstabe oder Text
    if pending_entry and pending_entry.get("choices"):
        opts = pending_entry["choices"]
        correct = pending_entry["correct"]
        if len(g) == 1 and g.isalpha():
            idx = ord(g.upper()) - 65
            if 0 <= idx < len(opts):
                return opts[idx] == correct, False, None
            return False, False, None
        if given.strip() == correct:
            return True, False, None
        for o in opts:
            if fold(o) == g:
                return o == correct, False, None
        return fold(correct) == g, False, None

    # Flaggen-Emoji direkt
    if mode == "country2flag":
        return given.strip() == entry["flag"], False, None

    targets = [fold(a) for a in accepted_answers(entry, mode)]
    if g in targets:
        return True, False, None

    # Exakter Treffer bei einem *anderen* Land: klare Verwechslung, kein Fuzzy-Rettungsanker
    for other in entries:
        if other["iso"] == entry["iso"]:
            continue
        if g in [fold(a) for a in accepted_answers(other, mode)]:
            return False, False, other

    # Fuzzy, aber nur wenn eindeutig
    best, best_d = None, 99
    for other in entries:
        for a in accepted_answers(other, mode):
            ok, d = fuzzy_ok(g, fold(a))
            if ok and d < best_d:
                best, best_d = other, d
            elif ok and d == best_d and best and best["iso"] != other["iso"]:
                best = None  # mehrdeutig -> keine Gnade
    if best and best["iso"] == entry["iso"]:
        return True, True, None
    return False, False, best if best and best["iso"] != entry["iso"] else None


def schedule(st, correct):
    st["seen"] = st.get("seen", 0) + 1
    if correct:
        st["correct"] = st.get("correct", 0) + 1
        st["box"] = min(MAX_BOX, st.get("box", 1) + 1)
    else:
        st["wrong"] = st.get("wrong", 0) + 1
        st["box"] = 1
    st["due"] = (today() + dt.timedelta(days=BOX_DAYS[st["box"]])).isoformat()
    st["last"] = dt.datetime.now().isoformat(timespec="seconds")
    return st


def check_unlock(entries, prog):
    """Naechste Region oeffnen, wenn die Hauptstaedte der aktuellen sitzen."""
    unlocked = prog["unlocked"]
    cur = unlocked[-1]
    if cur == REGION_ORDER[-1]:
        return None
    isos = [e["iso"] for e in entries if e["region"] == cur and e.get("status") in STATUS_CORE]
    core = [card_id(i, "capital") for i in isos]
    if not core:
        return None
    solid = sum(1 for c in core if prog["cards"].get(c, {}).get("box", 0) >= UNLOCK_BOX)
    if solid / len(core) >= UNLOCK_RATIO:
        nxt = REGION_ORDER[REGION_ORDER.index(cur) + 1]
        if nxt not in unlocked:
            unlocked.append(nxt)
            return nxt
    return None


def cmd_grade(args):
    entries = load_countries()
    by_iso = {e["iso"]: e for e in entries}
    prog = load_progress()
    pending = load_json(PENDING, {}).get("cards", {})

    try:
        batch = json.loads(args.batch)
    except ValueError as ex:
        die("--batch ist kein gueltiges JSON: %s" % ex)
    if isinstance(batch, dict):
        batch = [batch]

    results, requeue = [], []
    for item in batch:
        cid = item.get("card", "")
        iso, mode = split_card(cid)
        entry = by_iso.get(iso)
        if not entry or mode not in MODES:
            results.append({"card": cid, "error": "unbekannte Karte"})
            continue

        given = str(item.get("answer", ""))
        correct, fuzzy, other = match_answer(given, entry, mode, entries, pending.get(cid))

        st = prog["cards"].get(cid, {"box": 1, "seen": 0, "correct": 0, "wrong": 0})
        box_before = st.get("box", 1) if prog["cards"].get(cid) else 0
        prog["cards"][cid] = schedule(dict(st), correct)

        res = {
            "card": cid,
            "given": given,
            "correct": correct,
            "fuzzy": fuzzy,
            "expected": reference_answer(entry, mode),
            "also_accepted": [a for a in accepted_answers(entry, mode)[1:]][:4],
            "box_before": box_before,
            "box_after": prog["cards"][cid]["box"],
            "due": prog["cards"][cid]["due"],
        }
        if entry.get("note"):
            res["note"] = entry["note"]
        if other is not None:
            res["confused_with"] = {"iso": other["iso"], "name": other["name"]}
            key = "%s->%s" % (iso, other["iso"])
            prog["confusions"][key] = prog["confusions"].get(key, 0) + 1
        if not correct:
            requeue.append(cid)
        results.append(res)

    unlocked = check_unlock(entries, prog)
    save_json(PROGRESS, prog)

    payload = {
        "results": results,
        "correct": sum(1 for r in results if r.get("correct")),
        "total": len([r for r in results if "error" not in r]),
        "requeue": requeue,
    }
    if unlocked:
        payload["unlocked_region"] = unlocked
    emit(payload)


def cmd_teach(args):
    entries = load_countries()
    prog = load_progress()
    rng = random.Random()
    regions = [args.region] if args.region else prog["unlocked"]
    cards = prog["cards"]

    unseen = [
        e
        for e in entries
        if e["region"] in regions and not any(card_id(e["iso"], m) in cards for m in MODES)
    ]
    if len(unseen) < args.n:
        weak = sorted(
            (e for e in entries if e["region"] in regions and e not in unseen),
            key=lambda e: min(
                (cards[card_id(e["iso"], m)]["box"] for m in MODES if card_id(e["iso"], m) in cards),
                default=9,
            ),
        )
        unseen += weak[: args.n - len(unseen)]
    rng.shuffle(unseen)

    emit(
        {
            "lesson": [
                {
                    "iso": e["iso"],
                    "land": e["name"],
                    "hauptstadt": e["capitals"][0],
                    "weitere_hauptstaedte": e["capitals"][1:],
                    "flagge": e["flag"],
                    "region": e["region"],
                    "subregion": e["subregion"],
                    "note": e.get("note", ""),
                }
                for e in unseen[: args.n]
            ],
            "regions": regions,
        }
    )


def bar(counts):
    return " ".join("B%d:%d" % (b, counts.get(b, 0)) for b in range(1, MAX_BOX + 1))


def cmd_stats(args):
    entries = load_countries()
    by_iso = {e["iso"]: e for e in entries}
    prog = load_progress()
    cards = prog["cards"]

    boxes, per_region, per_mode = {}, {}, {}
    seen = corr = 0
    for cid, st in cards.items():
        iso, mode = split_card(cid)
        e = by_iso.get(iso)
        if not e:
            continue
        if args.region and e["region"] != args.region:
            continue
        boxes[st["box"]] = boxes.get(st["box"], 0) + 1
        seen += st.get("seen", 0)
        corr += st.get("correct", 0)
        r = per_region.setdefault(e["region"], {"seen": 0, "correct": 0, "solid": 0, "cards": 0})
        r["seen"] += st.get("seen", 0)
        r["correct"] += st.get("correct", 0)
        r["cards"] += 1
        r["solid"] += 1 if st["box"] >= UNLOCK_BOX else 0
        m = per_mode.setdefault(mode, {"seen": 0, "correct": 0, "solid": 0, "cards": 0})
        m["seen"] += st.get("seen", 0)
        m["correct"] += st.get("correct", 0)
        m["cards"] += 1
        m["solid"] += 1 if st["box"] >= UNLOCK_BOX else 0

    def acc(d):
        return round(100.0 * d["correct"] / d["seen"], 1) if d["seen"] else None

    weakest = sorted(
        (
            {
                "card": cid,
                "land": by_iso[split_card(cid)[0]]["name"],
                "mode": split_card(cid)[1],
                "box": st["box"],
                "wrong": st.get("wrong", 0),
                "seen": st.get("seen", 0),
            }
            for cid, st in cards.items()
            if split_card(cid)[0] in by_iso and st.get("wrong", 0)
        ),
        key=lambda x: (-x["wrong"], x["box"]),
    )[: args.weakest]

    # Tages-Streak aus dem Sessionlog
    days = set()
    if os.path.exists(SESSIONS):
        with open(SESSIONS, encoding="utf-8") as f:
            for line in f:
                try:
                    days.add(json.loads(line)["date"])
                except (ValueError, KeyError):
                    pass
    streak, d = 0, today()
    while d.isoformat() in days:
        streak += 1
        d -= dt.timedelta(days=1)

    total_cards = len(entries) * len(DEFAULT_MODES)
    solid = sum(1 for st in cards.values() if st["box"] >= UNLOCK_BOX)
    due_now = sum(1 for st in cards.values() if st["due"] <= today().isoformat())

    confusions = sorted(prog["confusions"].items(), key=lambda kv: -kv[1])[:8]
    conf_txt = [
        "%s statt %s (%dx)"
        % (by_iso[b]["name"] if b in by_iso else b, by_iso[a]["name"] if a in by_iso else a, n)
        for (k, n) in confusions
        for a, b in [k.split("->")]
    ]

    summary = (
        "Abdeckung %d/%d Karten in Box ≥%d · Trefferquote %s%% · %d fällig · Streak %d Tag(e) · %s"
        % (
            solid,
            total_cards,
            UNLOCK_BOX,
            round(100.0 * corr / seen, 1) if seen else "—",
            due_now,
            streak,
            bar(boxes),
        )
    )

    emit(
        {
            "summary_text": summary,
            "unlocked": prog["unlocked"],
            "cards_tracked": len(cards),
            "cards_total_default_modes": total_cards,
            "solid_cards": solid,
            "accuracy_pct": round(100.0 * corr / seen, 1) if seen else None,
            "due_today": due_now,
            "streak_days": streak,
            "boxes": boxes,
            "per_region": {k: dict(v, accuracy_pct=acc(v)) for k, v in per_region.items()},
            "per_mode": {k: dict(v, accuracy_pct=acc(v)) for k, v in per_mode.items()},
            "weakest": weakest,
            "confusions": conf_txt,
        }
    )


def cmd_session_log(args):
    os.makedirs(STATE_DIR, exist_ok=True)
    rec = {
        "date": today().isoformat(),
        "ts": dt.datetime.now().isoformat(timespec="seconds"),
        "mode": args.mode or "mixed",
        "correct": args.correct,
        "total": args.total,
        "seconds": args.seconds,
    }
    with open(SESSIONS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    emit({"logged": rec})


def cmd_admin(args):
    entries = load_countries()
    prog = load_progress()
    action = args.action

    if action == "state":
        emit({"unlocked": prog["unlocked"], "cards": len(prog["cards"]), "path": PROGRESS})
        return
    if action == "unlock":
        if args.value not in REGION_ORDER:
            die("Unbekannte Region: %s" % args.value, regions=REGION_ORDER)
        if args.value not in prog["unlocked"]:
            prog["unlocked"].append(args.value)
            prog["unlocked"].sort(key=REGION_ORDER.index)
        save_json(PROGRESS, prog)
        emit({"unlocked": prog["unlocked"]})
        return
    if action == "reset":
        if args.region:
            isos = {e["iso"] for e in entries if e["region"] == args.region}
            prog["cards"] = {
                c: s for c, s in prog["cards"].items() if split_card(c)[0] not in isos
            }
        else:
            prog = {"version": 1, "unlocked": [REGION_ORDER[0]], "cards": {}, "confusions": {}}
        save_json(PROGRESS, prog)
        emit({"reset": args.region or "alles", "cards": len(prog["cards"])})
        return
    if action == "export":
        emit(prog)
        return
    if action == "import":
        if not args.value or not os.path.exists(args.value):
            die("Datei fehlt: %s" % args.value)
        save_json(PROGRESS, load_json(args.value, prog))
        emit({"imported": args.value})
        return
    die("Unbekannte Admin-Aktion: %s" % action)


# ------------------------------------------------------------------ Selftest

def selftest():
    entries = load_countries()
    by = {e["iso"]: e for e in entries}
    fails = []

    def check(label, cond):
        if not cond:
            fails.append(label)

    def m(given, iso, mode):
        return match_answer(given, by[iso], mode, entries, None)

    check("Kernset 195", sum(1 for e in entries if e.get("status") in STATUS_CORE) == 195)
    check("Sucre/BO", m("sucre", "BO", "capital")[0])
    check("La Paz/BO", m("La Paz", "BO", "capital")[0])
    check("Kapstadt/ZA", m("kapstadt", "ZA", "capital")[0])
    check("Umlaut-Fold", m("Zuerich", "CH", "capital")[0] is False)
    check("Bern/CH", m("bern", "CH", "capital")[0])
    check("die schweiz", m("die Schweiz", "CH", "country")[0])
    check("Cote d'Ivoire", m("Cote d'Ivoire", "CI", "flag2country")[0])
    check("Ouagadougo fuzzy", m("Ouagadougo", "BF", "capital")[:2] == (True, True))
    check("Wagadugu falsch", m("Wagadugu", "BF", "capital")[0] is False)
    check("Niger != Nigeria", m("Niger", "NG", "country")[0] is False)
    check("Niger-Verwechslung erkannt", m("Niger", "NG", "country")[2] is not None)
    check("Oesterreich != Australien", m("Österreich", "AU", "flag2country")[0] is False)
    check("Prag/CZ", m("prag", "CZ", "capital")[0])
    check("Prague/CZ", m("Prague", "CZ", "capital")[0])
    check("Washington/US", m("Washington DC", "US", "capital")[0])
    check("leer ist falsch", m("", "DE", "capital")[0] is False)
    check("Region DE", m("Europa", "DE", "region")[0])
    check("Region falsch", m("Asien", "DE", "region")[0] is False)
    check("fold Artikel", fold("Die Schweiz") == "schweiz")
    check("Wales vorhanden", "GB-WLS" in by)
    check("Cardiff/Wales", m("cardiff", "GB-WLS", "capital")[0])
    check("London bleibt GB", m("London", "GB", "capital")[0])
    check("Bosnien &", m("Bosnien & Herzegowina", "BA", "flag2country")[0])
    check("Trinidad ohne und", m("Trinidad und Tobago", "TT", "flag2country")[0])
    check("fold ss", fold("Weißrussland") == "weissrussland")

    emit({"selftest": "FAIL" if fails else "OK", "failed": fails, "checks": 26})
    return 1 if fails else 0


# --------------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description="Atlas Quiz-Engine")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("next")
    p.add_argument("--n", type=int, default=15)
    p.add_argument("--mode", default="mixed")
    p.add_argument("--region")
    p.add_argument("--new", type=int, default=7)
    p.add_argument("--include", choices=["extras"], help="Landesteile/Gebiete mitfragen")
    p.set_defaults(fn=cmd_next)

    p = sub.add_parser("grade")
    p.add_argument("--batch", required=True)
    p.set_defaults(fn=cmd_grade)

    p = sub.add_parser("teach")
    p.add_argument("--n", type=int, default=8)
    p.add_argument("--region")
    p.set_defaults(fn=cmd_teach)

    p = sub.add_parser("stats")
    p.add_argument("--region")
    p.add_argument("--weakest", type=int, default=10)
    p.set_defaults(fn=cmd_stats)

    p = sub.add_parser("session-log")
    p.add_argument("--correct", type=int, required=True)
    p.add_argument("--total", type=int, required=True)
    p.add_argument("--mode")
    p.add_argument("--seconds", type=int)
    p.set_defaults(fn=cmd_session_log)

    p = sub.add_parser("admin")
    p.add_argument("action", choices=["reset", "unlock", "export", "import", "state"])
    p.add_argument("value", nargs="?")
    p.add_argument("--region")
    p.set_defaults(fn=cmd_admin)

    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if not getattr(args, "fn", None):
        ap.print_help()
        sys.exit(2)
    args.fn(args)


if __name__ == "__main__":
    main()
