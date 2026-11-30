/**
 * ScanDeliverItem - A single Scan & Deliver request in process.
 */
import React from 'react'
import PropTypes from 'prop-types'
import { formatDate } from '../hooks'

function ScanDeliverItem({ request }) {
  const { articleTitle, sourceTitle, status, requestDate } = request

  return (
    <div className="list-group-item px-0">
      <div className="small mb-1">
        <span className="badge text-bg-info">{status}</span>
      </div>
      <div className="fw-semibold">{articleTitle || 'Untitled'}</div>
      {sourceTitle && <div className="small text-muted">{sourceTitle}</div>}
      {requestDate && (
        <div className="small">Requested {formatDate(requestDate)}</div>
      )}
    </div>
  )
}

ScanDeliverItem.propTypes = {
  request: PropTypes.shape({
    id: PropTypes.string.isRequired,
    articleTitle: PropTypes.string,
    sourceTitle: PropTypes.string,
    status: PropTypes.string,
    requestDate: PropTypes.string,
  }).isRequired,
}

export default ScanDeliverItem
