---
name: TechHub Learning
description: A study-desk library for Vietnamese technology students, printed and marked up by hand.
colors:
  correction-blue: "#1d4ed8"
  correction-blue-deep: "#143bb0"
  blue-tint: "#e2eaff"
  correction-red: "#c22a2a"
  red-deep: "#8f1d1d"
  red-tint: "#fbe9e7"
  amber: "#8f5200"
  amber-tint: "#fff1d4"
  highlighter: "#ffe45c"
  ink: "#101824"
  ink-2: "#243347"
  ink-3: "#435164"
  paper: "#eef1f4"
  paper-deep: "#e3e9ef"
  sheet: "#ffffff"
  sheet-2: "#f6f8fa"
  rule: "#cbd4df"
  rule-strong: "#96a4b6"
typography:
  display:
    fontFamily: "Bahnschrift, DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"
    fontSize: "clamp(2.65rem, 5vw, 4.4rem)"
    fontWeight: 600
    lineHeight: 1.04
    letterSpacing: "-0.028em"
  headline:
    fontFamily: "Bahnschrift, DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"
    fontSize: "clamp(1.8rem, 2.8vw, 2.45rem)"
    fontWeight: 600
    lineHeight: 1.12
    letterSpacing: "-0.028em"
  title:
    fontFamily: "Bahnschrift, DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"
    fontSize: "1.4rem"
    fontWeight: 600
    lineHeight: 1.22
    letterSpacing: "-0.018em"
  body:
    fontFamily: "Segoe UI, Segoe UI Variable Text, system-ui, -apple-system, Helvetica Neue, Arial, sans-serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.68
    letterSpacing: "0em"
  label:
    fontFamily: "Cascadia Mono, Consolas, SFMono-Regular, ui-monospace, monospace"
    fontSize: "12.5px"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "0.08em"
  button:
    fontFamily: "Segoe UI, Segoe UI Variable Text, system-ui, -apple-system, Helvetica Neue, Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "0.005em"
rounded:
  hairline: "1px"
  sm: "2px"
spacing:
  container-pad: "28px"
  section-rhythm: "76px"
  block: "24px"
  tight: "8px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.button}"
    rounded: "{rounded.sm}"
    padding: "0 18px"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.correction-blue}"
    textColor: "{colors.sheet}"
  button-secondary:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    typography: "{typography.button}"
    rounded: "{rounded.sm}"
    padding: "0 18px"
    height: "44px"
  input-text:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "10px 12px"
    height: "44px"
  nav-link:
    backgroundColor: "transparent"
    textColor: "{colors.ink-2}"
    typography: "{typography.button}"
    padding: "9px 12px"
  tag-chip:
    backgroundColor: "{colors.sheet-2}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.sm}"
    padding: "5px 9px"
  status-chip:
    backgroundColor: "{colors.blue-tint}"
    textColor: "{colors.correction-blue}"
    typography: "{typography.label}"
    rounded: "{rounded.hairline}"
    padding: "4px 7px"
---

# Design System: TechHub Learning

## Overview

**Creative North Star: "The Marked-Up Handout"**

TechHub looks like a week of coursework on one desk: a photocopied handout, a sheet of graph paper, a library catalog card, a red pen someone used to correct a claim, and a highlighter run over the one sentence that matters. The interface is paper, not glass. Every screen is a document being read, annotated, approved, or filed — because the product's job is to move study material through a human review process and into a shared library.

The world is dense and frontal. Information sits in ruled bands and catalog rows rather than floating cards; headings are set in a condensed technical face; metadata is stamped in monospace; index numbers, section numerals, and file extensions behave like marks on a printed page. White sheets sit on a cool grey paper ground, and the only saturated colors are the ones a person would physically add: blue pen for links and focus, red pen for stamps and corrections, amber for a pending decision, yellow for a highlighter.

Nothing is polished for its own sake. Sheets are flat at rest, rules are hairlines, corners are nearly square, and motion is a 140 ms state change. The reward for craft goes into composition and typography — punched holes, folder tabs, double-ruled approval stamps, worksheet-lined textareas — not into gloss.

**Key Characteristics:**
- Paper-and-ink material: cool grey ground, white sheets, near-black ink.
- Document composition: numbered sections, ruled bands, catalog rows, index numerals.
- Annotation color discipline: blue and red are marks, never fills.
- Technical type: condensed display, humanist body, monospace metadata only.
- Flat at rest; depth appears only when a sheet is lifted.
- Near-square geometry: 2px radius, 1px rules, tab notches, punched holes.

## Colors

A four-ink print job on cool paper: one near-black, one blue, one red, one amber, plus a highlighter that never becomes a surface.

### Primary
- **Correction Blue** (#1d4ed8): links, focus rings, active filter states, the "approved" verdict, and the hover fill of a primary button. It is the reader's pen — it points and confirms.
- **Correction Blue Deep** (#143bb0): link hover only.
- **Blue Wash** (#e2eaff): the approved status chip and the 3px focus halo; never a page background.

### Secondary
- **Correction Red** (#c22a2a): approval stamps, the AI nav mark, danger outlines, and the red double rule that opens the contribution section. It marks a decision, not a mood.
- **Red Deep** (#8f1d1d): rejected-state text and error copy for contrast.
- **Red Wash** (#fbe9e7): rejected status chip and error notice.

### Tertiary
- **Review Amber** (#8f5200): pending status text only. Paired with **Amber Wash** (#fff1d4).
- **Highlighter Yellow** (#ffe45c): text selection and the single highlighted phrase in a hero or note. It is a marker stroke, never a card fill or a button.

### Neutral
- **Paper** (#eef1f4): the page ground, plus a 24px/120px blue-grey graph grid at 4–7% opacity.
- **Paper Deep** (#e3e9ef): the AI band, hovered nav items, disabled fields, hidden-status chips.
- **Sheet** (#ffffff): every document surface — hero sheet, catalog page, form panel, article body.
- **Sheet 2** (#f6f8fa): file-extension tiles, tag chips, neutral notices.
- **Ink** (#121a26): body copy, headings, primary button fill, 1px structural rules.
- **Ink 2** (#35435a): secondary copy, nav labels, table content.
- **Ink 3** (#5f6b7c): metadata, captions, descriptions, disabled labels.
- **Rule** (#d3dae3): internal dividers and worksheet ruling.
- **Rule Strong** (#a9b4c2): the outer edge of a sheet, input borders, tag outlines.

### Named Rules
**The Annotation Rule.** Blue and red are marks made *on* paper, never paper themselves. A screen may use blue or red as a fill only for a status chip or a focus halo smaller than 40px tall; everything else stays ink on sheet.

**The One Highlighter Rule.** Yellow appears at most once per screen, on at most one phrase. Its scarcity is what makes it read as a decision about what matters.

## Typography

**Display Font:** Bahnschrift (with DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui)
**Body Font:** Segoe UI (with Segoe UI Variable Text, system-ui, Helvetica Neue, Arial)
**Label/Mono Font:** Cascadia Mono (with Consolas, SFMono-Regular, ui-monospace)

**Character:** A German-condensed technical face against a humanist UI face, with typewriter labels holding the two together. The pairing reads like a printed course packet assembled by an engineer: authoritative headings, comfortable reading text, and metadata that looks typed into a form.

Bahnschrift is a Windows system face chosen for Vietnamese diacritic coverage; no webfont is downloaded. That constraint is deliberate — the page must render correctly offline and inside a university lab image.

### Hierarchy
- **Display** (600, `clamp(2.35rem, 5vw, 4.1rem)`, 1.02, −0.028em): page and hero headlines only. One per screen.
- **Headline** (600, `clamp(1.5rem, 2.5vw, 2.15rem)`, 1.1): section openings, article titles, panel titles.
- **Title** (600, 1.2rem, 1.1): catalog-row titles, subject names, comment headers.
- **Body** (400, 16px, 1.7): reading copy, capped at 68ch for descriptions and 72ch for article prose.
- **Label** (600, 9.5–10px, uppercase, 0.09–0.14em): catalog metadata, status chips, stamps, folder tabs, section numerals, file sizes.

### Named Rules
**The Typed-Metadata Rule.** Monospace is a material, not a style. It may only carry data the system generated or the user typed into a form — dates, counts, extensions, status, IDs, ranks. Never set a sentence, a description, or a marketing line in it.

**The Two-Line Rule.** A heading never exceeds two lines at its viewport's size. If it would, shorten the copy; do not shrink the type below the clamp floor.

## Layout

The page is a single centred document column, max 1180px with 28px gutters, sitting on the graph-paper ground. Sections are separated by a 76px top rhythm and opened by a ruled section head: a square section numeral, a display heading, and an optional right-aligned action on the same baseline as a 1px ink rule.

Recurring structures:
- **Hero:** two columns — a punched binder sheet with a stamped status and a ruled contents list on the right. Collapses to one column at 1080px.
- **Catalog:** two columns of full-bleed rows with a 52px gutter, each row opened by a 1px ink rule. One column below 980px.
- **Subject folders:** `repeat(auto-fit, minmax(215px, 1fr))` so a 1024px viewport holds four tabs and a phone holds one.
- **Detail:** `minmax(0, 1fr) 340px` with areas `head / read file`, 40px row gap and 52px column gap. The file card becomes a full-width block below the reading column at 980px.
- **Forms:** 0.82fr / 1.18fr split, 56px gap, with the aside sticky at `top: 118px`.
- **Dashboard:** a 2-up metric band over a chart-plus-legend sheet, then two-column lists.

Responsive steps are 1080px (hero and detail collapse), 980px (catalog, dashboard, and form split collapse), 680px (single-column, compact masthead, hidden role chip), and 420px (smallest action wrapping). Spacing stays generous; nothing is hidden to make a breakpoint fit except the role chip and secondary metadata already repeated elsewhere.

## Elevation & Depth

Depth is printed, not rendered. The default is flat: a sheet is a white rectangle with a 1px edge sitting on paper. Only two shadows exist, both offset downward with a negative spread so they read as a sheet resting on a desk rather than a glow around a box.

### Shadow Vocabulary
- **Sheet rest** (`box-shadow: 0 1px 0 rgba(18,26,38,0.04), 0 18px 38px -22px rgba(18,26,38,0.34)`): the hero binder sheet and the form panel — surfaces that represent a physical page on the desk.
- **Sheet lift** (`box-shadow: 0 2px 0 rgba(18,26,38,0.05), 0 24px 46px -24px rgba(18,26,38,0.32)`): folder tabs on hover only, paired with `translateY(-3px)`.

### Named Rules
**The Flat-At-Rest Rule.** Rows, cards, notices, chips, and panels are flat by default. A shadow is allowed only on a sheet that physically lifts off the desk, and only two shadow recipes exist.

**The No-Halo Rule.** Never a symmetric blur, colored glow, gradient text, or blurred decoration. If a shadow does not imply a light source above the page, it does not belong.

## Shapes

Corners are almost square: a 2px radius on sheets, buttons, inputs, and tabs; 1px on status chips. The silhouette vocabulary comes from paper handling rather than rounded UI:

- **Folder tab:** an 86×20px tab notched above the top-left corner, with square top corners and the body's radius only at the bottom.
- **Binder holes:** three 11px punched circles down the left edge of the hero sheet, drawn as inset shadows.
- **Stamp:** a 1px box with a second 1px outline offset 2px, rotated −2.4deg, used only where a real moderation decision exists.
- **Form mark:** a small rotated (−1.4deg) bordered label that looks taped onto the form aside.
- **Extension tile:** a 46px-wide tile with a 3px colored top edge keyed to the file type.
- **Double rule:** two stacked 1px lines (ink over rule, or red over red-tint) open the contribution section and close the footer.

### Named Rules
**The Hairline Rule.** A border is a line, not a frame. 1px everywhere; 2px only under an active nav item or a search line; 3px only as a structural top edge on a form panel or file tile. No border radius above 2px anywhere.

## Components

### Buttons
- **Shape:** rectangular, 2px radius, 44px minimum height, 18px horizontal padding, 13.5px/600 Segoe UI, 8px icon gap.
- **Primary:** ink fill, paper text. Hover swaps to correction blue with white text; active translates 1px down. Never a shadow.
- **Secondary:** transparent with a rule-strong border and ink text; hover inverts to ink fill and paper text.
- **Danger:** transparent with a red border and red-deep text; hover fills red with white text.
- **Small:** 36px height, 12px padding, 12.5px text, used inside rows and headers.
- **Text button:** underlined 12px ink-3 label for destructive inline actions such as hiding a comment.

### Chips
- **Status chip:** 9.5px uppercase monospace, 1px currentColor border, 1px radius, tinted background; blue for approved, amber for pending, red-deep for rejected, ink-2 on paper-deep for hidden.
- **Tag chip:** 12px ink-2 on sheet-2 with a rule border; hover shifts to blue text and blue border.

### Cards / Containers
- **Corner Style:** 2px radius, square top on folder tabs.
- **Background:** sheet on paper; sheet-2 for inset metadata.
- **Shadow Strategy:** flat except hero sheet and form panel (see Elevation).
- **Border:** 1px rule-strong for a sheet's outer edge, 1px ink for a structural row opening, 1px rule for internal division.
- **Internal Padding:** 26–30px for sheets, 22px vertical for catalog rows, 24px 20px for folder tabs.

### Inputs / Fields
- **Style:** 44px minimum height, 1px rule-strong border, 2px radius, white fill, 15px body text.
- **Focus:** border turns correction blue with a 3px blue-tint halo; no outline.
- **Textarea:** 132px minimum height with worksheet ruling drawn as a repeating 1.65em background gradient behind the text.
- **Error / Disabled:** errors are 13px red-deep semibold under the field; disabled fields take a paper-deep fill and ink-2 text, never reduced opacity.

### Navigation
- **Style:** 13.5px/600 Segoe UI labels in ink-2, 9px 12px padding, a 2px transparent bottom border reserved for state.
- **States:** hover gets ink text, a rule-strong underline, and a paper-deep wash; active gets ink text and an ink underline. The AI link is ink with a red icon and a red active underline.
- **Mobile:** below 1080px the links collapse behind a bordered "Menu" button and stack as full-width ruled rows; the primary action becomes a full-width button.

### Signature Components

**The Approval Stamp.** A double-ruled, rotated label carrying a real moderation verdict (`ĐÃ DUYỆT`, `CHỜ DUYỆT`, `TỪ CHỐI`). It appears only where a human decision exists — the hero sheet, the file card, the contribution invitation — never as generic decoration. Blue for approved, red for rejected or attention.

**The Binder Sheet.** The hero's white page: three punched holes on the left, a 1px inner frame at 5px inset, a ruled contents list, and a stamp in the lower corner. It is the page's anchor and the clearest statement of the world.

**The Catalog Row.** A full-width row opened by a 1px ink rule: a bordered extension tile, uppercase monospace metadata with middle-dot separators, a display-face title, a 13.5px description, and a footer with avatar, owner, size, and a right-aligned `XEM HỌC LIỆU →`. The whole row is clickable through a stretched link on the title.

**The Folder Tab.** A subject card shaped like a manila folder: an 86px tab above the top-left corner, the subject name in display type, and a monospace `XEM →` line. Hover lifts it 3px and inks the tab edge.

## Do's and Don'ts

### Do:
- **Do** keep the page on the graph-paper ground; let white sheets carry content.
- **Do** open sections with a numbered ruled head and close lists with a 1px ink or rule line.
- **Do** set counts, dates, extensions, ranks, and status in Cascadia Mono at 9.5–11px with 0.09em tracking.
- **Do** use the 2px radius and 1px hairline as the default geometry; reserve 3px only for structural top edges.
- **Do** keep blue and red as annotation: links, focus, status, stamps, danger.
- **Do** let one highlighter phrase and one stamp carry emphasis per screen.
- **Do** describe states in Vietnamese copy exactly as the product does (`Đã duyệt`, `Chờ duyệt`, `Từ chối`, `Đã ẩn`).

### Don't:
- **Don't** introduce gradient text, colored glows, blurred decorative shapes, or glassmorphism.
- **Don't** nest a card inside a card, or put a shadow on a row, chip, or notice.
- **Don't** use offset hard shadows, thick decorative borders, or radii above 2px.
- **Don't** set sentences, descriptions, or headings in monospace.
- **Don't** use yellow as a background, button fill, or status color.
- **Don't** add an eyebrow/kicker label above a heading; the section numeral and rule already do that job.
- **Don't** replace the system faces with a downloaded webfont; the offline lab image must render identically.
