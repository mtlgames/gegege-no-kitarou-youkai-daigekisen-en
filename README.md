# Gegege no Kitaro: Yokai Daigekisen English translation

Unofficial English fan translation of **Gegege no Kitaro: Yokai Daigekisen** (ゲゲゲの鬼太郎 妖怪大激戦; Nintendo DS,
Namco Bandai Games, 2008): the source text and tools that build the patch.

**Download:** the patch will be on the [Releases](../../releases) page once it is published. This repository holds no game
data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story, all dialogue, hint signs | Translated |
| Menus, Yokai Encyclopedia, bath, file screens, system messages | Translated |
| Graphics with text: name cards, banners, narration, area names, shop signs | Translated |
| Staff roll | Translated |
| Series logo on the title screen | Japanese: there is no official English version |
| Shouts and voice clips | Japanese audio, no subtitles |

Every scene was checked in the emulator (DeSmuME); nothing was tested on a real console. Current progress: `docs/status.md`.

## Apply the patch

Base ROM: `Gegege no Kitarou - Youkai Daigekisen (J)(Caravan).nds`, 33,554,432 bytes, CRC32 `B2CF403B`,
MD5 `ddb585832a3d0cb3ffb09408ee09efd3`, SHA-1 `cea4fb91529763f669ca2d01f872cd7e1cdc3762`.

Apply the `.xdelta` file with [Delta Patcher](https://www.romhacking.net/utilities/704/) or `xdelta3 -d -s original.nds
patch.xdelta patched.nds`, then start the game from power-on (old savestates show wrong text). The zip's README has the
numbers of the patched ROM.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English (added with the text extraction). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/gegege-no-kitarou-youkai-daigekisen-en
cd gegege-no-kitarou-youkai-daigekisen-en
# copy your dump to: rom/Gegege no Kitarou - Youkai Daigekisen (J)(Caravan).nds
#   (33,554,432 bytes, SHA-1 cea4fb91529763f669ca2d01f872cd7e1cdc3762; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/kitaro_daigekisen_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Bandai Namco's and is included only so
the translation can be checked against it. Gegege no Kitaro: Yokai Daigekisen is (c) its rights holders; this project is
not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
