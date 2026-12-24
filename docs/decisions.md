# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D7 come from the owner's harness prompt (pre-set answers for every one-shot run); D4 is the skill's default.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Default: engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved; go through every checkpoint without asking. |
| D7 | 2026-12-23 | Existing saves / review agent | user saves; review agent | No saves provided: build the debug tool. Review agent `claude:claude-opus-5-6:high` (harness setting; wins over other entries here). |
| D8 | 2026-12-23 | Medama Oyaji / Nezumi Otoko, or Crunchyroll's reported "Daddy Eyeball" / "Ratman" (Wikipedia, not checked at the source) | owner's earlier spellings, Crunchyroll's | Agent's default, not the owner's ruling: keep the spellings of the owner's two other Kitaro patches, whose glossary rows list the others under Avoid. Open for the owner to change. |
| D9 | 2026-12-23 | Title logo ゲゲゲの鬼太郎 (bg001, bg037) | keep Japanese, redraw | Agent's default under D5: kept, no official English logo found. The subtitle under it is redrawn as "Yokai Daigekisen". |
| D10 | 2026-12-23 | バンダイナムコゲームス | Namco Bandai Games, Bandai Namco Games | Agent's default: "Namco Bandai Games", the company's English name in 2008 (the order changed in 2014). |
| D11 | 2026-12-23 | わにゅうどう / 輪入道 | Wa-Nyudo (the glossary's hyphen rule), Wanyudo | Agent's default: "Wanyudo", the fused spelling English readers know; the one exception to the hyphen rule. The other Nyudo names keep the hyphen. |
| D12 | 2026-12-24 | Publish v1.0 | publish, hold | Publish: the owner's word after the human QA session ("all good ... publish"). Repo public, GitHub release v1.0. |
