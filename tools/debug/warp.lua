-- Debug warp and string viewer. From a cold boot it makes the boot script (SCRIPT_DATA 140) run any scene script, the
-- way the game's own leftover debug menu does (docs/re/scripts.md): it writes a few script words over that unused menu
-- in RAM, then points the script there. Flags are set with the game's own script opcode.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='s000'" --frames 900 --sheet
--   options, each --var NAME=..:
--     GOD=1         hearts stay full
--     TASKS=1       log the running tasks (function=state) and scene (script/offset) whenever they change: how a new scene's proof is found
--     STEPS='..'    run these steps instead of the scene's own (format: at SCENES)
--     BATCH='scene|steps|frames;..'  many scenes in one emulator, each from a savestate taken just before the warp
--                   (empty steps = the scene's own); shoots <n>_<scene>_<frame>.png every EVERY frames (default 60).
--                   For looking around; scene_states.py proves each scene from its own cold boot
--     VIEW=5        string viewer: shows MSG.PAK entry 5 in the game's dialogue box, strings FROM to TO (default all),
--                   logs "TEXT <entry><string> page n" (hex id) and shoots view_<entry>_<string>_<page>.png; no SCENE
--   scene_states.py passes SCENE_FLAG/SCENE_VAL from tools/debug/scenes.tsv. The proof is one of
--     4C=N          scene script N ran its own header and is still running (4C = field of the game state)
--     50=N          the scene script is still running and has been at offset N to N + FF (which branch of it played)
--     A4=N          story flag N is set (the flags start at +A4 in the save data)
--     20XXXXX=N     a task with that update function runs, in state N (its field +0x20 or +0x24; TASKS logs both)
--   and the scene's steps must all be done.
-- Lua 5.1 (DeSmuME): no bit operators.

local rd, wr = memory.readdword, memory.writedword
local ENGINE = 0x02185EB4   -- +4 current script task, +0x10 loaded messages, +0x18 text window task id, +0x28 game state
local SAVE = 0x02082CA4     -- pointer to the save data
local TASKS_HEAD = 0x0208CE00
local HERO = 0x02186A28     -- Kitaro's position: x, y, pixels x 0x1000 (0208E548 and 02177DC0 are copies)
local BASE, PC, WAIT, CHILD, VARS = 0x4C, 0x50, 0x58, 0x2C, 0x8C  -- script task fields
local MENU = 0x4B0          -- the debug menu inside script 140
local NONE = 0xFFFFFFFF

local function ram(p) return p >= 0x02000000 and p < 0x02400000 end

local function each_task(fn)  -- fn(task) until it returns true
  local t = rd(TASKS_HEAD + 8)
  for _ = 1, 400 do
    if not ram(t) then return end
    local nxt = rd(t + 8)
    if nxt == 0 then return end
    if fn(t) then return t end
    t = nxt
  end
end
local function task_by_id(id) return each_task(function(t) return rd(t + 0x14) == id end) end
local function task_in(f, state)  -- a task with update function f runs, in that state (nil: any)
  return each_task(function(t)
    return rd(t) == f and (not state or rd(t + 0x20) == state or rd(t + 0x24) == state)
  end) ~= nil
end

local function script_is(t, a, b)
  local s = rd(t + BASE)
  return ram(s) and rd(s) == a and rd(s + 4) == b
end
local boot  -- the task of script 140
local function find_boot()
  local t = rd(ENGINE + 4)
  if ram(t) and script_is(t, 0xA3, 0x44) then return t end
end
local function scene_task(num)  -- the child task that runs scene script num (nil: any), past its header
  local id, now = rd(boot + CHILD), rd(rd(ENGINE + 0x28) + 0x4C)
  local t = id ~= 0 and task_by_id(id)
  if t and script_is(t, 0x39, now) and rd(t + PC) >= 0x10 and now == (num or now) then return t end
end

local function flag(n)
  return math.floor(rd(rd(SAVE) + 0xA4 + 4 * math.floor(n / 32)) / 2 ^ (n % 32)) % 2 == 1
end
local function set_life(n) wr(rd(ENGINE + 0x28) + 0x3C, n) end

local function all_yokai()  -- open every encyclopedia page: the count of each yokai met
  local s = rd(SAVE)
  for i = 0, 126 do memory.writeword(s + 0x1A0 + 2 * i, 99) end
end

-- num: scene script; at: offset in the boot script to go to instead of a scene; area: 0-9 (default: leave it);
-- flags: story flags; init: runs at the warp; keys: steps:
--   "@20XXXXX=N" wait for that task state, hex ("@20XXXXX": any)    "@scene" wait until the scene script runs
--   "@flag=5E5" wait until that story flag is set
--   "90" wait frames  "a", "t128,96" press    "!4D0" jump the scene script to that offset    "life=1" set the life left
--   "mash=36EC" press A until the scene script is at that offset (to +FF)    "*218BCDC=80000" write that word to RAM
local ALL = { 0x1FF }  -- game cleared: the bath in the house menu
for f = 0x17C, 0x1AD do ALL[#ALL + 1] = f end  -- every area, boss rush and non-stop included
for f = 0x226, 0x24B do ALL[#ALL + 1] = f end  -- the bath's ingredients (table 0206D22C)
local HOUSE = 0x2B0  -- script 140: the menu of Kitaro's house
local READY = "@204F578=191 "  -- the house menu takes keys
local SCENES = {
  title = { at = 0x74, keys = "700 start 200" },  -- the press ends the animation before it
  file_new = { at = 0x74, keys = "700 start 200 start 200" },
  file_mark = { at = 0x74, keys = "700 start 200 start 200 a 200" },
  file_made = { at = 0x74, keys = "700 start 200 start 200 a 200 a 200" },
  -- the narrations (opcode 0x97), 2700 frames; A and Start did not skip them. Flag 1FD = opening, else 1FE = ending
  opening = { at = 0xEC, flags = { 0x1FD } },
  closing = { at = 0xB8, flags = { 0x1FE } },  -- 0xB8 clears 1FD first
  house_menu = { at = HOUSE },
  -- the notices after a stage, the boss rush and the non-stop run: 5DC-5DE ask for them, 1FB = record times shown
  notice_stage = { at = 0x214, flags = { 0x1FB, 0x5DC } },
  notice_rush = { at = 0x428, flags = { 0x1FB, 0x5EA, 0x5EB, 0x5DD } },
  notice_nonstop = { at = 0x428, flags = { 0x1FB, 0x5EA, 0x5EC, 0x5DE, 0x62A } },
  clear_save = { at = 0x214, flags = { 0x1FB, 0x5DC }, keys = "90 a 200 a 200" },  -- "save the clear data?", after the times
  -- the staff roll starts inside each ending; page 2 sets flag 5F4
  credits1 = { num = 137, flags = { 0x200 }, keys = "@scene mash=2AAC" },
  credits2 = { num = 137, flags = { 0x200, 0x1BB }, keys = "@scene mash=2210" },
  pause = { num = 0,keys = "@scene 200 start 60" },
  pause_quit = { num = 0, keys = "@scene 200 start 60 down a 60" },
}
for name, keys in pairs({ full = "", map = "a 200", nonstop = "a 200 a 300", rush = "a 200 right a 300",
                          save = "down a 150", saved = "down a 150 up a 200", book = "down down a 150",
                          book_page = "down down a 150 a 100", book_name = "down down a 150 r 60",
                          bath = "down down down a 150", bath_item = "down down down a 150 a 100",
                          bath_soak = "down down down a 150 a 100 left a 200",
                          -- save, back to the title, start: the file screen with a file on it
                          file = "down a 150 up a 250 a 150 down down down a 150 up a 900 start 200 start 200",
                          quit = "down down down down a 150" }) do
  SCENES["house_" .. name] = { at = HOUSE, flags = ALL, init = all_yokai, keys = READY .. keys }
end
SCENES.file_saved, SCENES.house_file = SCENES.house_file, nil
for i = 0, 139 do SCENES[string.format("s%03d", i)] = { num = i } end
-- The rooms in their area (row of the table at 02083BCC): the lower screen then shows its name and map
for i, r in ipairs({ { 0, 4 }, { 51, 61 }, { 29, 39 }, { 9, 18 }, { 73, 86 }, { 62, 72 }, { 40, 50 }, { 19, 28 }, { 87, 100 },
                     { 101, 110 } }) do
  for n = r[1], r[2] do SCENES[string.format("s%03d", n)].area = i - 1 end
end
-- Script 137, the house: which part plays depends on one flag each. ending1 and ending2: guess, by their length and flags.
for name, f in pairs({ ch1 = {}, ch2 = { 0x190 }, ch3 = { 0x1A2 }, ch4 = { 0x1AC }, ch5 = { 0x1B6 }, ch6 = { 0x1C4 },
                       ch7 = { 0x1CA }, ch8 = { 0x1DC }, ending1 = { 0x200 }, ending2 = { 0x200, 0x1BB }, epilogue = { 0x61F } }) do
  SCENES[name] = { num = 137, flags = f }
end
-- Script 139, the yokai alley (Yokai Yokocho): the same way (its last branch only leaves again)
for name, f in pairs({ alley1 = {}, alley2 = { 0x19A }, alley3 = { 0x1AD }, alley4 = { 0x1C3 } }) do
  SCENES[name] = { num = 139, flags = f }
end
-- story01-story10: the talk before each area, with every flag the story has set by then, so the game goes on from it as in a
-- real playthrough (ch* and alley* set one flag: enough for the talk, but the next one is then chapter 1's again).
-- Each row: script of the talk, then what the area before it and its talks leave set
local done = {}
for i, s in ipairs({ { 137 }, { 139, 0x190, 0x17C, 0x196, 0x15F }, { 137, 0x19A, 0x17D, 0x19D, 0x160 },
                     { 137, 0x1A2, 0x17E, 0x1A7, 0x161 }, { 137, 0x1AC, 0x1AD, 0x17F, 0x1B0, 0x162 },
                     { 137, 0x1B6, 0x180, 0x1BB, 0x163 }, { 137, 0x1C4, 0x1C3, 0x181, 0x164 },
                     { 139, 0x1CA, 0x182, 0x165 }, { 137, 0x1D2, 0x183, 0x166 }, { 137, 0x1DC, 0x184, 0x167 } }) do
  for k = 2, #s do done[#done + 1] = s[k] end
  SCENES[string.format("story%02d", i)] = { num = s[1], flags = { unpack(done) } }
end
-- Bosses beaten: jump to the target their script gives opcode 0x67, from the fight: the flag "intro seen" (0x14-0x1B
-- for the mid-bosses, 0x46) skips the talk before it, and a jump out of that talk hangs
local SEEN = { 0x46 }
for f = 0x14, 0x1B do SEEN[#SEEN + 1] = f end
local FIGHT = "@scene @flag=5E5 60"  -- the boss scripts set 5E5 when the walk-in is over and the fight starts
for num, at in pairs({ [111] = 0x184, [112] = 0x184, [113] = 0x184, [114] = 0x184, [115] = 0x4D0, [116] = 0x184,
                       [117] = 0x184, [118] = 0x184, [119] = 0x184, [121] = 0x260, [122] = 0x260, [123] = 0x2F0,
                       [124] = 0x260, [125] = 0x32C, [126] = 0x524, [127] = 0x374, [128] = 0x3C0, [133] = 0x260,
                       [134] = 0x294 }) do
  local fight = num == 134 and "@scene mash=9EC 60" or FIGHT  -- 134 has no such flag: press A through its talk
  SCENES[string.format("fight%03d", num)] = { num = num, flags = SEEN, keys = fight }
  SCENES[string.format("win%03d", num)] = { num = num, flags = SEEN, keys = fight .. string.format(" !%X", at) }
end
-- Tutorial boards, in the order of MSG 22: { scene, offset where its script draws the text }. The block of each sign starts
-- 0x3C before: it loads the parchment with its pictures, which the text must leave free
for i, b in ipairs({ { 0, 0x554 }, { 3, 0x7B8 }, { 3, 0x888 }, { 1, 0x7A8 }, { 1, 0x878 }, { 1, 0x6D8 }, { 1, 0x948 }, { 1, 0xA18 },
                     { 2, 0x544 }, { 51, 0xBDC }, { 52, 0x3E8 }, { 55, 0x888 }, { 56, 0xA60 }, { 56, 0xB30 }, { 56, 0xC00 },
                     { 29, 0xF40 }, { 29, 0x1010 }, { 29, 0x10E0 }, { 29, 0x11B0 }, { 29, 0x1280 }, { 32, 0x1010 }, { 32, 0x10E0 },
                     { 33, 0xE7C }, { 34, 0xCB0 }, { 53, 0x5C0 }, { 73, 0x1050 } }) do
  SCENES[string.format("board%02d", i - 1)] = { num = b[1], keys = string.format("@scene 100 !%X", b[2] - 0x3C) }
end
SCENES.pause_fight = { num = 125, flags = SEEN, keys = FIGHT .. " 150 start 60" }
SCENES.lost = { num = 125, flags = SEEN, keys = FIGHT .. " life=1" }  -- the first hit ends it: the talk after a defeat

-- Phase 8: every screen with text that the scenes above leave out
local function rep(s, n) return string.rep(" " .. s, n) end
local function menu(name, keys) SCENES[name] = { at = HOUSE, flags = ALL, init = all_yokai, keys = READY .. keys } end
menu("book_pages", "down down a 150 a 100" .. rep("r 28", 85))  -- 86 pages, one every 50 frames
SCENES.book_new = { at = HOUSE, keys = READY .. "down down a 150 r 60" }  -- a new game: every yokai but Kitaro is still dashes
menu("book_list", "down down a 150" .. rep("right 28", 11))
menu("bath_all", "down down down a 150" .. rep("right 28", 9) .. " down 28" .. rep("left 28", 9))
local FILE = "down a 150 up a 250 a 150 down down down a 150 up a 900 start 200 start 200 "  -- the file screen, with one file
menu("file_load", FILE .. "a 100 a 100 a 100")
menu("file_erase", FILE .. "down 60 a 100 a 100 up 40 a 200 up 40 a 200 up 40 a")  -- asks three times: it is the last file
menu("file_empty", FILE .. "a 100 right 60 a 150")
SCENES.file_record = { at = 0x74, keys = SCENES.file_made.keys .. " a 300 a 300 a 300" }  -- a new file, saved
-- The three files in RAM are 0xA4 bytes each from 0218BCDC: s16 number (-1 = none), s16 state (8 = damaged)
local DAMAGE = rep("*218BCDC=80000 *218BD80=80000 2", 90)  -- the game keeps reading the real files back
SCENES.file_damaged = { at = 0x74, keys = "700 start 200 start" .. DAMAGE .. " a" .. DAMAGE }
SCENES.file_damaged1 = { at = 0x74, keys = SCENES.file_damaged.keys:gsub(" %*218BD80=80000", "") }
-- The card fails: the test of each result becomes "movs ip, #1" (not equal)
SCENES.file_unread = { at = 0x74, keys = "700 start 200 *2066BF8=E3B0C001 start 200" }
SCENES.file_unsaved = { at = 0x74, keys = SCENES.file_made.keys .. " a 200 *2067270=E3B0C001 a 200" }
menu("bath_mix","down down down a 150 a 100 a 100 a 200 left 60")
menu("bath_unknown", "down down down a 150" .. rep("right 28", 9))
SCENES.bath_unknown.flags = { 0x1FF, 0x17C }  -- no ingredients found
menu("map_right","a 200 right 30" .. rep("right 30", 2) .. rep("up 30", 5))
menu("map_left", "a 200 left 60" .. rep("up 30", 5))
for i, n in ipairs({ 0, 51, 29, 9, 73, 62, 40, 19, 87, 101 }) do  -- the pause screen of each area: its map, then the links
  SCENES["area" .. i - 1] = { num = n, area = i - 1, keys = "@scene 200 start 80 x 60" }
end
for name, s in pairs({ kumo1 = { 29, "136,890" }, kumo2 = { 34, "268,960" }, kumo3 = { 40, "714,890" }, kumo4 = { 45, "368,700" },
                       shop1 = { 35, "600,640" }, shop2 = { 46, "600,640" }, expo1 = { 77, "190,650" }, expo2 = { 91, "190,650" } }) do
  SCENES["sign_" .. name] = { num = s[1], keys = "@scene 150 at=" .. s[2] .. " 60" }  -- Kitaro beside the sign
end
SCENES.boot = {}  -- no warp: the logos, the opening and the title
SCENES.credits_all,SCENES.opening_all, SCENES.closing_all = SCENES.credits1, SCENES.opening, SCENES.closing
SCENES.bravo = { num = 137, flags = { 0x61F }, keys = "@scene mash=356C" }  -- the banner bg085, after the epilogue
-- Pictures shown in the place of another, { table, row, picture }: bg004, bg005 and spr005 (nothing loads them), the balloon
-- the game picks by chance after a win
local BG, SPR = { 0x0207BC6C, 12 }, { 0x0207E368, 8 }
for name, s in pairs({ bg004 = { BG, 56, 4, "s000" }, bg005 = { BG, 56, 5, "s000" }, spr379 = { SPR, 380, 379, "win127" },
                       spr005 = { SPR, 19, 5, "map_right" } }) do
  local sc = {}
  for k, v in pairs(SCENES[s[4]]) do sc[k] = v end
  sc.init = function()
    if SCENES[s[4]].init then SCENES[s[4]].init() end
    for i = 0, s[1][2] - 4, 4 do wr(s[1][1] + s[2] * s[1][2] + i, rd(s[1][1] + s[3] * s[1][2] + i)) end
  end
  SCENES["pic_" .. name] = sc
end

local steps, wait
local function step()
  if wait > 0 then wait = wait - 1; return end
  local w = steps[1]
  if not w then return end
  local f, v = w:match("^@(%x+)=?(%x*)$")
  if w == "@scene" then if not scene_task() then return end
  elseif w:match("^@flag=") then if not flag(tonumber(w:sub(7), 16)) then return end
  elseif f then if not task_in(tonumber(f, 16), tonumber(v, 16)) then return end
  elseif w:sub(1, 1) == "!" then
    local t = scene_task()
    if not t then return end
    wr(t + PC, tonumber(w:sub(2), 16)); wr(t + WAIT, 0)
  elseif w:match("^mash=%x+$") then
    local t, to = scene_task(), tonumber(w:sub(6), 16)
    if not t then return end
    if rd(t + PC) < to or rd(t + PC) >= to + 0x100 then L.press("a", 6); L.press("-", 14); wait = 20; return end
  elseif w:match("^life=%d+$") then set_life(tonumber(w:sub(6)))
  elseif w:match("^at=") then
    local x, y = w:match("^at=(%d+),(%d+)$")
    wr(HERO, x * 0x1000); wr(HERO + 4, y * 0x1000)
  elseif w:sub(1, 1) == "*" then
    local p, x = w:match("^%*(%x+)=(%x+)$")
    wr(tonumber(p, 16), tonumber(x, 16))
  elseif w:match("^%d+$") then wait = tonumber(w)
  else L.press(w, 6); L.press("-", 14); wait = 20 end
  table.remove(steps, 1)
end

local function start(name, keys)
  local sc = SCENES[name] or error("warp.lua: no scene " .. tostring(name))
  if not (sc.num or sc.at) then steps, wait = {}, 0; return end
  local s, c = rd(boot + BASE), {}
  local function op(...) for _, w in ipairs({ ... }) do c[#c + 1] = w end end
  local function flags() for _, f in ipairs(sc.flags or {}) do op(0x15, f) end end
  if sc.at then flags(); op(0x0E, sc.at)
  else  -- the scene loader at 0x320, with our flags between its reset and its start
    op(0x90, 3, 0x57, 0x6B, sc.area or NONE, 0)
    flags()
    op(0x1B, 2, sc.area or NONE, 0x1B, 3, sc.num, 0x1F, 0, sc.num, 0x16, 0x5E5, 0x0E, 0x34C)
  end
  for i, w in ipairs(c) do wr(s + MENU + 4 * (i - 1), w) end
  wr(boot + PC, MENU)
  wr(boot + WAIT, 0)
  if sc.init then sc.init() end
  steps, wait = {}, 0
  for w in (keys or sc.keys or ""):gmatch("%S+") do steps[#steps + 1] = w end
end

-- String viewer: the opening's first dialogue (script 137, 0x3C0) becomes a loop over one MSG.PAK entry.
local TALK = 0x3C0
local LOAD_AREA, LOAD_ARG = 0x02028584, 0x02028598  -- opcode 0x77: r0 = MSG entry, from the area table or its argument
local W_STATE, W_SPEED = 0x20, 0x30    -- text window: state 201 types, 401 waits for a key; frames per character
local view, shown, page, lastState
local function view_start()
  if rd(LOAD_AREA) ~= 0xE1D000F0 or rd(LOAD_ARG) ~= 0xE1A00002 then error("warp.lua: opcode 0x77 moved, no VIEW") end
  for _, p in ipairs({ LOAD_AREA, LOAD_ARG }) do wr(p, 0xE3A00000 + VIEW) end  -- mov r0, #VIEW
  view = { from = FROM or 0 }
end
local function view_step()
  local buf, t = rd(ENGINE + 0x10), scene_task(137)
  if not t then return end
  if not view.to then
    if rd(t + PC) < 0x1F0 or not ram(buf) then return end  -- the dialogue opcode at 0x1E4 loads the entry
    local n = rd(buf) / 4
    view.to = math.min(TO or n - 1, n - 1)
    local w = {  -- var 4 = string: show it at position 1, next, until TO; then wait forever
      0x1B, 4, view.from, 0x7A, 0x80000004, 1, 0x17, 4, 0x1D, TALK + 12, 4, view.to + 1, 0x0F, NONE }
    for i, x in ipairs(w) do wr(rd(t + BASE) + TALK + 4 * (i - 1), x) end
    -- FFFF closes the window at once: end every string with FFFE (wait for a key) instead
    for i = 0, n - 1 do
      local p = buf + rd(buf + 4 * i)
      while memory.readword(p) < 0xFFFE do p = p + 2 end
      memory.writeword(p, 0xFFFE)
    end
    L.log(string.format("VIEW entry %d strings %d-%d of %d", VIEW, view.from, view.to, n))
  end
  if rd(t + PC) < TALK + 12 then return end
  local id = rd(t + VARS + 16)
  if id > view.to then L.stop(); return end
  local win = task_by_id(rd(ENGINE + 0x18))
  if not win then return end
  wr(win + W_SPEED, 0)
  local st = rd(win + W_STATE)
  if st == 401 and lastState ~= 401 then
    if id ~= shown then shown, page = id, 0 end
    page = page + 1
    L.log(string.format("TEXT %02X%02X page %d", VIEW, id, page))
    L.shot(string.format("view_%02d_%03d_%d.png", VIEW, id, page))
    L.press("a", 4); L.press("-", 6)
  end
  lastState = st
end

local jobs, job, jobStart = {}, 0, nil
for s in (BATCH or ""):gmatch("[^;]+") do
  local name, keys, frames = s:match("^%s*([^|]*)|([^|]*)|(%d+)%s*$")
  if not SCENES[name] then error("warp.lua: bad BATCH item " .. s) end
  jobs[#jobs + 1] = { name = name, keys = keys ~= "" and keys or nil, frames = tonumber(frames) }
end
local function batch(n)  -- one frame to load the state, then the warp
  if job > 0 and n - jobStart < jobs[job].frames then
    local k = n - jobStart
    if k == 0 then start(jobs[job].name, jobs[job].keys); L.log("JOB " .. job .. " " .. jobs[job].name) end
    if k > 0 and k % (EVERY or 60) == 0 then L.shot(string.format("%02d_%s_%05d.png", job, jobs[job].name, k)) end
    return k >= 0
  end
  if job == #jobs then L.stop(); return end
  if job == 0 then L.save_state("boot.dst") end
  job, jobStart = job + 1, n + 1
  JOB = job  -- textlog.lua starts a new log for each
  steps, wait = {}, 0
  L.load_state("boot.dst")
end

local lastTasks
local function log_tasks(n)
  local out = {}
  each_task(function(t)  -- below 02022000: fades, sprites, sound
    if rd(t) >= 0x02022000 then
      out[#out + 1] = string.format("%X=%X/%X", rd(t), rd(t + 0x20) % 0x10000, rd(t + 0x24) % 0x10000)
    end
  end)
  local t = scene_task()
  if t then out[#out + 1] = string.format("scene=%X/%X", rd(rd(t + BASE) + 4), rd(t + PC)) end
  local s = table.concat(out, " ")
  if s ~= lastTasks then L.log("TASKS " .. n .. " " .. s); lastTasks = s end
end

local passed = false
local function proven()
  if SCENE_FLAG == 0x4C then return scene_task(SCENE_VAL) ~= nil end
  if SCENE_FLAG == 0xA4 then return flag(SCENE_VAL) end
  if SCENE_FLAG == 0x50 then
    local t = scene_task(SCENES[SCENE].num)
    local pc = t and rd(t + PC) or 0
    passed = passed or pc >= SCENE_VAL and pc < SCENE_VAL + 0x100
    return t ~= nil and passed
  end
  return task_in(SCENE_FLAG, SCENE_VAL)
end

local last
L.on_frame(function(n)
  if not boot then
    boot = find_boot()
    if not boot then return end
    if VIEW then SCENE = "s137"; view_start() end
    if SCENE then
      start(SCENE, STEPS)
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end
  if BATCH and not batch(n) then return end
  if GOD and scene_task() then set_life(5) end
  -- most hearts: only a new game sets it; left at -1, Kitaro dies again as soon as he is put back after a defeat
  if scene_task() and rd(rd(ENGINE + 0x28) + 0x40) == NONE then wr(rd(ENGINE + 0x28) + 0x40, 5) end
  if steps then step() end
  if view then view_step() end
  if TASKS then log_tasks(BATCH and n - jobStart or n) end
  if SCENE_FLAG then
    local ok = (not steps or #steps == 0) and proven()  -- no steps: scene_states.py --sav-cases plays a route
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
