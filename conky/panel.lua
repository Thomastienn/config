-- Shared Cairo drawing for the desktop column: theme palette, text sizes, cards, and shapes.
local theme = dofile(os.getenv('HOME') .. '/thomas_config/themes/.generated/palette.lua')
require('cairo')

local ui = {colors = theme.colors, SMALL = 14, BODY = 16, LARGE = 40, CLOCK = 146}
-- Reused: Conky's Lua binding never frees extents, so one per call leaked ~180 MB in a day and a half.
local extents = cairo_text_extents_t:create()

function ui.color(context, color)
    cairo_set_source_rgb(context, color[1], color[2], color[3])
end

-- Text is regular or bold, the clock black. Returns the advance width.
-- align: 0 left (default), 0.5 centered, 1 right. Text wider than `limit` ends in an ellipsis.
function ui.text(context, value, x, y, size, color, align, bold, limit)
    align = align or 0
    ui.color(context, color)
    cairo_select_font_face(context, theme.fonts.ui .. (size == ui.CLOCK and ' Black' or ''), CAIRO_FONT_SLANT_NORMAL,
                           bold and CAIRO_FONT_WEIGHT_BOLD or CAIRO_FONT_WEIGHT_NORMAL)
    cairo_set_font_size(context, size)
    cairo_text_extents(context, value, extents)
    local length = utf8.len(value)
    while limit and length and length > 1 and extents.x_advance > limit do
        length = length - 1
        value = value:sub(1, utf8.offset(value, length) - 1):gsub('%s+$', '') .. '…'
        cairo_text_extents(context, value, extents)
    end
    -- Left-aligned ink starts exactly at x, so the large clock lines up with the small text.
    cairo_move_to(context, x - (align == 0 and extents.x_bearing or align * extents.x_advance), y)
    cairo_show_text(context, value)
    return extents.x_advance
end

function ui.fill(context, x, y, width, height, radius, color)
    cairo_new_path(context)
    cairo_arc(context, x + width - radius, y + radius, radius, -math.pi/2, 0)
    cairo_arc(context, x + width - radius, y + height - radius, radius, 0, math.pi/2)
    cairo_arc(context, x + radius, y + height - radius, radius, math.pi/2, math.pi)
    cairo_arc(context, x + radius, y + radius, radius, math.pi, 3*math.pi/2)
    cairo_close_path(context)
    ui.color(context, color)
    cairo_fill(context)
end

function ui.ring(context, x, y, radius, color)
    ui.color(context, color)
    cairo_set_line_width(context, 1.5)
    cairo_new_path(context)
    cairo_arc(context, x, y, radius, 0, 2*math.pi)
    cairo_stroke(context)
end

-- A pair of joined notes centered on x, y.
function ui.note(context, x, y, color)
    ui.color(context, color)
    for _, dx in ipairs({-7, 8}) do
        cairo_new_path(context)
        cairo_arc(context, x + dx, y + 9, 4.5, 0, 2*math.pi)
        cairo_fill(context)
    end
    cairo_set_line_width(context, 3)
    cairo_new_path(context)
    cairo_move_to(context, x - 4, y + 9)
    cairo_line_to(context, x - 4, y - 10)
    cairo_line_to(context, x + 11, y - 13)
    cairo_line_to(context, x + 11, y + 9)
    cairo_stroke(context)
end

-- A solid card; its content starts ui.PAD inside.
ui.PAD = 20
function ui.card(context, x, y, width, height)
    ui.fill(context, x, y, width, height, 18, ui.colors.background)
end

-- Context scaled so the window is `width` units wide.
function ui.open(width)
    local window = conky_window
    local surface = cairo_xlib_surface_create(window.display, window.drawable, window.visual,
                                              window.width, window.height)
    local context = cairo_create(surface)
    cairo_scale(context, window.width / width, window.width / width)
    cairo_set_line_cap(context, CAIRO_LINE_CAP_ROUND)
    return context, surface
end

function ui.close(context, surface)
    cairo_destroy(context)
    cairo_surface_destroy(surface)
end

return ui
