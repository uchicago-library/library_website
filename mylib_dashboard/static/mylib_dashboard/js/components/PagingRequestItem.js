/**
 * PagingRequestItem - A single paging request (item being retrieved).
 */
import React from 'react'
import PropTypes from 'prop-types'
import { formatDate, formatRequestStatus } from '../hooks'

function PagingRequestItem({ request }) {
  const {
    title,
    callNumber,
    locationName,
    pickupLocation,
    requestDate,
    status,
  } = request

  return (
    <div className="list-group-item px-0">
      {status && (
        <div className="small mb-1">
          <span className="badge text-bg-info">
            {formatRequestStatus(status)}
          </span>
        </div>
      )}
      <div className="fw-semibold">{title || 'Untitled'}</div>
      {callNumber && <div className="small text-muted">{callNumber}</div>}
      {locationName && <div className="small">From: {locationName}</div>}
      {pickupLocation && <div className="small">Pickup: {pickupLocation}</div>}
      {requestDate && (
        <div className="small">Requested {formatDate(requestDate)}</div>
      )}
    </div>
  )
}

PagingRequestItem.propTypes = {
  request: PropTypes.shape({
    id: PropTypes.string.isRequired,
    title: PropTypes.string,
    callNumber: PropTypes.string,
    locationName: PropTypes.string,
    pickupLocation: PropTypes.string,
    requestDate: PropTypes.string,
    status: PropTypes.string,
  }).isRequired,
}

export default PagingRequestItem
