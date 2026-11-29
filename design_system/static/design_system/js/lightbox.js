// Lightbox: shows a linked image larger, in a Bootstrap modal, without
// leaving the page. Mark the link to the full-size image with
// data-ucl-lightbox, set to the title the modal should show (blank uses the
// image's alt text):
//
//   <a href="large.jpg" data-ucl-lightbox="Title">
//     <img src="small.jpg" alt="…">
//   </a>
//
// Without JavaScript, or with a modifier key held, the link opens the image
// itself. Needs Bootstrap's bundle (bootstrap.bundle.min.js). Documented under
// Components › Images; the image class is in scss/components/_images.scss.
/* global bootstrap */
(function () {
  var modal = null;
  var lastLink = null;

  function build() {
    var el = document.createElement('div');
    el.className = 'modal fade';
    el.tabIndex = -1;
    el.setAttribute('aria-labelledby', 'ucl-lightbox-title');
    el.setAttribute('aria-hidden', 'true');
    el.innerHTML =
      '<div class="modal-dialog modal-xl modal-dialog-centered">' +
      '<div class="modal-content">' +
      '<div class="modal-header">' +
      '<h2 class="modal-title h5" id="ucl-lightbox-title"></h2>' +
      '<button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>' +
      '</div>' +
      '<div class="modal-body text-center">' +
      '<img class="lightbox__image img-fluid" alt="">' +
      '</div>' +
      '<div class="modal-footer justify-content-start">' +
      '<a data-ucl-lightbox-original href="">View the image on its own</a>' +
      '</div>' +
      '</div>' +
      '</div>';
    document.body.appendChild(el);
    el.addEventListener('hidden.bs.modal', function () {
      if (lastLink) {
        lastLink.focus();
      }
    });
    return el;
  }

  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[data-ucl-lightbox]');
    if (
      !link ||
      typeof bootstrap === 'undefined' ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }
    event.preventDefault();
    modal = modal || build();
    lastLink = link;
    var thumb = link.querySelector('img');
    var alt = thumb ? thumb.getAttribute('alt') : '';
    var image = modal.querySelector('.lightbox__image');
    modal.querySelector('.modal-title').textContent =
      link.getAttribute('data-ucl-lightbox') || alt || 'Image';
    image.setAttribute('src', link.getAttribute('href'));
    image.setAttribute('alt', alt || '');
    modal
      .querySelector('[data-ucl-lightbox-original]')
      .setAttribute('href', link.getAttribute('href'));
    bootstrap.Modal.getOrCreateInstance(modal).show();
  });
})();
