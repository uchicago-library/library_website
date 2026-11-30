# Redesign run log (#1109)

**Resume here:** #1124 a11y/visual QA (incl. the form control border contrast, D-list in Needs a human). Then #1128 (no template extends either old base; keep jquery.track-everything.js, voc-button.js, base/includes/{header,footer,css,js}.html and public_base.html pieces the frozen v1 endpoints need). #1130/#1121 review running.

Branch `1109-redesign-batch`, created from `1113-shared-partials-for-bootstrap-5` (`ca49299c`), with `origin/master` (`428e34d5`) merged in at `eee4f2ab`. The prompt is in `REDESIGN_PROMPT.md`.

## Progress

| Sub-issue | State | What's left | Commits |
| --- | --- | --- | --- |
| #1113 Shared partials and block templates | done | Every partial and block template is on Bootstrap 5. button, image_link and columns_block are replaced by #1123's blocks (D6, D8, D9). Reviewed by a subagent; its fixes are in `0bfd0c1b`. Open: the duplicate id when the same media item appears twice on a page (pre-existing, minor). The session title in the agenda block stays a styled paragraph, not a heading (Notion row). | `34ce42b7`..`0bfd0c1b` (with the PR 1 base-branch commits before `3da1a8da`) |
| #1123 New blocks (section, button group, columns) | done | Section (standard pages), button group, columns with text and buttons, and link cards (the audit's second block), each on a design system component, with data migrations for button, columns and image_link. Checked in the admin (previews, collapsed labels, the three-button limit, validation messages). Reviewed by a subagent and the UX review; fixes in `40fca111`, `d3d9a807` and `3ad1b4b2`. Open: none in code. Production data checks are under Needs a human. | `8dd63c85`..`3ad1b4b2` |
| #1114 Home and standard pages (+ carousel, banner) | done | Every template in `home` and `public` is on the new base. The carousel is retired (pages listed above) and the banner is a section page header. Reviewed by a subagent; fixes in `4e9b67aa` and `f7151b1f`. The JS (#1118) and icons (#1119) for these templates are done. Open: location and staff photos are now `alt=""` (the h1 names the subject), a call the content team may want to revisit. | `e601c993`..`4e9b67aa` |
| #1115 Collections and exhibits | done | Every lib_collections template is on the new base. Bugs fixed: the exhibit close date and location, the cluster-browse 500, the faculty exchange, supplementary access links that never showed, and a crash on a deleted related area. Reviewed by a subagent; fixes in `f96acd7c` and `eb16835d`. The browse and object routes need IIIF and MarkLogic, so they're checked by tests only. | `0a4d1550`..`f96acd7c` |
| #1116 News, events and conferences | done | Library News and conferences are on the new base, with page themes (D19). The events app was removed by master's #1137. Reviewed by a subagent; fixes in `bbc96c74`. Two changes in behaviour: a conference banner with a title but no image now shows on the plain dark page header, without its old primary-colour or GIF fallback, and the exhibit visit note shows only when the exhibit has dates. The NewsFeed React markup is #1120. | `1f0dfae7`..`bbc96c74` |
| #1117 Directories, results and the remaining public pages | done | No template extends `base/public_base.html` any more. Moved: alerts index, directory browses, MyLib (sign-in and dashboard shell), Ask a Librarian, the staff and departments directory, website search results, finding aids, and the 404 page. Bugs fixed: the snippet filter's double escaping, the finding aids pagination links, the 404 page's email link and its duplicate ids. Until #1120, MyLib's dashboard is unstyled: its old stylesheet assumes Bootstrap 3, so it isn't loaded on the new base. Reviewed by a subagent; fixes in `eaccfb87` (Loop's 404 was on the Bootstrap 3 base and lost its h1 and working tabs, so it now has its own Bootstrap 3 include; Loop's staff list markup; a note for an unknown finding-aids topic; more tests). Render tests for the alerts index, dirbrowse and MyLib templates are still missing. | `d16a8c9d`..`eaccfb87` |
| #1118 JavaScript | public sweep done | Handled per template, then a final sweep. The new base loads Bootstrap 5's bundle, the design system lightbox, jQuery (still needed by `library_website.js`, the tracking script and the LibCal buttons), `voc-button.js`, the events feed and the tracking script. It loads no Bootstrap 3 JS, bootstrap-select or ekko-lightbox. The only `data-toggle` attributes left in public templates are the deliberate dual ones in `local_media.html`. Bug fixed: the tracking script delayed lightbox clicks and then navigated to the bare image; it now skips `data-ucl-lightbox` (checked against HEAD's script in the browser). ekko's handler does nothing when ekko isn't loaded, so old `data-toggle="lightbox"` links in stored HTML open the image directly. The tracking script's `.spaces-toggle` tab selector stays, because other sites load the script. Loop's JS is done with #1125–#1127. | `9d16f0e7` |
| #1119 Icons | public sweep done | Handled per template, then a final sweep. Public templates and Python-built markup use Font Awesome 6 only; stored icon names go through `fa_icon`, which maps Font Awesome 4 names. The last Material Icons markup (the Ask page's `contact_link`) is gone. Left on purpose: `voc-button.js` keeps `fa fa-comment`, which renders in both FA4 and FA6 and is loaded by other sites; the Database Finder demo is a snapshot of an external page. React components are #1120, Loop #1125–#1127. | `4de310ad` |
| #1120 React components | done (public) | NewsFeed, CGIMailForm and MyLibDashboard are on Bootstrap 5 and design system classes, each checked in the browser at 390/1024/1280 (MyLib with mocked account services, including the loading and failure states). NewsFeed: story cards like "More news", badge colours matching `badge_color`, loading, error and empty states, focus to the first new story after "Load more". CGIMailForm: classes that work on Bootstrap 5 and Loop's Bootstrap 3 (checked on both), plus sending, failed-send and thank-you-focus states. MyLib: the design system's right-sidebar layout drawn by the app (the page overrides the base's layout block so `<main>` isn't nested), underline tabs, cards, alerts, `.sidebar`. Bundles are built in the container (a Windows build writes local paths into `webpack-stats.json`). Left for Loop (#1125–#1127): the CGIMail editor, which is a Loop page. `mylib_dashboard.scss` and `cgimail-editor.scss` stay; the first is no longer loaded anywhere. | `19231e37`, `35ceb775`, `b861d084` |
| #1125 Loop base | done | `base/intranet_base_bs5.html` beside the untouched old base: the shared head (`bs5/head_assets.html`), a Site Chrome header and footer with Loop's links and search (`bs5/loop_header.html`, `bs5/loop_footer.html`), breadcrumbs, and Loop's section navigation through the public partial. The old block names are kept. IntranetPlainPage renders on it, checked at 390/1024/1280 with a keyboard walk and no console errors. The old base's analytics config has a trailing space in the measurement ID (`'G-7CS8BD4F7F '`); it's kept as it was, and logged. Reviewed by a subagent; fixes in `48bdedf0` (the Site Chrome navbar search, Loop's own favicon, a title for pages without one, link text, and a layout block). | `3f75046e`, `48bdedf0` |
| #1126 Loop home, units, TOCs | done | Moved: the Loop home (news and a right sidebar, via the base's layout block), mail aliases (a Bootstrap accordion), AGS upload, the unit page, departments index and pages, unit reports, the TOC page and its icon list blocks (through `fa_icon`), the Loop index, and the shared minutes and reports includes (they nested a `<dl>` in a `<tbody>`). The Loop index and departments list now render escaped trees instead of unescaped HTML strings. Loop's 404 extends the Loop base directly, so `404_loop.html` is gone (D20 folded back); its deletion landed in `dd966e38` by mistake, so the Loop 404 is broken on that one commit only. Every page checked at 390/1024/1280 with no console errors. Dev has no mail aliases file, so the accordion is covered by a render test instead. Also fixed, under 1114: the banner feature image left a gap on phones (`dd966e38`). Reviewed by a subagent; fixes in `204f1ef0` (the unused unescaped `pages_html` and `units_html` are gone, the dead `intranethome/unit_page.html` deleted, two small template fixes). The nested index lists lost the old Bootstrap 3 styling (bold first level, indents); they're plain nested bullets now. | `ab495acc`, `204f1ef0` |
| #1127 Loop groups, news, staff, forms, search | done | No template extends `base/intranet_base.html` any more. Moved: the group pages, news story and index, the staff index and staff page, Loop forms (widget classes from `get_form`, radio and checkbox groups as `.form-check` options), Loop search, `units/unit_page.html`, and the CGIMail editor (its toggle no longer makes a second `.btn-primary`, and its SCSS no longer overrides button colours). Every page checked at 390/1024/1280 with no console errors, and axe run on the staff index, staff page, group, search, form and home. axe found two issues in the staff listing shared with the public directory, both fixed: an empty department link, and subject links under 24px. The staff index's typeahead targeted a field that didn't exist, so it's gone. Loop's JavaScript (#1118) and icons (#1119) were handled per template. Reviewed by a subagent; fixes in `c31e7503`: the staff directory's tab was titled "Page not found"; form errors are now linked to their fields; plus three small bugs and the editor's focus outline. Open: the CGIMail editor's own SCSS still restyles alerts with hard-coded colours, a Loop internal tool to bring onto the design system later. | `ee5e5a04`, `c31e7503` |
| #1131 Main navigation setting | done | `site_settings.MainNavigation`, a site setting holding a StreamField of dropdowns (groups of links) and plain links. It's rendered by `bs5/main_nav.html` in the public and Loop headers. A data migration fills both sites from the old headers: the public site's 76 links match the old header exactly, tracking labels included. Saving it, or Emergency Hours, clears the page cache. The blocks open collapsed in the editor, and saving both sites' data through the admin passes validation. The header still has the same labels at 390/800/1024/1280, and keyboard dropdowns work. Decisions in D22. Reviewed by a subagent; fixes in `e77cef7d`: page links get the request so they stay relative; `fill_main_navigation` fills fresh dev databases, whose sites come from a fixture loaded after migrating; protocol-relative URLs are rejected; and a test renders Loop's own menu. Dropdown ids changed (`nav-search` became `nav-search-1`); nothing in the code used them. | `b5776c4c`, `e77cef7d` |
| #1130 Site chrome endpoint (code parts) | done (review pending) | Callback check (a plain function name or a 400) on both endpoints, logged for master below. `v=1`, the default, is frozen; `v=2` serves the design system's chrome. `/external-include/` v1 is byte-identical to HEAD for every include, with and without a callback, checked by calling both versions of the view. `/navigation-elements/` had started serving the redesigned page (`0dc0be17`, merged before this run); its default goes back to the old page through a frozen template. Also: CORS for Library origins on HTML responses, 400s instead of 500s for a bad `include`, HTML instead of `None(...)` without a callback, and the contract on the Site Chrome page. Not done, because they need production: the LibGuides loading comparison, the access-log survey of consumers, and live chat status and hours in the browser. | `bf996e76` |
| #1121 Content audit command | done | `./manage.py audit_bootstrap3_content` (`--csv`, `--dry-run`; read-only). It scans 41 models: live pages, each by its own type, and snippets. On dev data, one page has stored Bootstrap 3 markup: **4084 Libraries & Hours** (raw HTML): `col-xs-*` ×21 and glyphicons ×14, to edit by hand, plus `img-responsive` ×7, which a data migration could fix. The other matches a plain SQL search finds (14 standard pages, 5 exhibits) are image alignment choice values (`pull-right`, `pull-left`), which the templates translate, not markup. Run it on a copy of production before release and add the list to the release checklist. Drafts and old revisions aren't scanned. | `e0f231f3` |
| #1124 Accessibility and visual QA | not started | | |
| #1128 Remove Bootstrap 3 assets | not started | Only if no template extends the old bases. | |

## Decisions

- **D1. Merging `origin/master`: the deleted events template.** Master's #1137 deleted the `events` app, including `events/templates/events/events_index_page.html`. This branch had changed that template (it dropped `body_class`). I accepted the deletion, because the events calendar is now a Wagtail page (#1136). For `package.json`, I kept the design system build scripts from this branch and added master's `test` script. I then ran `npm install` again to regenerate the lock file.

- **D2. Where the block audit decisions live.** Each block's decision is in the Notion "Blocks and widgets" database (Decision, Status, Notes, Design system component, Accessibility notes). Only the decisions with options worth weighing, or that change stored data, are repeated here. Rows whose user-set decision I changed: paragraph (Redesign → Update, D3), blockquote (Update → Merge, D7) and reusable_content (Redesign → Update).
- **D3. Paragraph block: Update rather than Redesign.** The block only outputs its rich text, so there is nothing in the block to redesign. What the new base lacks is styling for what rich text produces: `.richtext-image.left/.right/.full-width` and `.responsive-object` embeds were styled only by the old SCSS. Those rules go into the design system (Components › Images), and the block stays. I also considered limiting the rich text features, for example dropping h2–h4 from the editor because the heading block exists. I rejected it: about 11,300 paragraphs may already hold headings, and taking a feature away from the editor doesn't fix stored content.
- **D4. Headings: one block with a level choice.** The options were to keep four CharBlocks (h2–h5), to merge them into one `heading` StructBlock (text plus level), or to drop heading blocks in favour of rich text headings. I chose the merge, with a data migration (`StreamChildrenToStructBlockOperation` plus a custom operation that sets the level). It's Wagtail's own pattern (the bakerydemo `HeadingBlock`): one entry in the block picker instead of four, and a `label_format` that shows the heading text when collapsed. The level defaults to h2, and the help text says to choose it from the page outline, not for size (Typography › Headings: "no level skipped to get a smaller size"). I kept h5 among the levels, because 31 h5 blocks exist. The orphaned `h6` data (7 instances, no block definition) is left alone. It renders nothing today, and reviving it would add text to live pages that no editor has seen in years.
- **D5. Image blocks: a progressive lightbox in place of ekko-lightbox.** `image`, `solo_image` and `duo_image` link images to a larger version through ekko-lightbox (jQuery, Bootstrap 3). The options:
    - drop the lightbox and link to the original file;
    - port to another lightbox library;
    - a small script on Bootstrap 5's modal.

    I chose the modal. The link to the full-size image stays in the markup, so it works without JavaScript. With JavaScript, one shared modal opens instead, with Bootstrap's focus trap, Escape to close and focus restored afterwards. It needs no new library (Design Standards › Performance), and exhibits keep the in-page viewing they rely on. The pattern is documented in the design system (Components › Images) with a demo. Stored alignment values (`pull-left`, `pull-right`, `fullwidth`) are BS3 class names, but they are data: the template maps them to `float-md-start` / `float-md-end` / full width, so floats apply only from `md` and images stack on phones. No migration.
- **D6. Buttons: one emphasis switch per group, not a style per button.** `BUTTON_CHOICES` offers Primary, Secondary and Reservation. The design system has `.btn-primary` (one per view, for its single main action) and `.btn-default` for every other action. It has no reservation style, so `.btn-reserve` would be a one-off. A style choice on each button would let editors put three primaries side by side. Instead, the new button group has one option, "Highlight the first button", which makes only the first button `.btn-primary`. That keeps the design system's rule within each group, and it is one option instead of three. The data migration turns each `button` into a `button_group` of one: stored Primary buttons get the highlight on, Secondary and Reservation become `.btn-default`. `.btn-reserve` stays in the old SCSS for the templates that still use it, until they migrate. The run's requirements had me check `BUTTON_CHOICES` against the design system: Primary matches, Secondary matches `.btn-default`, and Reservation has no equivalent. That's where the decision comes from.
- **D7. blockquote and pullquote become one Quote block.** blockquote is plain text plus an attribution. pullquote is rich text with no attribution. The design system has no separate pull-quote style, and both render as a quotation. I kept the `blockquote` name, labelled it "Quote", and changed its `quote` to rich text. The data migration converts stored plain text to escaped paragraphs, with line breaks kept, and renames every `pullquote` to `blockquote`. The struct shapes then match, and the attribution is empty. Content is kept. The reverse migration can't tell former pullquotes apart, so it restores plain text for every quote and leaves all of them as blockquotes. Markup: `figure > blockquote.blockquote` with `figcaption.blockquote-footer`, as in Bootstrap 5.3. The rule goes in Components › Quotes.
- **D8. image_link merges into a new link cards block (#1123).** BS3 laid `image_link` out as floated `col-sm-4` cells, so three consecutive blocks sat in a row. Bootstrap 5's grid needs a shared `.row`, which separate blocks can't have. I considered three fixes:
    - CSS that makes each block an inline-block a third wide. Fragile, and not a pattern worth adding to the design system.
    - Grouping consecutive blocks at render time. The template would carry hidden structure that the editor can't see.
    - A `link_cards` block holding a list of one to six cards, with a data migration that groups each run of consecutive `image_link` blocks into one.

    I chose the third. The editor sees what visitors see. It's the second landing-page block the run's requirements allow when the audit shows a need: 60 uses, and it is the closest thing the site has to cards (Grouping Content: "links to pages with a featured image … should use the card component"). The design system rule for cards gains the link-card grid.
- **D9. Columns keep their name and become streams.** `columns_block` keeps its name, so the 17 stored instances keep their place. `new_column` changes from `RichTextBlock` to a small `StreamBlock` of `paragraph` (rich text) and `button_group`. The data migration wraps each stored rich text column as a stream with one paragraph, using `StreamChildrenToStreamBlockOperation`'s pattern through a custom operation, since the column is a child of a stream inside a stream. I chose a stream rather than a struct (rich text + buttons) because a stream lets the editor put buttons above or below the text. Two to four columns, from the old help text "Recommend 2-3 columns max" and the grid at `lg`.
- **D10. The banner becomes the section's page-header variant.** The options were to deprecate the banner in favour of section blocks at the top of each page, or to keep the banner fields and restyle them. Deprecating would leave every page that inherits a banner without a header on release day, unless editors added sections to hundreds of pages by hand. I kept the fields and `get_banner()`'s inheritance, so no data changes and every page that shows a banner today, its own or an ancestor's, keeps one on release day. Its markup is now the section component's page header variant (`.section--image.section--bleed.section--header`):
    - the scrim and white text replace the old translucent white box;
    - the image is cropped round its focal point;
    - the title links to the banner's section.

    The banner and the section block are one pattern in the design system. A later step could let editors replace a section's banner with a section block, but nothing requires it.
- **D11. StreamField data migrations cover every revision, through our own operation.** Wagtail's `MigrateStreamData` migrates only the latest and live revisions, has no reverse, and crashed on the dev database on a revision saved before the field existed (`KeyError: 'body'`). If old revisions keep the old block types, restoring one later silently drops that content: Wagtail skips block types it doesn't know. So `base/block_migrations.py` has `StreamDataMigration`, a `RunPython` that:
    - applies an operation to the live data and to every revision of the model, skipping revisions without the field;
    - matches revisions by page id as well as content type, because the dev fixture's content type ids disagree with its revisions';
    - runs a backward operation on reverse.

    Every redesign block migration uses it, and each migration depends on `wagtailcore` so the historical `Revision` model is available. Cost: on production, the migration touches every page revision of these models. That could take minutes; see Needs a human.
- **D12. Block previews in the block picker use the design system.** Wagtail 7.0 shows a preview for any block with `preview_value` (checked in the installed source, `wagtail/blocks/base.py`). Its default preview template loads no styles, so `library_website/templates/wagtailcore/shared/block_preview.html` extends it to load `main.css`, Font Awesome and Bootstrap's bundle. Blocks whose preview needs an image (image, solo, duo) get a description but no `preview_value`, because a preview can't rely on any particular image existing.
- **D13. The full-width section: what it decides.** The block is built on the new Components › Sections, and each option maps to a documented variant.
    - **Themes.** Light grey and Dark only. Maroon is kept for calls to action (Color, Grouping Content), and a white band wouldn't read as a band.
    - **Text over an image.** A uniform scrim of Greystone Black at 65% (`$ucl-scrim`). I computed that 62% is the minimum for 4.5:1 with white text over a pure white image; 65% gives 5.18:1. I considered a gradient, which would show more of the photograph, but text can sit anywhere across the width on a phone, and the guarantee matters more. The light-lake focus ring falls to 2:1 on that scrim, so image sections use a white one.
    - **Focal point.** The template converts Wagtail's focal point to `object-position`, so `object-fit: cover` keeps the subject in view at any aspect ratio. Renditions are avif and jpeg in several widths, with `sizes` matching where the section sits.
    - **Mobile.** The image layout keeps its text over the photo. The split layout stacks with the image first.
    - **Alt text.** The background image is always `alt=""`. The split image has an optional "Image description" field: blank means decorative.
    - **Heading level.** Always an h2, with no option. A section is one of the page's main parts, and an option would invite skipped levels.
    - **Full bleed with sidebars.** A section bleeds only on a page with no left or right sidebar (`body:has(.section--bleed)` clips the 100vw scrollbar overflow). Beside a sidebar it's a rounded panel at the column's width, and the split layout stacks there too: halves of that column would be about 270px. I rejected splitting the body around the section: the sidebars would end mid-page, and the template would need to know the stream's structure. The rule is in the design system.
- **D14. The section block is offered on standard pages only.** #1123 ties the new blocks to the standard page types. `StandardBodyFields(DefaultBodyFields)` adds `section`, so only `public.StandardPage` (which includes the home page) gets it, through one migration. The button group, link cards and columns stay in `DefaultBodyFields`, because they replace blocks every body field already has.
- **D15. Migrated links never block an editor from saving.** The new button and link card ask for somewhere to go. The old button and image link blocks had three optional link fields, and the old templates used the first one set. "Exactly one link" would refuse to save a page whose migrated button had both a page and a URL, even if the editor never touched it. So the rule is at least one, and the template keeps using the first of page, URL, document, as before. The same reasoning removed the card title's length cap (titles migrated from alt text can be long), lets a column's text be empty, and lets a columns block have one column.
- **D16. The UX review.** I applied two of its findings. The landing-page patterns (Section, Link cards, Columns) get their own "Landing page" group in the block picker, instead of sitting among Code, HTML and Markdown. Consecutive full-width sections keep a section break (spacing level 5) between them. I kept two things the review raised. The section shows its theme option even for the image layout, where it does nothing: Wagtail 7.0 has no conditional fields, and one combined seven-item select would be harder to scan than two short ones. Cards in a set stay the same height even when some have no image.
- **D17. Raw HTML pages move to the new base without their form styles.** `public_raw_html_page.html` loaded `public/css/webforms.scss` through django-compressor (libsass), which the new base doesn't load, and the stored HTML on those pages uses Bootstrap 3 form markup (`.form-group`, `.btn-submit`). I considered three options:
    - keeping that template on the old base, which would block #1128;
    - porting `webforms.scss` into the design system, which would mean documenting classes for markup we don't want;
    - moving the template and handing the stored markup to #1121.

    I chose the third, as the run's rules say: don't rewrite stored HTML, list it. The four raw HTML pages (3956, 4084, 4127, 4568 in dev) need checking and hand-editing before release. 4084 is the hours page, which also runs LibCal's jQuery hours plugins from its stored HTML; the new base still loads jQuery for them.
- **D18. Web exhibit themes survive, inside the design system.** Web exhibits had a per-exhibit colour, a Google font, a banner font size and kerning, compiled into about 400 lines of SCSS on every request (django-static-precompiler, which #1128 removes). The options:
    - drop exhibit theming;
    - port the SCSS;
    - a small design system pattern.

    Exhibits are the Library's most editorial pages, so dropping the identity would be a loss. Porting would keep a second styling system with arbitrary colours on text. So Components › Exhibit Themes lets the display font apply to the content's headings and the page header title. The colour becomes a decorative band under the header, and heading text uses it only when it reaches 4.5:1 on white, computed server-side. That way an editor can't pick an unreadable heading colour. The banner font size and kerning fields are no longer used: the page header has one size. Their data stays, and the fields could be hidden from the editor in a later cleanup.
- **D19. One page-theme pattern for exhibits and conferences.** Conferences had a primary and a secondary branding colour, compiled per request like the exhibits'. Instead of a second pattern, the unreleased exhibit theme became Components › Page Themes (`.page-theme`, `--theme-*`), with the helper in `base/page_theme.py`. Conferences use the primary colour only. The secondary colour is no longer used, because the Color guideline keeps one emphasis family per screen. Its data stays.
- **D20. Loop's 404 stays on Bootstrap 3 until Loop moves.** The 404 template serves both sites. Rather than markup that works on both bases, Loop gets `404_loop.html` in Bootstrap 3 markup and the public site keeps the design system version. #1125–#1127 can fold them back together.

- **D21. MyLib draws its own layout.** The dashboard's app renders the main column and its account sidebar (Layouts › Main column with right sidebar), so its page replaces the base's layout block rather than nesting `<main>` in `<main>`. Nothing is lost: `MyLibDashboardPage` has no `has_right_sidebar`, so the base's sidebar widgets (reusable content, quick links, hours) never rendered on it, on either base. The editor still offers those panels for this page type; hiding them is a small follow-up.

- **D22. The main navigation setting: what it holds and what it doesn't.** It's a site setting (`BaseSiteSetting`), so the public site and Loop each have their own menu in one place rather than a second setting. It holds the dropdowns and plain links. The four shortcut links (Ask a Librarian, hours, Support, MyLib) stay in the template, because two depend on the page (its library's chat link and hours, and the Emergency Hours text). Limits come from what the bar holds: at most eight items, up to four groups per dropdown (the widest today has four), twelve links per group, labels of 30 characters and short labels of 15. Settings have no drafts or history; that's acceptable while editing stays with a few administrators, who get it through Wagtail's per-setting permission. Each link can carry a tracking label, so the eight links whose `data-ga-label` differed from their text keep their analytics labels. Ids are derived (`nav-<short label>-<position>`), because nothing depended on the old ones.

## Design system changes

| Change | Page or file | Commit |
| --- | --- | --- |
| New component Images: `.figure-start`, `.figure-end` (float from md, max 40%), `.richtext-image` (.left/.right/.full-width), `.responsive-object`, `.lightbox__image`. Rules for figures, alt text vs captions, srcset and the lightbox. | `scss/components/_images.scss`, Components › Images | `7e40fbf0` |
| New utility `.clear-both`. | `scss/base/_layout.scss` | `7e40fbf0` |
| New published script `/static/design_system/js/lightbox.js` (Bootstrap modal for links marked `data-ucl-lightbox`), added to the Published Files table and the architecture tree. | `static/design_system/js/lightbox.js`, Contributing, Architecture | `7e40fbf0` |
| New demo, Content Blocks, with generated placeholder images in `static/design_system/img/demo/`. | `/design/demos/content-blocks/` | `7e40fbf0` |
| Rule: a figure at the column's width takes `.d-block.clear-both`. | Components › Images | `278df930` |
| New: Components › Quotes (figure > `.blockquote` + `.blockquote-footer`, no separate pull quote). | Components | `2fde48cf` |
| New: callouts in Grouping Content (`.bg-info-subtle`/`.bg-danger-subtle` with `.p-3.rounded`). | Guidelines › Grouping Content | `531249fd` |
| Rules: caption titles; the lightbox footer link's wording. | Components › Images, `lightbox.js` | `209953fa` |
| New rules: button groups (`.d-flex.flex-wrap.gap-2`, at most three, only the first the main action); `.btn-light` for the main action on dark surfaces; button labels. | Components › Buttons | `8dd63c85` |
| Rule: columns inside the content (`.row-cols-*`, two across beside a sidebar, three only from `lg`). | Layouts › Columns inside the content | `9f828748`, `d3d9a807` |
| Rule: link cards (`.stretched-link` titles, decorative images, a list, titles not headings). | Components › Cards | `8d642531` |
| `.section--dark` joins the on-dark focus outline list; bleeding sections keep a section break between them. | `base/_global.scss`, `_section.scss` | `d3d9a807`, `40fca111` |
| New component Page Themes (`.page-theme`, `--theme-display-font`, `--theme-accent`, `--theme-heading-color`), scoped to `#content` and kept off the sidebars; added as Exhibit Themes, then renamed before release. | `scss/components/_page-theme.scss`, Components › Page Themes | `3b611811`, `39f1ef74`, `eb16835d`, `aa4bffc8` |
| Underline tabs allowed as links between views of a page; the page header on its own page. | Components › Navigation, Sections | `f7151b1f` |
| Page header variant of Sections (`.section--header`, `.section__feature`). | Components › Sections | `ee5e46a2`, `f97ee846` |
| New component Sections (`.section`, `--light`, `--dark`, `--image`, `--split`, `--split-end`, `--bleed`, `__inner`, `__content`, `__media`, `__image`) and token `$ucl-scrim` (also published as `--ucl-scrim`, in `main.css` and `main-libapps.css`). Layouts links to it. Conventions allow a content-driven custom property inline. | `scss/components/_section.scss`, `_variables.scss`, Components › Sections, Layouts, Conventions | `74e454d2`, `cbfa4aa1`, `4d5cf80c` |

## Carousel pages (#1114)

The carousel is no longer offered or shown (`e601c993`), and `StandardPageCarouselItem` keeps its rows. These are the pages with items in the **dev** database (the test fixture). Production's list needs the same query (Needs a human):

`./manage.py shell -c "from public.models import StandardPageCarouselItem as C; [print(c.page_id, c.page.url_path, c.image_title, c.link) for c in C.objects.select_related('page').order_by('page_id', 'sort_order')]"`

| Page | Items | Suggested replacement |
| --- | --- | --- |
| 1753 The Joe and Rika Mansueto Library (`/mansueto/`) | 3, untitled and unlinked (photos only) | One image section (text over an image) at the top of the body, with the best photo: a heading for the library, a sentence, and buttons for hours and booking. The other photos can go in the body as images. |
| 1756 Hanna Holborn Gray Special Collections Research Center (`/scrc/`) | 2: an exhibition from 2017 ("Red Press") and a "test" item | Drop both: the exhibition closed in 2017 and the other is test data. For current exhibitions, use a split section (image beside the text) linking to the exhibit page. |
| 1757 The Joseph Regenstein Library (`/reg/`) | 3: All Night Study, Find Your Study Space, Ask A Librarian | Link cards, one per item, each with its image and link. They are three destinations, not one message, so cards fit better than a section. |
| 7233 Template test page | 2 test items | None (cleared by `make_template_test_page`). |

In general:
- one message with actions becomes a section (text over an image, or split);
- several destinations become link cards;
- an exhibition with dates becomes a split section linking to the exhibit page, removed when it closes.

## Issues to file

### Security: the site chrome endpoints serve any callback as script (fix on master)
`/external-include/` (`external_include()` in `base/views.py`) and `/navigation-elements/` (`navigation()` in `public/views.py`) put the `callback` query parameter into their JavaScript response unchecked. So `https://www.lib.uchicago.edu/external-include/?include=css&callback=alert(document.domain)//` makes the Library's domain serve script of the requester's choosing, which matters wherever another site trusts this domain for scripts. On the redesign branch (`bf996e76`) a callback must match `^[A-Za-z_$][\w$.]*$`, or the response is a 400. Master needs the same check now, ahead of the redesign release: it's a few lines (`valid_callback()` in that commit).

### Loop's analytics measurement ID has a trailing space
Both Loop bases call `gtag('config', 'G-7CS8BD4F7F ')`, with a space inside the quotes. If gtag doesn't trim it, Loop's page views may not reach the property. Check the GA4 property's reports, then remove the space in `intranet_base.html` and `intranet_base_bs5.html` together.

### Tests write to the development Redis and media folders
- **Labels:** bug, testing
- **Sub-issue of #1109:** no. It belongs in `master` now.

Tests use an in-memory SQLite database, but they keep the `default` cache (Redis, `redis://redis:6379/1` under Docker) and `MEDIA_ROOT`. Wagtail caches rendition objects in the `default` cache, keyed by image id and filter, so a test that renders image id 2 at `width-400` leaves a cached rendition. The development site then serves that rendition for its own image id 2, pointing at the test's `test_*.png` file. Each test run also leaves image files in `media/`.

- Under `if "test" in sys.argv`, set `CACHES` to `LocMemCache` (with a `renditions` alias too) and `MEDIA_ROOT` to a temporary directory.
- Done when running `./manage.py test base` leaves Redis and `media/` untouched.

### Rich text embeds have no iframe title
- **Labels:** accessibility, enhancement
- **Sub-issue of #1109:** yes (follow-up)

Videos embedded in a paragraph (Wagtail's rich text embed) render an `<iframe>` with no `title`, which fails WCAG 4.1.2. The video block (`video_with_title`) has a required title, and its description now recommends it over an embed in a paragraph. Options: a custom embed finder or rich text handler that adds the provider's title (oEmbed returns one), or removing the embed feature from paragraphs once the stored embeds have moved to video blocks (#1121's list). Done when no page renders an untitled iframe.

### Show file type and size on document links
- **Labels:** enhancement, accessibility
- **Sub-issue of #1109:** no

Links to Wagtail documents in rich text give no hint that they open a PDF or a spreadsheet, or how big it is. Add a rich text link handler for `doc` links that appends the type and size, such as "(PDF, 2 MB)", as the GOV.UK pattern does. Done when a document link shows its type and size in body text.

### Ideas from the #1113 planning notes, not built
- **Labels:** design, question
- **Sub-issue of #1109:** yes, if accepted

`redesign-notes.md` listed two ideas for #1113 PR 1: a floating "In this section" button at the bottom left on small screens, and a second header layer for site sections. Under the working agreement, ideas are questions until someone says yes, so the run didn't build them. The section navigation is an offcanvas opened by an "In this section" button below `lg` (Layouts). Decide whether either is wanted. If so, design it in the design system first (Layouts), then build it.

### #1123 body update (scope widened by the run)
- **Labels:** feature
- **Sub-issue of #1109:** yes (existing; paste as its new body)

Part of #1109.

New body blocks for more engaging landing pages, and the editor experience around them. Each new visual pattern goes into the design system first, as a component with its SCSS and documentation, and the block template is written against it.

- **Section** (standard pages): a full-width band with a heading, rich text and a button group, in four layouts: a plain background in a named theme, text over an image, or the image beside the text on either side. Text over an image keeps AA contrast whatever the image (a scrim token), images use their focal point and responsive renditions, the heading is an h2, and the band spans the viewport only on pages with no sidebar.
- **Button group:** one to three buttons, replacing the single button block through a data migration. Only the first can be the main action.
- **Columns:** each column holds rich text and a button group, with a data migration for the stored columns.
- **Link cards:** one to six cards, replacing the linked image block through a data migration that groups consecutive image links.
- **For editors:** few options with defaults, named themes, help text, `label_format`, limits, and a preview and description in the block picker.
- StreamField changes create migrations. See the migration rule in #1109. Editors can use the blocks once the release is live.

Done when the blocks are in the design system's Content Blocks demo and on the template test pages, with tests for each data migration.

### Footer columns wrap on pages with a long library name
- **Labels:** bug, design
- **Sub-issue of #1109:** yes (#1124)

On Special Collections pages at 1280px, the footer's address column holds "The Hanna Holborn Gray Special Collections Research Center", which is wider than the generic name. With every column sized to its content (`col-xl-auto`), the row overflows, and Library Social Media drops to a second line on its own. Either let the address wrap (a max width on that column, such as `col-xl-3`), or shorten the name in the footer to "Special Collections Research Center". Site Chrome documents the footer grid, so the fix goes there too. Done when the footer's five columns share one row at `xl` on every library's pages.

### Object pages never show citations
- **Labels:** bug
- **Sub-issue of #1109:** no

`CollectionPage`'s object route has the Chicago, APA and MLA citations commented out in `lib_collections/models.py`, with a note from 2021: "we're temporarily taking the citation service out". The redesigned template shows a "Cite this" toggle only when all three are present, so it never appears. Decide whether to restore the citation service; the template is ready for it. Done when "Cite this" shows on object pages with all three citations, or the dead code is removed.

## Needs a human

- **The release changes `/external-include/?include=js` for other sites.** Upstream redesign commit `ce34f87a` (before this run) removed `transformer-tabs.js` and `radiobuttoncontroller.js` from `base/includes/js.html`, and deleted both files. Sites that load the JS include get a compressed bundle without them. Nothing in the run restored them, since they were deliberate upstream changes. Check whether any consumer (LibGuides, VuFind, SFX) relied on them before release, and restore them in the frozen v1 include if one did.

- **Who may edit the main navigation (#1131).** Settings › Main navigation is open to superusers. Granting it to a group is a choice for the web team (Settings › Groups, "Can edit Main navigation").

- **Form control borders are 1.3:1 (#1124).** Every `.form-control`, `.form-select` and unchecked `.form-check-input` on the public site has a `#dee2e6` border on white, below WCAG 2.2's 3:1 for control boundaries (1.4.11). It is the design system's input border token, so the fix is a design system change; the #1124 pass should propose one.

- **Raw HTML pages (#1121).** Check pages 3956 (`/law/about/advisoryboard/dllboardapp/`), 4084 (`/libraries/libraries-hours/`), 4127 (`/scrc/visiting/contact/`) and 4568 (`/borrow/requesting/suggest-purchase/`) on staging. Their stored forms lost the old `webforms.scss` styling (D17). The dev fixture holds no content for them.
- **Staff integration tests need the directory service.** `staff.test_integration` and one `staff.test_unit` test fail in this environment (the university directory isn't reachable, and no credentials are set). They fail the same way without the redesign changes.

- **Stored content the new block rules flag, on production.** Run these counts on a copy of production before the release:
    - buttons or image links with no link at all (they now need one, and editors will be asked);
    - image links with neither link text nor alt text (their card title will be empty, and the card won't save until it's given one);
    - columns blocks with more than four columns (the limit is four).

    The dev fixture has none.

- **Migration time on production.** Each redesign block migration rewrites every revision of 20 page fields (D11). Run them on a copy of production first, time them, and check `wagtailcore_revision` afterwards. On dev (fixture data) each set ran in seconds.

- **Local dev media (changed by the run).** To check image blocks in the browser, I copied `design_system/static/design_system/img/demo/landscape.jpg` to `media/original_images/Star_Trek_William_Shatner.jpg`, which was missing (image 2 in the dev fixture, used by `make_template_test_page`). I also deleted image 2's stale rendition rows and cleared the dev Redis cache. All local development data, outside git.

- **Usage-limit check.** `mcp__ccd_session_mgmt__get_usage` isn't available in this environment, so the run relies on small steps and the Resume line instead.

## Final report

Not written yet.
