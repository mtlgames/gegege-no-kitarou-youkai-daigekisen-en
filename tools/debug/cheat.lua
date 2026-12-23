-- Playtest cheat: hearts stay full; hold SELECT to float through a room or to win a boss fight. For play.py, on every step:
--   play.py SESSION --rom ROM --state work/states/ch1.dst --script tools/debug/cheat.lua
--   "select+right*60"  Kitaro moves 4 pixels a frame that way, through walls and enemies (up, down, left too)
--   "select*10"        in a boss fight that has started: the boss is beaten (the game's own victory script runs)
-- Unlike warp.lua it needs no cold boot. Addresses: warp.lua, docs/re/scripts.md.

local rd, wr = memory.readdword, memory.writedword
local ENGINE, SAVE, TASKS_HEAD, HERO, KEYS = 0x02185EB4, 0x02082CA4, 0x0208CE00, 0x02186A28, 0x04000130
local BASE, PC, WAIT, CHILD = 0x4C, 0x50, 0x58, 0x2C
local SPEED = 4 * 0x1000
-- scene script = where it goes when its boss is beaten in the story (opcode 0x67; the same numbers as win* in warp.lua)
local WIN = { [111] = 0x184, [112] = 0x184, [113] = 0x184, [114] = 0x184, [115] = 0x4D0, [116] = 0x184, [117] = 0x184,
              [118] = 0x184, [119] = 0x184, [121] = 0x260, [122] = 0x260, [123] = 0x2F0, [124] = 0x260, [125] = 0x32C,
              [126] = 0x524, [127] = 0x374, [128] = 0x3C0, [133] = 0x260, [134] = 0x294 }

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
  local t = id ~= 0 and find_task(function(x) return rd(x + 0x14) == id end)
  if not t then return end
  wr(game + 0x3C, 5); wr(game + 0x40, 5)  -- hearts now and at most: warp.lua's starts skip the new game that sets the second
  local sel = held(2)
  if sel then
    local dx = (held(4) and SPEED or 0) - (held(5) and SPEED or 0)
    local dy = (held(7) and SPEED or 0) - (held(6) and SPEED or 0)
    if dx ~= 0 or dy ~= 0 then
      wr(HERO, rd(HERO) + dx); wr(HERO + 4, rd(HERO + 4) + dy)
    elseif not wasHeld then
      local to = WIN[rd(game + 0x4C)]
      if to and flag(0x5E5) and rd(t + PC) > 0x40 then
        L.log(string.format("CHEAT win scene %d at %X", rd(game + 0x4C), rd(t + PC)))
        wr(t + PC, to); wr(t + WAIT, 0)
      end
    end
  end
  wasHeld = sel
end)
