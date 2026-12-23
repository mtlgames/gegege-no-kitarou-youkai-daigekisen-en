# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/helvR12.bdf` | Adobe Helvetica 12, freedesktop.org `font/adobe-75dpi` (copied from the Donjara patch's repo) | Adobe/DEC permissive notice, `fonts/helvR12-COPYING.txt` | yes, with the notice in the release's docs | all English text, `font.pak` 1 and 9 (`tools/engine.py`) | f and a few others get a wider advance |
| `fonts/helvB12.bdf` | Adobe Helvetica Bold 12, same package | same notice | yes, with the notice | `font.pak` 7 (outlined) | 1 px outline added at build time |
| `fonts/Knewave-Regular.ttf` | Knewave, Google Fonts | SIL OFL 1.1, `fonts/knewave-OFL.txt` | yes, as drawn pixels | brush lettering in `tools/gfx.py`: name plates, cut-ins, house menu, title, victory banners | squeezed, outlined, coloured |
| `fonts/LilitaOne-Regular.ttf` | Lilita One, Google Fonts | SIL OFL 1.1, `fonts/lilitaone-OFL.txt` | yes, as drawn pixels | controls pages, bath results, encyclopedia seal | as above |
| `fonts/LiberationSans-Bold.ttf` | Liberation Fonts 2.x | SIL OFL 1.1, `fonts/LICENSE-Liberation.txt` | yes, as drawn pixels | copyright lines, signs | none |
| `fonts/LiberationSansNarrow-Bold.ttf` | Liberation Fonts 1.07.x | GPL-2.0 with Red Hat's font exception, `fonts/LICENSE-LiberationNarrow.txt` | yes, as drawn pixels | area names, map labels, signs | squeezed where a sign is short |
| `fonts/KaushanScript-Regular.ttf` | Kaushan Script, Google Fonts | SIL OFL 1.1, `fonts/kaushanscript-OFL.txt` | yes, as drawn pixels | opening and ending narration | none |
| `fonts/Tiny5-Regular.ttf` | Tiny5, github.com/Gissio/font_tiny5 | SIL OFL 1.1, `fonts/tiny5-OFL.txt` | yes, as drawn pixels | smallest labels: map buttons, jars, crates, flags | none |

Symbols (♥ ♪ → 『 』 and so on) are the game's own glyphs.
