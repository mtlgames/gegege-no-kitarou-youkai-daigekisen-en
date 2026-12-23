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
| `0x11` | target, keys | jump unless the keys are held (read in the handler `02024BC0`; bits 12-14 pick held / pressed / other pad reads) |
| `0x0A` / `0x0B` | target / none | call / return |
| `0x06` | target, flag, value | jump unless flag = value |
| `0x07` / `0x08` | target, n, n x (flag, value) | jump unless all match / unless any matches |
| `0x0F` | frames | wait (-1 = forever) |
| `0x15` / `0x16` | flag | set / clear a story flag |
| `0x17`, `0x18`, `0x1B` | variable (, value) | add 1, subtract 1, assign |
| `0x1D` | target, variable, value | jump unless variable = value |
| `0x1F` / `0x1E` | child slot, script / target | start a script file / an offset of this script as a child task |
| `0x39` | scene, _, _ | header of every scene script: the scene number, always the file's own |
| `0x67` | boss, target | where the script goes when the boss is beaten (verified: jumping there plays the victory banner and talk). Beaten = damage taken >= a limit; each boss's check is the 4th function of its row in the table at `0206D13C` (ids at `0208296C`), addresses in `tools/debug/cheat.lua` |
| `0x6B` | area, _ | reset story flags 0-200 and set the area (-1 = leave the area) |
| `0x77` | flags, MSG entry | start a dialogue scene: loads that entry of `MSG.PAK` (-1 = the current area's, from the area table; `02028560`) |
| `0x8F` | flags, 2 variables | menu of Kitaro's house; returns area and scene |
| `0x97` | _ | narration in pictures: the opening if flag `0x1FD` is set, else the ending if `0x1FE` is; clears both (`02029A68`) |
| `0x94` | scene + 4, _ | leave for another scene |

## Engine state in RAM (verified: `tools/debug/warp.lua` depends on all of it)

- `02185EB4`: `+4` current script task, `+0x10` loaded messages, `+0x18` text window task id, `+0x28` game state (`+0x4C` = scene, -1 at boot).
- Script task: `+0x2C` 8 child ids, `+0x4C` script, `+0x50` position, `+0x58` wait counter, `+0x8C` 8 variables.
- Tasks: list from `[0208CE00 + 8]`, next at `+8` (0 ends it), update function `+0`, id `+0x14`; most keep their state in `+0x24`.
- Save data: pointer at `02082CA4`, `0x2F8` bytes. `+8` = `0x2715`, `+0x14` play time in frames, `+0xA4` flags (one bit each, `u32` words),
  `+0x1A0` 127 x `s16` count per yokai (above 0 = its encyclopedia page is open), `+0x2F4` checksum (XOR of the slot's words; guess: 0x3E0 bytes).
- Text window task `02043FD8`: state `+0x20` (201 types, 401 waits for a key, 9999 idle), `+0x30` frames per character.

- Life left: game state `+0x3C` (5 at the start; the display copies it every frame). Most life: `+0x40`, set by a new game or a
  loaded file; -1 after a warp from the title, and then every respawn ends in another death (verified: compared with a real new game).

## Story flags (verified by warping with them set: `SCENES` in `tools/debug/warp.lua`)

| Flag | Meaning |
|---|---|
| `0x14`-`0x1B`, `0x46` | talk before the mid-boss (111-119) / boss seen: the fight starts at once |
| `0x17C`-`0x1AD` | areas open (`0x1FF` = game cleared: adds the bath to the house menu) |
| `0x190`, `0x1A2`, `0x1AC`, `0x1B6`, `0x1C4`, `0x1CA`, `0x1DC` | which talk script 137 (the house) plays: chapters 2-8 |
| `0x19A`, `0x1AD`, `0x1C3` | the same for script 139 (the yokai alley) |
| `0x226`-`0x24B` | bath ingredients found (48 rows x 0x18 at `0206D22C`, flag at `+0xC`) |
| `0x5F4`-`0x60C` | one per page of the staff roll (starts inside both endings) |
| `0x61F` | the epilogue talk in the house |
| `0x5E5` | set by a boss script when the fight itself starts |
| `0x5EB` / `0x5EC` | boss rush / non-stop run is on (guess, from the branches) |

## Which script speaks for which area

The highest message number of a script equals the last string of one MSG entry. Backed by `tools/extract.py`: with this table
(for `0x77` with -1) every talk line exists and only 5 real lines are left unsaid (`text.md`).

`0x79` picks the talking sprite: arguments actor, animation; actor -1 ends the talk. It comes before the `0x7A` lines it belongs to.

| Script | 0, 3 | 121 | 122 | 123 | 124 | 125 | 126 | 127 | 128 | 134 | 138 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MSG | 5 | 12 | 11 | 10 | 13 | 8 | 7 | 6 | 9 | 14 | 16 |

Script 137 runs the credits. Script 140 is boot, title, file select, and the debug menu.

## Leftover debug menu (read in the script; the menu itself was never run)

Not needed: `tools/debug/warp.lua` does the menu's job. It writes its own words over the menu in RAM and jumps there, with the menu's last
steps (scene number in variable 3, area in 2, then the loader at `0x320`). Verified: every scene in `tools/debug/scenes.tsv` starts this way.

Script 140 has a stage-select menu at `0x4B0` (texts: MSG 4, all stage numbers such as 1000-1506 and bosses 3000-3055).

```
0x2EC  A8 308        jump over the next two (the retail build disabled them)
0x2F4  11 308 100    pad test, 0x100 = R
0x300  0A 4B0        call the debug menu
```

Pointing the jump at `0x2EC` to `0x2F4` should bring the menu back behind R. The same pattern sits at `0x44`, `0xA4` and `0xFC`.

Scene links follow the area table: from `02083C1A` up to `020841D8`, 3 x `s16` rows that hold the same stage numbers (guess: layout).
