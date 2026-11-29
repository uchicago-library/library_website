# Redesign run log (#1109)

**Resume here:** #1113, block audit. Read the Notion "UCLD - Block audit" page and the "Blocks and widgets" database, then record a keep/update/redesign/merge/deprecate decision for each block, starting with the 8 blocks that still have Bootstrap 3 classes (agenda, columns_block, duo_img, image_link, img, solo_img, featured_library_expert, search_widget).

Branch `1109-redesign-batch`, created from `1113-shared-partials-for-bootstrap-5` (`ca49299c`), with `origin/master` (`428e34d5`) merged in at `eee4f2ab`. The prompt is in `REDESIGN_PROMPT.md`.

## Progress

| Sub-issue | State | What's left | Commits |
| --- | --- | --- | --- |
| #1113 Shared partials and block templates | partial | The partials are done on the base branch (PR 1). Still to do: the block audit decisions, the StreamField block templates (PR 2) and the pagination partial (PR 3). | |
| #1123 New blocks (section, button group, columns) | not started | | |
| #1114 Home and standard pages (+ carousel, banner) | not started | | |
| #1115 Collections and exhibits | not started | | |
| #1116 News, events and conferences | not started | | |
| #1117 Directories, results and the remaining public pages | not started | | |
| #1118 JavaScript | not started | Handled per template, then a final sweep. | |
| #1119 Icons | not started | Handled per template, then a final sweep. | |
| #1120 React components | not started | | |
| #1125 Loop base | not started | | |
| #1126 Loop home, units, TOCs | not started | | |
| #1127 Loop groups, news, staff, forms, search | not started | | |
| #1131 Main navigation setting | not started | | |
| #1130 Site chrome endpoint (code parts) | not started | | |
| #1121 Content audit command | not started | | |
| #1124 Accessibility and visual QA | not started | | |
| #1128 Remove Bootstrap 3 assets | not started | Only if no template extends the old bases. | |

## Decisions

- **D1. Merging `origin/master`: the deleted events template.** Master's #1137 deleted the `events` app, including `events/templates/events/events_index_page.html`. This branch had changed that template (it dropped `body_class`). I accepted the deletion, because the events calendar is now a Wagtail page (#1136). For `package.json`, I kept the design system build scripts from this branch and added master's `test` script. I then ran `npm install` again to regenerate the lock file.

## Design system changes

| Change | Page or file | Commit |
| --- | --- | --- |

## Issues to file

## Needs a human

- **Usage-limit check.** `mcp__ccd_session_mgmt__get_usage` isn't available in this environment, so the run relies on small steps and the Resume line instead.

## Final report

Not written yet.
