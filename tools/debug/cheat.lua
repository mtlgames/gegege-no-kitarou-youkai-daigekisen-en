-- Playtest cheat: hearts stay full; hold SELECT to float through a room or to win a boss fight. For play.py, on every step:
--   play.py SESSION --rom ROM --state work/states/ch1.dst --script tools/debug/cheat.lua
--   "select+right*60"  Kitaro moves 4 pixels a frame that way, through walls and enemies (up, down, left too)
--   "select*10"        in a boss fight that has started: the boss has taken all the damage it can, so the game itself ends
--                      the fight. (Jumping to the victory script, as win* in warp.lua, leaves garbage in the next scene.)
-- Unlike warp.lua it needs no cold boot. Addresses: warp.lua, docs/re/scripts.md.

local rd, wr = memory.readdword, memory.writedword
local ENGINE, SAVE, TASKS_HEAD, HERO, KEYS = 0x02185EB4, 0x02082CA4, 0x0208CE00, 0x02186A28, 0x04000130
local BASE, CHILD = 0x4C, 0x2C
local SPEED = 4 * 0x1000
-- boss id (opcode 0x67) = { pointer to its work area, damage taken in it, damage that beats it }: the boss's own check,
-- the fourth function in the table at 0206D13C
local BOSS = { [51] = { 0x0218BBE4, 0x20, 400 }, [52] = { 0x0218BC8C, 0xE0, 700 }, [53] = { 0x0218BBEC, 0x40, 500 },
               [54] = { 0x0218BC4C, 0x20, 400 }, [55] = { 0x0218BCA0, 0xF0, 500 }, [56] = { 0x0218BC98, 0x58, 500 },
               [57] = { 0x0218BC68, 0x60, 400 }, [58] = { 0x0218BCA8, 0xA0, 500 }, [59] = { 0x0218BC70, 0x54, 500 },
               [60] = { 0x0218BA1C, 0x494, 500 }, [61] = { 0x0218BC58, 0x70, 600 }, [62] = { 0x0218BC78, 0x90, 600 },
               [63] = { 0x0218BC3C, 0xDC, 600 }, [65] = { 0x0218BCB0, 0xC0, 1100 }, [66] = { 0x0218BCB8, 0x1B0, 1100 } }
local SCENE = { [111] = 51, [112] = 54, [113] = 57, [114] = 59, [115] = 53, [116] = 51, [117] = 54, [118] = 57, [119] = 59,
                [121] = 55, [122] = 56, [123] = 52, [124] = 58, [125] = 60, [126] = 61, [127] = 63, [128] = 62,
                [133] = 65, [134] = 66 }

local function ram(p) return p >= 0x02000000 and p < 0x02400000 end
local function held(bit) return math.floor(memory.readword(KEYS) / 2 ^ bit) % 2 == 0 end  -- 0 = pressed
local function flag(n) return math.floor(rd(rd(SAVE) + 0xA4 + 4 * math.floor(n / 32)) / 2 ^ (n % 32)) % 2 == 1 end
local function find_task(ok)
  local t = rd(TASKS_HEAD + 8)
  for _ = 1, 400 do
    if not ram(t) or rd(t + 8) == 0 then return end
    if ok(t) then return t end
    t = rd(t + 8)
  end
end
local function is_boot(t)  -- the task of script 140, which starts every scene as its child
  local s = rd(t + BASE)
  return ram(s) and rd(s) == 0xA3 and rd(s + 4) == 0x44
end

local wasHeld = false
L.on_frame(function()
  local boot, game = find_task(is_boot), rd(ENGINE + 0x28)
  if not (boot and ram(game)) then return end
  local id = rd(boot + CHILD)
  if id == 0 or not find_task(function(x) return rd(x + 0x14) == id end) then return end
  wr(game + 0x3C, 5); wr(game + 0x40, 5)  -- hearts now and at most: warp.lua's starts skip the new game that sets the second
  local sel = held(2)
  if sel then
    local dx = (held(4) and SPEED or 0) - (held(5) and SPEED or 0)
    local dy = (held(7) and SPEED or 0) - (held(6) and SPEED or 0)
    if dx ~= 0 or dy ~= 0 then
      wr(HERO, rd(HERO) + dx); wr(HERO + 4, rd(HERO + 4) + dy)
    elseif not wasHeld then
      local num = rd(game + 0x4C)
      local b = BOSS[SCENE[num]]
      local work = b and rd(b[1])
      if b and ram(work) and (flag(0x5E5) or num == 134) then  -- the walk-in is over; 134 has no such flag
        L.log(string.format("CHEAT win scene %d, damage was %d", num, rd(work + b[2])))
        wr(work + b[2], b[3])
      end
    end
  end
  wasHeld = sel
end)
