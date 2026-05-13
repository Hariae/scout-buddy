# UI Theme — Warm Parchment

**Theme 02** from the shortlist. Chosen for its editorial, trustworthy feel — warm and approachable without being flashy. Suits a job-search / content-curation product where users spend time reading.

---

## Palette

| Token | Hex | Usage |
|---|---|---|
| `--bg-page` | `#ede8dc` | Page / app background |
| `--bg-sidebar` | `#2c1a08` | Sidebar, modal headers |
| `--bg-card` | `#faf8f4` | Cards, topbar, popup body |
| `--bg-white` | `#ffffff` | Input fields |
| `--accent` | `#c07830` | Primary buttons, active states, match badges |
| `--accent-hover` | `#a0621e` | Button hover |
| `--accent-light` | `#f5e9d8` | Tag backgrounds, chip fills |
| `--text-primary` | `#1c1208` | Headings, body copy |
| `--text-secondary` | `#6b5a47` | Labels, subtitles |
| `--text-muted` | `#9e8b78` | Timestamps, helper text |
| `--text-sidebar` | `rgba(255,255,255,0.7)` | Inactive sidebar links |
| `--border` | `#d8cbb8` | Card borders, input borders |
| `--star` | `#f5c518` | Accent star icon on CTA button |

---

## Typography

- **Body / UI:** `-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`
- **Logo & headings:** `Georgia, "Times New Roman", serif` — gives the editorial feel
- **Label style:** `font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase` — used for card section labels, form labels

---

## Key Component Patterns

### Sidebar
- Background: `--bg-sidebar` (`#2c1a08`)
- Active nav item: left border `3px solid --accent`, subtle amber background tint
- User avatar: circular, amber background

### Cards
- Background: `--bg-card`, border `1px solid --border`, `border-radius: 10px`
- Hover: `box-shadow: 0 2px 12px rgba(28,18,8,0.1)`, border darkens to `#c8b89a`

### Buttons
- Primary: `background: --accent`, `border-radius: 6px`, white text, `font-weight: 700`
- Ghost: transparent, `border: 1.5px solid --border`, transitions to accent on hover

### Tags / Chips
- Default: `background: --tag-bg (#ede8dc)`, `border: 1px solid --border`
- Matched/active: `background: --accent-light`, `border-color: #d9b990`, text `--accent-hover`
- Filter chips (dismissible): pill shape, `border-radius: 20px`

### Match Badge
- Pill: `background: --accent-light`, amber border, `font-weight: 700`, `✦` prefix

### Toggles
- Off: `background: --border`
- On: `background: --accent`
- Knob: white circle, transitions left→right

### Modal / Popup
- Header: `--bg-sidebar` with white serif logo + amber tagline
- Body: `--bg-card` with warm-toned inputs and amber CTA

---

## Tone
Light mode · editorial / newspaper · warm neutrals · serif accents
