/**
 * AccountBlockWarning - Warning banner when account has blocks.
 */
import React from 'react'
import PropTypes from 'prop-types'

function AccountBlockWarning({ blocks = [] }) {
  if (!blocks || blocks.length === 0) {
    return null
  }

  return (
    <div className="alert alert-danger d-flex gap-3" role="alert">
      <i className="fa-solid fa-triangle-exclamation mt-1" aria-hidden="true" />
      <div>
        <strong>Account restrictions</strong>
        <ul className="mb-0">
          {blocks.map(block => (
            <li key={block.message}>{block.message}</li>
          ))}
        </ul>
      </div>
    </div>
  )
}

export default AccountBlockWarning

AccountBlockWarning.propTypes = {
  blocks: PropTypes.arrayOf(
    PropTypes.shape({
      type: PropTypes.string,
      message: PropTypes.string.isRequired,
      blockBorrowing: PropTypes.bool,
      blockRenewals: PropTypes.bool,
      blockRequests: PropTypes.bool,
    }),
  ),
}
