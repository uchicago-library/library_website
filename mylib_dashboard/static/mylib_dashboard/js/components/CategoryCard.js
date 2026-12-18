/**
 * CategoryCard - A card container for a category of items (e.g., Standard Loans).
 *
 * The maxItems prop controls how many items are initially displayed:
 * - If not set or 0, all items are shown
 * - If set to a positive number, only that many items are shown initially
 * - A "Show more" button allows users to reveal additional items in increments
 *
 * The isLoading prop shows a loading state inside the card while preserving
 * the card structure (title, manage link).
 */
import PropTypes from 'prop-types'
import React, { useId, useState } from 'react'

function CardLoadingState() {
  return (
    <div className="placeholder-glow">
      <span className="visually-hidden">Loading</span>
      <span className="placeholder col-12 mb-2" aria-hidden="true" />
      <span className="placeholder col-10 mb-2" aria-hidden="true" />
      <span className="placeholder col-8" aria-hidden="true" />
    </div>
  )
}

function CardErrorState({ message = 'Unable to load data', onRetry = null }) {
  return (
    <div className="alert alert-warning small mb-0">
      <p className={onRetry ? 'mb-2' : 'mb-0'}>
        {message || 'Unable to load data'}
      </p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="btn btn-default btn-sm"
        >
          Try again
        </button>
      )}
    </div>
  )
}

CardErrorState.propTypes = {
  message: PropTypes.string,
  onRetry: PropTypes.func,
}

function CardEmptyState({ message = 'No items' }) {
  const text = message || 'No items'
  // Rich-text override fields are sanitized by Wagtail, so we render the
  // editor's HTML (which may include <a>, <b>, <i>) directly.
  if (typeof text === 'string') {
    return (
      <div
        className="small text-muted"
        dangerouslySetInnerHTML={{ __html: text }}
      />
    )
  }
  return <div className="small text-muted">{text}</div>
}

CardEmptyState.propTypes = {
  message: PropTypes.node,
}

function CategoryCard({
  title,
  count,
  manageUrl = '',
  manageLabel = 'View all',
  maxItems = 0,
  isLoading = false,
  error = null,
  onRetry = null,
  emptyMessage = 'No items',
  children = null,
}) {
  // Convert children to array for slicing
  const childArray = React.Children.toArray(children)
  const totalItems = childArray.length

  // Track how many items are currently visible (starts at maxItems or all)
  const [visibleCount, setVisibleCount] = useState(maxItems || 0)
  // Help-text toggle for populated cards; empty cards always show it as zero-state
  const [isHelpExpanded, setIsHelpExpanded] = useState(false)
  const helpId = useId()

  // Determine what to display
  const effectiveLimit = visibleCount > 0 ? visibleCount : totalItems
  const displayedChildren = childArray.slice(0, effectiveLimit)
  const remainingItems = totalItems - effectiveLimit
  const hasMore = remainingItems > 0
  const isEmpty = !isLoading && !error && totalItems === 0
  const hasItems = !isLoading && !error && totalItems > 0

  // Show more handler - always reveal 10 additional items regardless of initial limit
  const handleShowMore = () => {
    setVisibleCount(prev => Math.min(prev + 10, totalItems))
  }

  const handleHelpToggle = () => {
    setIsHelpExpanded(prev => !prev)
  }

  // Check if manage link points to an external site
  const isExternal = manageUrl && /^https?:\/\//.test(manageUrl)

  // Determine content to render
  let content
  if (isLoading) {
    content = <CardLoadingState />
  } else if (error) {
    content = <CardErrorState message={error} onRetry={onRetry} />
  } else {
    content = displayedChildren
  }

  return (
    <div className="col">
      <div className="card h-100" data-ga-subcategory={`${title} Card`}>
        <div className="card-body d-flex flex-column">
          <div className="d-flex align-items-center gap-2 mb-2">
            <h3 className="h5 card-title my-0">{title}</h3>
            {!isLoading && !error && count !== undefined && (
              <span className="badge rounded-pill text-bg-light">{count}</span>
            )}
            {isLoading && (
              <span className="placeholder-glow" aria-hidden="true">
                <span className="placeholder rounded-pill px-2" />
              </span>
            )}
            {hasItems && (
              <button
                type="button"
                className="btn btn-default btn-sm ms-auto"
                aria-expanded={isHelpExpanded}
                aria-controls={helpId}
                aria-label={`About ${title}`}
                onClick={handleHelpToggle}
              >
                <i className="fa-solid fa-circle-question" aria-hidden="true" />
              </button>
            )}
          </div>
          {isEmpty && <CardEmptyState message={emptyMessage} />}
          {hasItems && (
            <div id={helpId} hidden={!isHelpExpanded} className="mb-2">
              <CardEmptyState message={emptyMessage} />
            </div>
          )}
          {hasItems ? (
            <div className="list-group list-group-flush">{content}</div>
          ) : (
            content
          )}
          {!isLoading && !error && !isEmpty && hasMore && (
            <button
              type="button"
              className="btn btn-default btn-sm align-self-start mt-2"
              onClick={handleShowMore}
              data-ga-label="Show more items"
            >
              + Show {Math.min(remainingItems, 10)} more item
              {Math.min(remainingItems, 10) !== 1 ? 's' : ''}
            </button>
          )}
          {manageUrl && (
            <a
              href={manageUrl}
              className="d-inline-block mt-auto pt-3"
              target={isExternal ? '_blank' : undefined}
              rel={isExternal ? 'noopener noreferrer' : undefined}
              data-ga-label={`${manageLabel} bottom`}
            >
              {manageLabel}{' '}
              {isExternal && (
                <>
                  <i
                    className="fa-solid fa-arrow-up-right-from-square fa-xs"
                    aria-hidden="true"
                  />
                  <span className="visually-hidden"> (opens in a new tab)</span>
                </>
              )}
            </a>
          )}
        </div>
      </div>
    </div>
  )
}

CategoryCard.propTypes = {
  title: PropTypes.string.isRequired,
  count: PropTypes.number,
  manageUrl: PropTypes.string,
  manageLabel: PropTypes.string,
  maxItems: PropTypes.number,
  isLoading: PropTypes.bool,
  error: PropTypes.string,
  onRetry: PropTypes.func,
  emptyMessage: PropTypes.node,
  children: PropTypes.node,
}

export default CategoryCard
