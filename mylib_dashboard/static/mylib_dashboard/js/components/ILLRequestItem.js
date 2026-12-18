/**
 * ILLRequestItem - A single ILL request in process.
 */
import React from 'react'
import PropTypes from 'prop-types'
import { formatDate } from '../hooks'

function ILLRequestItem({ request }) {
  const { title, author, status, requestDate } = request

  return (
    <div className="list-group-item px-0">
      <div className="small mb-1">
        <span className="badge text-bg-info">{status}</span>
      </div>
      <div className="fw-semibold">{title || 'Untitled'}</div>
      {author && <div className="small text-muted">{author}</div>}
      {requestDate && (
        <div className="small">Requested {formatDate(requestDate)}</div>
      )}
    </div>
  )
}

ILLRequestItem.propTypes = {
  request: PropTypes.shape({
    id: PropTypes.string.isRequired,
    title: PropTypes.string,
    author: PropTypes.string,
    status: PropTypes.string,
    requestDate: PropTypes.string,
  }).isRequired,
}

export default ILLRequestItem
