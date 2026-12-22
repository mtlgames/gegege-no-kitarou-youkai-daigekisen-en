# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: next, not started. Phase 0 (setup) passed 2026-12-23. `build.py` still copies the dump unchanged.
- **Done:** hooks and guard (in-session canary blocked), `tools/check.py`, `build.py`, DeSmuME QA fork qa-5 with `emu.py --selfcheck` ok on the original dump, xdelta3, boot route to the file select screen, decisions and glossary rulings, header and PAK archive layout (`docs/re/README.md`).
- **Next:** phase 1: earlier patches and docs, `MSG.PAK` / `SCRIPT_DATA.PAK` / `font.pak` formats, text encoding, pointers, control codes, the unknown compression in 4 PAKs, ARM9 strings, graphics-text survey. Two quick web searches found no earlier English patch, which doesn't rule one out. Nintendo's page for the game (story and cast text): https://www.nintendo.co.jp/ds/software/cggj/index.html
- **Open bugs:** none.
- **Not verified:** keyboard input in the DeSmuME GUI (`tools/desmume/desmume-qa/DeSmuME.exe`): not tested, because injected test keys never reached any window on this desktop in an earlier project. Scripted input works. The dump's SHA-1 was not compared with No-Intro (the file name is a scene release's).
- **Waiting on the user:** when convenient, open that DeSmuME GUI, load the ROM and check that the keys respond (needed only for playing by hand).
