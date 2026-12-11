---
name: mixn-atlas
description: Quizzt und lehrt Miloš alle Länder der Erde samt Hauptstädten, Flaggen und Regionen — mit Leitner-Boxen, Fortschritt und Scores. Nutze diesen Skill, wenn er lernen, quizzen, abgefragt werden oder seinen Stand sehen will — Formulierungen wie "quiz mich", "Länderquiz", "Hauptstädte üben", "weiter mit Atlas", "neue Runde", "wie steht's", "wo stehe ich", "Afrika üben", "10 Fragen", oder wenn er einfach einen Kontinent oder "Hauptstädte" in einem Lernkontext nennt. Auch wenn er eine Karte als falsch bewertet reklamiert oder ein Land/eine Hauptstadt im Datensatz korrigiert haben will.
---

# Atlas

Lern- und Quiz-Skill für die 195 Länder (193 UN-Mitglieder + Vatikanstadt + Palästina), deutsche Namen, deutsche Hauptstädte.

Alles unter `~/.dotfiles/agents/shared/skills/mixn-atlas/`. Das CLI läuft offline, nur Python-Stdlib:

```
python3 ~/.dotfiles/agents/shared/skills/mixn-atlas/scripts/atlas.py <befehl>
```

## Rollenteilung — das ist der Kern

**Das CLI entscheidet, welche Karte drankommt und ob eine Antwort richtig ist. Du entscheidest das nie.**

- Du formulierst Fragen, erklärst Fehler, baust Eselsbrücken, hältst das Tempo.
- Du überstimmst kein `correct: false` und rettest keine Antwort, die das CLI verworfen hat — auch nicht, wenn du sie für vertretbar hältst. Sag stattdessen: "Das CLI zählt das als falsch, erwartet war *X*" und biete an, die Antwort per Override aufzunehmen (siehe *Korrekturen*).
- Du erfindest keine Karten, keine Länder und keine Hauptstädte. Gefragt wird nur, was `next` liefert.
- **Deine Nachricht endet mit der/den Frage(n).** Kein Text danach, keine Antwortmöglichkeit, keine simulierte Nutzerzeile, keine Vorschau. Eine Zeile wie „user Estland" nach der Frage verrät die Lösung und macht die Karte wertlos.
- Merkst du, dass du dieselbe Zeile mehrfach schreibst: **sofort abbrechen** und die Runde im Listenformat neu stellen.

## Eine Runde

1. `atlas.py next --n 10` → Liste Karten mit `card`, `prompt`, `choices` (nur Multiple Choice), `hint`, `box`, `new`.
2. Stell **alle Fragen der Runde in einer einzigen Nachricht** als nummerierte Liste und warte auf eine Antwortnachricht (`1. Skopje 2. Luxemburg …` oder zeilenweise). `prompt` ist eine Vorlage — sprachlich glätten ja, inhaltlich verändern oder die Lösung andeuten nie.
   Frag nur dann einzeln, wenn er ausdrücklich darum bittet. Lange Ketten aus Zwei-Wort-Turns sind der Grund: darin verselbstständigt sich das Transkript-Muster, und es werden Antwortzeilen mitgeneriert, die die Lösung verraten.
3. Sagt er "Tipp", gib `hint` wörtlich. Sagt er "weiß nicht", werte es als falsch (`answer: ""`) — genau das ist der Lerneffekt.
4. Ein einziger Aufruf am Ende:
   ```
   atlas.py grade --batch '[{"card":"BF:capital","answer":"Wagadugu"}, …]'
   ```
5. Auflösen: pro Fehler eine Zeile mit der erwarteten Antwort, dem `note`-Feld falls vorhanden, und — wenn `confused_with` gesetzt ist — der Verwechslung ("Das ist die Hauptstadt der Ukraine"). Bei `fuzzy: true` war es richtig, erwähne nur die korrekte Schreibweise.
6. `requeue` aus der Antwort sofort noch einmal fragen, dann erneut graden. Danach:
   ```
   atlas.py session-log --correct 8 --total 10 --mode mixed --seconds 210
   ```
7. Schluss: eine Zeile Stand (`summary_text` aus `stats`), kein Bericht.

Bei `unlocked_region` in der Grade-Antwort: kurz feiern, die neue Region nennen.

## Lehren statt abfragen

Will er neue Länder lernen, bevor sie abgefragt werden:

```
atlas.py teach --n 8 [--region Afrika]
```

Gibt Land, Hauptstadt, Flagge, Subregion, Notiz. Präsentiere das als kompakten Block — Flagge, Land, Hauptstadt, ein Satz Kontext oder eine Eselsbrücke von dir — und quizze dieselben Länder direkt danach mit `next --mode capital`.

## Befehle

| Befehl | Zweck |
|---|---|
| `next [--n 15] [--mode MODUS] [--region Europa] [--new 7]` | Karten für die nächste Runde |
| `grade --batch '<json>'` | Bewerten + Leitner-Boxen fortschreiben (einzige Schreiboperation im Lernpfad) |
| `teach [--n 8] [--region …]` | Lernblock statt Quiz |
| `stats [--region …] [--weakest 10]` | Stand, Quoten, Box-Verteilung, Streak, Wackelkandidaten |
| `session-log --correct C --total T [--mode M] [--seconds S]` | Runde protokollieren (füttert den Streak) |
| `admin state \| unlock REGION \| reset [--region R] \| export \| import FILE` | Verwaltung |
| `--selftest` | 21 Grader-Checks, nach jeder Änderung am Skript laufen lassen |

Modi: `capital` (Land→Hauptstadt), `country` (Hauptstadt→Land), `flag2country`, `country2flag`, `subregion`, `region`. `--mode mixed` (Default) mischt alles Freigeschaltete.

## Wie das Lernen gesteuert wird

- **Leitner-Boxen 1–5**, Wiedervorlage nach 0 / 1 / 3 / 7 / 21 Tagen. Richtig → eine Box hoch, falsch → zurück auf Box 1.
- **Regionen** schalten der Reihe nach frei: Europa → Amerika → Asien → Afrika → Ozeanien, sobald 85 % der Hauptstadt-Karten der aktuellen Region in Box ≥3 stehen. `admin unlock Asien` überspringt das, wenn er es will.
- **Modi bauen aufeinander auf**: `capital` ist der Einstieg; `flag2country` und `subregion` ab Box 2, `country` (die schwerere Umkehrung) ab Box 3, `country2flag` nach `flag2country`. `region` erscheint erst, wenn zwei Kontinente offen sind — vorher wäre die Antwort immer dieselbe.
- Pro Runde kommen höchstens `--new` neue Karten (Default 7), der Rest ist Wiederholung.

## Korrekturen

Reklamiert er eine Bewertung oder eine Schreibweise:

1. `data/overrides.de.json` anpassen — `capital` (Primärantwort), `capital_extra` (gilt ebenfalls als richtig), `capital_aliases` / `name_aliases` (weitere akzeptierte Schreibweisen), `note` (Hinweis beim Auswerten).
2. `python3 scripts/build_data.py` neu laufen lassen (braucht Netz; Wikidata drosselt auf ~1 Anfrage/Minute, bei HTTP 429 einfach kurz warten und wiederholen). Schlägt der Build fehl, bleibt die alte `countries.json` unangetastet.
3. `--selftest` hinterher.

Der Lernfortschritt in `state/` überlebt einen Rebuild.

## Fehlerfälle

- `data/countries.json fehlt` → `build_data.py` anbieten.
- `next` liefert `cards: []` → nichts fällig. Vorschlag: neue Region freischalten, `--region` setzen oder eine `teach`-Runde.
- Er will bei Null anfangen: `admin reset` (alles) oder `admin reset --region Afrika`. Vorher nachfragen, das ist nicht umkehrbar.

## Beispielrunde

Eine Nachricht, alle Fragen, dann Stille:

```
Runde läuft — 10 Karten, 3 davon neu. Antworte am Stück, Nummern reichen.

1. Burkina Faso — Hauptstadt?
2. 🇱🇻 — welches Land?
3. Belarus — Hauptstadt?
…
```

Er antwortet in einer Nachricht. Dann ein `grade --batch`, dann die Auflösung am Stück:

```
8/10.
Burkina Faso: **Ouagadougou** — „Wagadugu" ist die deutsche Lautschrift und zählt nicht.
Belarus: du hattest Kiew — das ist die Ukraine. Minsk.
Beide kommen gleich nochmal. Stand: 61/1170 Karten sicher, Quote 79 %, Streak 4 Tage.
```
