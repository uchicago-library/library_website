// The body's block picker (PickerStreamBlock in base/models.py) leaves out
// retired blocks. Wagtail builds its list of known block types from the same
// groups before this runs, so a retired block already on a page still
// renders, and can be edited, moved, duplicated or deleted; only the picker
// stops offering it.
;(function () {
  const { StreamBlockDefinition } = window.wagtailStreamField.blocks

  class PickerStreamBlockDefinition extends StreamBlockDefinition {
    constructor(name, groupedChildBlockDefs, initialChildStates, meta) {
      super(name, groupedChildBlockDefs, initialChildStates, meta)
      const retired = meta.retiredBlocks || []
      this.groupedChildBlockDefs = groupedChildBlockDefs
        .map(([group, defs]) => [
          group,
          defs.filter(def => !retired.includes(def.name)),
        ])
        .filter(([, defs]) => defs.length)
    }
  }

  window.telepath.register(
    'base.blocks.PickerStreamBlock',
    PickerStreamBlockDefinition,
  )
})()
