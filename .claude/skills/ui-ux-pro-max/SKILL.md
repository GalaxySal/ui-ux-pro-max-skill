---
name: ui-ux-pro-max
description: "UI/UX design intelligence for web, mobile, and desktop. This skill should be used when designing, building, reviewing, or fixing interfaces, including pages, components, design systems, accessibility, interaction, responsive layout, typography, color, charts, and stack-specific UI implementation. Searchable local data: 80 searchable styles (51 active), 194 product palettes and reasoning profiles, 74 font pairings, 141 UX guidelines, 105 icons, 20 GSAP presets, 25 chart types, and 23 stacks."
---

# UI/UX Pro Max - Design Intelligence

Searchable local UI/UX guidance: 80 searchable styles (51 active), 194 product palettes and exact reasoning profiles, 74 font pairings, 141 UX guidelines, 105 curated icons, 20 GSAP presets, 25 chart types, and 23 technology stacks.

Use it when the task changes how something looks, feels, moves or is used. Skip it for backend, infrastructure and other non-visual work. For a small fix, go straight to the Query Contract; steps 1 to 3 are for new pages and projects.

## 1. Decide first

Settle these in a sentence each. If the project already has a `DESIGN.md` or similar, or another installed design skill covers them, follow that instead.

1. Who uses this, where, and what are they doing at that moment?
2. What would everyone build for this request? Do not build that, or its easy opposite.
3. What from the subject itself will people remember? Show the real thing, and give it a job on the page. Decoration around the subject does not count.

Then search for colors, fonts and layout that serve those answers. When a result contradicts an answer, the answer wins, also for the suggested page pattern and style.

**Fonts.** Do not pick a face because the trade usually has one: a serif for books, a warm slab for coffee, mono for tech. Look at letters that already exist around the subject, such as a crate stencil, a shop sign, a ticket or a form, and choose by that. Never start from Inter, Roboto, Geist, Poppins, Montserrat or a company's own face such as Samsung Sans or Google Sans; full list: `data/ozel/yorgun-fontlar.txt`. JetBrains Mono and other code faces are right for code, terminals and developer tools, not as decoration. A face the user or project already uses stays, whatever any list says; note it in `DESIGN.md`.

The tool gives every project different candidates on purpose, so always pass `-p "Project Name"`; the first one is not the answer. Products of one type get the same palette, so take the main hue from the subject.

**One signature.** Give the page one element from the subject that does a job, and keep the rest quiet. Ideas, undo and Turkish text: `references/craft.md`. When turning a product answers a question (sides, parts, colors, size), use real 3D: `references/3d.md`.

## 2. Write DESIGN.md, then build from it

For a new project, write `DESIGN.md` in the project root before any page code. About one screen: front matter with `name`, `colors`, `typography`, `rounded`, `spacing`; then short sections in this order, leaving out any that say nothing: Overview (the three answers), Colors, Typography, Layout, Components, Do's and Don'ts. Give each value a reason that comes from the subject. Never copy the `DESIGN.md` of another brand.

If Node is available, check it: `npx -y -p @google/design.md designmd lint DESIGN.md`. Fix errors and contrast warnings; unused-color warnings are fine. Then run `python scripts/projects.py save <path>/DESIGN.md`: it remembers the faces and main color on this computer and warns when they repeat another project. Take every color, size and font in the code from `DESIGN.md`.

## 3. Pick the stack

The project's own stack, or the one the user names, always wins; React, Next.js and Vue get the same care as the rest. Detect it from `package.json` deps (react/next/vue/svelte/astro/solid-js/nuxt/@angular), `pubspec.yaml` (Flutter), `*.xcodeproj`/`Package.swift` (SwiftUI), `composer.json` (Laravel), or React Native markers (`app.json` + `react-native` dep). For a **new web project** with no stack given, propose one with a one-line reason and continue unless the user objects:
- One page, little interaction: plain HTML, CSS and JavaScript (`vanilla-js`)
- Content site: `astro`
- Site plus a dashboard, editor or other busy area: `astro`, with `solid` only in the busy area
- App only, no public pages: `solid`
- Needs a library that exists only for React or Vue: use that framework
- Native mobile or desktop: ask
- A dashboard for several people needs a server and a login. If you build it without them, say so plainly.
- New Solid code is 2.x while most examples are 1.x: read `node_modules/solid-js/skills/solid-2.0/SKILL.md` before writing it. An existing 1.x project stays on 1.x.

## 4. House rules (they win over any search result)

- Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.
- Never invent testimonials, logos, user counts or stats. Leave the section out. If a must-have is missing, such as a phone number, address or domain, show a visible draft note in its place and list it in your final message.
- Light by default. Go dark only when the brief asks for it or the product is used in the dark or to view images.
- Blue, indigo or violet is the main color only when the subject or brand calls for it. "It looks trustworthy" is not a reason.
- Glass, aurora, neumorphism, clay, bento and glow only when the user names them.
- No colored stripe on a card's edge. No decorative gradient, on text least of all; a gradient that means something, such as a heat map or the sky, is fine.
- No fake life: viewer counts, countdowns without a deadline, screenshots or phone mockups filled with invented data.
- Leave scrolling and the mouse pointer alone. No fade-in on every section.
- Underlined links, dense tables, visible borders and native controls are welcome when they help.
- Platform systems are free at home. In an iOS, macOS, Windows or Android app, or when the user names Apple's guidelines, Fluent, Material or another design system, follow it fully, glass and system type included. Take San Francisco and Segoe from the system, never as bundled files; give Material the product's own seed color. Do not dress an ordinary website in a platform's look unless asked.
- Number steps only when the order matters. No stat banner, FAQ accordion or pill badge that the brief did not ask for.
- On screens people work with: a status never looks like a button, never covers content, and uses at most two signals. When an item is done, its wording, main action and place name the next step. A state change does not resize a row or move the control under the pointer; the item may leave for its next list. Finished work never sits above work that is waiting.
- What people look for most is a list or a figure, not a sentence.
- Before delivering, use the screen in a browser: empty, partly done, all done, and with a busy day's data. If everything is red, nothing is urgent.
- A page the public should find must have its content in the HTML the server sends, not only after JavaScript runs. For such pages read `references/geo.md`. Private screens get `noindex`.

## Query Contract

Three or four searches are usually enough; put independent ones in a single command. Run them from this directory, or use the quoted absolute path of `scripts/search.py`. If `python` is not found, try `python3`, then `py -3`. Without Python, search the CSV files in `data/` directly (see `references/search.md`); steps 1 to 4 need no script at all.

```bash
python scripts/search.py "<product> <industry> <keywords>" --design-system -p "Project Name"
python scripts/search.py "<concern>" --domain <domain>
python scripts/search.py "<keyword>" --stack <stack>
```

1. **New page or system-wide direction**: `--design-system`.
2. **One concern or component bug**: one `--domain`.
3. **Implementation in a known stack**: `--stack`. For a component bug in a known stack, run the `--domain` search from item 2 first, then `--stack` for implementation details.

Build each query around **one dominant intent**, with 2 to 5 terms, and check that the result fits the product. **Retry once** with a narrower query or an explicit domain; if that fails, say that nothing matched and label general advice as such. **Do not persist unverified output.** For accessibility use explicit accessibility outcome terms, such as `"focus not obscured" --domain ux`.

**Domains:** `product`, `style`, `color`, `typography`, `google-fonts`, `landing`, `chart`, `ux`, `icons`, `gsap`, `react`, `web`.
**Stacks:** `astro`, `solid`, `vanilla-js`, `react`, `nextjs`, `vue`, `svelte`, `nuxtjs`, `nuxt-ui`, `angular`, `laravel`, `html-tailwind`, `shadcn`, `threejs`, `product-3d`, `swiftui`, `react-native`, `flutter`, `jetpack-compose`, `javafx`, `wpf`, `winui`, `avalonia`, `uno`, `uwp`, `pyside6-qss`.

Results never override the user or the repository, nor authorize installing packages or unrelated changes. Keep private data out of queries.

## Before delivering

- Run `python scripts/slop_check.py <project folder>`. Remove every FIX. For each LOOK, remove it or write the reason beside it as a comment: `slop-ok: <reason>`.
- Contrast 4.5:1 for text, visible focus, everything reachable by keyboard, labels on fields and icon buttons, 44px touch targets.
- No horizontal scroll at 360px, no layout shift while loading, reduced motion respected.

## References (read only when needed)

- `references/craft.md`: signature element, real scale and time, undo, Turkish text
- `references/3d.md`: when a product deserves 3D, tested viewer, weight
- `references/geo.md`: public pages that search engines and AI assistants should find and quote
- `references/search.md`: all search options, tokens, dials, RTL, saved design systems, troubleshooting
- `references/quick-reference.md`: full UX rules by category; read §1 to §3 before delivering an app
- `references/pro-rules.md`: polish and checklist for native mobile apps
