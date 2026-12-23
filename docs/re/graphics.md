# Graphics text survey

Static sweep of every picture in the ROM (2026-12-23), read by eye on contact sheets: 89 backgrounds, 546 sprites including the
streamed frames, all `STGDATA`, `OYAJIBATH` and `CUTINDATA` tilesets. Render again: `pak.py`, then `nitro.py bg|spr OUT`, `stage.py OUT`, `contact.py`.

State: `done` = redrawn in English by `tools/gfx.py` (run it alone for before and after pictures in `work/gfx/out`), `keep` = stays,
with the reason, `todo` = still to redraw (`tests/test_recon.py` fails on one). `tools/gfxcover.py`
names the tour scenes that load each row (`tools/debug/scenes.tsv`) and fails on a row no scene loads, unless it says "never loaded".
The game never loads bg004, bg005 and spr005: the scenes `pic_*` put them in the place of another picture.

## Formats (verified: they render)

- `bgNNN` = row of the background table, `sprNNN` = row of the sprite table (`archives.md`). NITRO files: NCGR tiles, NCLR palette, NSCR map, NCER cells, NANR animation.
- Some sprites load each frame's tiles into one VRAM slot (a move table in the NCER): edit the tiles in the NCGR, not the cell.
- `STGNNN` = `STGDATA` tileset NNN + map NNN+1. Tileset: `u32` tiles, 8 bytes, 256 BGR555 colours, tiles, 1 byte per tile (none when 8bpp).
  Map: `u16 w, u16 h`, NITRO map entries. Tiles are shared inside a map: a wider sign needs new tiles (1024 at most).

## Backgrounds

| Id | Japanese | Scene | State |
|---|---|---|---|
| bg001 | ゲゲゲの鬼太郎 (logo) | title | keep: the Japanese logo, no official English one found (D5) |
| bg086 | 妖怪大激戦, © 水木プロ・フジテレビ・東映アニメーション © 2008 NBGI | title | done |
| bg036 | the same copyright line | boot | done |
| bg037 | ゲゲゲの鬼太郎 under the 40th anniversary logo | boot | keep, as bg001 |
| bg004 | 鬼太郎の移動 / 下入力で「しゃがむ」 / 髪の毛針（左右のみ） / リモコンげた（5方向に発射可） | controls 1 | done |
| bg005 | ジャンプ（2段ジャンプ可能） / 空中でⒶ パラシュート（再入力で閉じる） / 空中で下入力（急降下キック） | controls 2 | done |
| bg006 | 古今東西妖怪大図鑑～もくじ～ / ならび | encyclopedia index | done |
| bg056 | 古今図鑑 (seal) | encyclopedia cover | done |
| bg019 | 妖怪横丁 (gate) | area picture | done |
| bg029 | こんにちは、人間のみなさん / ゲゲゲの鬼太郎です | intro | done |
| bg030 | 妖怪の世界も人間の世界と / 同じように、妖怪同士 / 仲がいいとは、かぎりません | intro | done |
| bg031 | 今回は、ある妖怪の / 企みによって起こった / 大事件の話です / あっ、人間には関係ないなんて / 思わないで下さい | intro | done |
| bg032 | 今回は、君にもいっしょに / 戦ってもらいますよ… | intro | done |
| bg047 | こんにちは、人間のみなさん / ゲゲゲの鬼太郎です / どうやら、妖怪の世界は / 平和を取り戻したようですね | ending | done |
| bg048 | とりあえず、人間の君に / お礼を言わなければいけませんね | ending | done |
| bg049 | でも、妖怪の世界は / 人間に見える世界だけじゃ / ないんですよ… | ending | done |
| bg050 | そう…君の知らない世界で / よからぬことを企む奴らも / いるんですよ… | ending | done |
| bg084 | 鬼太郎 勝利 | boss cleared | done |
| bg085 | 鬼太郎 天晴 | cleared, better result | done |
| bg033, bg034, bg035 | none (BANDAI, BEC, BANDAI NAMCO Games) | boot | keep: Latin |

## Bath minigame (`OYAJIBATH`, compressed)

Never shown: ARM9 has no path to `OYAJIBATH.PAK` or `CUTINDATA.PAK` (every other archive's is there), and the bath played to
its end goes back to the house without a result. The redraws were only checked as pictures.

| Id | Japanese | State |
|---|---|---|
| 4 + map 5 | せいこう | done |
| 6 + map 7 | しっぱい | done |

## Menu and HUD sprites

| Id | Japanese | State |
|---|---|---|
| spr004 | kanji digits 〇一二三四五六七八九 / | done |
| spr005 | ゲゲゲの森, オフィス街, 九鬼島 (くきじま), 倉庫街, 遊園地 with furigana, two colours each. The messages write the island 九喪島 / くもじま and the road signs くも島: one English name for all | done |
| spr010 | L ばんごう, R なまえ (2 states each); two sets of kanji digits 一-九〇 | done |
| spr018 | でかける, セーブする, ここんとうざいようかいだいずかん, 鬼太郎パワーアップ, ゲームをやめる; small tabs でかける, きろく, ココンをみる, ちゃわんぶろ, ゲームをやめる | done |
| spr019 | labels of the travel map (scene `house_map`), 96 x 32, below the wire animations: ゲゲゲの森, 倉庫街, 九喪島, 市街地, 遊園地, 魔の倉庫街, 魔の九喪島, 魔の市街地, 魔の遊園地, 魔眼城 (まがんじょう), ボスラッシュ, ノンストップ, most with furigana, four colours each | done |
| spr020 | やめる, まぜる, まぜない (4 states each; OK! is Latin) | done |
| spr023 | きろくを読む, きろくを消す, はい セーブします, いいえ セーブしません, はい 消します, いいえ 消しません, さいごのファイルを消す, やっぱり消さない, はい タイトルへ, いいえ ゲームをつづける (4 states each) | done |
| spr028 | こんかいのクリアタイム | done |
| spr029 | ベストクリアタイム | done |
| spr045 | X エリアマップ, X リンクマップ (2 states each) | done |
| spr289 | 完 (red seal) | done |
| spr545 | なにかボタンを押すのじゃ | done |
| spr379 | イェス, ダディ! (balloons, streamed) | done |
| spr380 | イェス, おとっつぁん! (balloons, streamed) | done |
| spr395, 401, 404, 424, 427, 428 | 仮 (placeholder drink icons) | keep: placeholders, never loaded (no row of the ingredient table `0206D22C` has them) |
| spr190 | wooden sign, scribble | keep: not readable |
| spr161, 180 and others | 金 on Konaki Jiji's bib | keep: character design |

## Cut-in names (streamed, some sliding in as cut pieces of the same word)

| Id | Japanese | State |
|---|---|---|
| spr057 | 鬼太郎, 目玉おやじ | done |
| spr058 | ネコ娘 | done |
| spr059 | ねずみ男 | done |
| spr060 | 子泣きじじい, 一反もめん | done |
| spr061 | ぬりかべ | done |
| spr062 | 砂かけばばあ | done |

## Name plates (encyclopedia; brush lettering 144 x 64, small furigana above) - all done

The names in kana are in MSG 3: spell the plate as the text does. Look-alike kanji were read by eye: check against MSG 3 when drawing.

| Id | Japanese |
|---|---|
| spr192-199 | 姥火, 海座頭, 狼男, おどろおどろ, おりたたみ入道, 陰摩羅鬼, ガイコツガラス, かまいたち |
| spr200-207 | キジムナー, 旧鼠, 海月の火玉, さざえ鬼, 蛇骨婆, 朱の盆, たんたん坊, 天火 |
| spr208-215 | 百々目鬼, ドラキュラ, ぬっぺっぽう, のっぺらぼう, 半魚人, 風の神, 二口女, 魔女 |
| spr216-223 | 百々爺, 夜叉, 雪女, 雷獣, 雷の神, 天邪鬼, 手の目, 吹き消し婆 |
| spr224-231 | ラクシャサ, 見上げ入道, 謎の妖怪, ぶるぶる, 蟹坊主, いやみ, 釜鳴り, 黒坊主 |
| spr232-239 | こうもりねこ, ゴーゴン, 死神, だるま, のびあがり, 船幽霊, ベリアル, ポルターガイスト |
| spr240-247 | まくら返し, 輪入道, 以津真天, 吸血鬼エリート, 邪魅, 水虎, 双頭のミイラ, チー |
| spr248-255 | 沼御前, フランケン, 雪入道, がしゃどくろ, 牛鬼, ぬらりひょん, 大百足, バックベアード |
| spr256-263 | バックベアード, 鬼太郎, 目玉おやじ, ネコ娘, ねずみ男, 砂かけばばあ, 子泣きじじい, 一反もめん |
| spr264-271 | ぬりかべ, 油すまし, 大化けガラス, 傘化け, かわうそ, 座敷童子, 呼子, ろくろ首 |

## Stage signs (`STGDATA`, compressed)

| Id | Japanese | State |
|---|---|---|
| STG016 | もめんや (shop board, yokai village) | done |
| STG018 | もめんや (board, cloth, small banner), すましや (gourd sign), 酒 (curtain), 油 (jar), みそ (crates), 世界百名砂 (banner), すな (jars), 洗い張り… (light-blue banner by もめんや, found by the visual QA) | done |
| STG164, 194, 224, 254 | ← くも島海岸 (road sign; 224 and 254 are the dark version) | done |
| STG200, 260 | みやげ くものや (shop board, seen far) | done |
| STG202, 262 | みやげ くものや, ひもの, さざえ (flags) | done |
| STG392, 458 | 世界魔境展 (hall sign) | done |
| STG084, 088, 132, 136, 286, 298, 368, 434, 602 and other city maps | shop boards and posters | keep: scribble, not readable at pixel level |

The dark-world pairs (260, 262, 458) were found by searching all tilesets for the same tile shapes, so a redraw must go into each.
`STGDATA` 660-702 hold no pictures; 703 is a tileset without a map.

## Not graphics, kept in mind

- Voice clips (`sound_kitaro.sdat`) are not transcribed: phase 2 lists the voiced lines that have no text on screen.
- 3D models or video: none, no other file types in the ROM.
