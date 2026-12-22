/**
 * AlertBanner - Shows recalled, overdue, and due soon counts.
 */
import React from 'react'
import PropTypes from 'prop-types'

function AlertBanner({
  recalledCount = 0,
  overdueCount = 0,
  dueSoonCount = 0,
}) {
  const alerts = []

  if (overdueCount > 0) {
    alerts.push({
      type: 'overdue',
      className: 'alert-danger',
      message: `${overdueCount} item${overdueCount !== 1 ? 's' : ''} overdue`,
    })
  }

  if (recalledCount > 0) {
    alerts.push({
      type: 'recalled',
      className: 'alert-warning',
      message: `${recalledCount} item${recalledCount !== 1 ? 's' : ''} recalled`,
    })
  }

  if (dueSoonCount > 0) {
    alerts.push({
      type: 'due-soon',
      className: 'alert-info',
      message: `${dueSoonCount} item${dueSoonCount !== 1 ? 's' : ''} due soon`,
    })
  }

  if (alerts.length === 0) {
    return null
  }

  return (
    <div className="d-flex flex-wrap gap-2 mb-3" role="status">
      {alerts.map(alert => (
        <div
          key={alert.type}
          className={`alert ${alert.className} py-2 px-3 mb-0`}
        >
          {alert.message}
        </div>
      ))}
    </div>
  )
}

AlertBanner.propTypes = {
  recalledCount: PropTypes.number,
  overdueCount: PropTypes.number,
  dueSoonCount: PropTypes.number,
}

export default AlertBanner
