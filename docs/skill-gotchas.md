# Skill gotchas
One line each: the skill file it belongs in, then the fact.

- Template `tools/clean.py`: `work/__pycache__` was listed twice, so `--yes` crashed on the second delete; fixed here (skip paths already picked).
- `references/pipeline.md` §Publish: `gh release create` right after the switch to public got a 404 on the asset upload and left an empty draft; `gh release upload`, then `gh release edit --draft=false`, finished it.
- `references/pipeline.md` §Checks: when the build adds the line breaks, `batches.py`'s `stub()` gets the raw `en` and can never fire. Give it the lines as drawn, and test it once with a greedy wrap (here `wrap_problems()`, `tests/test_engine.py`).
- `references/emulator-qa.md` (visual QA): `vqa.py` shows an EN|JP pair at half size when the pair is 900 px or wider; make sheets one column wide so it doubles them instead.
- `references/emulator-qa.md` §Debug tool: `scene_states.py regen` misses with `emu.py exit 3221225794` (0xC0000142) mean the Windows desktop is out of process room, not a broken scene: run it again with `--resume`.
