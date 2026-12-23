"""review.py batch mNN ..  |  review.py story CHAPTER ..  -- independent reviews by the review agent (docs/decisions.md D7), 4 at a time.

batch: pairs file of work/tl/mNN.tsv -> work/review/mNN.report.md. story: work/qa/story/chapters/CHAPTER.txt ->
work/qa/story/reports/CHAPTER.md. The agent cannot start programs, so brief, glossary, style and text go into the prompt.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SKILL  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
AGENT = "claude:claude-opus-5-6:high"


def run(job):
    kind, name = job
    if kind == "batch":
        text, out = ROOT / f"work/review/{name}.txt", ROOT / f"work/review/{name}.report.md"
        subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out", f"work/review/{name}.txt"],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        docs = ["docs/reviewer-brief.md"]
    else:
        text, out = ROOT / f"work/qa/story/chapters/{name}.txt", ROOT / f"work/qa/story/reports/{name}.md"
        docs = ["docs/story-reviewer-brief.md"]
    out.parent.mkdir(parents=True, exist_ok=True)
    docs += ["glossary.md", "docs/style-reference.md", "docs/synopsis.md"]
    parts = [f"===== {d} =====\n{(ROOT / d).read_text(encoding='utf-8')}" for d in docs]
    parts.append(f"===== {text.name} (the whole file; nothing else to read) =====\n{text.read_text(encoding='utf-8')}")
    prompt = "Follow the brief below. All inputs are in this prompt; use no tools.\n\n" + "\n\n".join(parts)
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT, "--out", str(out)],
                       cwd=ROOT, input=prompt.encode("utf-8"), capture_output=True)
    print(f"{name}: exit {r.returncode}" + (f" {r.stderr.decode(errors='replace')[-300:]}" if r.returncode else ""), flush=True)
    return r.returncode


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        sys.exit(any(list(pool.map(run, [(sys.argv[1], n) for n in sys.argv[2:]]))))
