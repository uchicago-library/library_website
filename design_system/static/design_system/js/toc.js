// Table of contents: fills a <nav data-ucl-toc> with links to the headings
// that follow it in the page's <main>, h2s (and h3s with
// data-ucl-toc-levels="3"), so it lists rich text headings and heading
// blocks alike. A heading without an id gets one from its text.
//
//   <nav class="toc" aria-label="On this page" data-ucl-toc hidden>
//     <p class="toc__title">On this page</p>
//     <ul class="toc__list"></ul>
//   </nav>
//
// The nav stays hidden until it has two links or more, and without
// JavaScript. Headings inside an element marked data-ucl-toc-skip, or
// visually hidden, are left out. Documented under Components › Table of
// Contents; the styles are in scss/components/_toc.scss.
(function () {
  function slug(text) {
    return (
      text
        .toLowerCase()
        .normalize('NFKD')
        .replace(/[̀-ͯ]/g, '')
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '')
        .slice(0, 60) || 'section'
    );
  }

  function ensureId(heading) {
    if (heading.id) {
      return heading.id;
    }
    var base = slug(heading.textContent);
    var id = base;
    var n = 2;
    while (document.getElementById(id)) {
      id = base + '-' + n;
      n += 1;
    }
    heading.id = id;
    return id;
  }

  function link(heading) {
    var item = document.createElement('li');
    var a = document.createElement('a');
    a.href = '#' + ensureId(heading);
    a.textContent = heading.textContent.replace(/\s+/g, ' ').trim();
    item.appendChild(a);
    return item;
  }

  function build(nav) {
    var scope = nav.closest('main') || document.querySelector('main') || document.body;
    var deep = nav.getAttribute('data-ucl-toc-levels') === '3';
    var list = nav.querySelector('.toc__list');
    // The nav and the headings, in document order: only those after the
    // nav are listed.
    var all = Array.prototype.slice.call(
      scope.querySelectorAll(deep ? '[data-ucl-toc], h2, h3' : '[data-ucl-toc], h2')
    );
    var headings = all.slice(all.indexOf(nav) + 1).filter(function (heading) {
      return (
        !heading.hasAttribute('data-ucl-toc') &&
        !nav.contains(heading) &&
        !heading.closest('[data-ucl-toc-skip], .visually-hidden') &&
        heading.textContent.trim()
      );
    });
    if (!list || headings.length < 2) {
      return;
    }
    var sublist = null;
    var last = null;
    headings.forEach(function (heading) {
      var item = link(heading);
      if (heading.tagName === 'H3' && last) {
        if (!sublist) {
          sublist = document.createElement('ul');
          last.appendChild(sublist);
        }
        sublist.appendChild(item);
      } else {
        list.appendChild(item);
        last = item;
        sublist = null;
      }
    });
    nav.hidden = false;
  }

  function init() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-ucl-toc]'), build);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
