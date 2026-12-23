# AUTO 1 quotation system — rules for integrating Figma designs

Read this before turning a Figma frame into code here. This repo is **not** a component-based app: it is a few hand-written static HTML files with inline CSS and JS, served as-is by GitHub Pages. Figma output (React, Tailwind, shadcn…) is a reference to translate, never code to paste.

Live site: https://nobphawat3195-lgtm.github.io/AI-BOT/quotation.html · UI language: Thai (`<html lang="th">`).

## 1. Project structure

```
quotation.html   ← the product (~250 KB): quotation editor + dashboard, history, customers, reports, settings
guide.html       ← user manual: animated 8-step reel, full manual in 11 chapters with real screenshots (assets/guide/*.webp, sample data only), FAQ; prints as an A4 handout (`.js-print`). Update its text and screenshots whenever a label, price rule or service fee changes
lite.html        ← AUTO 1 LITE: separate black-and-white quotation page for old phones. Plain ES5, no CSS variables/grid, no images, fonts or animation, own draft key `autoPartsLiteDraft`; pricing, discount and VAT rules copied from quotation.html — change both when a rule changes
crm.html         ← separate mobile/iPad CRM for credit customers (own page, own code; not analysed in depth)
index.html       ← separate "AI Trading Bot" page (unrelated to quotations)
assets/bg/       ← WebP photo(s) for the living background + README.md (how to swap a photo)
nobphawat3195-lgtm.github.io/   ← legacy copies, leave alone
```

- No package.json, no bundler, no framework, no lint config, no tests in the repo, no CI workflow. Deploy = merge to `main`.
- Each page is one file: `<style>` in `<head>`, markup, one `<script>` at the end of `<body>`. Keep it that way; do not introduce a build step.
- Preview locally: `python3 -m http.server 8765` from the repo root, then open `http://localhost:8765/quotation.html`. Relative asset paths (`assets/bg/…`) must keep working under the `/AI-BOT/` sub-path on GitHub Pages.
- Verification is done with Playwright (chromium) against the served page; see "Before you ship" below.

### `quotation.html` layout

| Part | Where (search for) |
|---|---|
| Base CSS + tokens | first `<style>`, `:root{` (line ~9) |
| Premium screen theme | `PREMIUM SCREEN THEME (screen only)` (~L258) |
| Motion layer (Aurora, Spotlight, …) | comment banners from ~L514 |
| Finish layer (glass, hairlines, grain) | `FINISH LAYER` (~L664) |
| Home hero + app views CSS | `.view`, `.stat-card`, `.service-card` (~L1043+) |
| AMG chrome-silver theme (overrides the palette) | `@media screen{ :root{…}` (~L1184) |
| Garage hero clip SVG + canvas FX | `.clip`, `mountClipFx` |
| Living background | `LIVING BACKGROUND` CSS (~L1450) and JS `mountLiveBg` |
| Print rules (paper sheet) | `@media print{` (~L1608 and ~L1768) |
| Views markup | `<section id="view-home|services|quote|customers|history|reports|settings|contact" class="view">` |
| App JS | single `<script>` (~L2466–L4213) |

CSS is **layered, later wins**: base → premium → finish → AMG → print. A new rule that must beat an older one goes in the matching late layer, not in an earlier block.

## 2. Design tokens

Plain CSS custom properties on `:root`, redefined per layer (there is no token file, no Style Dictionary, no transform step). Hex values are copied by hand.

```css
/* base (L9) */
--navy0:#0b1a2e; --navy1:#0f2a4a; --navy2:#12345f;
--blue:#1e6fff; --blue2:#4d9fff; --cyan:#48d8ff;
--amber:#ff8a1e; --gold:#ffc861; --green:#0fa968; --red:#e0334f;
--font:'Kanit',sans-serif;                 /* the document font; the user's font picker overwrites it */
--ink:#e8f1ff; --sub:#93aacd; --line:#24334f; --line2:#1b2740;
--bg:#05090f; --card:rgba(14,23,40,.82); --panel:rgba(18,29,50,.72);
--input-bg:rgba(6,11,21,.66); --th-bg:rgba(30,111,255,.12); --th-ink:#a9c8ff;

/* finish layer (L670): chrome-only extras */
--font-display:'Chakra Petch','Kanit',sans-serif;   /* chrome/labels only, never the document body */
--obsidian:#04070d; --glass:rgba(13,21,36,.72); --platinum:#c9d6e8; --champagne:#e8c98a;

/* AMG layer (L1185) — the look on screen today */
--bg:#050b17; --ink:#eef2f8; --sub:#a9b6ca; --blue:#2e6bff; --blue2:#8fb8ff;
--chrome:linear-gradient(135deg,#f7f9fc,#bac4d2 32%,#6e7a8c 50%,#e4e9f0 68%,#98a4b6);
--card-fill / --glass-fill   /* navy gradient panels */
```

Current visual direction: **navy + chrome/silver + electric blue, yellow/gold as the accent**. Map Figma colour styles/variables onto these names; add a new variable only when no existing one fits, and put it in the layer where it is used. In `@media print` the same variables are reset to a white paper palette (`--ink:#0f1e33; --bg:#fff; …`), so anything that uses variables prints correctly for free; hard-coded colours do not.

The living background has a CSS-only **cinematic pass** (`.lb-cine`: god rays, anamorphic flare, bokeh, light sweep, vignette; transform/opacity only, no blend modes for cost). In the light theme the backdrop is the dark film scene and the cards stay white; text that sits directly on the backdrop is switched to light. Since PR #58 there is a light/dark screen theme (`html[data-theme]`, toggle saved in `auto1UiTheme`; with nothing saved the inline `<head>` script follows `prefers-color-scheme`) and the default document font is IBM Plex Sans Thai with Thai fallbacks. **Light = pearl + gold** (`#faf6ee` page, `#fffdf9` cards, gold `#9a6d14`/`#c49a3c` accents, faded sepia workshop photo); **dark = AMG chrome blue** (opaque navy cards, chrome gradient headings). Both live in the `THEMES` block just before PAPER SHEET. Full cinematic motion runs on the home view only; on every other view the background is calm (cine layer hidden except the vignette, background animations paused, video paused) so the work pages stay smooth.

Typography: Thai-first. The first-paint Google Fonts `<link>` (with `preconnect`) carries only the faces on screen at load: IBM Plex Sans Thai 400–700, Kanit 200–400 (HUD) and Chakra Petch 500–700. The picker's other fonts (Noto Sans Thai, Kanit full, Sarabun, Prompt, Mitr, Itim, Srisakdi, Chonburi, Charmonman, Trirong) load on demand through `ensureFont(name)` / `FONT_QUERY`, called from `setFont`; a new picker font needs an entry there. Body is `var(--font)`. Never set document text with a hard-coded family; `setFont(name)` swaps `--font` at runtime.

Spacing, radii and shadows are literal px values per component (no scale tokens). Typical: radii 7–16px, panels 14–22px, shadow `var(--glow)`.

## 3. Components

There is no component library, no Storybook. "Components" are CSS classes plus markup written inline or built as template strings in JS.

| Pattern | Class / id |
|---|---|
| Buttons | `.btn`, `.btn-print` (primary, light chrome), `.btn-ghost`, `.btn-danger`; icon inside `.btn .ico` (17px) |
| Cards / panels | `.panel-card` (+ `.panel-head`, `.panel-sub`), `.stat-card` (inside `.dash-stats`), `.service-card`, `.note-banner`, `.view-head` |
| Nav | `.tn-menu` → `.tn-item` (buttons with `data-view`; the guide link is an `<a>` without it) |
| Tables | quotation `table.items` (inputs in cells), plain tables for history/customers |
| Form fields | `.field`, `label`, `input`; printed twins `.pmirrored` (screen input) + `.pmirror` (print text) |
| Settings rows | `.lb-settings`, `.lb-row` (label · range · output) |

Views are `<section class="view" id="view-NAME" hidden>`; `showView(name)` toggles `hidden`, restarts `.view-enter`, sets `body.dataset.view`, and triggers per-view renderers. Add a view by: new `<section>`, add the name to `VIEWS`, a nav button with `data-view`.

Rendering is imperative: `renderItems()` builds the table rows as HTML strings (always pass user text through `escapeHtml`), `recalc()` recomputes totals, `save()`/`load()` persist state.

## 4. Frameworks & libraries

None at runtime: vanilla JS (ES2020, one global scope, `function` declarations and `const` tables), vanilla CSS. No jQuery, no CDN scripts. Only external request is Google Fonts. Canvas 2D is used for particle FX (`mountClipFx`, living-background sparks). Do not add a library for something CSS or ~30 lines of JS can do.

Motion helpers are all in-file ports of ReactBits-style effects (`mountTilt`, `mountSpotlight`, `mountButtons`, `mountSparks`, `mountReveal`, `countTo`, `mountParallax`) started from `mountMotion()`. New motion follows the same rules:

- Prefer `transform`/`opacity` and individual `translate`/`rotate`/`scale` properties; avoid layout-affecting animation.
- Always honour reduced motion: JS reads `REDUCED` / `HOVERS` (top of the motion section); CSS has `@media (prefers-reduced-motion:reduce){…}`. A `still` state must show a calm final frame, not nothing.
- Decorative layers are `pointer-events:none`, `aria-hidden="true"`, and `display:none` in print (`.no-print`).

## 5. Asset management

- **Logo:** embedded as a base64 JPEG in `<img id="logoImg">` (so it survives offline and prints); users can replace it (`handleLogo`, stored in the draft). Keep `DEFAULT_LOGO_SRC` working.
- **Photos:** `assets/bg/auto1-<id>.webp` (desktop, ≤ ~1500px wide, q≈75) and `auto1-<id>-sm.webp` (640px tall, phones ≤700px / Save-Data). Referenced by relative path from `LB_SCENES` in the script. They are lazy-loaded (one `Image()` probe, `decode()`, then shown); a failed load must degrade silently. `assets/bg/README.md` documents swapping a photo (crop, `ar`, focal point `fx/fy`, hotspot fractions).
- No image pipeline: compress with any tool (Pillow works) before committing; keep `assets/bg/` in the low hundreds of KB. No CDN config.
- **Video:** one muted AI film loop in `assets/video/` (`auto1-workshop.mp4` desktop ≤ ~2.5 MB, `-sm.mp4` phones ≤ ~1 MB, re-encoded from the source with `-preset veryslow -tune film`; H.264, no audio, seamless crossfaded loop). `LB_VIDEO` / `mountBgVideo()` add it over the scene photo after load; skipped for reduced motion, Save-Data or background off; plays only on the home view (paused elsewhere and in hidden tabs); a missing file just leaves the photo. The same clip also plays inside the home hero frame (`mountHeroFilm`, `.hero-film`; `.hero.has-film` hides the drawn car/mechanic, the spark canvas and, at ≤640px, the HUD card; reduced motion / Save-Data get the WebP poster `auto1-<id>.webp` / `-sm.webp`; it runs only while the hero is on screen on the home view and then sets `body.hero-film-on`, which pauses the page background film, so only one video decodes at a time). Two clips take turns, one per visit (`LB_VIDEOS`, last index saved in `auto1BgClip`): `auto1-suspension` (Kling 4.0, low-angle shock/spring fit and a red-hot brake disc, 1280×720, 5.84 s loop, ~0.84 MB / ~0.31 MB) and `auto1-workshop`. First clip: Veo 3.1 AI shot of a mechanic at the engine bay, cut to a 6.8 s loop (seconds 1.2–8 of the source, last 1.2 s crossfaded into its first 1.2 s), 1280×720 CRF 28 (~2.1 MB) and 854×480 CRF 30 (~0.9 MB). In the light theme the home view raises `.lb-scenes` to 0.62 so the film shows; labels sitting directly on it (`.stat-foot-note`, home `.section-label`) get a frosted pill.
- User uploads (car photo, logo) become data URLs inside the saved draft.

## 6. Icon system

No icon font or sprite file. Icons are **inline SVG, 24×24 viewBox, `fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"`** (Feather/Lucide style), always with `class="ico"` and `aria-hidden="true"`:

```html
<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"
     stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="…"/></svg>
```

Size comes from the parent (`.btn .ico{width:17px;height:17px}`, `.tn-bell .ico`, …). Colour is inherited via `currentColor`. For a Figma icon: export as SVG, keep only the paths, normalise to this stroke style, no fixed width/height or fills. The living background has its own hidden `<symbol id="lbi-*">` set (wrench, gear, plug, wheel, nut, battery, oil, car, bolt) used via `<use href="#lbi-…">`. A few emoji (🖼 📷 🗂️ 🖨) still appear in labels; prefer SVG for new UI.

## 7. Styling approach

- Hand-written global CSS, class-based, no methodology (no BEM, no modules, no CSS-in-JS, no Tailwind). Class names are short and descriptive (`.tn-item`, `.stat`, `.lb-scene`); feature groups share a prefix (`lb-` living background, `clip-` hero clip, `tn-` top nav).
- Theme layers are wrapped in `@media screen{…}` so print stays a clean paper document. Anything decorative belongs in a `@media screen` block.
- **Responsive:** desktop-first with `max-width` breakpoints: **900px** (tablet), **700px** (live background swaps to `-sm` image), **640px** (phone; tables scroll inside `.table-scroll`). The nav menu becomes a horizontal scroller at ≤900px. `viewport-fit=cover` is set; use `100lvh`/`100vh` pairs for full-height layers. Check 390×844 and ≥1280 wide.
- **Top bar:** at ≥901px `.topnav` is one sticky row (~60px); up to 1600px the branch name folds into the avatar and items tighten, at ≤1120px tighter still; any leftover menu overflow scrolls sideways. ≤900px uses the bottom tab bar. Don't let it wrap: a wrapped sticky bar ate ~37% of an iPad landscape screen.
- **Touch:** `@media (pointer:coarse)` raises row insert/delete buttons and selects to 36px and checkboxes to 22px (screen only).
- **Loading:** the hero film's `src` is set only after `window.load` (poster first); the page background film uses `preload='none'` so it is fetched only when it first plays.
- Stacking (don't reorder): `.live-bg{z-index:0}` < `body::before` (blueprint grid, 1) < `.wrap` (1) < popovers. `z-index:-1` for the background does not work because `html` and `body` both paint a background.
- Readability over the photo: cards are ~0.8 alpha navy; `--dim` per view (`body[data-view=…] .live-bg`) controls the navy grade; the quote editor is the darkest.
- **Performance (iPhone Safari)** — the `PERFORMANCE` CSS block (after the intro CSS) and `MOBILE` (`(max-width:768px),(pointer:coarse)`) in the script. Rules that keep the page at 60 fps on a 4×-throttled phone:
  - Infinite animations move only `transform`/`opacity` (`translate`/`scale`/`rotate`). Never animate `background-position`, `left`, `stroke-dashoffset`, `filter` or `box-shadow` in a loop (the grid drift, top hairline and totals sheen were converted for this).
  - On touch/small screens: no `backdrop-filter`, no `mix-blend-mode` on the living background, no CSS `filter` on playing video or over animated layers, no film grain, a single vignette, half the background glints, no circuit packets. Before adding a decorative layer, count the full-screen layers: a 3× phone pays ~12 MB per screen-sized layer.
  - Canvas: DPR ≤ 1–1.5 on `MOBILE`, fewer particles, batch strokes by colour, no full-canvas gradient fills per frame (the intro's hot core is the CSS `.ci-heat`).
  - Frame loops run only when visible: `mountLiveBg`'s `tick` runs only on the home view in a visible tab and sleeps when nothing moves (wakes on scroll/pointer); `mountClipFx` stops off-screen; films pause off-home/hidden. Check: the rAF count must be 0 on the quote editor and in a hidden tab.
  - Intro gate: `afterIntro('reveal'|'done', fn)`. While `html.intro` (without `.intro-reveal`) the app underneath is `visibility:hidden` and its animations paused; films, and the background loop wait for the gate. `mountIntro` tears everything down at the end (rAF, timers, listeners, canvas backing store, the `#cineIntro` node; `AUTO1_INTRO.done === true`).
  - `body.lb-on` turns off the dark theme's `background-attachment:fixed` (it repainted the page on every scroll step).

## 8. Business rules that Figma changes must never break

- **Pricing:** default sell = cost × 1.5 (`MARKUP`). Alt category `alt` = (cost × 1.07) × 1.7 and writes 15 into the line's discount cell (`PRICE_CATS`, `setCat`); the 15% is shown, not folded into the price. Example: cost 1,000 → 1,500.00, or 1,819.00 with 15% → 1,546.15.
- **Line discount** (`parseDisc`): each row has a `%` / `บาท` selector (`it.discType`, default pct, `setDiscType`); a typed suffix wins and syncs the selector (`5%` = 5%, `500บ` = 500 baht). The selector is `.no-print`; paper shows the label (`5%` or `500.00 บ`). **Overall discount**: checkbox + number + `บาท`/`%` select. Then **VAT 7%** (checkbox) on the discounted total, **off by default**: the shop's prices already include VAT (its form says ราคารวมภาษีมูลค่าเพิ่ม 7% แล้ว, printed under the totals when VAT is off). The last choice is remembered (`vatPref`, saved with `vatInc:1`; older drafts without it start off), same in lite.html; `ยอดรวมสุทธิ` plus Thai baht-text (`bahtText`). Sample check: costs 1,480 + 650, 5% overall, VAT → 3,195.00 / 3,035.25 / 212.47 / 3,247.72.
- **One price box per row** (`PRICE_MODES`, `priceMode`, `setCat`): the cost column (screen only, header `ราคา / ชนิดราคา`) holds a single number input plus a select saying what the number is: `std` ทุน ×1.5, `alt` ทุน +7% ×1.7 −15%, or `direct` ราคาเต็ม (stored as `it.direct=true` + `it.price`, used as is, no cost needed). Switching the select keeps the typed number and re-reads it; `alt` writes the automatic 15% and leaving it clears that. The resulting sell price shows under the box (`.price-hint`) and in the printed sell column; on phones (≤760px card) the separate sell row is hidden because the hint says it. New rows (`blankRow`) start as `std`. The shop asked for exactly this (like lite.html's single box); don't split it back into separate cost/sell inputs or ✎ toggles.
- **Every branch uses this site** — never write one branch's name, phone or address into a page. `shopDefaults()` has no branch; a new device gets the home reminder `#branchNudge` until it has a branch name and phone. `FIRST_BRANCH` only fills fields missing from old drafts. Settings → **ข้อมูลสาขา** (`#branchCard`, `BRANCH_FORM`, `mountBranchForm`) edits the same fields as the quotation form, both ways. One phone number: `setBranchPhone` writes `shopPhone` and `shopBranchPhone`; read it with `shopPhoneValue()`.
- **Home hero carries no slogan** (the shop asked for an official-looking site): the `h1` is screen-reader only (`.sr-only`, ระบบใบเสนอราคา AUTO 1). Don't put a marketing headline back over the film.
- **Look of the site** (settings → รูปแบบเว็บไซต์, `#lookCard`, `mountLookPicker`): background `look` in `auto1LiveBg` = `auto` (films take turns) / `workshop` / `suspension` / `plain` / `photo` (own picture, `auto1BgPhoto` = `{url, ar}`, ≤1600px, ≤~400 KB, in the backup as `prefs.bgPhoto`), plus the light/dark buttons. `applyLook()` swaps films and photo in place (event `auto1look`, `swapFilm`, `AUTO1_BG.picture`); never reload the page for it, a reload starts a new quotation.
- Cost price and price-category columns are `.no-print`; they never appear on paper.
- The customer's name is **optional** (the shop often quotes by car only): no warning on print or in `validateFields`; a blank customer box prints `ชื่อ` with an empty line to write in; history shows ไม่ระบุชื่อลูกค้า.
- **Printed sheet = `#printSheet`** (since the professional-quotation PR): `buildPrintSheet()` rebuilds it from the form (on save, `beforeprint` and `printQuote`), and the last `<style>` block (**PRINT SHEET**, `ps-` classes) prints only it; `#doc` (the editor) is not printed. Layout: logo + seller legal name/address/tax ID/branch/phone · title ใบเสนอราคา / QUOTATION with เลขที่ / วันที่ / ยืนราคาถึง (Thai dates, Buddhist year) · customer and vehicle boxes · items laid out like the shop's own paper form (AUTO1 Quotation/ใบเสนอราคา): an AI quotation prints **job sets** (`it.grp`, from `aiSetOf`): each set's parts, then its service fee right under them, then a `รวม<ชุด> =` total row (no separate labour section; the shop rejected that); any other quotation prints one list in entry order; continuous numbering, a `รหัสสินค้า (SKU)` column; over 18 rows (sets count their total row) `.ps-dense` tightens the rows so it stays on one A4 · terms + totals (รวมเป็นเงิน, ส่วนลด, ราคาหลังหักส่วนลด / ราคายังไม่รวมภาษีมูลค่าเพิ่ม, ภาษีมูลค่าเพิ่ม 7%, จำนวนเงินรวมทั้งสิ้น) · amount in words · 3 signatures (ผู้เสนอราคา, ผู้อนุมัติ, ลูกค้า). Long lists: `thead` repeats, rows never split, `.ps-end` (totals → signatures) stays together; ≤14 lines use `.ps-fill` (min-height 236mm) so the signatures sit at the foot. lite.html builds the same sheet with tables (`buildSheet`).
- **Shared helpers:** `/* SHARED-HELPERS:START … END */` (roundMoney, bahtText, tax-ID mod-11 check, Thai dates, doc-number series, item types) is byte-identical ES5 in quotation.html and lite.html; `node tests/bahttext.test.js` extracts it from both files, checks they match and tests it. Every money figure is rounded with `roundMoney` where it is made (unit price, line, discount, each total) and words are made from the rounded total. Dates are local (`localISO`, never `toISOString`).
- **Older notes on the editor's own print rules below still describe `#doc`, which no longer reaches paper.** `@media print` forces `#view-quote` only, white paper palette, hides the whole motion layer. Item-table columns are **percentages** (phones print with a narrow layout width, px columns overflow); the description column takes the rest so ordinary part names stay on one line. On paper the shop card is hidden and its details print as small text under the logo (`#shopSmall`, filled by `syncPrintMirrors`); the customer card spans the sheet with a large car photo (`.photo-box.has-photo`). `syncPrintMirrors` also sets `html[data-psize]` (xl/lg/md/sm by row count) which scales the table letters, and `#doc` pins signatures/notes to the page foot so short quotations fill the A4. The last block in `<style>` is the **PAPER SHEET** layer: white letterhead (no dark banner, so it reads with print-backgrounds off), customer facts in one framed box, empty photo/hints hidden, navy-ruled table and totals. `#doc` min-height is **236mm** (set in the last print block; Safari on iPad prints ~25–30mm header/footer margins and 248mm pushed the foot note onto a blank page 2). The print item table uses `table-layout:auto` because iPad Safari honours fixed percentages to the letter and long amounts spilled past the cell edge; `html[data-numlong]` (any line ≥ 100,000) prints the figures a size smaller. Test with 25–30mm top/bottom margins and real fonts (the sandbox can't reach Google Fonts; serve `@fontsource` files through a Playwright route). After any layout change, print the quote to PDF and confirm 1 page.
- Persistence is `localStorage` only, per device: `autoPartsQuotationDraft`, `autoPartsSkuCatalog`, `autoPartsQuoteHistory`, `auto1LiveBg`, `auto1UiTheme` (light/dark screen theme; light is the default since PR #58), `auto1BgClip` (index of the background film shown last, so visits alternate), `auto1DocSeq` (`{day:'YYYYMMDD', n}` last used number of the per-day series QT-YYYYMMDD-NNN, shared with lite.html, saved in the backup as `prefs.docSeq`; `nextDocNo` also skips numbers found in history), `auto1AiLearn` (SKU/qty corrections the AI learned, by normalised wording), `auto1LastBackup` (ISO time of the last backup file; the home nudge `#backupNudge` shows after 7 days or if never backed up while there is history), `auto1IntroDay` (local date the cinematic intro last played; it plays once a day, tap / Esc / ข้าม to skip, never with reduced motion; decided by an inline `<head>` script so the page never flashes. The intro (`#cineIntro`, `mountIntro`) is ~3 s: dark → light slit → camera rush with chrome rings → impact at 1000 ms (flash, shake, shockwave, canvas spark burst) → AUTO 1 + Thai title slam → fly-through into the app; CSS transforms/opacity + one canvas whose sparks are a pure function of time; `AUTO1_INTRO.seek(ms)` freezes a frame for screenshots), and `autoPartsLiteDraft` for lite.html. Wrap access in try/catch; never rename a key without a migration.
- **Backup / restore** (settings view, `#backupCard`; `exportBackup`, `importBackup`, `mergeBackup`): one JSON file `AUTO1-backup-YYYY-MM-DD.json` = `{app:'AUTO1-quotation', version:1, history, sku, draft, prefs}`. Restore always **merges**, never deletes: history union by `id`, newest first, capped at `HISTORY_MAX` (2000); SKU pairs by `normThai(name)` with this device winning; shop fields copied only where this device is blank or still at `shopDefaults()`; logo only if still the default; the quote in progress only when this device has no named item and no customer. A file without `app:'AUTO1-quotation'` is rejected. Any new localStorage data must be added to the backup file and to `mergeBackup`.
- **AI quotation** (`AI_RULES`, `aiReadText`, `aiBuildRows`, `aiOpen`/`aiApply`; button `🤖 จัดใบอัตโนมัติ` beside the paste box). The shop's knowledge from Drive `SKU AUTO1.xlsx` is written into `AI_RULES`: each job has keys (Thai spellings, longest wins after `normThai`), the part SKU (`S-…` rows), `pair` (fitted in pairs → qty 2 unless a side ซ้าย/ขวา/LH/RH or a count is given), labour rows (`ค่าบริการ…` SKU + price, `per:'job'` once or `per:'side'` × parts), `align` (adds `ตั้งศูนย์ล้อ` 450 once for suspension/steering work; the dialog can switch it off) and a category (`AI_GROUPS`). Shop rules agreed in chat: cost = the supplier's final price per piece (net column ÷ qty; any supplier discount is already in it) × 1.5; `คู่ละ` = price ÷ 2 per piece × 2; lower control arm labour = 400 per side shown, 50% off, a pair nets 400 (no SKU in the file yet); front shocks/arms/ball joints/links always in pairs; front brake pads = 1 set. Input: LINE text (`อันละ/คู่ละ/ตัวละ…`), a spreadsheet price list pasted with tabs (name ⇥ genuine ⇥ replacement ⇥ note, columns keep their place) or the same as spaced text (decimals mark money, so `555 JAPAN` stays a note); `รุ่นรถ`/`ทะเบียน` lines or a lone model (T32, BR-V) fill `custCar`. The pick dialog (`#aiDialog`, moved to `<body>` so the phone tab bar can't cover it) ticks lines, chooses genuine/replacement per line, and can build **two sheets** (`AI_SHEETS`, bar `#aiSheetBar`; `#sheetLabel` prints `(ราคาแท้)`/`(ราคาทดแทน)` under the title). Rows get `grp`; `renderItems` then draws a `tr.grp-row` heading with the category subtotal before each category (screen + paper), so **never index `#itemsBody` children**, use `rowEl(i)` (`tr[data-i]`). Rows get `grp` = their **job set** (`AI_SETS`/`aiSetOf`/`aiSetOrder`): ชุดโช้คอัพหน้า (shock + mounts, mount bearings/rubbers, bump stops, boots, spring seats), ชุดโช้คอัพหลัง, ชุดปีกนก / ลูกหมากช่วงล่าง (arms, ball joints, stabiliser links/bushes, tie rods, rack ends, wheel bearings/hubs), ชุดแร็คพวงมาลัย, ชุดระบบเบรค, one set per fluid (ชุดน้ำมันเบรค…), other systems by group, อื่นๆ, and ตั้งศูนย์ล้อ last; parts first, the set's service fee under them. Labour prices follow the SKU file (the shop confirmed: front shock 600 per pair, rear shock 200 for the pair — one row, printed 400 −50%), and every service-fee row is written like the shop's form (`aiLaborRow`): full price = SKU price × 2 with 50% off, so the net is the SKU price (wheel bearing 1,200 −50% = 600, alignment 900 −50% = 450); **per-side jobs** (`perSide`: lower arms, disc grinding) are written **per pair** (`perSideShape`), as the shop asked: 1 × 800 −50% = 400 for two sides (front + rear grinding: 2 × 800 −50% = 800); an odd side count is n × 400 −50%. Their names carry no ข้างละ. Brake pads/shoes carry **no** ชุดซ่อมเบรค service fee (the shop said changing pads needs none); the grinding is their service. A line that is only a car model (`วีออส08`, `VIOS 14-17`) fills the car and is not an item. **A service the shop types itself** (a line starting ค่าบริการ/ค่าแรง/ค่าเปลี่ยน/บริการ, `AI_SERVICE_RE`, or a pure-work job in `AI_SERVICE_JOBS`: grind, align, balance, rotate, nitro, patch, air-con service) is never a part with ×1.5: with a price, that price is the full fee shown less 50% (`เจียรจานแบบประชิด 800` → 800 −50% = 400) and the job's automatic fee is not added again (`typedService`); without one, the job's own fee is used. Fluids and parts without a SKU stay parts. **Brake pads always get disc grinding** (`GRIND_LABOR` 60301209 ค่าบริการเจียร์จานเบรก-แบบประชิด, 400 × sides −50%: a pair of discs nets 400): front pads → 2 sides, rear pads → 2 more, in ชุดระบบเบรค, skipped for an axle whose new discs are on the quote (`GRIND_FOR`) or when the text already names เจียร์จาน; the checker flags pads without it. **Brake cleaner** (`BRAKE_SPRAY`, สเปรย์ทำความสะอาดเบรค Liquid Moly, 390 a can as the selling price, `direct`, no ×1.5): 2 cans per axle whose pads/shoes change (front pads; rear pads or shoes), in ชุดระบบเบรค, unless a spray line is already typed (rule `brakeSpray`); the checker flags pads without it. Its SKU is still blank: the shop will send it, then set `BRAKE_SPRAY.sku`. **Dust boots** (ปลอกกันฝุ่น, ยางกันฝุ่นโช้ค, …ติดกันกระแทก) belong to ชุดโช้คอัพหลัง (`shockBootR`); only wording with หน้า goes to the front set (`shockBoot`). Front/rear twins are settled by the whole line, not just the matched key (`aiFrontRear`, `AI_FRONT_REAR`: shockBoot/shockBootR, bumpF/bumpR, mountF/mountR, shockF/shockR): หน้า anywhere → front, หลัง → rear (the check runs on normThai'd text, where หน้า reads หนา). Supplier lists come in any order: rows are sorted into sets, and bare accessory words have their own keys (เบ้าโช้ค → front mount, ยางกันกระแทก → front shock bump stop, never ยางกันกระแทกปีกนก; กันฝุ่น/ยางกันฝุ่น → rear boot). When only rear shocks are on the quote, unmarked front-type accessories (`AI_FRONT_ACC`: mounts, mount bearings/rubbers, bump stops, spring seats) follow them to ชุดโช้คอัพหลัง (rear twin part where one exists, else `setOverride`). The sheet name (`.ps-sheet`) under QUOTATION; AI rows are typed `part`/`labor`. Every apply can be undone from the toast. Learning: editing the SKU or qty of an AI row stores it under the line's wording in `auto1AiLearn` (exported in the backup `prefs.aiLearn`, merged without overwriting). The job menu (`AI_MENU`) adds job words to the paste box. Smarter reading: `aiStripCar` moves car models written inside a line (VIOS 14-17, วีออส, BRV16-17, CT09…, `CAR_MODELS_EN`/`CAR_MODEL_TH`) out of the item name into the vehicle; `aiCalc` works out `650x2` (qty 2), `1,200/2` (600 each), `250+100`, and a supplier discount after a price (`tociko-20%`, `ลด 43%`, applied to the last price on the line, i.e. the replacement column); quantity units `4 ลิตร`/`ลิตรละ` set qty and unit; `aiFuzzy` (edit distance on mark-less spelling, ≤1–2 letters) maps misread words to a job and `aiFixName` prints the catalogue spelling. The dialog tags such lines `คำนวณ …` / `แก้คำที่อ่านผิด`. To add a job or fix a price, edit `AI_RULES`; keep labour SKUs/prices in step with the shop's file.
- **ผู้ช่วย AI ตรวจใบ** (`#aiCheck` under the item table, `aiCheck`/`aiCheckRender`/`aiCheckFix`, re-run 300 ms after every `recalc`): an on-device reviewer, no network or API key. It flags, each with a one-tap fix where one exists: a pair part (rule `pair`) at qty 1 with no side → 2; a job whose service fee is missing (by labour SKU or name, honouring `skipLaborIf`) → inserts `aiLaborRow` after the set; suspension/steering work without alignment → adds it; a missing SKU the rules/catalogue know; a duplicate line → merge; no price; no car; a sell price more than 35% away from what the shop usually quotes for that wording. The price memory is `auto1AiLearn.prices` (normalised name → last 6 sell prices, filled by `aiRememberPrices` whenever a quotation is logged to history; merged on restore without overwriting). Screen only (`.no-print`).
- **Reading photos / PDFs** (`📷 อ่านรูป / PDF` beside the AI button, `aiReadFile`): runs fully on the device, nothing is uploaded. Photos go through Tesseract.js 5.1.1 (LSTM, `tha`+`eng` best_int), PDFs through pdf.js 3.11.174's text layer; both are vendored in `assets/ocr/` (~13 MB with licences) and loaded only on first use (`loadScriptOnce`, the worker caches the models). `ocrPrepare` upscales/greys the photo (a local-threshold black-and-white pass was tried and read worse), `ocrJoin` glues Thai glyphs by gap, `ocrRebuild` turns positioned words into the text the AI reader already understands: supplier lines with a discount % become `name ใช้ q อันละ <net amount ÷ q>`, two-price lists become tab rows with columns placed by x position; `ocrMoney` refuses >6-digit integers (part numbers); on a line written with decimals only decimal tokens inside a price column count as money. Benchmark: the Lapatchai BR-V photo reads 42/43 lines with the right job and prices. `thaiFix` maps PDF private-use Thai glyphs (U+F700–F71A) and `ํา` back to real characters; `aiMatch` falls back to matching without vowel/tone marks (`aiSkel`); `AI_JUNK` drops header/total/letterhead lines; unknown OCR lines without a price start unticked. The text lands in the paste box so the shop can correct it, then the pick dialog opens.
- Public JS hooks used by markup `onclick`/tests: `recalc`, `showView`, `parsePasteText`, `setCat`, `AUTO1_BG` (`set`, `next`, `show`, `preload`, `prefs`). Keep their names.

## 9. Translating a Figma frame, step by step

1. `get_design_context` for the node → treat the React/Tailwind output as a spec. Extract colours, type scale, spacing, radii, effects.
2. Map colours to existing variables (§2). Only add a variable when truly new.
3. Write plain HTML + CSS in the right layer (screen-only styling inside `@media screen`), reuse `.btn`, `.panel-card`, `.field`, `.ico` before inventing classes.
4. Icons → inline SVG per §6. Images → WebP under `assets/<area>/`, relative path, `-sm` variant for phones if large.
5. Mobile first check at 390px, then 900/1280; add motion only with a reduced-motion path.
6. Keep Thai copy exactly as designed (don't "fix" wording); labels in the quote editor must stay in sync with `README`/`guide.html` (the guide mirrors real labels and numbers).

## 10. Before you ship

- Console clean: no `pageerror`; the only acceptable failed request in a sandbox is Google Fonts.
- **`node tests/ai-rules.test.js`** (Playwright, opens quotation.html from disk): every AI/pricing rule the shop agreed in chat, as paste-text → expected rows (qty, net, set), plus VAT-off default and optional customer name. Run it before shipping any change to pricing, `AI_RULES`, sets or service fees, and **add a case for every bug the shop reports**, so a fixed bug cannot come back.
- **`node tests/branch-look.test.js`** (Playwright over http): no page names one branch, branch details and phone reach the paper, existing devices keep theirs, look picker, backup. Test storage over http, not `file://`: Chromium can lose file:// localStorage on a reload.
- Quote regression: paste `โช๊คอัพหน้า TOKICO ราคา 1480` + `ผ้าเบรคหน้า ราคา 650`, confirm 2,220.00 / 975.00, discount/VAT totals as in §8.
- Print to PDF (A4): exactly 1 page, no background, no cost column.
- Views: home, quote, services, settings render and are readable over the background; nav still switches views.
- Reduced motion (`reducedMotion:'reduce'`): no running animations in decorative layers.
- No horizontal overflow at 390px.
- Workflow used in this repo: develop on the assigned branch, push, open a draft PR (use the repo PR template if one is added), mark ready, squash-merge, then merge `origin/main` back into the branch.
