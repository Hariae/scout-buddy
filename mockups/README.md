# Scout Buddy — UI Mockups

Static HTML mockups for the Scout Buddy frontend. These are standalone files (no build step) — open in any browser to view.

---

## Screens

| Screen | File | Screenshot |
|---|---|---|
| Login Popup | [login-popup.html](login-popup.html) | [screenshots/login-popup.png](screenshots/login-popup.png) |
| Feed | [landing.html](landing.html) | [screenshots/feed.png](screenshots/feed.png) |
| Customize Feed | [landing.html](landing.html) *(click "Customize Feed" in sidebar)* | [screenshots/customize-feed.png](screenshots/customize-feed.png) |
| Jobs for You | [landing.html](landing.html) *(click "Jobs for You" in sidebar)* | [screenshots/jobs-for-you.png](screenshots/jobs-for-you.png) |

---

## Screenshots

### Login Popup
![Login Popup](screenshots/login-popup.png)

### Feed
![Feed](screenshots/feed.png)

### Customize Feed
![Customize Feed](screenshots/customize-feed.png)

### Jobs for You
![Jobs for You](screenshots/jobs-for-you.png)

---

## Theme

See [theme.md](theme.md) for the full design token reference, typography rules, and component patterns.

**Theme 02 — Warm Parchment**
Light mode · editorial / newspaper · warm neutrals · serif accents

Primary accent: `#c07830` · Sidebar: `#2c1a08` · Background: `#ede8dc`

---

## Handoff to React

When converting these mockups to React components:

1. Copy the `:root` CSS variable block from either HTML file into a `theme.css` or Tailwind config
2. Each card / section maps directly to a component in `src/components/`
3. The sidebar nav maps to `src/components/Layout/index.tsx`
4. Filter chips → reusable `<FilterChip>` component
5. Post cards → `<PostCard>` component in `src/components/PostCard/`
6. Match badge → `<MatchBadge>` used inside PostCard and job board cards
