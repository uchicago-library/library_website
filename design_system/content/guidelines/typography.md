---
title: "Typography"
description: "Which heading, text style, link and table to use, and what the system changes from Bootstrap's defaults."
---

The typeface is **UChicago Sans Serif**. `main.css` declares it in four weights — Light 300, Regular 400, SemiBold 600 and Bold 700, each with an italic — so no font stylesheet needs loading beside it. The font files are served by UChicago Creative. The full stack, with its system fallbacks, is `$font-family-sans-serif` on the [tokens page](/design/tokens/).

Everything else is Bootstrap 5.3's typography, except where this page says so. [A History of the Book](/design/demos/typography/) shows every element in continuous prose.

## Headings

- Use `<h1>` to `<h6>` in order: one `<h1>` per page, and no level skipped to get a smaller size.
- Sizes are Bootstrap's, which shrink with the screen below the `xl` breakpoint. The system sets weights, line heights and spacing. Headings are in the body text colour, and `<h6>` is small, uppercase and muted.
- Document pages, pages of running text, get a larger `<h1>` (`3rem`) and `<h2>` (`2.25rem`), which also shrink on smaller screens. Landing pages, with a search box, sections or widgets, keep Bootstrap's sizes so their many headings don't compete. The Wagtail base marks document pages with `.content-document` on `#content`; elsewhere, add that class to the element around the page's title and content.
- Display headings, `.display-1` to `.display-4`, are for a hero only, and still go on the heading level the outline needs.

## Body Text

- `.lead` is for the introductory paragraph under a page title, once per page.
- `.text-muted` is for secondary information, such as captions, metadata and helper text, and never for anything a reader needs.
- `<small>` is for fine print and legal notices.
- `.text-truncate-3` cuts a preview to three lines, such as a news card's excerpt, and `.text-truncate-2` to two, such as an event's summary. Use it only where the full text is one click away, and never on text a reader needs.

## Line Length

Running text stops at about 75 characters a line, whatever the width of its column: lines much longer than that are hard to follow back to the next line. Typographers recommend 45 to 75 characters, and large news sites set their articles at 56 to 66.

The system applies this to paragraphs, block quotes and lists without a class inside `<main>`, through `$ucl-text-max-width` (`58ch`; one `ch` is wider than an average letter). Headings, tables, images, cards and components keep the full width of the column, so a page's grid still lines up. Centred text stays centred. To let a paragraph run the full width, give it `.mw-100`.

## Inline Elements

- `<strong>` marks importance and `<em>` marks stress or a term. Use neither for decoration.
- `<mark>` highlights a match, such as a search term in a result.
- `<del>` and `<ins>` show an edit the reader needs to see. `<s>` marks something no longer accurate, such as a superseded date.
- Avoid `<u>`: underlined text reads as a link.
- `<code>` is for code and `<kbd>` for a key to press. The system gives `<code>` and `<pre>` a tinted background.

## Links

- Links are Lake, from `$link-color`, and never maroon, which is reserved for calls to action. See [Color](/design/guidelines/color/).
- Leave links in the default colour. Of Bootstrap's `.link-*` classes, only `.link-info` matches the interactive role; the others would make a link read as a status.
- **A heading that is a link** (a card's title, an item's title in a list of news or exhibits, a page title linking to its index) keeps the heading's colour, without an underline; the underline appears on hover and keyboard focus. The system does this for any `a` directly inside `h1`–`h6` or `.h1`–`.h6`, so templates need no class. Its size and place already say it's a link to the item it names, and a page of underlined, blue headings is hard to scan. Links in running text keep their colour and underline: there, colour alone wouldn't set them apart from the words around them.
- **A link card** responds as a whole: on hover or focus its border turns Lake and its title is underlined. See [Cards](/design/implementation/components/#cards).

## Tables

Lists, description lists, code blocks, tables and blockquotes are Bootstrap's, unchanged, and [Bootstrap's documentation](https://getbootstrap.com/docs/5.3/content/tables/) covers their markup. Which table to use:

- `.table` for any data table, inside `.table-responsive`, with a `<caption>` or a heading naming it, and `scope` on the header cells.
- Add `.table-striped` when the rows are long or many, so the eye keeps its line.
- Add `.table-sm` in dense UI, such as a dashboard.
- Add `.table-hover` only when a whole row is a link or an action.
- Avoid `.table-bordered`. Borders group content, and [Grouping Content](/design/guidelines/grouping-content/) keeps them for components.
