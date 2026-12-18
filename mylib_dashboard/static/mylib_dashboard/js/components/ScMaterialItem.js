/**
 * ScMaterialItem - A Special Collections material request from Aeon.
 */
import React from 'react'
import PropTypes from 'prop-types'
import { formatDate } from '../hooks'

function ScMaterialItem({ request }) {
  const {
    title,
    author,
    callNumber,
    itemVolume,
    scheduledDate,
    status,
    activityName,
  } = request

  return (
    <div className="list-group-item px-0">
      <div className="fw-semibold">{title || 'Untitled'}</div>
      {author && <div className="small text-muted">{author}</div>}
      {callNumber && <div className="small text-muted">{callNumber}</div>}
      {itemVolume && <div className="small">Volume/Box: {itemVolume}</div>}
      {activityName && <div className="small">Event: {activityName}</div>}
      {scheduledDate && (
        <div className="small">Scheduled: {formatDate(scheduledDate)}</div>
      )}
      {status && <div className="small mb-1">{status}</div>}
    </div>
  )
}

ScMaterialItem.propTypes = {
  request: PropTypes.shape({
    id: PropTypes.string.isRequired,
    title: PropTypes.string,
    author: PropTypes.string,
    callNumber: PropTypes.string,
    itemVolume: PropTypes.string,
    activityName: PropTypes.string,
    scheduledDate: PropTypes.string,
    status: PropTypes.string,
  }).isRequired,
}

export default ScMaterialItem
