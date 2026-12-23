# Gegege no Kitaro: Yokai Daigekisen (NDS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 build.py`        -> build/kitaro_daigekisen_en.nds (checks the dump against `rom.sha1` first)
- Extract:  `python -X utf8 tools/extract.py`  -> script/*.json (keeps every `en`; format: `docs/re/text.md`)
- Marker:   `python -X utf8 build.py --marker` -> build/marker.nds, every string shows its id
- Tour:     `python -X utf8 tools/tour.py talk` (every dialogue page against its expected pixels), `tools/tour.py scenes` (which string shows in which box); `--rom build/kitaro_daigekisen_en.nds` for the English build; run in the background
- Visual QA: `tools/tour.py talk` and `scenes --every 50` on the English build, `scenes --every 50 --rom jp`, then `tools/tour.py sheets` -> `work/qa/sheets`, logs in `work/qa/cover`; `tools/gfxcover.py` (which scene loads each picture), `tools/skill.py textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv`; then `qa_gate.py` and `vqa.py` with `docs/visual-qa-brief.md` (skill, §Visual QA). `tour.py scenes NAME ..` runs single scenes
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Graphics: `python -X utf8 tools/gfx.py [bg086 ..]` -> work/gfx/out, before and after pictures; `build.py` puts them into the ROM
- Fixes:    `python -X utf8 tools/fixes.py FILE --since none` (lines `NN:NNN English`) checks box fit and glossary, then writes `script/`
- Find:     `python -X utf8 tools/grepmsg.py REGEX ..` -> script strings by id, Japanese or English
- Review:   `python -X utf8 tools/review.py batch mNN ..` or `story CHAPTER ..` (review agent; run in the background)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kitaro_daigekisen_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kitaro_daigekisen_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='win125'" --frames 2000 --sheet` (scene names: `tools/debug/scenes.tsv`; options, steps, many scenes at once: top of `warp.lua`); never ask the user to play to a scene
- Strings:  same with `--var VIEW=5` (MSG.PAK entry; `FROM`, `TO`) instead of `SCENE`: shows every string in the game's own dialogue box
- States:   `python -X utf8 "$(python tools/skill.py)/scripts/scene_states.py" regen tools/debug/scenes.tsv --rom build/kitaro_daigekisen_en.nds --warp tools/debug/warp.lua --out work/states --jobs 4` (all scenes from cold boots, proof shots in `work/states/*.png`; run in the background; `--resume` goes on where a killed run stopped)
- Release:  `python -X utf8 tools/release.py --version X.Y` (added in phase 9; patch + verify; never publish without the user)

## Paths
- Original ROM: `rom/Gegege no Kitarou - Youkai Daigekisen (J)(Caravan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (qa-5, gitignored; version and URL in its `SOURCE.txt`; refetch: `fetch_emu.py desmume --version qa-5`). Savestates: `work/states/`.
- Text: `script/` (from phase 4). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>`, never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`); reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- Emulator slots are shared with other repos on this machine: `emu.py` waits for a free one. Don't raise `EMU_SLOTS` or stop other repos' emulators; run emulator jobs in the background.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
