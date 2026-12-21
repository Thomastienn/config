# Brave: Cozy Mint

A color-only theme generated from the [selected desktop preset](../themes/cozy-mint.toml).
Run setup once before loading this folder so its generated manifest exists.

## Install

1. Open `brave://extensions`.
2. Enable **Developer mode**.
3. Click **Load unpacked**.
4. Select `thomas_config/brave` inside your home directory.

For dark browser dialogs and settings pages, also set Brave's color mode
to **Dark** in browser settings.

## Palette

| Color | Hex | Use |
| --- | --- | --- |
| Near-black blue | `#121D27` | Window frame, inactive tabs, address bar |
| Dark slate | `#1E2B37` | Toolbar and active tab surface |
| Cream | `#F1E8D6` | Address bar, toolbar and bookmark text |
| Amber | `#E8A24A` | Active tab text and toolbar icons |
| Muted slate | `#9FABB6` | Inactive tab text |
| Mint | `#9CCBA8` | Chromium new-tab header |

## New tab page

Brave manages its new-tab background separately. Open a new tab, click
**Customize**, then choose a solid background or upload
`~/.local/state/thomas-config/theme/wallpaper.png` to match the desktop.
The `ntp_*` colors also support Chromium's standard new-tab page.

## Edit or remove

Edit the selected TOML preset and run `theme apply`. `manifest.json` is a generated
symlink; edit `themes/templates/brave/manifest.json.in` only to change its structure.
Restart Brave through the `brave` launcher (`$mod+b`, menu or default browser) to
apply the generated colors; it loads this folder at every launch. The switcher
leaves the browser open.

To remove the theme on Linux, open `brave://settings/appearance` and click
**Use Classic**.

References: [Chromium theme format](https://developer.chrome.com/docs/extensions/mv2/themes)
and [Brave new-tab customization](https://support.brave.com/hc/en-us/articles/360040912932-How-do-I-customize-my-New-Tab-Page).
