// Chooser modals (pages, documents, images, and the rich text link chooser;
// Wagtail marks an open one .modal.in)
// open with the cursor in their search box. After a search submitted with
// Enter, the first result takes the focus, so Enter again chooses it and
// Tab moves through the rest. Wagtail's modals load their content by AJAX,
// so this watches the page for it rather than hooking into Wagtail's code.
;(function () {
  const SEARCH = 'input[type="search"], input[name="q"]'
  const RESULT =
    '[data-chooser-modal-choice], a.choose-page, a.image-choice, a[data-chooser-choice]'
  let searchedWithEnter = false

  function visible(element) {
    return element && element.offsetParent !== null
  }

  function focusSearch(modal, force) {
    const search = [...modal.querySelectorAll(SEARCH)].find(visible)
    if (search && (force || !modal.dataset.uclFocused)) {
      modal.dataset.uclFocused = 'true'
      search.focus()
    }
  }

  // Bootstrap's modal focuses itself when its fade-in ends, after the
  // content has loaded, so focus the search box again then.
  if (window.jQuery) {
    window.jQuery(document).on('shown.bs.modal', event => {
      focusSearch(event.target, true)
    })
  }

  function focusFirstResult(modal) {
    const result = [...modal.querySelectorAll(RESULT)].find(visible)
    if (result) {
      searchedWithEnter = false
      result.focus()
    }
  }

  document.addEventListener('keydown', event => {
    if (event.key === 'Enter' && event.target.matches?.(`.modal ${SEARCH}`)) {
      searchedWithEnter = true
    }
  })

  // Results count as new only when the mutation added them, so the focus
  // doesn't land on the previous search's results.
  function addedResults(records) {
    return records.some(record =>
      [...record.addedNodes].some(
        node =>
          node.nodeType === 1 &&
          (node.matches(RESULT) || node.querySelector(RESULT)),
      ),
    )
  }

  new MutationObserver(records => {
    const fresh = addedResults(records)
    document.querySelectorAll('.modal.in, .modal.show').forEach(modal => {
      focusSearch(modal)
      if (searchedWithEnter && fresh) {
        focusFirstResult(modal)
      }
    })
    document.querySelectorAll('.modal:not(.in):not(.show)').forEach(modal => {
      delete modal.dataset.uclFocused
    })
  }).observe(document.body, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ['class'],
  })
})()
