# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: next, not started. Phase 1 (research and recon) passed 2026-12-23. `build.py` still copies the dump unchanged.
- **Done:** phase 0 (setup). Phase 1: archives, compression, fonts, messages, scripts and graphics are decoded with tools in `tools/`, notes in `docs/re/` (index: `docs/re/README.md`), survey of all Japanese graphics in `docs/re/graphics.md`.
- **Next:** phase 2. Start with the game's own debug menu in script 140: change one jump and hold R (`docs/re/scripts.md`, read in the script but not run yet). It lists every stage and boss number. Then `tools/debug/warp.lua`, `tools/debug/scenes.tsv` and the string viewer. The area table and stage links in ARM9 are in `docs/re/text.md` and `scripts.md`.
- **For later phases:** the game has a proportional text mode that is switched off; 5 patched instructions turn it on (`docs/re/text.md`, proven in the emulator on the file select screen). All 14 archives already rebuild byte for byte (`tests/test_pak.py`), which is most of phase 3.
- **Open bugs:** none.
- **Not verified:** the graphics survey comes from the ROM's pictures, not from playing: which scene shows each picture is a guess until the marker tour (phase 5). Voice clips were not listened to. Keyboard input in the DeSmuME GUI (`tools/desmume/desmume-qa/DeSmuME.exe`) is not tested, because injected test keys never reached any window on this desktop in an earlier project; scripted input works. The dump's SHA-1 was not compared with No-Intro (the file name is a scene release's).
- **Waiting on the user (nothing blocks):**
  - Names: Medama Oyaji and Nezumi Otoko, as in your other Kitaro patches, or "Daddy Eyeball" and "Ratman", as Crunchyroll's subtitles reportedly have them? Going with yours (D8).
  - When convenient, open that DeSmuME GUI, load the ROM and check that the keys respond (needed only for playing by hand).
