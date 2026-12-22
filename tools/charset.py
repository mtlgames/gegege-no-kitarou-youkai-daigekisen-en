"""Text codes: a code is the glyph's cell number in the 16px fonts (font.pak 1, 7, 9). Read from zoomed cell sheets.

SMALL: the 8x16 font (font.pak 3) shares cells 000-105 and has its own kanji from 106.
"""
BASE = (
    "　0123456789/%:’”"
    "・,.!?()+-=ー~…『』±"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
    "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽぁぃぅぇぉっゃゅょゎ"
    "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
    "ヴガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポァィゥェォッャュョヮ"
    "゛゜、。♥♪★&#※$→←↑↓"
)
KANJI = (
    "一右雨円王音火花貝学" "気九休金玉空犬見下月口校五左山三" "子糸四七車手出小耳字十女上人水生"
    "正青夕石赤川千先早草足村大男竹虫" "中町天田土二日入年白八百文本名木" "目立力森林六引羽雲園遠黄夏科何家"
    "歌回会海絵画角活間外岩顔丸汽記帰"
    "弓京兄教強近牛魚計形原元言戸古工" "交行高公広光考谷黒国今午後語合才" "細作算止矢思市姉紙室社首秋週春書"
    "少色食心新親自寺時弱場数図西声星" "晴雪切船線前組走多太体弟台地池茶" "昼長鳥朝直通店点電刀東冬当答頭同"
    "道読内南配半馬売買麦番父風分聞米"
    "歩方北母毎妹万明鳴毛門夜野友用曜" "来楽里理話悪安暗医委育飲員院運泳" "駅央横屋温化荷開界階寒感漢館岸起"
    "期客究級宮急球去橋曲局業銀区苦君" "具係軽血決県研庫湖向幸港根号祭皿" "仕死使始指歯詩式島者写主守取酒州"
    "集拾終習宿暑所章昭消商勝植申身神"
    "真深進次事持実受重住意助乗豆世整" "昔全想相送息速族他対待炭短打第代" "題談着注柱丁調帳追庭定笛鉄転都投"
    "湯登等度動童農波霊箱畑発反坂板倍" "皮悲筆氷表品美鼻秒病負福服部物平" "辺勉牧味命面問役薬油由有遊予羊葉"
    "陽洋様落流旅両礼列練路緑和鬼郎妖" "怪魔眼街倉喪娘砂泣城○符"
)
CHARS = BASE + KANJI
SMALL = BASE + ""

assert len(BASE) == 0x106, hex(len(BASE))
assert len(CHARS) == 716 and len(set(CHARS)) == 716, (len(CHARS), [c for c in CHARS if CHARS.count(c) > 1])
CODE = {c: i for i, c in enumerate(CHARS)}
CODE[" "] = 0  # cell 0 is the only blank; decoding gives the ideographic space
CODE.update({"'": CODE["’"], '"': CODE["”"]})  # the English fonts draw these two straight
# cells the English build redraws; what the game's fonts lack goes behind their last cell
LATIN = {c: CODE.setdefault(c, 716 + i) for i, c in enumerate("*;<>@[]_—é^\\`{|}")}
LATIN.update({c: CODE[c] for c in map(chr, range(0x20, 0x7F)) if c in CODE})
