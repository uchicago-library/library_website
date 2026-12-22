---
title: "Components"
description: "The rules this system adds to Bootstrap's components: which variants to use and which to avoid, and what each needs for accessibility and tracking."
---

Every component is Bootstrap 5.3's, styled by the system's tokens, and [Bootstrap's documentation](https://getbootstrap.com/docs/5.3/components/) covers its markup. This page holds only the rules this system adds. The classes the system defines itself, such as `.btn-default` and `.panel`, are listed with their notes on the [tokens page](/design/tokens/) and in [tokens.json](/design/tokens.json). The [Components demo](/design/demos/components/) shows them in place.

## Buttons

- **One `.btn-primary` per view**, for its single main action. Every other action is `.btn-default`, which is complete on its own: do not add `.btn-outline-secondary` beside it.
- **On a dark or image background**, use `.btn-outline-white`, and `.btn-light` for the view's one main action.
- **Buttons side by side** (a button group, at most six) sit in `.d-flex.flex-wrap.gap-2`, so they wrap onto a new line on a narrow screen instead of shrinking. At most one of them is the main action, in any position. Bootstrap's `.btn-group` is something else: it joins buttons into one control, such as a toolbar.
- **A button's label says where it goes or what it does** ("Book a room", not "Click here"), in a few words, so it makes sense read on its own.
- **An action that loses data** is `.btn-danger-x`, with `<i class="fa-solid fa-exclamation me-2" aria-hidden="true"></i>` before its label. Do not use a filled `.btn-danger`.
- **Size.** The default size suits every standard context: forms, modals, cards, toolbars. `.btn-sm` is for dense UI where space is short, such as tables and inline actions, and never for emphasis. `.btn-lg` is only for the main call to action in a hero or an empty state.
- **Not used:** `.btn-secondary`. `.btn-info` is the active state built into tabs and navigation, so do not put it on a standalone button. Avoid `.btn-link`: if the action navigates, use an `<a>`.
- **Elements.** `.btn` works on `<button>`, `<a>` and `<input>`. An `<a>` styled as a button that acts on the page rather than navigating takes `role="button"`.

## Forms

- Every control has a `<label>` tied to it by `for` and `id`. A placeholder is not a label.
- A group of radio buttons or checkboxes sits in a `<fieldset>` with a `<legend>`.
- A select beside a text input in an `.input-group`, such as a search box's field picker, takes `.input-group-select`, so the text input keeps most of the row on a phone.
- An `.input-group` has pill outer corners, so a search box's input and its pill button read as one shape, like the header's search field.
- **A filter bar** (`.filter-bar`) holds the filters above a listing, such as the directory's or the collections', as one GET form: a visible "Filter" label (`.filter-bar-label`), each filter a small label over a native `.form-select-sm` (`.filter-bar-field`), then an Apply button and, once a filter is set, a "Clear filters" link (`.filter-bar-actions`). A sort goes last, in `.filter-bar-field.filter-bar-sort`, and moves to the end of the row. Native selects stay compact however long the list, and need no script. Don't submit on change (WCAG 3.2.2): Apply submits. The first option means no filter, such as "All subjects", with an empty value.
- **A collapsible filter bar** (`details.filter-panel` around the `.filter-bar`, its `summary` a `.btn.btn-default.btn-sm` reading "Filter and sort") keeps the filters out of the way where most visitors won't need them, such as search results. It starts closed, and is rendered `open` when a filter or sort is set, so what's applied stays visible; the summary also says how many are set. A native disclosure needs no script and reports its state to screen readers.

## Cards

- A card is the grouping unit for repeated content: thumbnails, and links to pages with a featured image, such as news. See [Grouping Content](/design/guidelines/grouping-content/).
- Set `data-ga-category` and `data-ga-subcategory` once, on the row holding the cards, and `data-ga-label` on each link. See [Event Tracking](/design/implementation/event-tracking/).
- **A link card** is one link, to a page or a resource, with an image or an icon and an optional sentence. The whole card responds: the title's link takes `.stretched-link`, so the card has one tab stop and one accessible name, its title. The image is decorative (`alt=""`), since the title names the link; an icon takes `aria-hidden="true"`. Its title keeps the heading's colour, and on hover or keyboard focus the card's border turns Lake and the title is underlined (`_card.scss`).
- **A set of link cards is a list:** `ul.row.list-unstyled` with each card in `li.col`, and `.h-100` on each card so a row's cards are the same height. Two across from `sm`, three from `lg`, and two at most beside a sidebar.
- Card titles in a set of link cards are not headings: the set is one group of links, and a heading level chosen for the cards could break the page's outline. Give the set a heading before it if it needs one.

```html
<ul class="row row-cols-1 row-cols-sm-2 row-cols-lg-3 g-4 list-unstyled" data-ga-subcategory="Link cards">
  <li class="col">
    <div class="card h-100">
      <img class="card-img-top h-auto" src="…" alt="">
      <div class="card-body">
        <p class="h5 card-title mb-1"><a class="stretched-link" href="…" data-ga-label="Study spaces">Study spaces</a></p>
        <p class="card-text small mb-0">Quiet floors, group rooms and carrels.</p>
      </div>
    </div>
  </li>
</ul>
```

## Event Lists

Upcoming events, such as a page's Workshops & Events, as an agenda: one event per row, a date badge, then the title and the time (`_event-list.scss`).

- `ul.event-list` of `li.event-list__item`, rows divided by rules, no boxes. The title (`p.event-list__title`) keeps the heading's colour; its link takes `.stretched-link`, so the whole row is the link and the title is underlined on hover or keyboard focus.
- **The date badge** (`.date-badge`: `__weekday`, `__day`, `__month`, stacked) shows the start date at a glance, in Lake Dark on a light Lake tint, like the [icon links](#icon-links)' discs. It repeats the date, so it takes `aria-hidden="true"`, and the text under the title says the date to screen readers (`.visually-hidden`) before the times, or "On view through" the end date for an event over several days. The time line adds the location, or an "Online" badge for an online event. The summary, when there is one, follows in `.event-list__summary`, cut to two lines (`.text-truncate-2`).
- The title is a paragraph, not a heading; give the list a heading before it.
- On the site, `library_website.js` builds the list from the LiveWhale feed, in place of a "Loading events…" line (`data-events-layout="list"`).

```html
<ul class="event-list">
  <li class="event-list__item">
    <span class="date-badge" aria-hidden="true"><span class="date-badge__weekday">Wed</span><span class="date-badge__day">20</span><span class="date-badge__month">Jan</span></span>
    <div>
      <p class="event-list__title"><a class="stretched-link" href="…">Manuscript Meet &amp; Greet</a></p>
      <p class="small text-body-secondary mb-0"><span class="visually-hidden">Jan 20, 2027, </span>3:00 pm – 4:30 pm</p>
    </div>
  </li>
</ul>
```

## Icon Links

A short list of links, up to three or four, each led by an icon in a Lake disc: the Custom Icon Links widget in a sidebar, for example (`_icon-links.scss`). Use link cards where the links need an image or a sentence.

- `ul.icon-links` of `li > a.icon-links__link`, holding `span.icon-links__icon` (the icon, `aria-hidden="true"`) and `span.icon-links__label`.
- No box round each link: the list usually sits in one already, such as the sidebar, and a box in a box adds noise. The whole row is the link; on hover or keyboard focus its label is underlined. An item without a link (`span.icon-links__link`) doesn't react.

```html
<ul class="icon-links">
  <li><a class="icon-links__link" href="…"><span class="icon-links__icon"><i class="fa-solid fa-door-open fa-fw" aria-hidden="true"></i></span><span class="icon-links__label">Book a room</span></a></li>
</ul>
```

## Heading Links

A section's heading can link to the full listing it previews, such as a page's News or Workshops & Events, in place of a separate "View all" link beside it (`_heading-link.scss`).

- `h2 > a.heading-link`, then the arrow: `i.fa-solid.fa-arrow-right.heading-link__icon` with `aria-hidden="true"`. The heading keeps its colour; the arrow, in the link colour, shows it is a link. On hover or keyboard focus the heading is underlined and the arrow moves on.
- **The heading must name where the link goes:** "News" for the news, "Workshops & Events" for the calendar. A screen reader announces it as a link with the heading's text, so a heading that names something else ("Explore") makes a vague link. Where the destination differs from what the heading says, keep a separate link with its own text.
- One link per heading, around the whole heading text. Don't link part of a heading.
- Widgets that feature a single item, such as an expert or a research guide, don't link their heading to a listing: the item itself is the link.
- A widget whose rich text is only ever lists of links, such as the sidebar's quick links, wraps it in `.link-list`, as does the social media widget: no bullets or indent, and links in the text colour with no underline until hover or focus. The rich text can't take a class, and `.list-unstyled` works only on the list itself. Never on rich text that puts links in sentences, where the underline is what marks them.
- A sidebar widget's "View all" link, under its list (such as Hours Today's "View all library hours"), is a small default button, `.btn.btn-default.btn-sm`, or `.btn-light` on a `.panel-highlight`. Sidebar headings are small (`.h5`) and the widgets sit close together, so a linked heading would be easy to miss there.

```html
<h2 id="news-heading"><a class="heading-link" href="/about/news/">News<i class="fa-solid fa-arrow-right heading-link__icon" aria-hidden="true"></i></a></h2>
```

## Images

- **An image with a caption is a figure**, as Bootstrap writes it: `figure.figure > img.figure-img.img-fluid` and a `figcaption.figure-caption`. A figure that should take its own line at the column's width gets `.d-block` and `.clear-both`, so it never squeezes in beside an image floated above it.
- **A caption's title comes first**, in `.d-block.fw-semibold.text-body`, then the caption and the credit in the figure caption's own muted colour.
- **Alt text says what the image shows.** A caption doesn't replace it: the caption adds a title, credit or context, and screen readers read both. A decorative image takes `alt=""`.
- **An image beside the text** is `.figure-start` or `.figure-end`. It floats from the `md` breakpoint, at most 40% of the column, and takes the full width below `md`, so a phone never shows a narrow strip of text beside it. Put `.clear-both` on the element that must start below it. Embeds (`.ratio`, and Wagtail's `.responsive-object`) and sections start below it by themselves, since their frames and backgrounds would otherwise be drawn over the image.
- **Wagtail rich text images** (`.richtext-image` with `.left`, `.right` or `.full-width`) follow the same rules, and embedded videos (`.responsive-object`) fill their width at their own aspect ratio. For a video block, use Bootstrap's `.ratio.ratio-16x9` with a `title` on the `<iframe>`.
- **Serve several sizes.** Give the image a `srcset` and a `sizes` that matches the column it sits in, so a phone doesn't download a desktop image.
- **To show an image larger, link it to the full-size file** and mark the link `data-ucl-lightbox`, set to a title, or left blank to use the alt text. With `/static/design_system/js/lightbox.js` loaded after Bootstrap's bundle, the image opens in a modal on the page, with the figure's caption under it: focus moves into it, Escape closes it, and focus returns to the link. Mark the caption's title `data-ucl-lightbox-skip`, since the modal shows the link's title as its heading. Without JavaScript the link opens the file. Add visually hidden text to the link, such as "View larger", so its purpose is clear when read aloud.

```html
<figure class="figure figure-end">
  <a href="/media/reading-room.jpg" data-ucl-lightbox="The reading room">
    <img src="/media/reading-room-400.jpg" srcset="… 400w, … 800w" sizes="(min-width: 768px) 320px, 100vw"
         class="figure-img img-fluid" alt="Readers at long tables under arched windows">
    <span class="visually-hidden">View larger</span>
  </a>
  <figcaption class="figure-caption">The reading room, 1931.</figcaption>
</figure>
```

## Sections

A section sets one part of a page apart as a band, for a call to action or the parts of a landing page: a heading, a sentence or two, and a [button group](#buttons). Use one where a visitor should stop and act, not to box ordinary text.

- **Layouts.** Pick one:
    - a plain band in a theme: `.section--light` or `.section--dark`;
    - text over a photograph: `.section--image`;
    - the photograph beside the text: `.section--split` with a theme, plus `.section--split-end` to put the image second.

    Themes are named for what they look like, not chosen colour by colour. Maroon is not one of them: it is kept for calls to action ([Color](/design/guidelines/color/)).
- **Text over a photograph stays readable whatever the image.** `$ucl-scrim` (Greystone Black at 65%) darkens it, keeping white text at least 5.18:1 even over a white image, and the focus outline turns white. Don't lighten it to show more of the photograph. A photograph behind text is decorative, `alt=""`, since the text carries the message.
- **Crop round the focal point.** `.section__image` fills its area with `object-fit: cover`, positioned by `--section-focus` (an `object-position`, such as `30% 40%`), so the subject stays in view at every width. Serve it in several sizes with `srcset`.
- **A photograph beside the text may carry meaning.** Give it alt text, or `alt=""` when it is decorative.
- **On a phone** the image layout keeps its text over the photograph, and the split layout puts the image above the text, whichever side it takes from `md`. Side by side, the text stays within the site header's container (`.container-lg`), however wide the screen. The split layout stacks only below `md`, on a phone. From `md` the image and the text sit side by side, halves when the section spans the viewport; in a column, such as beside a sidebar, the image takes two fifths and the text three, so the text keeps a readable width.
- **Headings.** The section's heading is an `<h2>`: a section is one of the page's main parts. Name the section with `aria-labelledby` pointing at it.
- **Width.** On a page with no sidebar, add `.section--bleed`: the band spans the viewport, and its content sits in the page's single column (`.container-md > .row > .col-lg-10.mx-auto`, as in [Layouts](/design/implementation/layouts/#single-column)), so it lines up with the text above and below. On a page with a sidebar, use `.section--bleed-below-lg`: below `lg`, where the sidebars stack under the content or collapse into a menu, the band spans the viewport; from `lg` it's a rounded panel at the column's width, since breaking out of a column with a sidebar beside it would cover the sidebar.
- **Buttons** on the dark theme and on a photograph are `.btn-light` for the main action and `.btn-outline-white` for the rest.
- **The page header** is the image layout with `.section--header` and `.section--bleed`, flush under the site header, for a page's banner. On the banner's own page it holds the page's `<h1>`. Where the page's heading says something else, such as a news category, the header's title is a paragraph styled as one (`p.h1`) and the `<h1>` follows below. Its content lines up with the page's body: the single column on a page without sidebars, `.container-lg` beside them. A square emblem can sit beside it from `md` (`.section__feature`, decorative). A page using its section's banner gets the compact header (`.section--header-compact`): shorter, naming the section as a link to the section's page (`p.h2 > a`), not as a heading. Its own `<h1>` follows the breadcrumbs, so the order reads section, where you are, then title, and no strip of white sits above the banner.
- **Sparingly.** A page with several dark or image bands loses the contrast that makes one stand out ([Dark Surfaces](/design/guidelines/color/#dark-surfaces)).

```html
<section class="section section--image section--bleed" aria-labelledby="visit-heading">
  <img class="section__image" src="…" srcset="…" sizes="100vw" alt="" style="--section-focus: 30% 40%">
  <div class="section__inner">
    <div class="container-md">
      <div class="row">
        <div class="col-lg-10 mx-auto">
          <div class="section__content">
            <h2 id="visit-heading">Visit the reading room</h2>
            <p>Anyone can use the collections. Request what you'd like to see before you come.</p>
            <div class="d-flex flex-wrap gap-2">
              <a class="btn btn-light" href="…">Plan your visit</a>
              <a class="btn btn-outline-white" href="…">See the hours</a>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>
```

## Page Themes

A web exhibit or a conference can have its own display font and accent colour, the one place a page steps outside the brand typeface and palette. Everything else on the page stays the system's.

- **Set it on `<body>`** with `.page-theme` and custom properties from the page's settings: `--theme-display-font` (a `font-family`, loaded from Google Fonts by the page) and `--theme-accent`, a colour. Strip anything but the characters a font list needs from an editor's font setting before it reaches the attribute.
- **The display font** goes on the headings of the page's content (`#content`) and its page header's title, never on running text, and never on the site's header, footer or sidebars.
- **The accent colour** is decorative: a band under the page header. It colours headings too (`--theme-heading-color`) only when it reaches 4.5:1 on white; otherwise headings stay in the body text colour, whatever the editor picks. The page works out the contrast and leaves the property unset.
- **One accent per page.** A second branding colour is not used: [Color](/design/guidelines/color/) keeps one emphasis family per screen.
- Headings inside a [section](#sections) keep the section's colours.

```html
<body class="page-theme" style="--theme-display-font: 'Playfair Display', serif; --theme-accent: #5b2a86; --theme-heading-color: #5b2a86">
```

## Quotes

- **A quotation is a figure**, so its attribution stays tied to it: `figure.quote > blockquote.blockquote` for the words, and `figcaption.blockquote-footer` for who said them. Put the title of a work in `<cite>`.
- **A line at its start** (`.quote`) sets the quotation apart, so it can't be read as a paragraph of the page's own text.
- **Centered, under a large quotation mark** (`.quote.quote--pull`), for a short quotation that stands on its own, such as a reader's words on a landing page. The mark is generated by CSS and hidden from screen readers. Use it for a quotation from somewhere else: one repeated from the page's own text adds nothing for a screen reader user, who hears it twice.

```html
<figure class="quote">
  <blockquote class="blockquote">
    <p>A library is not a luxury but one of the necessities of life.</p>
  </blockquote>
  <figcaption class="blockquote-footer">Henry Ward Beecher, <cite>Star Papers</cite></figcaption>
</figure>

<figure class="quote quote--pull">
  <blockquote class="blockquote">
    <p>The reading room was full every evening.</p>
  </blockquote>
  <figcaption class="blockquote-footer">A student, 1932</figcaption>
</figure>
```

## Table of Contents

- **For a long page with several parts**, a list of links to its headings at the top (`nav.toc`), so readers can see what it covers and jump to what they need. A page with fewer than three parts doesn't need one.
- **Built from the page's headings** by `design_system/js/toc.js`: the h2s that follow it in `<main>`, and their h3s with `data-ucl-toc-levels="3"`. A heading without an id gets one from its text. Headings inside `[data-ucl-toc-skip]` are left out.
- **Hidden until it has two links**, and without JavaScript (the `hidden` attribute), so it never shows empty.
- **Its title is a label, not a heading** (`.toc__title`), so it doesn't change the page's outline. The `nav`'s `aria-label` repeats it, for screen reader landmarks.
- On the Library website, it's the Table of contents block.

```html
<nav class="toc" aria-label="On this page" data-ucl-toc data-ucl-toc-levels="3" hidden>
  <p class="toc__title">On this page</p>
  <ul class="toc__list"></ul>
</nav>
<script src="/static/design_system/js/toc.js"></script>
```

## Accordions

- When an accordion's labels act as section titles, make each `.accordion-header` a heading one level below the section it sits in.
- For a long set of items, `.accordion-two-column` lays them in two columns from the `md` breakpoint. Wrap the items in a `.row`, and each `.accordion-item` in a `.col-md-6`.
- The tracking script recognises accordion buttons and sends a `tab` event, so they need no tracking attribute.

## List Groups

- `.active` is visual only. Add `aria-current` to the active item, so assistive technology conveys it too.
- In a list of results, `data-ga-position` on each link records how far down readers click.

## Tables

- Wrap a table in `.table-responsive`, so it scrolls sideways on a narrow screen instead of overflowing the layout.
- Which table to use is in [Typography](/design/guidelines/typography/#tables).

## Icons

- The icon set is Font Awesome 6.5.2.
- A decorative icon takes `aria-hidden="true"`. An icon that carries meaning on its own needs a text alternative, such as a `.visually-hidden` span.

## Alerts

- Each variant keeps its Bootstrap meaning.
- A link inside an alert takes the alert's own colour, so it stays legible on every variant. Add `.alert-link` only if you also want it bold.
- **A site-wide alert banner** sits above the header, full width: `.alert.rounded-0.mb-0` with `role="alert"`, its text inside the site's container. Map its severity to a variant: high to `.alert-danger`, low to `.alert-warning`, and anything else, informational, to `.alert-info`.

## Badges

- A badge's colour only repeats what its text, or the text around it, already says.
- Tags, such as news categories, can take varied colours that mean nothing, as light tints of the brand colours: `.badge.badge-tint-lake`, `-ivy`, `-violet`, `-terracotta` or `-goldenrod` (`components/_badge.scss`). The colour is picked from the tag's name, so a tag has the same colour everywhere: `badge_color` in `lib_news/templatetags/lib_news_tags.py`, mirrored in `lib_news/js/NewsFeed.js`. Tints, not solid fills: several sit on each card, and solid ones outweigh the title. Maroon (calls to action) and brick (it reads as an error) are left out. All five are in the [Components demo](/design/demos/components/#demo-cards).
- **Subjects** are linked tags: `<ul class="tag-list">` of `<li><a class="tag">`, small neutral pills, used wherever subjects are listed (the staff directory, collections, exhibits, staff profiles). Neutral, because a listing shows several per item and colour would add noise. Give the list an `aria-label`, such as "Subjects".

## Navigation

- Navs, tabs, pills and breadcrumbs are Bootstrap's. Keep the ARIA attributes Bootstrap's examples carry.
- **Underline tabs** (`.nav-underline`) are the system's one change: every tab is bold, the inactive ones Dark Greystone and the active one the body text colour over a maroon underline. Use them for tabs inside a component, such as the search box; Bootstrap's boxed `.nav-tabs` inside a bordered box would nest borders. They also switch between views of one page that are separate URLs, such as the space types of a browse: then they are links in a `<nav>` with its own `aria-label`, and the current one carries `aria-current="page"`.
- Give every `<nav>` its own `aria-label`, since a page usually has several.
- End a breadcrumb on the current page, unlinked.
- Put the breadcrumbs first in the page's body, before a section navigation and its "In this section" button on small screens: where you are comes before where you can go. Beside a section navigation they span both columns; on a single column they line up with it. They're left out on the home page and its direct children, where the trail would be the current page alone.
- The site's own header and footer are in [Site Chrome](/design/implementation/site-chrome/).

## Pagination

- Wrap it in a `<nav>` with its own `aria-label`, and mark the current page with `aria-current="page"`.
- Put `data-ga-label` on Previous and Next, and `data-ga-position` on the numbered pages.
