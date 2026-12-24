-- Logs every string the game draws, with the box it goes to. Add it to any run, after warp.lua:
--   emu.py build/marker.nds .. --script tools/debug/warp.lua --script tools/debug/textlog.lua --var "MSGKEYS='build/marker.keys.lua'"
-- MSGKEYS (default build/kitaro_daigekisen_en.keys.lua) is written by build.py with the ROM: use the one of the ROM that runs.
--   TEXT <entry><string>             hex id, once per run or BATCH scene (textcover.py reads these)
--   BOX NN:NNN <caller> x y w h flags font   tiles; once per string and box. caller = address after the draw call, "talk" = dialogue window
--   PAK <archive> <entry>            every archive entry loaded, again after 600 frames: which scene shows which picture
-- At full speed the emulator misses the first call of a hooked function after a boot or state load, so a string drawn once,
-- like the area name of a room, is not logged. With emu.py --debugger nothing is missed, 10 times slower.
local keys = dofile(ROOT .. (MSGKEYS or "build/kitaro_daigekisen_en.keys.lua"))
local rd = memory.readdword
local at, seen, last = {}, {}  -- string address -> id; lines already logged; id looked up last

local function reg(n) return memory.getregister("arm9.r" .. n) end
local function ram(p) return p >= 0x02000000 and p < 0x02400000 end
local function once(s) if not seen[s] then seen[s] = true; L.log(s) end end
local function shows(id)  -- L.text exists only under humanqa.py: a report names a string shown again, too
  if L.text and seen["TEXT " .. id] then L.text(tonumber(id, 16)) else once("TEXT " .. id) end
end

local function lookup(t, n, off)  -- string n, or the one at offset off, of the message table at t
  if not ram(t) then return end
  local count = rd(t) / 4
  if count > 200 or count % 1 ~= 0 or count < 1 then return end
  local entry = keys[count .. ":" .. rd(t + 4 * count - 4)]
  for i = 0, entry and off and count - 1 or -1 do if rd(t + 4 * i) == off then n = i end end
  if entry and n and n < count then
    last = { entry, n }
    at[t + rd(t + 4 * n)] = last
  end
end
L.on_exec(0x020357A4, function() lookup(reg(1), reg(0)) end)
L.on_exec(0x020357A8, function() lookup(reg(1), nil, reg(0)) end)

local function box(text, what)
  local id = at[text] or what:match("^020312E0") and last  -- there the text was copied to the stack
  if not id then return end
  shows(string.format("%02X%02X", id[1], id[2]))
  once(string.format("BOX %02d:%03d %s", id[1], id[2], what))
end

local function draw(sp)  -- 020357B0: r1-r3 = x y w; stack: h, first tile, flags, font, text
  box(rd(sp + 16), string.format("%08X %d %d %d %d %d %d", reg(14), reg(1), reg(2), reg(3), rd(sp), rd(sp + 8), rd(sp + 12)))
end
L.on_exec(0x020357B0, function() draw(reg(13)) end)
L.on_exec(0x020357B8, function() draw(reg(13) + 0x58) end)
-- The draw loop, r8 = text, r0 = 2 x position: a missed letter does not matter. Finds the id by the string's hash (build.py)
local drawn, pos = 0, 0
L.on_exec(0x02034D40, function()
  local p, h, i = reg(8), 0, reg(0)
  local known = p == drawn and i > pos
  drawn, pos = p, i
  if known then return end
  for _ = 1, 1100 do
    local c = memory.readword(p)
    if c >= 0xFFFE then break end
    h, p = (h * 65599 + c) % 0xFFFFFFFB, p + 2
  end
  for id in (keys["h" .. string.format("%.0f", h)] or ""):gmatch("%x+") do shows(id) end
end)
-- dialogue without a hook: the window task (id at 02185ECC) keeps the text at +94, the talk's messages are at 02185EC4
local shown
local function same(a, b)
  for i = 0, 2046, 2 do
    local c = memory.readword(a + i)
    if c >= 0xFFFE then return i > 0 and memory.readword(b + i) >= 0xFFFE end
    if c ~= memory.readword(b + i) then return false end
  end
end
L.on_frame(function(n)
  if n % 4 > 0 then return end
  local id, t = rd(0x02185ECC), rd(0x0208CE08)
  for _ = 1, 400 do
    if not ram(t) or rd(t) == 0x02043FD8 and rd(t + 0x14) == id then break end
    t = rd(t + 8)
  end
  local text, msgs = ram(t) and rd(t + 0x94) or 0, rd(0x02185EC4)
  if not ram(text) or not ram(msgs) or shown and same(text, shown) then return end
  for i = 0, rd(msgs) / 4 - 1 do
    if i > 200 then return end
    local s = msgs + rd(msgs + 4 * i)
    if same(text, s) then
      shown = s
      lookup(msgs, i)
      box(s, "talk")
      return
    end
  end
end)
local frame, loaded, lastJob = 0, {}, nil
L.on_frame(function(n)
  frame = n
  if JOB ~= lastJob then lastJob, loaded, seen, shown = JOB, {}, {}, nil end
end)
local function pak()  -- r0 = "/NAME.PAK", r1 = entry
  local p, name = reg(0), ""
  if not ram(p) then return end
  for i = 1, 12 do
    local c = memory.readbyte(p + i)
    if c == 46 or c == 0 then break end
    name = name .. string.char(c)
  end
  local key = name .. " " .. reg(1)
  if frame - (loaded[key] or -600) >= 600 then loaded[key] = frame; L.log("PAK " .. key) end
end
L.on_exec(0x0201620C, pak)
L.on_exec(0x02016258, pak)
local function layer(c, text)  -- draw into a text layer: the script opcodes, the home in the encyclopedia
  box(text, string.format("%08X - - %d %d %d %d", reg(14), rd(c + 0x14), rd(c + 0x18), rd(c + 4) % 16, rd(c + 0xC)))
end
L.on_exec(0x0203528C, function() layer(reg(0), reg(1)) end)
L.on_exec(0x02035298, function() layer(reg(0), reg(4)) end)
