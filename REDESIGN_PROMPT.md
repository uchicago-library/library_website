Carry out the website redesign, uchicago-library/library_website#1109, and its open sub-issues, from start to finish in this session. I won't be reviewing as you go. You make the decisions, record them, and keep working. I'll review the whole branch at the end.

## The goal

The public site and Loop should come out of this modern and engaging for visitors, and easy for editors to work with. They should follow current web development and design best practice, meet WCAG 2.2 AA, and have every visual pattern trace directly to the design system.

Don't settle for a one-to-one port of the Bootstrap 3 site where a better pattern exists. This migration is also how the design system gets refined: it doesn't yet have rules for everything you'll run into. When it has no answer, extend it. Write the rule on the right documentation page, add the component's SCSS and a demo, and then use it in the site. Make the design system change in the same commit as the site change, or in the commit just before it. A template should never style something the design system doesn't describe.

## Read first

1. Issue #1109 and every sub-issue, with their comments. Read them with the GitHub MCP tools, because `gh` isn't installed. The issue's "Approach", "Decisions" and "Release" sections are binding, except where this prompt changes the branch workflow.
2. On the feature branch: `CLAUDE.md`, `design_system/CLAUDE.md`, and then the pages it points to in `design_system/content/contributing/` (`index.md`, `architecture.md`, `conventions.md`).
3. The design intent and rules: everything in `design_system/content/foundations/`, `guidelines/` and `implementation/`.
4. `.claude/skills/create-template/SKILL.md`. It covers every public template you write or migrate. Use the Loop parts of it as far as they apply.
5. The Notion block audit, "UCLD - Block audit" (System / Tasks). It contains the "Blocks and widgets" and "Page types" databases, plus a checklist of open steps, including the Wagtail editor-experience items.

## Branch and commits

- Fetch, then create one working branch, `1109-redesign-batch`, from the current checked out branch. Then merge `origin/master` into it. Master is about 16 commits ahead, including #1140 (LiveWhale events) and #1142 (the sidebar layout), and both change templates you'll migrate. If migrations conflict, use `./manage.py makemigrations --merge`. Resolve `package-lock.json` by running `npm install` again.
- All work happens on this branch. Never rebase it. Never push. Don't commit to `master` or `1109-website-redesign`.
- **Each commit belongs to exactly one sub-issue** and starts with its number, matching the existing history: `1113 Rebuild the pagination partial on Bootstrap 5`. I'll split the branch into one PR per sub-issue by cherry-picking, so never mix two sub-issues in one commit. Changes that don't belong to any sub-issue start with `1109`.
- Every commit passes the project's checks for the files it touches: black, isort, flake8, eslint, prettier, stylelint and `djhtml --check` (see `CLAUDE.md`), plus the tests of the affected apps. When `design_system/` changes, also follow that app's definition of done.
- You have my standing approval to commit on this branch without asking. Any skill that says to wait for approval before committing (task-pipeline, for example) is overridden on this point. Follow the rest of what those skills say.

## No GitHub writes. Keep a log instead.

Don't create, edit, comment on or close issues or PRs. Keep **`REDESIGN_LOG.md`** at the repo root, and commit it under `1109` each time it changes. It's how I review the run, and it's how you pick up the work after a context compaction. Re-read it before starting each sub-issue. It has these sections:

- **Progress.** One row per sub-issue: done, partial or not started, what's left, and the commit range.
- **Decisions.** Number each one (D1, D2…). For each: the question, the options you considered, what you chose and why, and which design system rule or best practice it rests on. If you added or changed that rule, say so. Record any call I might have made differently. Skip the obvious ones.
- **Design system changes.** Every rule, component, token or documentation page you added or changed, with its commit. I'll review these separately, because LibGuides and Day Pass consume the same stylesheets.
- **Issues to file.** Concerns that are out of scope for the sub-issue you're working on: bugs you notice, follow-ups, design system gaps, and things that belong in `master` now rather than at the release. Also include updated bodies for any sub-issue whose scope this prompt widens (#1123 at least). Write each one ready to paste into a new issue: a title, a body in the style of the existing sub-issues, labels, and whether it's a sub-issue of #1109.
- **Needs a human.** Anything you couldn't do or verify, and why: access, production data, staging, external sites, or the Apache logs.
- **Final report.** Written last. What changed, how you verified it, what's still open, and the order to merge the sub-issue PRs in.

## Running across usage limits

This run will outlast the account's 5-hour usage window, probably several times. Stopping is expected. Losing work is not.

- **Save this prompt.** Your first commit (`1109`) saves this prompt verbatim as `REDESIGN_PROMPT.md` at the repo root, next to the log. Later sessions resume from these two files and the git history, with no memory of this conversation.
- **Keep a "Resume here" line** at the top of `REDESIGN_LOG.md`. It gives the next concrete step and anything half-done. Update it at every commit.
- **Work in small steps.** A step is one template, one partial or one block, and it ends in a commit. An interruption should cost at most the step in progress.
- **Write a heartbeat.** Keep `.redesign-run.json` at the repo root, untracked: add it to `.git/info/exclude`, not to `.gitignore`. It holds `{"status": "running" | "paused" | "done", "updated_at": <ISO time>, "next": <the Resume here line>}`. Rewrite it at every step boundary.
- **Check the limit at every step boundary.** Call `mcp__ccd_session_mgmt__get_usage`. If the 5-hour window is at 85% or more, pause: finish and commit the current step, set the heartbeat to `paused`, and end your turn with a one-line note. Don't start a step you can't finish. Don't wait or sleep inside the turn either. A scheduled task, or I, will resume the run after the reset. If the usage tool isn't available where you're running, skip this check, and rely on the small steps and the Resume line.
- **When you resume,** read `REDESIGN_PROMPT.md`, the log and `git log --oneline -30`, then run `git status`. If you find uncommitted changes, finish them if the Resume line explains them. Otherwise, `git stash push -m "redesign: unexplained changes <time>"` and log it. Never `git reset --hard`. Then set the heartbeat to `running` and carry on.
- **Spend tokens where they count.** Use subagents on a smaller model (`model: "sonnet"` or `"haiku"`) for read-only sweeps. Use the full model for design, implementation and review. Grep before you read, read only the part of a large file you need, and don't re-read what the log already records.
- When the final report is written, set the heartbeat to `done`.

**Notion:** record block-level findings in the "Blocks and widgets" database itself. Use the properties that are already there: Decision, Status, Notes, Accessibility notes, Design system component, and BS3 / FA4 markup. Then tick the steps on the block audit page as you finish them. Don't change the database schemas, and don't create new databases. Everything that isn't about a single block goes in the log, so that nothing is tracked in two places.

## Block and page requirements that aren't in the issues yet

These come from me. They're as binding as the issues.

- **A full-width section block.** One block, for calls to action and more engaging landing pages, with these layouts:
  - a plain background, from a set of named themes;
  - a background image, with the text on top;
  - split, with half image and half content, and the image on either side.

  The content is a heading, rich text and a button group. Follow the audit's Wagtail guidance: the block holds the layout settings (theme, layout, image) and wraps a small set of simple children, rather than turning every style into its own option.

  The things you have to solve:
  - Text over an image keeps AA contrast whatever image the editor picks. Use an overlay or scrim from the tokens.
  - Use the image's focal point.
  - Use responsive renditions.
  - Decide how each layout stacks on mobile.
  - Decide alt text: a background image is decorative, while a split image may carry meaning.
  - Keep the heading level right within the page outline.
  - Decide how full bleed works on pages with sidebars. Pick one: only on full-width layouts with a contained fallback, splitting the body around the section, or another approach you can justify.

  Build the component in the design system first, then write the block against it. Each of the block's options maps to one of the component's documented variants.
- **A button group of one to three buttons**, side by side, wrapping cleanly on small screens. It's used in the section and in columns, and wherever else a body has buttons. Decide whether the existing single `button` body block (`ButtonBlock`) becomes this group through a data migration. Don't end up with two blocks that do the same job. Check `BUTTON_CHOICES` against the design system's button variants.
- **Columns that hold more than rich text.** `ColumnsBlock` currently has `RichTextBlock` columns only. Each column needs at least rich text and a button group. Move the existing content into the new structure with a data migration.
- **Stop using the carousel.** It's the `carousel_items` inline panel on `StandardPage` (`public/models.py`, `StandardPageCarouselItem`), not a StreamField block. Remove it from the editor and stop rendering it. Keep the model and its data, so nothing is lost before release. List every page that has carousel items in the log, with a suggested replacement for each, for example a full-width section.
- **The banner.** These are the `banner_*` page fields. `get_banner()` makes child pages inherit them from an ancestor, so a change reaches every page in a section. Decide whether the banner evolves into the full-width section (or a variant of it at the top of the page) or gets deprecated, and log the decision. Whichever you choose, every page that shows a banner today, its own or an inherited one, must still have a sensible header on release day.
- **Editor experience for every block you add or change:**
  - few options, with sensible defaults;
  - named themes instead of separate colour or style switches;
  - help text that says what to use the block for;
  - `label_format` so that collapsed blocks are recognisable;
  - `max_num` and `min_num` where the design has limits;
  - a block preview and description in the block picker (`preview_value`, `description`), which Wagtail 7.0 supports.

  Check against the Wagtail 7.0 docs rather than from memory.

## Order

Use this order unless the code shows a dependency that calls for a different one. If you change the order, log a decision.

1. **#1113, the shared partials and StreamField block templates.** Make the block-audit decisions here (keep, update, redesign, merge or deprecate) for each block and widget, using the usage counts in the database and the audit's checklist.
2. **The blocks from the requirements above:** the section, the button group and columns. Commit them under `1123`. A second new landing-page block is welcome only if the audit shows a clear need.
3. **The public migrations:** #1114, #1115, #1116, #1117. The carousel and banner work goes under `1114`. Do the work of #1118 (JavaScript) and #1119 (icons) for each template as you migrate it. Finish each of those two sub-issues with one final sweep.
4. **#1120,** the React components.
5. **Loop:** #1125, then #1126 and #1127.
6. **#1131,** the main navigation as a Wagtail setting, including the data migration that fills it with today's links and the hook that clears the cache.
7. **#1130,** the code parts only: validating the callback, the small bugs, a versioned v2 response for the Bootstrap 5 chrome (the current output stays the default and stays frozen), CORS for new consumers, and the contract documented on the Site Chrome page. The measurements and the Apache-log research go under "Needs a human". Also log the callback-injection fix as an issue to file against `master` now.
8. **#1121, the content audit.** Write a management command that lists every page whose stored content uses Bootstrap 3 or glyphicon markup, with a dry-run mode. Run it against the dev database, and put the results and your hand-edit-or-migrate recommendation for each page in the log.
9. **#1124, accessibility and visual QA on the local site.** For each page type, public and Loop, use the verify-library-website and a11y-review skills. Fix what falls within the redesign, and log the rest.
10. **#1128, last, and only if no template extends the old bases.** Keep `jquery.track-everything.js`, `voc-button.js`, and anything else another Library site might load from `/static/`. You can't check those other sites, so log that check under "Needs a human". If templates still depend on the old bases, leave #1128 undone and log why.

Out of scope: #1122 (but keep every `data-ga-*` attribute you replace, and give the new blocks' links and buttons the attributes described on the Event Tracking page), #1129, the release PR, staging, and syncing back to the ucld repository. Log anything you notice that belongs to them.

## How to decide on your own

- **Weigh the options against the goal.** Which one makes the page better for visitors, makes editing simpler and clearer, and fits the design system most directly? If the design system doesn't settle it, decide from best practice and established patterns, then write the result into the design system so the next decision is already made.
- **Prefer consistency to one-offs.** Reuse a pattern that's already on the site before inventing a new one. A new pattern must be good enough to use everywhere.
- **The design system decides first,** then Bootstrap 5.3, then Wagtail and Django conventions, then general best practice. WCAG 2.2 AA is the baseline, and no decision trades it away.
- **Be careful with stored data, not with design.** You can change a style or a template as much as the goal calls for. Anything that changes data in the database needs these safeguards:
  - Restructuring StreamField data is fine when it keeps the content: a column becoming a stream, or a block becoming another. Use Wagtail's `wagtail.blocks.migrations` operations, test it on the dev database, and make it reversible where the operations allow.
  - Don't rewrite the HTML stored in rich text or raw-HTML blocks. That's #1121's list, for editors or a later migration.
  - Don't delete a block, field or model that has stored content. Hide it from the editor, stop rendering it if the requirements say so, and log what's left.
- **Never do these. Log them instead:**
  - Change what an existing external consumer of `/external-include/` or `/navigation-elements/` receives.
  - Remove or rename a design system class, token or custom property that LibGuides or Day Pass might use.
  - Upgrade Wagtail, Django or Bootstrap.
  - Delete a static file another site might load.
  - Edit `master`.
  - Touch production or external services.
- A blocker never stops the run. Log it and move on to the next thing you can do. If something you skipped gets unblocked later, go back to it.

## Verifying

- Each sub-issue ends with its "Done when" condition met and checked. That means:
  - tests written per the create-template skill's test rules, plus a test for each data migration on representative data;
  - the pages looked at in the browser at 390, 1024 and 1280 px, with the keyboard walk (use verify-library-website, and `make_template_test_page` for blocks and widgets, extended to cover every layout of the new blocks);
  - no console errors.
- For the new blocks, also check them in the Wagtail admin as an editor would: the picker preview, the collapsed labels, the limits, and the validation messages.
- Before the final report, run the full suite (`./manage.py test --parallel`) and every lint job.
- You can use subagents for wide read-only sweeps, such as grepping every app for Bootstrap 3 classes. Once each sub-issue is finished, have a subagent review its diff, without giving it your conclusions. For the new blocks and any design system change, also get a separate UX review (the ux-review skill) against the goal above. Fix what holds up.
- If the environment can't run something (Docker, Elasticsearch, a browser), log it, check what you can, and say plainly in the final report what wasn't verified.

You're done when every in-scope sub-issue and requirement is either done or has a log entry saying exactly what's left and why, the full test suite and lint pass on the branch, and the final report is written.
