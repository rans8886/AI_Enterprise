# Design System — Jira Test Plan Creator

**Register:** Product (internal QA workbench)
**Source of truth:** `007_AI_Agents/Test-Plan-Agent-BLAST/assets/styles.css` (CSS custom properties) and `007_AI_Agents/Test-Plan-Agent-BLAST/.streamlit/config.toml` (Streamlit theme)
**Preview:** `.commandcode/design/design-system.html`

---

## Color System

Light warm-neutral canvas, deep ink text, restrained teal accent. Status colors are always paired with text labels.

| Token | Hex | OKLCH | Role | Referenced by |
|---|---|---|---|---|
| `--tp-bg` | `#f4f2ed` | `oklch(0.961 0.007 88.6)` | Page background | `.stApp` |
| `--tp-surface` | `#ffffff` | `oklch(1.000 0.000 89.9)` | Panels, chat messages, forms | `.tp-ticket`, `.tp-empty`, `[data-testid="stChatMessage"]`, `[data-testid="stForm"]` |
| `--tp-sidebar-bg` | `#eeece6` | `oklch(0.943 0.008 91.5)` | Sidebar surface | `[data-testid="stSidebar"]` |
| `--tp-example-bg` | `#efede7` | `oklch(0.946 0.008 91.5)` | Example prompt chip | `.tp-example` |
| `--tp-ink` | `#1a2521` | `oklch(0.253 0.017 170.6)` | Primary text | `.stApp`, headings, `.tp-ticket-summary`, `.tp-example` |
| `--tp-muted` | `#5c6963` | `oklch(0.508 0.018 166.2)` | Secondary text, captions | `.tp-subtitle`, `.tp-ticket-meta`, `.tp-meta`, `.tp-side-note`, `.tp-empty p` |
| `--tp-border` | `#dcd7cc` | `oklch(0.880 0.016 86.4)` | Borders and dividers | `.tp-header`, `.tp-ticket`, `.tp-empty`, `.tp-example`, sidebar |
| `--tp-accent` | `#0c6b5b` | `oklch(0.474 0.084 177.2)` | Focus ring, hover accent | `*:focus-visible`, `.stDownloadButton button:hover` |
| `--tp-accent-strong` | `#084c42` | `oklch(0.375 0.065 179.7)` | Ticket link emphasis | `.tp-ticket-key` |
| `--tp-ok-bg` | `#e2efe9` | `oklch(0.941 0.016 166.7)` | Configured badge background | `.tp-badge-ok` |
| `--tp-ok-ink` | `#14513f` | `oklch(0.391 0.069 169.1)` | Configured badge text | `.tp-badge-ok` |
| `--tp-ok-border` | `#bfd9cd` | `oklch(0.863 0.032 166.1)` | Configured badge border | `.tp-badge-ok` |
| `--tp-warn-bg` | `#f6ead6` | `oklch(0.941 0.030 80.7)` | Missing badge background | `.tp-badge-warn` |
| `--tp-warn-ink` | `#7a4d0d` | `oklch(0.461 0.095 68.9)` | Missing badge text | `.tp-badge-warn` |
| `--tp-warn-border` | `#e3c999` | `oklch(0.846 0.069 82.6)` | Missing badge border | `.tp-badge-warn` |
| `--tp-error-bg` | `#f7e4e0` | `oklch(0.933 0.022 31.8)` | Error panel background | `.tp-error` |
| `--tp-error-ink` | `#8a2f20` | `oklch(0.437 0.127 31.8)` | Error panel text | `.tp-error` |
| `--tp-error-border` | `#ddb6ac` | `oklch(0.808 0.048 34.7)` | Error panel border | `.tp-error` |

**Streamlit theme tokens (`.streamlit/config.toml`):** `base = light`, `primaryColor = #0c6b5b` (matches `--tp-accent`), `backgroundColor = #f4f2ed` (matches `--tp-bg`), `secondaryBackgroundColor = #ffffff` (matches `--tp-surface`), `textColor = #1a2521` (matches `--tp-ink`), `font = sans serif`.

**Dark mode:** Not implemented in v1. The app forces the light theme.

---

## Typography

System sans-serif for product UI; monospace only for example prompt tokens.

| Token | Value | Used by |
|---|---|---|
| `--tp-font-sans` | `"Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif` | Global UI (`html, body, [class*="css"]`) |
| `--tp-font-mono` | `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` | `.tp-example` |
| `--tp-text-xs` | `0.82rem` | Badges, ticket meta, page meta, sidebar note |
| `--tp-text-sm` | `0.85rem` | Example prompt |
| `--tp-text-md` | `0.9rem` | Ticket key link |
| `--tp-text-base` | `1rem` | Subtitle, sidebar title |
| `--tp-text-lg` | `1.15rem` | Empty-state heading |
| `--tp-text-xl` | `2rem` | Page heading (`.tp-header h1`) |

**Not yet tokenized:** raw `font-weight` values (600/700), line-heights (1.15/1.45/1.5/1.55), and heading letter-spacing (`-0.015em`) are literal values in `assets/styles.css`.

---

## Spacing

**Not yet tokenized:** spacing currently uses literal `rem` values in `assets/styles.css` (for example `gap: 1.5rem`, `padding: 0.75rem 0.9rem`, `padding-bottom: 1.25rem`). No spacing custom properties exist yet; they must be tokenized if the design expands.

---

## Component Tokens

| Token | Value | Used by |
|---|---|---|
| `--tp-radius-sm` | `6px` | `.tp-example` |
| `--tp-radius-md` | `8px` | `.tp-badge` |
| `--tp-radius-lg` | `10px` | `.tp-ticket`, `.tp-error` |
| `--tp-radius-xl` | `12px` | `.tp-empty`, chat messages, forms |
| Focus ring | `2px solid var(--tp-accent)`, offset `2px` | `*:focus-visible` |
| Shadows | None | Not used; hierarchy comes from borders and spacing |

---

## Button System

| Variant | Implementation | Token / source |
|---|---|---|
| Primary (`Create plan`) | Streamlit `form_submit_button(type="primary")` | Theme `primaryColor` (`#0c6b5b`, matches `--tp-accent`) |
| Secondary (`Save settings`, `Test Jira`, `Test Groq`) | Streamlit default button | Theme `secondaryBackgroundColor` / `--tp-border` |
| Downloads (`Download Markdown`, `Download JSON`) | `st.download_button` | Hover border uses `--tp-accent`; minimum height `2.4rem` |

**Not yet tokenized:** button radius/min-height are Streamlit platform defaults plus literal `min-height: 2.4rem` in `assets/styles.css`.

---

## Motion

No custom motion, transitions, or keyframes are defined in v1. Streamlit platform defaults apply. `prefers-reduced-motion` remains untouched because no custom animation exists.

---

## Anti-References

This design must not look like:

- A purple/blue gradient SaaS landing page.
- Glassmorphism, glow effects, or floating stat cards.
- A grid of repeated feature cards or pill-everything navigation.
- A dark terminal or industrial CMD report theme.
- Emoji-driven UI copy.
- Generic centered hero marketing layouts.

The surface is an internal product tool: calm light canvas, clear hierarchy, readable tables, restrained accent, explicit status text.
