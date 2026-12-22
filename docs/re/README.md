# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Subsystem |
|---|---|
| `text.md` | encoding, control codes, messages, pointers, drawing, proportional mode, fonts, boxes |
| `archives.md` | PAK layout, compression, free space, entry tables |
| `scripts.md` | event scripts, dialogue opcodes, leftover debug menu |
| `graphics.md` | survey of all Japanese drawn as graphics |

Earlier work on this game: none found. Web searches (2026-12-23) turned up no fan patch, tool or format notes, in any language.
That doesn't rule one out. Nintendo's page (story and cast): https://www.nintendo.co.jp/ds/software/cggj/index.html

## Header and files (verified: read from the dump with ndspy, 2026-12-23)

- Title `KITARO_DS___`, game code `CGGJ`, maker `AF` (Namco), 32 MiB, CRC32 `B2CF403B`, used size `0x16AB0E0`, the rest `0xFF`.
- ARM9: file offset `0x4000`, RAM `0x02000000`, `0x852B8` bytes, not compressed. No ARM9 overlays.
- `python -X utf8 tools/ndsrom.py <dump>` prints `identical`: the ndspy load and `ndsrom.save` round trip is byte-exact.
- 15 files, all in the root: 14 `.PAK` archives and `sound_kitaro.sdat`.

## PAK archives (layout and compression: `archives.md`)

| File | Entries | Stored | Content |
|---|---|---|---|
| `font.pak` | 10 | plain | fonts and their palettes |
| `MSG.PAK` | 23 | plain | messages |
| `SCRIPT_DATA.PAK` | 143 | plain | event scripts |
| `BG_NCGR`, `BG_NCLR`, `BG_NSCR` | 101, 98, 109 | plain | NITRO backgrounds (magics `RGCN`, `RLCN`, `RCSN`) |
| `SPR_NANR`, `SPR_NCER`, `SPR_NCGR`, `SPR_NCLR` | 544, 544, 544, 426 | plain | NITRO sprites (magics match) |
| `STGDATA`, `HITDATA`, `OYAJIBATH`, `CUTINDATA` | 704, 120, 8, 4 | compressed | stage tilesets and maps, collision (guess: the name), bath minigame, cut-in pictures |

## Boot (verified: `work/qa/boot1`; last paragraph `work/qa/smoke`)

Logos (Bandai Namco Games, Bandai / BEC, 40th anniversary logo with the Japanese series name and copyright line) until
about frame 720, then an opening animation. The anniversary logo screen holds Japanese drawn as graphics.

`tools/routes/boot.txt` ends on the file select screen of an empty save: Medama Oyaji in a speech balloon on the top screen,
「さて　おぬしのファイルを／つくるとするかのう」 (MSG 19, string 0). Three file slots below.
