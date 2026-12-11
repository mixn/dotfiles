#!/usr/bin/env python3
"""Baut data/countries.json aus Wikidata (deutsche Namen) + mledoze/countries (ISO, Region, Flagge).

Braucht Netz. Laeuft nicht im Lernpfad -- atlas.py liest nur die fertige JSON.
Schreibt sortiert und atomar, damit ein Re-Build als lesbares Diff sichtbar wird.
"""

import json
import os
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
OUT = os.path.join(DATA, "countries.json")
OVERRIDES = os.path.join(DATA, "overrides.de.json")
EXTRAS = os.path.join(DATA, "extras.de.json")

MLEDOZE = "https://raw.githubusercontent.com/mledoze/countries/master/countries.json"
WDQS = "https://query.wikidata.org/sparql"
UA = "atlas-skill/0.1 (personal geography learning tool)"

OBSERVERS = ["VA", "PS"]

REGION_DE = {
    "Africa": "Afrika",
    "Americas": "Amerika",
    "Asia": "Asien",
    "Europe": "Europa",
    "Oceania": "Ozeanien",
}

SUBREGION_DE = {
    "Australia and New Zealand": "Australien und Neuseeland",
    "Caribbean": "Karibik",
    "Central America": "Mittelamerika",
    "Central Asia": "Zentralasien",
    "Central Europe": "Mitteleuropa",
    "Eastern Africa": "Ostafrika",
    "Eastern Asia": "Ostasien",
    "Eastern Europe": "Osteuropa",
    "Melanesia": "Melanesien",
    "Micronesia": "Mikronesien",
    "Middle Africa": "Zentralafrika",
    "North America": "Nordamerika",
    "Northern Africa": "Nordafrika",
    "Northern Europe": "Nordeuropa",
    "Polynesia": "Polynesien",
    "South America": "Suedamerika",
    "South-Eastern Asia": "Suedostasien",
    "Southeast Europe": "Suedosteuropa",
    "Southern Africa": "Suedliches Afrika",
    "Southern Asia": "Suedasien",
    "Southern Europe": "Suedeuropa",
    "Western Africa": "Westafrika",
    "Western Asia": "Westasien",
    "Western Europe": "Westeuropa",
}
# Umlaute zurueck (Quelltext bleibt ASCII-sauber, Ausgabe ist deutsch)
SUBREGION_DE = {k: v.replace("Sued", "Süd") for k, v in SUBREGION_DE.items()}


def fetch(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def sparql(query):
    url = WDQS + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)["results"]["bindings"]


QUERY = """SELECT ?iso ?countryDe ?countryEn ?capitalDe ?capitalEn WHERE {
  VALUES ?iso { %s }
  ?c wdt:P297 ?iso .
  ?c rdfs:label ?countryDe . FILTER(lang(?countryDe)="de")
  OPTIONAL { ?c rdfs:label ?countryEn . FILTER(lang(?countryEn)="en") }
  OPTIONAL {
    ?c p:P36 ?st . ?st ps:P36 ?cap .
    FILTER NOT EXISTS { ?st pq:P582 ?end }
    ?cap rdfs:label ?capitalDe . FILTER(lang(?capitalDe)="de")
    OPTIONAL { ?cap rdfs:label ?capitalEn . FILTER(lang(?capitalEn)="en") }
  }
}"""


def dedupe(seq):
    out = []
    for x in seq:
        if x and x not in out:
            out.append(x)
    return out


def load_extras():
    """data/extras.de.json: vollstaendige Eintraege, die es in ISO 3166-1 nicht gibt."""
    if not os.path.exists(EXTRAS):
        return []
    extras = load_json(EXTRAS, [])
    req = ("iso", "name", "capitals", "region", "subregion", "status")
    for e in extras:
        missing = [k for k in req if not e.get(k)]
        if missing:
            sys.exit("Zusatzeintrag unvollstaendig (%s): %s" % (e.get("iso", "?"), ", ".join(missing)))
        e.setdefault("name_aliases", [])
        e.setdefault("capital_aliases", [])
        e.setdefault("flag", "")
        e.setdefault("note", "")
    return extras


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    print("Lade mledoze/countries ...", file=sys.stderr)
    mled = fetch(MLEDOZE)
    by_iso = {c["cca2"]: c for c in mled}

    un = sorted(c["cca2"] for c in mled if c.get("unMember") and c["cca2"] != "VA")
    if len(un) != 193:
        sys.exit("Erwarte 193 UN-Mitglieder, bekomme %d -- Quelle geprueft?" % len(un))
    isos = un + OBSERVERS

    print("Frage Wikidata fuer %d Laender ..." % len(isos), file=sys.stderr)
    rows = sparql(QUERY % " ".join('"%s"' % i for i in isos))

    agg = {}
    for r in rows:
        i = r["iso"]["value"]
        a = agg.setdefault(
            i, {"names": [], "names_en": [], "caps": [], "caps_en": []}
        )
        a["names"].append(r["countryDe"]["value"])
        if "countryEn" in r:
            a["names_en"].append(r["countryEn"]["value"])
        if "capitalDe" in r:
            a["caps"].append(r["capitalDe"]["value"])
        if "capitalEn" in r:
            a["caps_en"].append(r["capitalEn"]["value"])

    missing = [i for i in isos if i not in agg]
    if missing:
        sys.exit("Wikidata liefert nichts fuer: %s" % ", ".join(missing))

    overrides = {}
    if os.path.exists(OVERRIDES):
        overrides = json.load(open(OVERRIDES, encoding="utf-8"))

    entries = []
    for iso in isos:
        a = agg[iso]
        ov = overrides.get(iso, {})
        m = by_iso[iso]

        names = dedupe(a["names"])
        name = ov.get("name") or min(names, key=len)  # "Niederlande" statt "Koenigreich der ..."
        caps = dedupe(a["caps"])
        if ov.get("capital"):
            caps = dedupe([ov["capital"]] + caps)
        caps = dedupe(caps + ov.get("capital_extra", []))

        name_aliases = dedupe(
            [n for n in names if n != name]
            + dedupe(a["names_en"])
            + ov.get("name_aliases", [])
        )
        capital_aliases = dedupe(
            dedupe(a["caps_en"])
            + ov.get("capital_aliases", [])
        )

        if not caps:
            sys.exit("Keine Hauptstadt fuer %s (%s) -- override noetig" % (iso, name))

        region = REGION_DE.get(m["region"])
        subregion = SUBREGION_DE.get(m["subregion"])
        if not region or not subregion:
            sys.exit("Region/Subregion nicht gemappt fuer %s: %s / %s" % (iso, m["region"], m["subregion"]))

        entries.append(
            {
                "iso": iso,
                "name": name,
                "name_aliases": [x for x in name_aliases if x != name],
                "capitals": caps,
                "capital_aliases": [x for x in capital_aliases if x not in caps],
                "flag": m["flag"],
                "region": region,
                "subregion": ov.get("subregion", subregion),
                "status": "observer" if iso in OBSERVERS else "un",
                "note": ov.get("note", ""),
            }
        )

    # Handgepflegte Zusatzeintraege (Landesteile, Gebiete) -- nicht aus der Quelle ableitbar.
    extras = load_extras()
    entries += extras

    # Aliase, die mit der Primaerantwort eines anderen Landes kollidieren, fliegen raus.
    primary_names = {e["name"].lower() for e in entries}
    primary_caps = {c.lower() for e in entries for c in e["capitals"]}
    for e in entries:
        e["name_aliases"] = [x for x in e["name_aliases"] if x.lower() not in primary_names]
        e["capital_aliases"] = [x for x in e["capital_aliases"] if x.lower() not in primary_caps]

    n_un = sum(1 for e in entries if e["status"] == "un")
    n_obs = sum(1 for e in entries if e["status"] == "observer")
    assert n_un == 193, "UN-Mitglieder: %d" % n_un
    assert n_obs == 2, "Beobachter: %d" % n_obs
    for e in entries:
        # Flagge darf leer sein (Nordirland hat keine offizielle) -- Flaggenmodi entfallen dann.
        assert e["capitals"] and e["region"] and e["subregion"], e["iso"]

    entries.sort(key=lambda e: e["iso"])
    payload = {"version": 1, "source": ["wikidata", "mledoze/countries"], "countries": entries}

    os.makedirs(DATA, exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write("\n")
    os.replace(tmp, OUT)
    print("OK: %d Eintraege (%d UN + %d Beobachter + %d Zusatz) -> %s"
          % (len(entries), n_un, n_obs, len(extras), OUT))


if __name__ == "__main__":
    main()
