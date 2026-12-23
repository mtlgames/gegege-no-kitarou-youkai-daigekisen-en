# Visual-QA reviewer brief - Gegege no Kitaro: Yokai Daigekisen (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- the title logo ゲゲゲの鬼太郎 (D9), 金 on Konaki Jiji's bib, and shop boards and posters in the city that are scribble in the original too;
- the pressed words YOKAI ENCYCLO-PEDIA behind the text of the lower screen (古今図鑑 in the original), and the page art over their hyphen;
- the red victory banner over the whole upper screen, and fireballs, flames or fading in front of a menu;
- the travel map: labels at the sides show only their edge until one of them is picked;
- the encyclopedia lists the same name several times (Neko Musume 5, Medama Oyaji 2, Backbeard 2): one page per costume or form;
- encyclopedia pages while playing (`rooms_`, fights): the plate of the yokai just met, drawn or wiped away by a moving paw;
- `talk_` sheets come from the string viewer: every line in the same scene, whoever speaks. Judge the text and the box, not the portraits;
- `pic_` sheets put an unused picture in another one's place: judge the picture only;
- the page arrow at the bottom middle of the dialogue box: the game's own fixed spot, one pixel row under the tails of g and y
  (measured); an issue only if part of a letter is hidden;
- the encyclopedia's opened entries are on the `book_pages_` sheets: a list-only sheet is not "detail view not toured";
- the two small ornaments at the ends of the YOKAI ALLEY arch, unreadable scribble in the original too;
- `pic_bg004`, `pic_bg005`: the darker shapes in the green are hills, in the original too;
- "Hours played: 0, minutes: 0" (a new save) and clear times of 00:00:00.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
