// Short labels for collapsed blocks in the Wagtail editor. A block made with
// ShortLabelStructBlock (base/models.py) is labelled with the first of its
// labelFields that has a value, cut to MAX_LENGTH characters, after its
// labelPrefix: an image reads "Img: " and its title, else its caption, alt
// text, citation, or the image's own title. Long labels pushed the block's
// icon aside.
;(function () {
  const MAX_LENGTH = 40
  const { StructBlockDefinition } = window.wagtailStreamField.blocks

  function clip(text) {
    const flat = String(text).replace(/\s+/g, ' ').trim()
    return flat.length > MAX_LENGTH
      ? `${flat.slice(0, MAX_LENGTH - 1).trimEnd()}…`
      : flat
  }

  class ShortLabelStructBlockDefinition extends StructBlockDefinition {
    render(...args) {
      const block = super.render(...args)
      const fields = this.meta.labelFields || []
      const prefix = this.meta.labelPrefix || ''
      const defaultLabel = block.getTextLabel.bind(block)
      block.getTextLabel = opts => {
        let text = null
        if (fields.length) {
          fields.some(name => {
            const child = block.childBlocks[name]
            const label =
              child && child.getTextLabel ? child.getTextLabel(opts) : null
            if (label) {
              text = label
            }
            return Boolean(label)
          })
        } else {
          text = defaultLabel(opts)
        }
        if (!text) {
          return null
        }
        return prefix + clip(text)
      }
      return block
    }
  }

  window.telepath.register(
    'base.blocks.ShortLabelStructBlock',
    ShortLabelStructBlockDefinition,
  )
})()
