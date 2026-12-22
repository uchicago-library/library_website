// Choosing an image in an image block fills its blank alt text field with
// the image library's alt text, when it has a good one (review round 22).
// The editor sees it and can change it; the page saves only with alt text
// in the block or "Decorative" ticked (base/alt_text.py).
//
// Wagtail's image chooser sets its hidden input to the image's id and fires
// a bubbling "change" on it. A struct block's fields share a name prefix,
// so the image "body-0-value-image" has its alt text in
// "body-0-value-alt_text" and its checkbox in "body-0-value-decorative".
// The library's alt text comes from the admin URL image_alt_view serves.
;(function () {
  function adminRoot() {
    const config = document.getElementById('wagtail-config')
    try {
      const pages = JSON.parse(config.textContent).ADMIN_URLS.PAGES
      return pages.replace(/pages\/$/, '')
    } catch (error) {
      return '/admin/'
    }
  }

  document.addEventListener('change', event => {
    const input = event.target
    if (!(input instanceof HTMLInputElement) || input.type !== 'hidden') {
      return
    }
    const match = /^(.*)-image$/.exec(input.name || '')
    if (!match || !input.value) {
      return
    }
    const form = input.form || document
    const alt = form.querySelector(`[name="${match[1]}-alt_text"]`)
    const decorative = form.querySelector(`[name="${match[1]}-decorative"]`)
    if (!alt || alt.value.trim() || (decorative && decorative.checked)) {
      return
    }
    fetch(`${adminRoot()}image-alt/${encodeURIComponent(input.value)}/`, {
      credentials: 'same-origin',
    })
      .then(response => (response.ok ? response.json() : { alt: '' }))
      .then(data => {
        // Only if the field is still blank: the editor may have typed.
        if (data.alt && !alt.value.trim()) {
          alt.value = data.alt
          alt.dispatchEvent(new Event('input', { bubbles: true }))
          alt.dispatchEvent(new Event('change', { bubbles: true }))
        }
      })
      .catch(() => {})
  })
})()
