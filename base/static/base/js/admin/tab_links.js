// A link to "#tab-<name>" inside the editor, such as the Content tab's link
// to the Promote tab (PROMOTE_TAB_LINK_PANEL in base/models.py), switches to
// that tab as if its label were clicked, and moves the focus to the tab.
;(function () {
  document.addEventListener('click', event => {
    const link = event.target.closest?.('a[href^="#tab-"]')
    if (!link || link.matches('[role="tab"]')) {
      return
    }
    const name = link.getAttribute('href').slice('#tab-'.length)
    const tab = document.getElementById(`tab-label-${name}`)
    if (!tab) {
      return
    }
    event.preventDefault()
    tab.click()
    tab.focus()
    tab.scrollIntoView({ block: 'nearest' })
  })
})()
