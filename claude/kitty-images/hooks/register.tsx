import type { EngineInterface, Register } from 'claude-code'

type Call = { tool_use_id?: string; tool: string; input?: unknown; output?: unknown }
// A read image carries its bytes; a sent one only its path. `open` is the file a click opens.
type Picture = { type: string; base64?: string; path?: string; open: string }
type Thumb = { png: string; width: number; height: number }

const MAX_IMAGES = 8
// One tree's Images may hold 2 MiB decoded; base64 is 4/3 of that.
const MAX_BASE64 = Math.floor((2 * 1024 * 1024 * 4) / 3) - 1024
const SINGLE = { px: '800x640', columns: 60, rows: 20 }
const MANY = { px: '480x360', columns: 36, rows: 12 }

// shortcut: assumes cells twice as tall as wide, measure the cell if pictures look stretched
export const fit = (width: number, height: number, maxColumns: number, maxRows: number) => {
  const columns = Math.max(1, Math.min(maxColumns, (maxRows * 2 * width) / height, width / 8))
  return {
    columns: Math.max(1, Math.round(columns)),
    rows: Math.max(1, Math.min(maxRows, Math.round((columns * height) / width / 2))),
  }
}

export const pictures = ({ tool, input, output }: Call): Picture[] => {
  const out = output as any
  const found: Picture[] =
    tool === 'Read' && out?.type === 'image'
      ? [{ type: out.file.type, base64: out.file.base64, open: (input as any).file_path }]
      : tool === 'SendUserFile' && Array.isArray(out?.attachments)
        ? out.attachments
            .filter((a: any) => a.isImage)
            .map((a: any) => ({
              type: a.media_type ?? `image/${a.path.split('.').pop().toLowerCase()}`,
              path: a.path,
              open: a.path,
            }))
        : []
  // Only these reach magick, whose other formats can run code or fetch URLs.
  return found.filter(p => /^image\/(png|jpe?g|gif|webp)$/.test(p.type) && (p.base64 || p.path))
}

// Rows redraw on every scroll, so each finished conversion is kept (undefined: not convertible).
const thumbs = new Map<string, Thumb | undefined>()

const SCRIPT = `if [ -n "$3" ]; then cat -- "$3"; else base64 -d; fi |
  magick "$1:-[0]" -auto-orient -thumbnail "$2>" -depth 8 png:- | base64 -w0`

async function convert($: EngineInterface, picture: Picture, px: string): Promise<Thumb | undefined> {
  const { stdout: png, exitCode } = await $.process.run(
    ['sh', '-c', SCRIPT, 'sh', picture.type.replace('image/', ''), px, picture.path ?? ''],
    { stdin: picture.base64 ?? '' },
  )
  if (exitCode) throw new Error('conversion killed')
  if (!png) return undefined
  const header = new DataView(Uint8Array.from(atob(png.slice(0, 32)), c => c.charCodeAt(0)).buffer)
  return { png, width: header.getUint32(16), height: header.getUint32(20) }
}

async function thumb($: EngineInterface, id: string, picture: Picture, px: string) {
  const key = `${id} ${px}`
  if (!thumbs.has(key)) {
    try {
      thumbs.set(key, await convert($, picture, px))
    } catch {
      // A newer redraw kills this one's conversion and runs its own, so keep nothing.
      return undefined
    }
    if (thumbs.size > 100) thumbs.delete(thumbs.keys().next().value!)
  }
  return thumbs.get(key)
}

// Detached, so the viewer outlives this call.
const OPEN = `[ -e "$1" ] && setsid -f xdg-open "$1" >/dev/null 2>&1`

async function open($: EngineInterface, path: string) {
  const { exitCode } = await $.process.run(['sh', '-c', OPEN, 'sh', path])
  if (exitCode) $.ui.toast(`Cannot open ${path}`)
}

async function draw($: EngineInterface, e: any, calls: readonly Call[], row: any) {
  const all = calls.flatMap(call => pictures(call).map((picture, i) => ({ id: `${call.tool_use_id} ${i}`, picture })))
  if (!all.length) return row

  const size = all.length > 1 ? MANY : SINGLE
  const made = await Promise.all(
    all.slice(0, MAX_IMAGES).map(async p => ({ ...p, thumb: await thumb($, p.id, p.picture, size.px) })),
  )
  let used = 0
  const shown = made.flatMap(p => (p.thumb && (used += p.thumb.png.length) <= MAX_BASE64 ? [{ ...p, thumb: p.thumb }] : []))
  const hidden = all.length - shown.length
  const maxColumns = Math.min(size.columns, Math.max(1, (e.viewport?.columns ?? 80) - 4))

  const { Box, Button, Image, Text } = $.ui.resolve(e) as any
  return (
    <Box flexDirection="column">
      {row}
      <Box flexDirection="row" flexWrap="wrap" columnGap={1} rowGap={1} paddingLeft={2}>
        {shown.map(({ id, picture, thumb: t }) => (
          <Button key={id} plain onPress={() => open($, picture.open)}>
            <Image source={{ png: t.png }} {...fit(t.width, t.height, maxColumns, size.rows)} alt="[image]" />
          </Button>
        ))}
        {hidden > 0 ? <Text dimColor>{`+${hidden} more`}</Text> : null}
      </Box>
    </Box>
  )
}

export const register: Register = on => {
  // Terminal only: the phone and desktop apps draw these themselves.
  on('ui.render', { component: 'ToolGroup', surface: 'terminal' }, async ($, e, next) => {
    const row = await next(e)
    // An unfolded group draws each call as a ToolUse row, handled below.
    return e.props.isExpanded ? row : draw($, e, e.props.calls, row)
  })
  on('ui.render', { component: 'ToolUse', surface: 'terminal' }, async ($, e, next) =>
    draw($, e, [e.props], await next(e)),
  )
}
