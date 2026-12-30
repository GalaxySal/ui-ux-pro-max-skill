# Craft: what makes a page feel made for its subject

Pick one or two ideas that fit. All of them at once is noise.

## One signature with a job

One element comes from the subject and does something useful. Everything else stays quiet.

- A fruit farm: the crate on the page fills as the number of crates changes, and that number goes into the order.
- A tailor: the size table is a measuring tape you drag.
- A ferry line: the next departure is the largest thing on the page.

Test: remove it. If the page still works the same, it was decoration.

**The first idea belongs to everyone.** Asked about a game with cars, every model thinks of a road; about prices, a bill; about a month, a calendar leaf. A receipt, ticket, map, folder, noticeboard or calendar may be right, but only when the second and third idea were worse. Look for those in another part of the subject, not in another object for the same thought.

**It has to be seen.** On the first screen, squint: the signature is what remains. A thin line, a small label or an idea explained only in `DESIGN.md` is not a signature.

## Weight and room

- The question most people come with gets the most room and the largest type. If every section has the same shape and size, nobody decided what matters.
- Leave out the empty half. When there is no rumor, no opponent or no price, write one line or nothing; do not fill a box with "unknown".
- A label repeated on every row belongs in one heading.
- A list opens in the order of the question in the title: a page that asks what it costs starts sorted by cost, and large differences look large.
- On a wide screen use the width. A narrow text column with an empty right half is a phone page that was not finished.
- Long details open on request; the answer stays visible.

## Real scale, real time, own order

- **Scale:** things that differ in size are drawn in their real proportion to each other. A loaf is bigger than a bun.
- **Time:** the page knows what is true now: open or closed, in season, sold out, next departure. Compute it from facts the owner gave, in the owner's time zone, and keep the plain fact visible without JavaScript.
- **Order:** arrange by what matters in the subject, not by Home, About, Services. A bakery goes by when things leave the oven, a clinic by what hurts.
- **Print:** what is used on paper gets a print style: menu, ticket, invoice, recipe, timetable.

Never invent the facts these need. If they are missing, choose another idea.

## Motion comes after reading

- Text and pictures are readable the moment they arrive. Never start them at `opacity: 0` and wait for a script or a scroll; if it fails, the page is empty.
- Once is enough: an opening move plays one time and rests. Anything longer than five seconds gets a stop button.
- `prefers-reduced-motion` stops looping videos and scripts too, not only CSS.
- Text on a video or photo: a poster, a background color in the same tone, and enough contrast on the brightest frame.
- Nothing is laid over running text: no fade at the edge, no blur, no pattern strong enough to read.

## Consent windows

At most a quarter of the screen, and it does not cover the headline or the main action. Refusing is as easy as accepting: same place, same size, same contrast. Better still, set nothing that needs asking.

## Care while using it

- **Undo instead of asking.** Do the action, show what happened, offer undo for a few seconds. Ask first only when it truly cannot be undone, such as a payment or a sent message.
- **Keep unfinished work.** A half-filled form survives reload, back and a lost connection. Clear it after success. Never store passwords or card data.
- **Errors keep the input,** say what to do, and stand next to the field.
- **Slow connection:** the page's space is reserved, text comes first, a second tap does not send twice.

## Screens people work with

- What people look for most is a list or a figure, not a sentence.
- A state change does not resize a row or move the control under the pointer; the item may leave for its next list.
- If everything is red, nothing is urgent.

## Written language

Check the rules of the language the page is in, not of English. For Turkish:

- `lang="tr"` on `html`; `toLocaleUpperCase('tr')`, so that i becomes İ and ı becomes I.
- Sort with `new Intl.Collator('tr')`; format with `Intl.NumberFormat('tr-TR')` and `Intl.DateTimeFormat('tr-TR')`.
- No plural after a number: "3 sipariş", not "3 siparişler".
- Do not glue suffixes to variables: "Ayşe'nin", "Ali'nin" and "Umut'un" all differ. Write "Sipariş: Ayşe" or "Ayşe adına" instead.
- Sentence case for headings and buttons. Buttons say what happens: "Siparişi gönder".
- Text is often longer than in English: test buttons and narrow columns with the real words.

## Familiar things are welcome

Underlined links, dense tables, visible borders and native controls are not old-fashioned; people understand them at once. A gradient is right when it carries meaning: a heat map, the sky, a data scale. Numbers belong on steps that really follow each other, such as a recipe or an installation. The house rules ban decoration, not these.
