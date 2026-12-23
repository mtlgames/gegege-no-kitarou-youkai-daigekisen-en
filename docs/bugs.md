# Bugs from the agent playtest (phase 9)

Ten playtesters, one per chapter, and one for a real new game and a finished save. Ticked = fixed and seen in the emulator, or ruled out
with the reason. Sessions with their shots: `work/pt/` (p = first build, q = after the first fixes).

Not reached by anyone: Demon Downtown's mid-boss room, a win over Tantanbo there, five of its six item notices, and side rooms of
most areas. Their texts were checked in the scene and dialogue tours only.

## Fixed

- [x] p01 0014, p12 0031 - encyclopedia list, yokai not met yet: Japanese garbage behind the dashes. The string in ARM9 has no end code and the
  Japanese box cut it off; now nine dashes and an end code (`tools/engine.py`, scene `book_new`).
- [x] p01, p02, p03 (9 lines) - hint boards: the text ran over the pictures on about 18 of 26. The tour had opened the boards without their
  pictures. Each board has its own text box now (`BOARDS` in `tools/engine.py`), and scenes `board00`-`board25` load the pictures.
- [x] p11 0023 - encyclopedia, Gashadokuro: "above all the eyes" read as a position; now "especially his eyes".
- [x] p11 0027 - bath: "OK!" in wide Japanese letters beside "Quit"; redrawn like the other buttons (`spr020`).
- [x] p01 0094 - "Save your completed game data?" came after every chapter and read as the end of the game; now "Save your progress?".
- [x] q07 0026 - shop sign "Kumo's Gift Shop" made the island a person; the sign says みやげ くものや, now "Kumonoya Gifts".
- [x] visual QA - hint boards 04 and 18: a line touched the frame; one reworded, one box moved.

## Not a bug of the patch

- [x] q04, q06, q07 - no clear-time screen after a boss: the game shows those notices only once record times are unlocked (flag 1FB, `warp.lua`).
- [x] q05 0080-0084 - after the staff roll the game starts over with the opening: the Japanese ROM does the same (`work/qa/cr_jp`).

- [x] p01 0094 - scraps of colour above the save question: the Japanese ROM shows them too (`work/qa/al_jp`).
- [x] p01 0033, p03 0058, q05 0012 - Kitaro dies again right after he is put back: the warped starts had no "most hearts" value, which a new
  game sets (`docs/re/scripts.md`). The real new game (p12) went on normally after a defeat. `warp.lua` and `cheat.lua` set it now.
- [x] p02 0066, q07 0019-0022 - garbage or a black screen in the scene after a boss win: the old cheat jumped to the victory script with the boss
  still loaded; the Japanese ROM did the same. `cheat.lua` now fills the boss's damage instead, and the game goes on cleanly
  (`work/qa/hw_*`; the last boss runs into the credits).
- [x] p04 0004-0018 - chapter 1's talk after chapter 4's, then a black screen: a start with only one story flag. Starts `story01`-`story10` have all.
- [x] q04 0005 - the wrong alley talk after the house talk: `story04` had one flag too many; corrected.
- [x] p04 0007 - Neko Musume's small sprite in wrong colours: the Japanese ROM does the same when the two house talks follow each other,
  which the story never does.
- [x] p11 0022 - the OK stamp touches the last letter of a long name: it is a stamp, placed by the game, and the name stays readable.
