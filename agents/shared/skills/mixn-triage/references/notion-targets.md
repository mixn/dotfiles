# Notion targets

Where non-task captures go, with the exact shape each page expects. Fetch the target before writing: the format below was right in December 2026, but he edits these pages by hand, and the live page wins.

Fetch results come back in Notion's tag form (`<b>…</b>`, `<i>…</i>`, no leading tabs). Copy that form when you anchor an edit. Use `update_content` anchored on an existing line; `insert_content` without an anchor appends below everything, which is wrong for pages with structure.

## Eloquence (words, phrases, idioms)

Load the `mixn-eloquence` skill and follow it. It owns the page, the entry shape and the debrief. Words already on the page count as handled: complete the Things to-do and mark the word "(already there)" in the report.

## Quotes (quotes, mantras, sayings; default when the source is unknown)

Page: `https://app.notion.com/p/fa9e21a84ed640c389b7f14e92bbebbe`

Entries are separated by `---`. Each one is a bold italic quote, optionally followed by a source line:

```
---

> <i><b>Perfection is lots of little things done well.</b></i>

— [https://www.youtube.com/watch?v=UBj9H6z6Uxw](https://www.youtube.com/watch?v=UBj9H6z6Uxw)
```

Leave the source line out when the source is unknown; do not invent one. Append new entries after the last entry: anchor on the last entry's final line and rewrite it as that line, then `---`, then the new entry.

## Cinephile (quotes from a film or series)

Database: `https://app.notion.com/p/b7feb3a1842c4f33b05108cfab73bb31`, data source `collection://94eb7e9c-ca51-40b4-aec1-ffac60f1b295`. Properties: Name (title), Category, Rating, Platform, Watched.

Find the film's page with `notion-search` restricted to that data source. Quotes live in the page body as plain block quotes, optionally under an episode heading and with a timestamp:

```
> Art gives the chaos of the world an order that doesn't exist.

<code>53:05</code>
```

Append the quote at the end of the page body. If the film has no page yet, create one with only Name set (the official title) and the quote in the body, and say so in the report so he can fill in rating and platform. Cinephile is his record of what he watched; it is not the to-add list (that is the FILM. area in Things).

## Fashion v2 Wishlist (clothes, shoes, accessories he wants)

Page: `https://app.notion.com/p/24034a3f6ea4801dae2be855c14268a8`. Database "Wishlist", data source `collection://24034a3f-6ea4-8198-881e-000b52fd4ba2`.

| Property | How to fill it |
|---|---|
| Item Name (title) | Brand and product, e.g. "Carhartt WIP Detroit Jacket" |
| URL (`userDefined:URL`) | The shop link, if the capture has one |
| Price | Number in euros, read from the shop page if there is a link |
| Notes | Size or colour from the capture, otherwise empty |
| Category | Relation to the Tag data source `collection://24034a3f-6ea4-81a8-851a-000b1b133f55`. Look up its rows and pick the matching one; leave it empty when nothing fits |
| Status | Leave it; it defaults to Active |

When the capture has a link, fetch the page for the exact name and price. Leave Photo empty.

## Life TODO (bucket list)

Page: `https://app.notion.com/p/5ccf29f890ec43ca87637e87740573f0`

A plain checklist under a 2025 itinerary. Append `- [ ] <experience>` after the last checklist line, in his wording.
