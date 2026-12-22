# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract: next, not started. Phase 3 (identity build) passed 2026-12-23: the unedited build equals the dump byte for byte.
- **Done:** phase 0 (setup). Phase 1: archives, compression, fonts, messages, scripts and graphics are decoded with tools in `tools/`, notes in `docs/re/` (index: `docs/re/README.md`), survey of all Japanese graphics in `docs/re/graphics.md`. Phase 2: `tools/debug/warp.lua` starts any place in `tools/debug/scenes.tsv` from a cold boot and has a string viewer (commands: `AGENTS.md`). Phase 3: `build.py` unpacks and repacks the 14 archives, ARM9 and the file system; `build(edits)` takes new unpacked bytes per archive entry (`tests/test_identity.py`: no edits = the dump; an edit changes only its own entry).
- **Next:** phase 4 (extract to `script/`, round-trip test, coverage of the text ranges). Start from `docs/re/text.md` and `tools/msg.py`.
- **For later phases:**
  - The phase 2 check uses `--resume`: it skips scenes whose state is newer than the built ROM. `build.py` leaves the file alone when nothing changed. After a changed build it runs all of them again (about 25 minutes when other repos hold most emulator slots). `win*` scenes stop at the first victory line; an English build may need more frames.
  - The string viewer was compared with the decoded text for entries 14, 19 and 22 only. Strings made for other screens (menus, lists) show in the dialogue box, not in their own layout.
  - No save editor: the game has no typed names or money, and the warp sets flags directly. `work/saves/house.dsv` (not in git: the hook refuses saves) is a save the game wrote, with everything unlocked; to remake it, run scene `house_saved` for 700 frames and copy the `.dsv` from its `--out` folder.
  - The game has a proportional text mode that is switched off; 5 patched instructions turn it on (`docs/re/text.md`, proven in the emulator on the file select screen).
  - Seen on screen and easy to miss: the opening and ending narrations (`opening`, `closing`: pictures bg029-032 and bg047-050), the red victory banner over every big boss (`win125`; bg085 is a second banner, "天晴", whose trigger is not known), speech bubbles in the victory pose, clear times with small headings (`notice_stage`), the bath screens (`house_bath*`).
  - The staff roll runs from frame 600 to 7800 in `credits1`; `scenes.tsv` stops it early, so give `--frames 8000` to see all pages.
- **Open bugs:** none.
- **Not verified:** the graphics survey comes from the ROM's pictures, not from playing: which scene shows each picture is a guess until the marker tour (phase 5). Voice clips were not listened to. Keyboard input in the DeSmuME GUI (`tools/desmume/desmume-qa/DeSmuME.exe`) is not tested, because injected test keys never reached any window on this desktop in an earlier project; scripted input works. The dump's SHA-1 was not compared with No-Intro (the file name is a scene release's). Boss victories are reached by a script jump, not by winning. Boss rush and non-stop are only started, not played to their end.
- **Waiting on the user (nothing blocks):**
  - Names: Medama Oyaji and Nezumi Otoko, as in your other Kitaro patches, or "Daddy Eyeball" and "Ratman", as Crunchyroll's subtitles reportedly have them? Going with yours (D8).
  - When convenient, open that DeSmuME GUI, load the ROM and check that the keys respond (needed only for playing by hand).
