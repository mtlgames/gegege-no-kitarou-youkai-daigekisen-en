# Skill gotchas
One line each: the skill file it belongs in, then the fact.

- `references/pipeline.md` §Checks: when the build adds the line breaks, `batches.py`'s `stub()` gets the raw `en` and can never fire. Give it the lines as drawn, and test it once with a greedy wrap (here `wrap_problems()`, `tests/test_engine.py`).
