---
name: Dealroom
description: Local deal research with inspectable evidence
colors:
  nav: "#142238"
  nav-muted: "#b1bdd0"
  ground: "#f4f6fa"
  surface: "#fff"
  ink: "#1c2a40"
  muted: "#59677c"
  line: "#dde3ed"
  accent: "#285de5"
  accent-hover: "#194bc9"
  accent-soft: "#edf2ff"
  green: "#17704d"
  green-soft: "#eaf6ef"
  amber: "#946010"
  amber-soft: "#fff4df"
  red: "#b5353d"
  red-soft: "#fff0f1"
typography:
  headline:
    fontFamily: '"Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif'
    fontSize: "30px"
    fontWeight: 650
    lineHeight: 1.3
    letterSpacing: "-0.025em"
  title:
    fontFamily: '"Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif'
    fontSize: "18px"
    fontWeight: 650
    lineHeight: 1.55
    letterSpacing: "-0.015em"
  body:
    fontFamily: '"Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif'
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.55
  answer:
    fontFamily: '"Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif'
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.85
  button:
    fontFamily: '"Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif'
    fontSize: "12px"
    fontWeight: 600
    lineHeight: 1.55
rounded:
  panel: "14px"
  control: "7px"
  source-chip: "6px"
  badge: "5px"
spacing:
  workspace-gap: "24px"
  main-inline: "38px"
  mobile-inline: "20px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.surface}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "9px 15px"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.button}"
    rounded: "{rounded.control}"
    padding: "9px 15px"
  evidence-panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    padding: "20px"
  source-chip:
    backgroundColor: "#f2f5fb"
    textColor: "#4f6588"
    rounded: "{rounded.source-chip}"
    padding: "7px 9px"
  source-chip-selected:
    backgroundColor: "#e4edff"
    textColor: "#234fbe"
  badge-supported:
    backgroundColor: "{colors.green-soft}"
    textColor: "{colors.green}"
    rounded: "{rounded.badge}"
    padding: "3px 7px"
---

# Design System: Dealroom

## Overview

**Creative North Star: "The Evidence Workspace"**

Dealroom uses a navy navigation rail, cool light ground and white reading surfaces to organize a local research task. Cobalt identifies actions and linked evidence; compact controls leave room for the question, answer and supporting passages. This description follows the implemented workspace and its surface direction contract.

The defining interaction is citation selection: a citation chip selects and expands the corresponding evidence entry, then brings the evidence panel into view. Documents and test results use the same restrained surfaces and explicit status language. Imagery is code-first: inline SVG line icons and an authored SVG favicon; no raster illustration is part of the interface.

**Key Characteristics:**

- Navy navigation and cool, flat reading surfaces.
- Compact system sans typography with comfortable passage line heights.
- Cobalt actions and linked citation selection.
- Text labels accompany green, amber and red status treatments.

## Colors

The palette pairs a blue-black navigation frame with cool neutrals and a single cobalt action accent.

### Primary

- **Cobalt** (`accent`): primary actions, focus and active evidence tabs; the deeper `accent-hover` is the primary-button hover treatment.
- **Cobalt wash** (`accent-soft`): informational badge backgrounds. Citation chips have their own exact neutral and selected values recorded in component tokens.

### Neutral

- **Navigation navy** (`nav`) and **navigation mist** (`nav-muted`): the navigation frame and supporting rail text.
- **Workspace frost** (`ground`) and **paper** (`surface`): workspace ground and reading surfaces.
- **Ink** (`ink`), **slate** (`muted`) and **divider** (`line`): primary text, supporting text and panel borders.
- **Evidence green**, **review amber** and **error red**, paired with their `*-soft` backgrounds: supported or available outcomes, review/unavailable/refused outcomes, and request errors. Status must retain the visible label.

### Named Rules

**The Action and Evidence Rule.** Use cobalt for primary actions, selected citations and active evidence tabs; use green, amber and red with explicit status text for outcomes.

## Typography

**Body Fonts:** Segoe UI, -apple-system, BlinkMacSystemFont, Arial, sans-serif. The shipped interface uses one workhorse system family for reading, controls and navigation. No separate display font or mono family is present.

### Hierarchy

- **Headline:** 650, 30px, 1.3, -0.025em; page headings. At 700px and below, 25px. Document detail headings use 24px and -0.02em, reduced to 20px on mobile.
- **Title:** 650, 18px, 1.55, -0.015em; base section headings. Local overrides include 16px answer headers, 14px evidence titles and 13px example headings.
- **Body:** 400, 14px, 1.55; inherited interface baseline. Answer text is 15px/1.85 with a 72ch maximum measure, reduced to 14px on mobile. Document passages are 13px/1.9; evidence passages are 11px/1.85.
- **Label and controls:** 12px/600 buttons; 13px/600 question label. Metadata ranges from 9px to 12px in the current build. Tabular numerals support test IDs and progress summaries.

The existing system-font headline treatment and uppercase brand subtitle are not promoted to reusable display or eyebrow rules. There is no manufactured modular type scale.

## Layout

The desktop shell reserves 224px for a fixed full-height navigation rail and 70px for the header. Main content has 37px top, 38px side and 40px bottom padding, a 1600px maximum width, and flexible height. The question-and-answer column sits beside a 330px evidence column with a 24px gap. Evidence is sticky at 22px; its empty-state minimum height is 444px.

- At **1600px and above**, main top padding becomes 46px; evidence becomes 370px wide with a 30px grid gap, and the textarea minimum height becomes 135px.
- At **1200px and below**, the rail becomes 204px, main side padding 26px, evidence 290px and grid gap 20px. The deal identity tag is hidden.
- At **1000px and below**, the workspace becomes one column and evidence loses stickiness and its minimum height. Source text loses its desktop 310px scroll-height cap. Test controls stack beneath their introduction.
- At **700px and below**, the rail becomes an in-flow top navigation band, the app left margin is removed, header height becomes 51px and main padding becomes 26px 20px 30px. Recent history, the separate new-question control, rail footer, nav count and keyboard hint are hidden. The evidence panel follows the answer and examples; document tables scroll within their container and hide the version column.

Spacing is practical rather than a strict scale: 8px icon gaps, 20?24px panel insets and 24px desktop column separation recur. The question footer keeps scope and submission together, wrapping when needed. Source names and passage text wrap; chips truncate long names while retaining a full title tooltip.

## Elevation & Depth

The workspace is predominantly flat. White surfaces, cool ground, 1px borders and selected-source tint establish depth. Panels carry no shadows.

**Shadow Vocabulary:** `0 7px 22px #152b4420` is used only for the transient toast. Its fixed positioning and fade identify a temporary notification.

Motion is restrained: buttons transition background, border and text color over .16s; the toast fades over .18s; native progress changes over .2s ease-out; skeletons pulse over 1.4s ease-in-out. Reduced-motion preference disables animation, transitions and smooth scrolling. The unused `.progress-fill` helper is not a reusable live component.

## Shapes

Primary reading panels use 14px corners and a 1px divider border. Buttons use 7px, source chips 6px and badges 5px. Search fields and expanded source entries use 8px corners; passage blocks use 11px. Mobile document tables use 10px corners. The system relies on modest rounded rectangles and restrained line icons, with circles reserved for connection dots.

Icons are authored SVG paths in a 24px viewBox, with no fill, currentColor strokes, 1.7 stroke width and rounded caps and joins. The common rendered size is 19px, with smaller context-specific sizes. Decorative icons are aria-hidden.

## Components

**Buttons ? compact task controls.** Primary buttons use the cobalt fill, white text and recorded 9px 15px padding; secondary buttons use white with a #d6deeb border and #edf2fa hover fill. The shared minimum height is 38px. On mobile, primary buttons become 11px with 9px 12px padding and 37px minimum height. Disabled buttons have .5 opacity and a not-allowed cursor. Pending action buttons retain focusability with aria-disabled="true", .65 opacity and a wait cursor; handlers guard repeated execution. Hover darkens the primary fill. No distinct pressed visual is defined.

**Question form and inputs ? an open writing surface.** A bordered 14px panel contains a labeled borderless, vertically resizable textarea and separated footer. The desktop textarea is 16px/1.65 with a 111px minimum height. The footer holds native document scope and a submit button; a native answer-mode select follows below. Busy state makes the textarea read-only, disables the scope and mode selectors, marks submission aria-disabled and changes its label to Searching. The pending textarea stays focusable. Search fields use white surfaces, 1px borders, 8px corners and 9px 12px padding. Errors appear as red-soft inline alerts, not a separate invalid-field design.

**Navigation ? a stable navy frame.** Active routes use #29416b and white text; hover uses #20314b. The current link exposes aria-current="page". Hash routes are `#ask`, `#documents` and `#tests`. Session question history is transient and visible on desktop only. The mobile navigation is the same set of routes in a horizontal band.

**Answer and status badges ? readable outcomes.** Answer text is pre-wrapped inside a white bordered panel. A labeled badge distinguishes Source-supported, Not answerable and Request refused, with actual elapsed time alongside. Copy and Save JSON are text actions. Green, amber, red and blue badges use 3px 7px padding, 5px corners and 10px/600 text. The blue badge uses #345fbc text; it is not interchangeable with a primary button.

**Signature: linked citations and evidence ? selection completes the answer.** Numbered chips under an answer use the `source-chip` tokens. Selecting one switches to Cited, marks it active, expands the matching document-plus-locator entry and scrolls the evidence panel into view. Selected entries use #f6f9ff, 8px corners and 9px horizontal inset. Source header buttons expose aria-expanded. Cited and Retrieved tabs have cobalt active text and a 2px active underline. Retrieved passages carry an explicit disclaimer. Entries display the actual locator, source date, optional version, earlier-draft/OCR status, pre-wrapped passage and View document action. Missing evidence and refused requests have explicit empty states.

**Documents and passage cards ? inspectable source text.** Search, file-type filter and sorting precede a bordered table. Rows show a friendly title plus original filename, date, version where space permits, status and an accessible open control. PDF, XLSX and DOCX markers use distinct soft background colors. Detail view includes file metadata, Ask this document, optional OCR notice, passage search and locator-headed passage cards. No original-file preview is represented.

**Test suite ? actual execution with inspectable results.** Native selection chooses the supplied or additional question set. Running state disables question-set selection, marks the run button aria-disabled while retaining focus, provides Stop, and shows native progress with text counts and elapsed time. Completed, stopped and interrupted states retain available results. Each result links to its answer, and native details disclose expected checks and reasons. Expanded check details persist while progress polling renders new results. The interface labels scores as development checks and offers JSON results after a run.

**Feedback and accessibility ? explicit and keyboard reachable.** The index readiness notice, offline connection state, inline role=alert errors, loading skeletons and polite toast are distinct states. Answer and progress sections use aria-live; search loading sets aria-busy. Controls have labels, source toggles expose expansion, the page has navigation/main landmarks, and a skip link targets main. Focus uses a 3px #83a5ff outline with 3px offset on buttons, links and selects; text fields use 2px cobalt with 4px offset. Native details summary gets the same 3px focus outline. The N shortcut creates a fresh question outside text controls; Ctrl/Cmd+Enter submits. The render cycle restores the active control and text selection where the matching control remains available. Stable keys preserve citation, source, session-history and test-result focus; check summaries retain focus during live polling. This record does not claim a full assistive-technology audit.

Implementation sources: `frontend/styles.css` is authoritative for visual values; `frontend/index.html` defines the shell; `frontend/app.js` defines rendered components and state. `PRODUCT.md` supplies durable product constraints and `.impeccable/surfaces/workspace.md` records this surface's direction. Review images in `.impeccable/review/` are evidence, not shipping assets. The sidecar's sample snippets are isolated documentation previews; their data is illustrative and their synthesized tonal ramps are panel metadata, not additional app tokens.

## Do's and Don'ts

### Do:

- **Do** use #285de5 for primary actions and #194bc9 for their hover state.
- **Do** keep primary reading surfaces white with #dde3ed borders and 14px panel corners.
- **Do** link each citation to its actual document and locator, and expose the expanded state on the source button.
- **Do** keep a source-supported outcome distinct from not answerable, refused, retrieved-only and earlier-draft states.
- **Do** preserve keyboard focus indicators, native controls, the skip link and reduced-motion behavior.

### Don't:

- **Don't** use the generated sidecar tonal ramps as new application colors without an intentional design change.
- **Don't** label retrieved passages as supporting citations or development checks as held-out accuracy.
- **Don't** replace the 1000px single-column evidence flow with a clipped fixed side panel.
- **Don't** introduce raster decoration into the current code-first workspace.
