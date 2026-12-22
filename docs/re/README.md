# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

No subsystem files yet: phase 1 adds them.

## Header and files (verified: read from the dump with ndspy, 2026-12-23)

- Title `KITARO_DS___`, game code `CGGJ`, maker `AF` (Namco), 32 MiB, CRC32 `B2CF403B`, used size `0x16AB0E0`, the rest `0xFF`.
- ARM9: file offset `0x4000`, RAM `0x02000000`, `0x852B8` bytes, not compressed. No ARM9 overlays.
- `python -X utf8 tools/ndsrom.py <dump>` prints `identical`: the ndspy load and `ndsrom.save` round trip is byte-exact.
- 15 files, all in the root: 14 `.PAK` archives and `sound_kitaro.sdat`.

## PAK archives (layout verified: every entry of all 14 archives parses and the last one ends at the file end, give or take padding)

`u32 count`, `"2.01"`, 8 zero bytes, then `count` entries of 16 bytes: `u32 offset, u32 unpacked size, u32 stored size, u32 flag`.
Flag `0x80000000` = stored uncompressed, `0` = compressed.

| File | Entries | Stored | Content |
|---|---|---|---|
| `font.pak` | 10 | plain | fonts (guess: the name) |
| `MSG.PAK` | 23 | plain | messages (guess: the name) |
| `SCRIPT_DATA.PAK` | 143 | plain | event scripts (guess: the name); 140 start with u32 `0x39` |
| `BG_NCGR`, `BG_NCLR`, `BG_NSCR` | 101, 98, 109 | plain | NITRO backgrounds (magics `RGCN`, `RLCN`, `RCSN`) |
| `SPR_NANR`, `SPR_NCER`, `SPR_NCGR`, `SPR_NCLR` | 544, 544, 544, 426 | plain | NITRO sprites (magics match) |
| `STGDATA`, `HITDATA`, `OYAJIBATH`, `CUTINDATA` | 704, 120, 8, 4 | compressed | stage, collision, bath minigame, cut-in data (guess: the names) |

The compression is unknown: the blocks do not start with the BIOS LZ type bytes (`0x10`, `0x11`), and ndspy's LZ10 rejects them.

## Boot (verified: `work/qa/boot1`; last paragraph `work/qa/smoke`)

Logos (Bandai Namco Games, Bandai / BEC, 40th anniversary logo with the Japanese series name and copyright line) until
about frame 720, then an opening animation. The anniversary logo screen holds Japanese drawn as graphics.

`tools/routes/boot.txt` ends on the file select screen of an empty save: Medama Oyaji in a speech balloon on the top screen,
「さて　おぬしのファイルを／つくるとするかのう」, a known string for finding the text encoding. Three file slots below.
