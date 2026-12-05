# Zentro Design System — Trust Navy & Royal Blue Logistics Theme
> Deep Trust Navy with Royal Blue power and Sky Blue accents. Designed to project rock-solid financial confidence, operational reliability, and institutional trust for Pakistani e-commerce merchants.

**Theme:** Professional Trust & Performance (Paper & Slate Fog canvas with Deep Trust Navy gravity, Royal Blue functional punctuation, and Sky Light Blue highlights)

---

## 1. Tokens & Color Palette

| Token Name | Hex Value | Tailwind Token | Semantic Role |
| :--- | :--- | :--- | :--- |
| **Trust Navy (Forest Ink)** | `#0b192c` | `bg-forest-ink`, `bg-navy-trust` | **Dominant institutional dark** — navigation bar, dark hero sections, card borders, primary typography gravity. |
| **Royal Trust Blue (Lime Voltage)** | `#2563eb` | `bg-lime-voltage`, `bg-trust-blue` | **Primary CTA & Functional Punctuation** — primary action pills, active tab pills, confirm buttons, primary highlights. |
| **Sky Light Blue** | `#0ea5e9` / `#38bdf8` | `bg-sky-accent`, `text-sky-accent` | **Accent & status highlights** — modern badges, progress tracks, active indicators, tech badges. |
| **Deep Midnight** | `#06152d` | `bg-spruce` | Deep navy tonal contrast for hero section borders and secondary dark accents. |
| **Soft Ice Mist (Linen Mist)** | `#dbeafe` / `#eff6ff` | `bg-linen-mist`, `bg-ice-blue` | Soft sky wash for table row highlights, verified tags, and subtle pill containers. |
| **Signal Blue** | `#0284c7` | `bg-signal-blue` | Technical indicators, courier identifiers, and informational badges. |
| **Alarm Red** | `#ef4444` | `bg-alarm-red` | Critical alerts: fake rider claims, fraud warnings, cancelled orders. |
| **Charcoal** | `#334155` | `text-charcoal` | **Primary readable body text** — clean slate typography with optimal contrast. |
| **Obsidian** | `#0f172a` | `text-obsidian` | High-contrast display headlines and section headings. |
| **Pebble** | `#94a3b8` | `text-pebble`, `border-pebble` | Muted secondary text, placeholder copy, subtle structural dividers. |
| **Slate** | `#64748b` | `text-slate-wise` | Supporting helper labels, timestamps, and subdued icons. |
| **Fog** | `#f1f5f9` | `bg-fog`, `border-fog` | Card surfaces, tab switcher tracks, and subtle table headers. |
| **Paper** | `#ffffff` | `bg-paper` | Base page canvas, clean modal interiors, and input surfaces. |

---

## 2. Shape & Border Radius Tokens

| Component | Radius Value | Tailwind Class | Usage Rule |
| :--- | :--- | :--- | :--- |
| **Buttons** | `9999px` | `rounded-full` | **All buttons are pills by default.** Professional, friendly, modern. |
| **Tags / Badges** | `9999px` | `rounded-full` | Status labels, courier badges, category chips. |
| **Nav Segments** | `9999px` | `rounded-full` | Active navigation links and segmented filter controls. |
| **Inputs** | `10px` | `rounded-[10px]` | Form inputs, select dropdowns, textareas. |
| **Standard Cards** | `10px` / `14px` | `rounded-[10px]` | Standard KPI cards, table containers, settings panels. |
| **Large Cards** | `28px` | `rounded-[28px]` | Dark section hero cards (Trust Navy gradient blocks). |

---

## 3. Typography Rules

* **Display Headlines:** Inter weight **900 (Black)**, tightly tracked (`tracking-[-0.03em]`), commanding authority and modern fintech aesthetic.
* **Section Headings:** Inter weight **700 (Bold)**, size 20px–32px, `tracking-[-0.015em]`.
* **Body Copy:** Inter weight **400 / 500**, color Charcoal (`#334155`).
* **Micro Labels:** Inter weight **600 / 700**, size 11px–12px, uppercase with `tracking-wider`.

---

## 4. Key Component Patterns

### A. Primary CTA Pill Button
* Fill: `bg-trust-blue` (`#2563eb` / `bg-lime-voltage`)
* Text: `text-white`, Inter weight 700
* Radius: `rounded-full` (9999px)
* Hover: `hover:bg-blue-700 hover:shadow-md transition-all`

### B. Outlined Secondary Pill Button
* Fill: `bg-paper` (`#ffffff`)
* Border: `1px solid #0b192c` (`border-forest-ink`) or `border-slate-300`
* Text: `text-forest-ink` (`#0b192c`), Inter weight 600
* Radius: `rounded-full`

### C. Segmented Filter Tabs
* Track container: `bg-fog p-1 rounded-full border border-slate-200`
* Active Tab: `bg-trust-blue text-white font-bold rounded-full shadow-xs`
* Inactive Tab: `text-charcoal hover:text-obsidian hover:bg-white rounded-full`

### D. Dark Section Hero (Trust Navy Block)
* Background: Gradient from `#0b192c` to `#1e3a8a`
* Radius: `rounded-[28px]`
* Headline: Pure white text with sky-accent badges
* Body: `text-blue-100/90`
