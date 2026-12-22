# Event scripts (`SCRIPT_DATA.PAK`)

Tool: `tools/script_dis.py [N ..] [--text]`.

## Format (verified: `test_every_script_parses`; argument counts read from the 186 handlers, table at `0208265C`)

`u32` opcode, then `u32` arguments. Jumps are byte offsets into the script. An argument `0x80000000 + n` reads variable n.
Variable length: `0x07`, `0x08` (switch: target, n, n x (flag, value)) and `0x6D` (menu: 5 args, n, n x (x, y, value)).
Scripts hold no text, only message numbers, so translation never edits them.

| Opcode | Arguments | Meaning |
|---|---|---|
| `0x74` / `0x75` | _, _, MSG entry / none | open / close a text layer |
| `0x76` | x, y, w, h, message, flags | draw a message of that entry |
| `0x7E` / `0x80` | as `0x74` / `0x76` | the same on the other screen (guess: used once, by the debug menu) |
| `0x7A` | message, position | dialogue line of the current area (`text.md`) |
| `0x0E`, `0xA8` | target | jump (`0xA8` sets the script position and nothing else) |
| `0x11` | target, keys | jump depending on the pad (guess: when the keys are not held) |
| `0x0A` | target | call |

## Which script speaks for which area

The highest message number of a script equals the last string of one MSG entry (guess, from that match):

| Script | 0, 3 | 121 | 122 | 123 | 124 | 125 | 126 | 127 | 128 | 134 | 138 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MSG | 5 | 12 | 11 | 10 | 13 | 8 | 7 | 6 | 9 | 14 | 16 |

Script 137 runs the credits. Script 140 is boot, title, file select, and the debug menu.

## Leftover debug menu (read in the script, not yet run: phase 2 starts here)

Script 140 has a stage-select menu at `0x4B0` (texts: MSG 4, all stage numbers such as 1000-1506 and bosses 3000-3055).

```
0x2EC  A8 308        jump over the next two (the retail build disabled them)
0x2F4  11 308 100    pad test, 0x100 = R
0x300  0A 4B0        call the debug menu
```

Pointing the jump at `0x2EC` to `0x2F4` should bring the menu back behind R. The same pattern sits at `0x44`, `0xA4` and `0xFC`.

Scene links follow the area table: from `02083C1A` up to `020841D8`, 3 x `s16` rows that hold the same stage numbers (guess: layout).
