# Public pages: search engines and AI assistants (GEO)

For pages the public should find: home, product, article, docs, menu, local business. Not for dashboards, admin, checkout or anything behind a login.

Google treats this as ordinary SEO, and nothing here guarantees a citation. Do not promise the user one.

## Must have

1. **Content in the first HTML.** The crawlers of ChatGPT, Claude and Perplexity do not run JavaScript. Prerender or render on the server: `.astro` pages, Next.js or Nuxt server rendering, or plain HTML. In a React, Vue or Solid app without server rendering, the page is empty for them.
2. **Facts as text.** Price, address, opening hours, ingredients, sizes and dates belong in text, not only in an image, a canvas or a tab that loads later.
3. **Clear structure.** One `h1` that names the subject, headings that say what follows, lists and tables for lists and tables, `lang` on `html`, real `a href` links.
4. **A head that matches the page.** Unique `title` and description, canonical URL, Open Graph image. Canonical, Open Graph and sitemap need the real domain: read it from one setting and leave them out until it is known. Add a sitemap when there is more than one page.
5. **Something only this site knows.** First-hand details, own photos, own numbers, who wrote it and when it was last changed. Put the source next to a figure. Ask the user for missing facts; never invent numbers, quotes, reviews or awards.
6. **Fast and stable on a phone.** Same checks as the rest of the skill.

## When it fits

- **Structured data (JSON-LD):** for rich results of a product, article, recipe, event or local business. It repeats what is visible on the page and adds nothing new. AI search does not require it.
- **robots.txt:** search bots and training bots are separate. `OAI-SearchBot` and `Claude-SearchBot` serve search; `GPTBot` and `ClaudeBot` collect training data. Allow the search bots on public pages. Whether to allow training is the owner's decision. If you cannot ask, leave `robots.txt` open and mention the choice in your final message.
- **llms.txt:** Google ignores it. Add it only when the user asks or the site is developer documentation.

## Do not

- Add an FAQ, summary box or keyword section that readers did not need. The house rules still win.
- Cut text into small pieces or write a second version for machines.
- Hide text for crawlers, stuff keywords, or generate many near-identical pages.
- Put private or per-user data in prerendered HTML.

## Check before delivering

Fetch the page without a browser and look for the main facts:

```bash
curl -s http://localhost:4321/ | grep -i "<one word of a fact, such as the price>"
```

If it is missing there, assistants cannot see it. On a private page, confirm the opposite: no personal data in the HTML, and `noindex` is set.

## Sources (checked 2026-12-30)

- Google, guide to generative AI features: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- OpenAI crawlers: https://developers.openai.com/api/docs/bots
- Vercel, crawlers and JavaScript: https://vercel.com/blog/the-rise-of-the-ai-crawler
- GEO paper, KDD 2024 (sources, quotations and statistics helped; keyword stuffing did not): https://arxiv.org/abs/2311.09735
