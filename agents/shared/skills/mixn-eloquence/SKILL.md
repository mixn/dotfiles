---
name: mixn-eloquence
description: Add a word, phrase or idiom to Miloš's Notion "Eloquence" vocabulary page, fully enriched and in the right place. Use this whenever the user wants a word recorded, remembered, looked up for the collection, or added to Eloquence — phrasings like "add X to Eloquence", "new word: X", "put X in my vocab page", "remember this word", "X — add that one", or when they simply paste a word or expression (German or English) alongside a mention of Eloquence, their word list, or their vocabulary page. Also use when they want to resolve an entry parked in the page's ⚠️ Unclear block, or when they ask what a word means in a context where they are clearly collecting it rather than just asking. Requires the Notion MCP server.
---

# Eloquence

The page: **⏱️ Eloquence** — `https://app.notion.com/p/4be6b610bbfe4754907e644cbfefba6c`

It is a personal vocabulary collection with two Notion tabs, 🇬🇧 ENGLISH and 🇩🇪 DEUTSCH, each holding A–Z entries in one fixed shape. The user reads it top to bottom; they are not querying a database. That is why uniformity matters more than richness — an entry that breaks the shape is worse than one that is merely brief.

## Before writing anything

Fetch the page and read the `📐 Format & Rules` toggle at the top. That toggle is the authoritative spec and it wins over anything written here, because the user edits it directly. This file exists so you know where to look and what the job is; the page tells you the current rules.

At ~375 entries the fetch is too large to come back inline and lands in a file instead. Extract the page text with `jq -r '.text' <file>` and grep it for the rules toggle, the neighbouring headwords and the ⚠️ block. Do not try to read it whole.

## Deciding the tab

The word goes in the tab of the language the user gave it in. This is a capture rule, not a semantic one: `Kataklysmus` is German, `Cataclysm` is English, and both may exist independently because their register differs between languages. If the user supplies both forms, write both entries, one per tab, each in its own language, and cross-reference them in the note line.

Fremdwörter follow the same rule. `iatrogen` handed over in a German sentence is a German entry, even though `iatrogenic` exists.

## Entry shape

```
<b>headword</b>  ·  Domain · Register

One-line meaning, plain and concrete.

<i>Synonyms:</i> three · to · five · curated

1. Short sentence.
2. Short sentence, different grammatical form.
3. Short sentence.

<i>Note:</i> only when the word is genuinely opaque.
```

German entries use `<i>Synonyme:</i>` and `<i>Merke:</i>`, and their sentences and chips are German (`Medizin · formal`, `Rhetorik · abwertend`).

### The look is fixed, the markup is not

What he sees never changes: bold headword, chips, italic labels, numbered sentences, `---` between entries. The markup Notion's API uses for that look does change. Until late 2026 it was `**`/`*` with two leading tabs on every line; the fetch now returns `<b>`/`<i>` tags with no indentation, as above. Both render the same, but a page that mixes them drifts.

So before writing, look at the entries next to your anchor in the fresh fetch and write yours in exactly that form. If the fetch disagrees with this file or with the rules toggle, the fetch wins, because it is what the page holds today. Never write an entry from memory of an older format.

Some judgement calls that keep the page useful:

- **Synonyms are curated, not dumped.** Three good ones beat twenty from a thesaurus. Proper nouns like `Magna Carta` have none — drop the line entirely rather than inventing filler.
- **Sentences are short and varied.** Show the word conjugated, declined, nominalised — that is what makes it usable rather than merely recognisable.
- **The note line is the escape hatch**, and it earns its place only when something would otherwise stay opaque: etymology that unlocks the word, a false friend (`pathetisch` ≠ *pathetic*), a usage trap, or the original spelling when you corrected a typo. A note that restates the definition is noise.
- **No colour formatting.** Bold headword only.

## Sorting

A–Z by headword within the tab, under `##` letter headings. German Ä/Ö/Ü sort as A/O/U and ß as ss, per dictionary convention.

Idioms and phrases sort by their **key noun**, not their first word: *die Leviten lesen* → L, *Kampf gegen Windmühlen* → W, *in companionable silence* → S. Write the headword so the sorting is visible: `<b>Leviten, die ~ lesen</b>`, `<b>Windmühlen, Kampf gegen ~</b>`.

## Inserting

Use `update-page` with the `update_content` command. Do not use `insert_content` — appending lands the entry *below* the `<tabs>` block instead of inside a tab, which is invisible in the UI and annoying to undo.

Anchor on the **headword line of the alphabetical neighbour** and rewrite it as: your new entry, a `---` divider, then that same line. Headwords are unique across the page. Letter headings are not — `## M` exists in both tabs and fails as an ambiguous match.

Add no indentation. The tab an entry lands in comes from its anchor.

**Example**: adding `Weltschmerz` to the German tab, between `wankelmütig` and `Windmühlen`:

```
old_str:
<b>Windmühlen, Kampf gegen ~</b>  ·  Allgemein · Redewendung

new_str:
<b>Weltschmerz</b>  ·  Philosophie · formal

Tiefe Traurigkeit über die Unzulänglichkeit der Welt.

<i>Synonyme:</i> Lebensschmerz · Melancholie · Trübsinn · Weltverdrossenheit

1. Ihn packte der Weltschmerz.
2. Ein Roman voller Weltschmerz.
3. Weltschmerz ist keine Diagnose.

<i>Merke:</i> von Jean Paul geprägt; im Englischen als Lehnwort übernommen.

---

<b>Windmühlen, Kampf gegen ~</b>  ·  Allgemein · Redewendung
```

After the write, fetch again and check that the new entry matches its neighbours and sits inside the right tab.

If truncation hid the neighbourhood you need, fetch again or ask the user for the adjacent headword — guessing an anchor produces a failed or, worse, a misplaced edit.

## Spelling and doubt

Words often arrive misheard. Correct an obvious misspelling silently and record the original in italics in the note line: `captured as <i>…</i>` / `erfasst als <i>…</i>` — the user can then spot a wrong call at a glance, and one word from them fixes it.

When two plausible readings mean genuinely different things (`Volitity` → *volatility* or *volition*?), do not choose. Add it to the `⚠️ Unclear` / `⚠️ Unklar` block at the end of that tab with the candidates listed. A parked word is honest; a confidently wrong entry teaches the wrong thing.

Coinages deserve the same honesty. If the phrase has no dictionary existence — the user has a few — write the entry, then say so in the note and give the established form alongside it.

## Existing entries

Check whether the word is already there before adding. If it is, extend that entry rather than creating a twin. When a word arrives that resolves something parked in the ⚠️ block, write the full entry into the alphabet and delete the parked bullet — leaving both is how the block silently becomes a second backlog.

## Confirming

The user often captures a word before knowing what it means, so the debrief doubles as the first lesson. Give each word its meaning right there; they should not have to open Notion to find out.

One line per word, grouped by tab:

```
- **entropy**: disorder; the slow slide of things into chaos. *Left alone, every codebase turns entropic.*
```

That is the headword, the one-line meaning (shortened if you can), and the single example sentence that teaches the most. Add a third piece only when the entry has a note that changes how the word is used, such as a false friend or a confusable twin (*temporal* ≠ *temporary*). German words get German meanings, as on the page.

Words that were already on the page get the same line, marked *(already there)*. The user handed them over because they had forgotten them.

Leave placement out of the per-word lines. After the list, add only what the user may want to check: a corrected spelling, a chip you were unsure about, a word you parked instead of filing. Keep the debrief short. The user is adding words, not commissioning a report.
