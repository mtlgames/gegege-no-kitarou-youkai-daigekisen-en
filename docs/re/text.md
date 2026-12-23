# Text: encoding, messages, engine

Tools: `tools/charset.py` (cells), `tools/msg.py` (messages), `tools/font.py` (font files). RAM addresses; ARM9 file offset = address - 0x02000000 + 0x4000.

## Where the text is

| Range | Content | State |
|---|---|---|
| `MSG.PAK`, 23 entries, 1454 strings | all text drawn with the font | verified: `test_messages_roundtrip`, `test_known_string` |
| graphics | everything else in Japanese | `docs/re/graphics.md` |
| NDS banner (6 language slots) | 「ゲゲゲのきたろう / ようかいだいげきせん / バンダイナムコゲームス」, UTF-16 | verified: read with ndspy |
| ARM9 | one string: ten dashes at `0208299C`, the encyclopedia name of a yokai not met yet (same as MSG 0:20). No Japanese | verified: read at the 17 draw call sites (text comes from `020357A4` or a number buffer everywhere else); `test_no_text_outside_the_script` finds no script word of 3+ characters in any other block of the ROM, in 6 encodings |

| MSG entry | Strings | Content |
|---|---|---|
| 0 | 21 | area names, pause menus |
| 1, 2, 3 | 141 each | yokai encyclopedia: description, home/area, name |
| 17 | 141 | names in hiragana: the sort key of the encyclopedia list, never drawn (below) |
| 4 | 20 | leftover debug menus (script 140); 15-18 look like the house menu and file select in plain text (guess: unused) |
| 5-14, 16 | 46-91 | dialogue, one entry per area (table below; 16: script 138, extra) |
| 15 | 23 | mostly test strings |
| 18 | 24 | drinks for the bath minigame |
| 19 | 35 | file select, save, load, erase |
| 20 | 26 | credits (script 137) |
| 21 | 3 | clear time |
| 22 | 26 | tutorial boards |

## Encoding (verified: round trip of all 1454 strings; known line on the file select screen)

- Entry: `u32` offsets, one per string (first offset / 4 = count), then `u16` codes, strings back to back.
- A code is a font cell number, no standard order. 716 cells (`0x2CC`). Cell 0 is the blank.
- Latin letters, digits and `. , ! ? ( ) + - = / : % # &` exist. Missing: `" ' * ; < > @ [ \ ] ^ _` and backquote, braces, bar. There is a `’` and a `”`.
- An encyclopedia name can repeat for several slots (costumes, variants): translate by id, keep them equal.
- Sort key (verified: read in the compare function `02030F24`-`02030F90`): MSG 17 strings are compared cell by cell through a `u16`
  order table at `02078048`. That table has A a B b C c ... in order, so an English name in MSG 17 sorts the list alphabetically:
  give 17:N the same English as 03:N.

## `script/` (made by `tools/extract.py`; verified: `tests/test_extract.py`)

- `msgNN.json` = MSG entry NN, ids `NN:NNN`; `banner.json` = the NDS menu title. `en` empty = the build keeps the Japanese.
  Running the extractor again keeps every `en`. `build.py` puts the English in.
- `cue` on dialogue: `script:offset actor/position` for every place a script says the line. In a talk of two people both share the
  actor, one per position; which side is who changes from picture to picture (70/0 is Kitaro in MSG 9, Neko Musume in MSG 14).
- No script says these (every other dialogue string has a cue): 05:053, 05:066, 05:067, 09:060, 13:051 and the test lines
  15:000-004. No script takes a message number from a variable.

| Code | Text form | Meaning |
|---|---|---|
| `FFF0`-`FFF7` | `{v0}`-`{v7}` | variable: copied from slot n (0x2A bytes each, 21 codes with the terminator, at `0218657C`) by `020355FC` |
| `FFFD` | `{n}` | new line |
| `FFFE` | `{end}` | end; the draw routine returns `0x4000` |
| `FFFF` | `{END}` | end; the draw routine returns 0 |

No code takes an argument.

## Pointers and loading (verified: read in the disassembly)

- No absolute pointers to strings: only the offset table in each entry. Strings can grow freely; `msg.build` rewrites the table.
- `02035740(entry, buffer)` loads an entry (buffer 0 = allocate its unpacked size), `020357A4(n, entry)` returns string n.
- Dialogue: script opcode `0x7A` (message, position) draws from the entry of the current area. Table at `02083BCC`, 13 rows of
  3 x `s16`: MSG entry, first scene, area name (string of MSG 0). Rows 0-12: entries 5, 6, ... 14, 15, 15, 15. The task field
  `+0x34`, when not -1, overrides the entry.
- Position 0, 1, 2 picks a row of 3 x `s16` at `02082568` (box and speaker side).

## Drawing (verified: disassembly, plus the proof build below)

`020357B0(bg, x, y, w, h, base tile, flags, font, text)`, x y w h in 8 px tiles, 17 call sites. It fills a context and runs
`02034C50(ctx, text, start, max)`, which returns 0 (`FFFF`), `0x4000` (`FFFE`), or position + `0x8000` when the box is full.

| Flag | Meaning |
|---|---|
| 2 | fixed advance (context `+0x2C`); clear = the glyph's own width + spacing (`+0x2A`) |
| 4 | centre each line |
| 8 | right-align each line |

- A glyph that would cross the box width wraps to the next line, in the middle of a word: our line breaks must fit (width gate, phase 5).
- **The game has a proportional mode.** Every font file has a width per glyph, but all call sites set flag 2.
  Changing the 5 `tst r0, #2` at `02034C90`, `02034CEC`, `02034DD0`, `02034E2C`, `020350AC` (bytes `02 00 10 E3`) to `tst r0, #0`
  turns it on everywhere. Verified with a proof ROM: boot route, English file-select line centred with proportional spacing.
- Widths of the 16 px font: A 13, M 14, W 14, a 9, e 8, m 11, l 4, i 3, `.` 2. About 25 average letters in a 208 px line.
- The blank cell 0 needs a sensible width for English spaces (check in phase 5).
- Guess: numbers go through `0203587C` (at most 12 digits, two digit tables); not traced for the HUD.

## Engine patches (`tools/engine.py`; verified: marker build)

`build.py` applies them as soon as `script/` holds any English. The three 16 px fonts get Latin letters from Helvetica 12 (`docs/fonts.md`)
and an ink width per cell; characters the game lacks go into new cells after 715.

| What | Where | Why |
|---|---|---|
| proportional text | the 5 `tst` above | English at a fixed 16 px is unreadable |
| longest string 0x400 codes | copy limit `020355F8` (was 0x101), dialogue buffer `02043E28` (was 0x200 codes) | English has about twice the codes of the Japanese; `extract.pack` refuses longer strings |
| line search over 512 codes | `0202F244` (was 60) | the encyclopedia text shows one line more per meeting and looks for the line ends in one line's worth of codes |
| stack room for 320 codes | `02031134`, `020312F4`, `02031300` (was 64) | encyclopedia list: the description is copied to the stack |
| home drawn without a copy and without 出身 ("from") | `0203121C`-`0203125C`, `0202E8C4`-`0202E8C8` | the copy holds 16 codes; write "From ..." in the string if wanted |
| list numbers in digits | `0203100C` | they were kanji digits |
| list numbers centred in their box | `0203102C` (flags 2 to 6) | left-aligned digits began under the flames at the left edge |

- The game breaks a full line in the middle of a word. `tools/layout.py` stores every break; its `BOX` table and `docs/boxes.tsv` hold the measured boxes.
  Its breaks: the fewest lines, then no name of `glossary.md` cut in two, then lines of even length. `batches.py lint` checks the lines as drawn.

## Fonts (verified: rendered; `font.pak`)

| Entry | Content |
|---|---|
| 1, 7, 9 | 16 x 16, 716 cells, same layout, different pixels |
| 3 | 8 x 16 small font, 768 cells; the cells follow `SMALL` in `charset.py` |
| 5 | 8 x 8 |
| 0, 2, 4, 6, 8 | palettes (guess: size and BGR555 values) |

Glyph file: `u32 size - 4, u16 w, u16 h`, then per cell `u16 width` and 4bpp 8 x 8 tiles in reading order.

## Box list for the width gate (static: x, y, w, h in tiles from the call sites)

| Call | Box | Flags | Font |
|---|---|---|---|
| `02031050` | 1, 7, 6, 2 | 2 | 16 px |
| `020310A8` | 7, 7, 22, 2 | 2 | 16 px |
| `0203126C` | 16, 11, 16, ? | 6 | 16 px |
| `020312DC` | 1, 15, 30, 8 | 2 | 16 px |
| `0204B950` | 1, 0, 26, 2 (area name) | ? | 16 px |
| `02050B50` | 2, 0, 30, 24 | 2 | small |
| `0206447C` | 1, 1, 30, 2 | 6 | 16 px |
| `02064598`, `020646C0` | 4, 12 / 4, 16, 16, 2 | ? | 16 px |
| `0206B6E0`, `0206B78C` | 0, 8 / 0, 17, 32, 2 | 6 | 16 px |
| `0206BC10` | computed, w 8, h 2 | 6 | font 2 |
| `02046AAC`, `020680A0`, `02068128`, `02069778`, `0206987C` | computed | 6 | 16 px |

Which text goes into which box, and how wide it really is (frames, buttons): `docs/boxes.tsv`, measured in the marker build.
`02031050` is the number in the encyclopedia list, `02050B50` a debug menu, the balloons (`020680A0`, `02068128`, `0206987C`) grow with
the line count: n lines get 3 + n tiles, so 3 lines fit. The dialogue window is 30 x 4 tiles at the bottom of the lower screen; credits
and tutorial boards are drawn by the script through `0203528C`, which also takes left, centre or right alignment.
