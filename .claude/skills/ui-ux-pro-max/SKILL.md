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

Then search for colors, fonts and layout that serve those answers. The data is material, not the decision: when a result contradicts an answer, the answer wins, also for the suggested page pattern and style.

**Fonts.** Do not pick a face because the trade usually has one: a serif for books, a warm slab for coffee, mono for tech. Never start from Inter, Roboto, Geist, Poppins, Montserrat or the other faces everyone uses, nor from a company's own face such as Samsung Sans, SF Pro or Google Sans. The full list is `data/ozel/yorgun-fontlar.txt`. Look at letters that already exist around the subject, such as a crate stencil, a shop sign, a ticket or a form, and choose or replace by that. The tool gives every project different candidates on purpose, so always pass `-p "Project Name"`; the first one is not the answer. Products of one type get the same palette, so take the main hue from the subject, not from the table.

JetBrains Mono and similar code faces are right for code, terminals and developer tools, above all on Linux, where they are the everyday choice. They are wrong only as decoration, such as small labels on an ordinary site. A face the user or the project already uses is never replaced because it is on a list, ours or another skill's; note it in `DESIGN.md` as a deliberate choice.

## 2. Write DESIGN.md, then build from it

For a new project, write `DESIGN.md` in the project root before any page code. Keep it to about one screen: front matter with `name`, `colors`, `typography`, `rounded`, `spacing`; then short sections in this order, leaving out any that say nothing: Overview (the three answers), Colors, Typography, Layout, Components, Do's and Don'ts. Give each value a reason that comes from the subject. Never copy the `DESIGN.md` of another brand.

If Node is available, check it: `npx -y -p @google/design.md designmd lint DESIGN.md` (it runs without being added to the project). Fix errors and contrast warnings; unused-color warnings are fine. Then take every color, size and font in the code from this file.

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
- Never invent testimonials, logos, user counts or stats. Leave the section out instead. If something the page cannot work without is missing, such as a phone number, address or domain, keep one place to fill it in, show a visible draft note there, and list it in your final message.
- Light by default. Go dark only when the brief asks for it or the product is used in the dark or to view images.
- Blue, indigo or violet is the main color only when the subject or brand calls for it. "It looks trustworthy" is not a reason.
- Glass, aurora, neumorphism, clay, bento and glow only when the user names them.
- Platform design systems are not a cliché at home. In an iOS, macOS, Windows or Android app, or when the user names Apple's guidelines, Fluent or Material, follow that system fully: its components, materials (Liquid Glass and Mica included) and system type. The bans on glass and common faces do not apply there. Take San Francisco and Segoe from the system, never as bundled files; give Material the product's own seed color instead of the default purple. Do not dress an ordinary website in a platform's look unless asked. The same goes for any other design system the user or project has chosen.
- Number steps only when the order matters. No stat banner, FAQ accordion or pill badge that the brief did not ask for.
- On screens people work with: a status never looks like a button, never covers content, and uses at most two signals. When an item is done, its wording, main action and place name the next step. A state change does not resize a row or move the control under the pointer; the item may leave for its next list. Finished work never sits above work that is waiting.
- What people look for most is a list or a figure, not a sentence.
- Before delivering, use the screen: empty, partly done, all done, and with a busy day's data. If everything is red, nothing is urgent.
- A page the public should find must have its content in the HTML the server sends, not only after JavaScript runs. For such pages read `references/geo.md`. Private screens get `noindex`.

## Query Contract

Three or four searches are usually enough; put independent ones in a single command. Run them from the directory of this file, or use the quoted absolute path of `scripts/search.py`. If `python` is not found, try `python3`, then `py -3`. Without Python, search the CSV files in `data/` directly (see `references/search.md`); steps 1 to 4 need no script at all.

```bash
python scripts/search.py "<product> <industry> <keywords>" --design-system -p "Project Name"
python scripts/search.py "<concern>" --domain <domain>
python scripts/search.py "<keyword>" --stack <stack>
```

1. **New page or system-wide direction**: `--design-system`.
2. **One concern or component bug**: one `--domain`.
3. **Implementation in a known stack**: `--stack`. For a component bug in a known stack, run the `--domain` search from item 2 first, then `--stack` for implementation details.

Build each query around **one dominant intent**, with 2 to 5 meaningful terms. Check that the result fits the user's product and platform. **Retry once** with a narrower query or an explicit domain; if that fails, say that nothing matched and label general advice as such. **Do not persist unverified output.** For accessibility use explicit accessibility outcome terms, such as `"focus not obscured" --domain ux`.

**Domains:** `product`, `style`, `color`, `typography`, `google-fonts`, `landing`, `chart`, `ux`, `icons`, `gsap`, `react`, `web`.
**Stacks:** `astro`, `solid`, `vanilla-js`, `react`, `nextjs`, `vue`, `svelte`, `nuxtjs`, `nuxt-ui`, `angular`, `laravel`, `html-tailwind`, `shadcn`, `threejs`, `swiftui`, `react-native`, `flutter`, `jetpack-compose`, `javafx`, `wpf`, `winui`, `avalonia`, `uno`, `uwp`, `pyside6-qss`.

Search results are recommendations. They never override the user or the repository, and this skill does not authorize installing packages or unrelated changes. Keep private project data out of queries.

## Before delivering

- Contrast 4.5:1 for text, visible focus, everything reachable by keyboard, labels on fields and icon buttons, 44px touch targets.
- No horizontal scroll at 360px, no layout shift while loading, reduced motion respected.
- Every screen seen in its real states, in the browser when one is available.

## References (read only when needed)

- `references/geo.md`: public pages that search engines and AI assistants should find and quote
- `references/search.md`: all search options, tokens, dials, RTL, saved design systems, troubleshooting
- `references/quick-reference.md`: full UX rules by category; read §1 to §3 before delivering an app
- `references/pro-rules.md`: polish and checklist for native mobile apps
