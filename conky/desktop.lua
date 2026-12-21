-- The desktop column: clock, then cards for weather, tasks, system, music and the month, drawn entirely in Cairo.
local ui = dofile(os.getenv('HOME') .. '/thomas_config/conky/panel.lua')
local weather = dofile(os.getenv('HOME') .. '/thomas_config/conky/weather.lua')
local c = ui.colors

-- Units of desktop.conf. The cards end on the bar's right edge; GAP separates them.
local WIDTH, EDGE, GAP, ROW, PAD = 552, 530, 14, 32, ui.PAD
-- The bottom row: system and music on the left, the month on the right.
local LEFT_WIDTH, BOTTOM, TRACK = 226, 330, 92
local TASKS_EVERY = 60
local due, tasks, done, tasks_read = {}, nil, 0, 0
local track, updated, gpu

function conky_telemetry(usage)
    gpu = usage == 'sleep' and 'Asleep' or tonumber(usage)
    return ''
end

-- Only Cairo draws what these commands print, so task and track text never becomes Conky commands.
local function run(command)
    local pipe = io.popen('{ ' .. command .. '; } 2>/dev/null')
    local output = pipe and pipe:read('*a') or ''
    if pipe then pipe:close() end
    return output
end

local function read_tasks()
    local days, count, rows = run('/usr/bin/python3 ' .. os.getenv('HOME') .. '/thomas_config/conky/tasks.py')
        :match('^([^\n]*)\n(%d+)\n(.*)$')
    due, tasks, done = {}, days and {}, tonumber(count) or 0
    for day in (days or ''):gmatch('%d+') do due[day] = true end
    for line in (rows or ''):gmatch('[^\n]+') do
        tasks[#tasks + 1] = {line:match('^(%S+)\t([^\t]*)\t(.*)$')}
    end
end

local function read_track()
    local artist, title = run([[[ "$(playerctl status)" = Playing ] && playerctl metadata --format '{{artist}}	{{title}}']])
        :match('^([^\t]*)\t([^\n]+)')
    track = title and {artist = artist, title = title}
end

-- Tasks as a card from y down; returns its bottom edge.
local function upcoming(context, y, today)
    local rows = tasks and #tasks or 0
    local height = PAD * 2 + 14 + math.max(rows, 1) * ROW
    ui.card(context, 0, y, EDGE, height)
    local left, right, line = PAD, EDGE - PAD, y + PAD + 13
    ui.text(context, 'Upcoming', left, line, ui.BODY, c.text, 0, true)
    if done > 0 then ui.text(context, done .. ' done today', right, line, ui.SMALL, c.muted, 1) end
    line = line + 4
    if rows == 0 then
        ui.text(context, tasks and 'No pending tasks' or 'Tasks unavailable', left, line + ROW, ui.BODY, c.muted)
    end
    for index = 1, rows do
        local day, label, text = tasks[index][1], tasks[index][2], tasks[index][3]
        line = line + ROW
        local late = day ~= '-' and day < today
        ui.fill(context, left, line - 10, 10, 10, 5, late and c.error or day == '-' and c.separator or c.primary)
        local width = ui.text(context, label, right, line, ui.BODY, late and c.error or day == today and c.text or c.muted, 1)
        ui.text(context, text, left + 24, line, ui.BODY, c.text, 0, false, right - left - 24 - width - 24)
    end
    return y + height
end

local function month(context, x, y, today)
    local width = EDGE - x
    ui.card(context, x, y, width, BOTTOM)
    local now = os.date('*t')
    local first = os.date('*t', os.time{year = now.year, month = now.month, day = 1, hour = 12})
    local days = os.date('*t', os.time{year = now.year, month = now.month + 1, day = 0, hour = 12}).day
    local function column(index) return x + PAD + 13 + (index - 1) * (width - 2 * PAD - 26) / 6 end
    ui.text(context, os.date('%B'), x + PAD, y + PAD + 13, ui.BODY, c.text, 0, true)
    local line = y + PAD + 47
    for index, letter in ipairs({'S', 'M', 'T', 'W', 'T', 'F', 'S'}) do
        ui.text(context, letter, column(index), line, ui.SMALL, c.muted, 0.5)
    end
    -- Six-week months sit a little tighter to stay inside the card.
    local step = first.wday + days - 2 >= 35 and 37 or 42
    for day = 1, days do
        local slot = first.wday + day - 2
        if day == 1 or slot % 7 == 0 then line = line + step end
        local center, key = column(slot % 7 + 1), string.format('%04d%02d%02d', now.year, now.month, day)
        local color = key < today and c.separator or c.text
        if key == today then
            ui.fill(context, center - 15, line - 20.5, 30, 30, 15, c.primary)
            color = c.background
        elseif due[key] then
            ui.ring(context, center, line - 5.5, 14, key < today and c.error or c.primary)
            color = key < today and c.error or c.text
        end
        ui.text(context, tostring(day), center, line, ui.BODY, color, 0.5, key == today)
    end
end

local function system(context, y, height)
    local function percent(variable) return tonumber((conky_parse('${' .. variable .. '}'))) end
    local meters = {{'CPU', percent('cpu cpu0')}, {'Memory', percent('memperc')}, {'GPU', gpu},
                    {'Disk', percent('fs_used_perc /')}}
    if conky_parse('${if_existing /sys/class/power_supply/BAT0}1${endif}') == '1' then
        meters[5] = {'Battery', percent('battery_percent')}
    end
    ui.card(context, 0, y, LEFT_WIDTH, height)
    local left, right, step = PAD, LEFT_WIDTH - PAD, (height - 2 * PAD - 22) / (#meters - 1)
    for index, meter in ipairs(meters) do
        local line, value = y + PAD + 12 + (index - 1) * step, meter[2]
        local number = type(value) == 'number'
        ui.text(context, meter[1], left, line, ui.SMALL, c.muted)
        ui.text(context, number and string.format('%.0f%%', value) or value or '--', right, line, ui.SMALL, c.text, 1, number)
        ui.fill(context, left, line + 7, right - left, 5, 2.5, c.shade5)
        if number and value > 0 then
            -- Full is only bad news for memory and disk.
            local high = value >= 90 and (meter[1] == 'Disk' or meter[1] == 'Memory')
            ui.fill(context, left, line + 7, math.max(5, (right - left) * math.min(value, 100) / 100), 5, 2.5,
                    high and c.error or c.primary)
        end
    end
end

local function playing(context, y)
    ui.card(context, 0, y, LEFT_WIDTH, TRACK)
    ui.fill(context, 16, y + 18, 56, 56, 12, c.secondary)
    ui.note(context, 44, y + 46, c.background)
    ui.text(context, track.title, 86, y + 42, ui.BODY, c.text, 0, true, LEFT_WIDTH - 86 - 14)
    ui.text(context, track.artist, 86, y + 63, ui.SMALL, c.muted, 0, false, LEFT_WIDTH - 86 - 14)
end

function conky_draw_desktop()
    if not conky_window then return end
    -- Expose events redraw without new data; read it once per update.
    local update = conky_parse('${updates}')
    if updated ~= update then
        updated = update
        read_track()
        if os.time() - tasks_read >= TASKS_EVERY then
            tasks_read = os.time()
            read_tasks()
        end
    end
    local context, surface = ui.open(WIDTH)
    local today = os.date('%Y%m%d')
    -- The clock and date sit on the painted wall itself.
    ui.text(context, (os.date('%I:%M'):gsub('^0', '')), 0, 126, ui.CLOCK, c.text)
    ui.text(context, os.date('%A, ') .. tonumber(os.date('%d')) .. os.date(' %B'), 2, 164, 22, c.text)
    local y = weather(context, 188, EDGE) + GAP
    y = upcoming(context, y, today) + GAP
    system(context, y, track and BOTTOM - TRACK - GAP or BOTTOM)
    if track then playing(context, y + BOTTOM - TRACK) end
    month(context, LEFT_WIDTH + GAP, y, today)
    ui.close(context, surface)
end
