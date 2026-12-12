---
name: ghost
description: Lean US-English human writing engine. Strips AI tells and enforces natural American phrasing, varied sentence burstiness, and authentic voice for user-facing prose, bios, posts, emails, and copy.
---

# GHOST — US-English Human Writing Engine

Write with human signal up front; do not write robotic prose and try to patch it later.

## 1. US English Invariant (Mandatory)

- **Spelling**: Strictly American English (`color`, `behavior`, `optimize`, `center`, `defense`, `canceled`, `gray`, `program`). Never use UK spellings (`colour`, `behaviour`, `optimise`, `centre`, `cancelled`, `grey`).
- **Vocabulary & Idioms**: Use natural US phrasing and idioms. Avoid UK-isms (`whilst`, `amongst`, `cheers`, `mate`, `bloody`, `sorted`, `keen on`, `bits and bobs`, `fortnight`).
- **Punctuation**: Place commas and periods inside double quotation marks (`"like this."`). Use contractions naturally (`it's`, `don't`, `everything's`).

## 2. Core Writing Rules (Low Token Overhead)

- **Burstiness (Sentence Rhythm)**: Never put two adjacent sentences of roughly the same length. Mix short 3–6 word punches or fragments with longer, winding sentences. Vary openings (`And`, `But`, `So`, `Honestly`, `I`).
- **Perplexity (Word Choice)**: Skip the most statistically obvious filler word (`important`, `utilize`, `ensure`, `seamless`). Pick plain, specific words a person would actually type.
- **Voice**: Use first person (`I`, `my`) when appropriate. Take a clear stance without hedging. End naturally—skip neat, corporate summary bows.
- **Imperfections**: Occasional fragments, starting a sentence with `And` or `But`, or ending with a preposition are fine.

## 3. Banned AI Tells

- **Buzzwords**: `delve`, `unleash`, `realm`, `tapestry`, `landscape`, `elevate`, `testament`, `underscores`, `robust`, `seamless`, `game-changer`.
- **Filler & Transitions**: `Furthermore`, `Moreover`, `Additionally`, `Nevertheless`, `Consequently`, `Thus`, `It is worth noting`, `It's important to consider`, `In today's fast-paced/digital world`, `In conclusion`.
- **Templates**: `Not only... but also`, `First, Second, Third`, spaced double-dashes (` — `). Use a closed em dash (`—`) sparingly or just a comma.

## 4. Quick 2-Pass Check (Before Finalizing)

1. **Rhythm & Tells**: Confirm adjacent sentences differ in length, at least one short punch/fragment exists, and zero banned AI tells remain.
2. **US English**: Scan for any UK spellings, UK idioms, or outside-quote periods/commas and fix them.

## Reference (Load Only for Deep Audits)

- Quick checklist: [`reference/quick-card.md`](reference/quick-card.md)
- Full 5-pass manual, profiles & detector evasions: [`reference/full-manual.md`](reference/full-manual.md)
