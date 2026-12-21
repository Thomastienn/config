-- Weather card of the desktop column; weather.py passes in the numbers.
local ui = dofile(os.getenv('HOME') .. '/thomas_config/conky/panel.lua')
local c = ui.colors
local now, week = {}, {}

-- A missing value arrives as '-' and stays nil.
local function numbers(...)
    local list = {}
    for index, value in ipairs({...}) do list[index] = tonumber(value) end
    return list
end

-- Temperature, feels like, weather code, night flag, minute of the last update, stale flag.
function conky_weather(...) now = numbers(...) return '' end
-- Per day: weekday (Monday is 0), high, low, weather code.
function conky_forecast(...) week = numbers(...) return '' end

local function temperature(value)
    return value and (string.format('%d°', math.floor(value + 0.5)):gsub('-', '−')) or '--°'
end

local function condition(code)
    if code == 0 then return 'Clear', 'clear' end
    if code == 1 then return 'Mostly clear', 'clear' end
    if code == 2 then return 'Partly cloudy', 'cloud' end
    if code == 3 then return 'Overcast', 'cloud' end
    if code == 45 or code == 48 then return 'Fog', 'fog' end
    if code and code >= 51 and code <= 57 then return 'Drizzle', 'rain' end
    if code and code >= 61 and code <= 67 then return 'Rain', 'rain' end
    if code and code >= 71 and code <= 77 then return 'Snow', 'snow' end
    if code and code >= 80 and code <= 82 then return 'Showers', 'rain' end
    if code == 85 or code == 86 then return 'Snow showers', 'snow' end
    if code and code >= 95 and code <= 99 then return 'Thunderstorm', 'storm' end
    return 'Weather unavailable', nil
end

local function icon(context, code, night, x, y, color, scale)
    local _, kind = condition(code)
    if not kind then return end
    cairo_save(context)
    cairo_translate(context, x, y)
    cairo_scale(context, scale, scale)
    ui.color(context, color)
    cairo_set_line_width(context, 1.4)
    cairo_new_path(context)
    if kind == 'clear' then
        if night then
            cairo_arc(context, 0, 0, 7, 0.4, 5.2)
            cairo_curve_to(context, -2, -5, -2, 4, 6.5, 2.7)
        else
            cairo_arc(context, 0, 0, 4, 0, 2*math.pi)
            for index = 0, 7 do
                local angle = index * math.pi/4
                cairo_move_to(context, math.cos(angle)*7, math.sin(angle)*7)
                cairo_line_to(context, math.cos(angle)*9, math.sin(angle)*9)
            end
        end
    else
        cairo_move_to(context, -7, 4)
        cairo_curve_to(context, -14, 3, -12, -6, -6, -5)
        cairo_curve_to(context, -5, -13, 6, -12, 8, -5)
        cairo_curve_to(context, 15, -6, 16, 4, 9, 4)
        cairo_close_path(context)
        if kind == 'rain' then
            for _, dx in ipairs({-5, 1, 7}) do
                cairo_move_to(context, dx, 8)
                cairo_line_to(context, dx - 2, 11)
            end
        elseif kind == 'snow' then
            for _, dx in ipairs({-5, 1, 7}) do
                cairo_move_to(context, dx - 1.5, 9)
                cairo_line_to(context, dx + 1.5, 9)
                cairo_move_to(context, dx, 7.5)
                cairo_line_to(context, dx, 10.5)
            end
        elseif kind == 'fog' then
            for _, dy in ipairs({8, 11}) do
                cairo_move_to(context, -8, dy)
                cairo_line_to(context, 9, dy)
            end
        elseif kind == 'storm' then
            cairo_move_to(context, 2, 6)
            cairo_line_to(context, -2, 10)
            cairo_line_to(context, 2, 10)
            cairo_line_to(context, -2, 15)
        end
    end
    cairo_stroke(context)
    cairo_restore(context)
end

-- Draws the card from y down and returns its bottom edge.
return function(context, y, width)
    local left, right = ui.PAD, width - ui.PAD
    if not now[5] then
        ui.card(context, 0, y, width, 56)
        ui.text(context, 'Weather unavailable', left, y + 34, ui.BODY, c.muted)
        return y + 56
    end
    ui.card(context, 0, y, width, 196)
    local label, kind = condition(now[3])
    local x = left
    if kind then
        icon(context, now[3], now[4] == 1, left + 22, y + 44, c.primary, 1.7)
        x = left + 58
    end
    x = x + ui.text(context, temperature(now[1]), x, y + 55, ui.LARGE, c.text) + 16
    ui.text(context, label, x, y + 38, ui.BODY, c.text)
    ui.text(context, 'Feels like ' .. temperature(now[2]), x, y + 58, ui.SMALL, c.muted)
    -- Weather data must credit Open-Meteo (CC BY 4.0).
    ui.text(context, 'Open-Meteo' .. (now[6] == 1 and string.format(', cached %02d:%02d', now[5] // 60, now[5] % 60) or ''),
            right, y + 32, 12, c.muted, 1)
    for index = 1, #week // 4 do
        local first = index * 4 - 3
        local center = left + 16 + (index - 1) * (right - left - 32) / 6
        ui.text(context, ({'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'})[week[first] + 1], center, y + 95, ui.SMALL, c.muted, 0.5)
        icon(context, week[first + 3], false, center, y + 118, c.text, 1)
        ui.text(context, temperature(week[first + 1]), center, y + 155, ui.BODY, c.text, 0.5, true)
        ui.text(context, temperature(week[first + 2]), center, y + 176, ui.SMALL, c.muted, 0.5)
    end
    return y + 196
end
