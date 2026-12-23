# Skill gotchas
One line each: the skill file it belongs in, then the fact.

- `references/pipeline.md` §Checks: when the build adds the line breaks, `batches.py`'s `stub()` gets the raw `en` and can never fire. Give it the lines as drawn, and test it once with a greedy wrap (here `wrap_problems()`, `tests/test_engine.py`).
- `references/emulator-qa.md` (visual QA): `vqa.py` shows an EN|JP pair at half size when the pair is 900 px or wider; make sheets one column wide so it doubles them instead.
- `references/emulator-qa.md` §Debug tool: `scene_states.py regen` misses with `emu.py exit 3221225794` (0xC0000142) mean the Windows desktop is out of process room, not a broken scene: run it again with `--resume`.
