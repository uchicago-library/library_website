---
title: "Site Chrome"
description: "The header and footer that frame every Library page, and the markup to reuse them."
---

On the Library website itself, the header and footer are `base/templates/base/includes/bs5/header.html` and `footer.html`, included by the public base template `base/templates/base/public_base_bs5.html`. Loop, the staff intranet, has its own: `loop_header.html`, with Loop's sections in the global navbar and the Loop search, in grey (`.global-navbar--loop`, Dark Greystone) so staff can tell the intranet from the public site, and `loop_footer.html`, included by `base/templates/base/intranet_base_bs5.html`. Both bases load the same stylesheets from `bs5/head_assets.html`.

The navigation bar's links are not in those templates: editors keep them in Wagtail, under Settings › Main navigation, one menu per site (the public site's dropdowns, Loop's sections), and `bs5/main_nav.html` renders them with the markup below. Saving the setting clears the page cache, so a change shows at once. The older header that `/external-include/` serves to other sites doesn't read the setting.

## Header

Two bands. `.logo-bar` carries the logo, the shortcut links and the mobile toggle; `.global-navbar` carries the dropdown menus and the search field. The header at the top of these pages is an instance of it, carrying the documentation's links in place of the Library's; the [Database Finder demo](/design/demos/database-finder/) shows it with the Library's.

```html
<header role="banner">
  <div class="logo-bar bg-white">
    <div class="container-md"><!-- logo, shortcut links, mobile toggle --></div>
  </div>
  <nav id="global-navbar" class="navbar navbar-expand-md navbar-dark global-navbar p-0" aria-label="Main navigation">
    <div class="container-md"><!-- dropdowns, search --></div>
  </nav>
</header>
```

`role="banner"` is required rather than decorative: LibGuides injects this header inside a `<header>` of its own, and a nested `<header>` loses the implicit banner role. The stylesheet also hangs a rule on it.

The `id` is the analytics hook only — `jquery.track-everything.js` uses it to attribute navigation events. All styling is on the `.global-navbar` class, so a second navigation bar can reuse the appearance without claiming the id.

### Dropdown groups

A dropdown holds titled groups of links. With `.dropdown-layout-balanced`, the groups flow down two columns from md, so a short group leaves no gap beside a long one, and sit one per column from lg. Set `--dropdown-columns` to the number of groups, five at most; add `.dropdown-layout-single` when there's only one. The older row grid (`row row-cols-*` with `.col` groups) still works, for headers already pasted into other platforms.

```html
<ul class="dropdown-menu" aria-labelledby="nav-borrow-1">
  <li class="dropdown-layout dropdown-layout-balanced container-lg mx-auto" style="--dropdown-columns: 2">
    <div class="dropdown-group">
      <p class="dropdown-group-title">Borrow</p>
      <a class="dropdown-item text-wrap" href="…">Due Dates &amp; Loan Periods</a>
    </div>
    <div class="dropdown-group"><!-- the next group --></div>
  </li>
</ul>
```

## Simple header

A header without navigation: a maroon band with the white logo. It reuses `.global-navbar`, so the colour follows the brand token.

```html
<header role="banner">
  <div class="global-navbar py-2">
    <div class="container-md">
      <a href="https://www.lib.uchicago.edu/">
        <img src="https://www.lib.uchicago.edu/web-resources/img/white-logo.png"
             alt="University of Chicago Library" height="35">
      </a>
    </div>
  </div>
</header>
```

## Footer

```html
<footer role="contentinfo" class="footer">
  <div class="container-md">
    <div class="row justify-content-xl-between">
      <div class="col-12 col-md-6 col-lg-3 col-xl-auto mb-4">
        <h2 class="footer-heading">Column heading</h2>
        <!-- list of links -->
      </div>
      <div class="col-12 col-xl-auto order-2 order-xl-3 mb-4 text-xl-center">
        <!-- logo, address and closing text -->
      </div>
    </div>
  </div>
</footer>
```

`.footer` supplies the dark surface, white links and unstyled lists — Bootstrap has no footer component, so this one is ours. `.footer-heading` styles a column heading. The grid has four link columns and a logo and address column. The four link columns share a row from `lg`. From `xl`, the logo and address column joins them, centred with `text-xl-center`; every column is sized to its content (`col-xl-auto`) and the row spreads them evenly (`justify-content-xl-between`), so no heading or link wraps. Fixed widths such as `col-xl-2` are too narrow for the longer labels. Below `xl` the logo and address sit under the links, left-aligned. Give icons in the lists `fa-fw`, so the labels line up.


## The chrome for other sites

Two endpoints serve this chrome to the Library's other websites. Other sites style what they return, so it is a contract: change it with the same care as the stylesheet URLs, and add a version rather than change one.

| Endpoint | Returns |
| --- | --- |
| `/external-include/?include=header` | The header. |
| `/external-include/?include=footer` | The footer. |
| `/external-include/?include=css` | The `<link>` tags the header and footer need. |
| `/external-include/?include=js` | The `<script>` tags the header needs. |
| `/navigation-elements/` | A whole page of chrome around empty content. |

- **Versions.** Without `v`, or with `v=1`, both endpoints return the Bootstrap 3 chrome that sites already load. That version is frozen. `v=2` returns the design system's: the header and footer on this page, the stylesheets from `bs5/head_assets.html`, and Bootstrap's bundle.
- **Links.** `/external-include/` makes the links and asset URLs in its markup absolute (`https://www.lib.uchicago.edu/…`); in version 2, anchors such as a dropdown's `href="#"`, `mailto:` and `tel:` links stay as they are. `/navigation-elements/` returns its links as the page has them.
- **JSONP.** `callback=name` wraps the markup in a call to that function. The name must be a plain function name of up to 100 characters (ASCII letters, digits, `_`, `$` and dots, not starting with a digit); anything else gets a 400. An empty `callback=` counts as none.
- **HTML with CORS.** Without a callback, the endpoints return HTML. Sites in the site's CORS allowlist (`CORS_ALLOWED_ORIGINS` in `library_website/settings/base.py`, served by django-cors-headers) get `Access-Control-Allow-Origin`, so a script there can `fetch` the HTML. Prefer this to JSONP for new sites, and add the site to the allowlist.
- **Errors.** A missing or unknown `include`, an unknown `v`, or a bad `callback` gets a 400 with a plain-text reason.
- **Caching.** Responses are cached for up to six hours. The chat status and today's hours in the header can be that old: a site that needs them live should read `/chat-status/` and `/json-hours/`.
