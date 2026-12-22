/**
 * LoanItem - A single loan item row within a category card.
 */
import React from 'react'
import PropTypes from 'prop-types'
import { formatDate } from '../hooks'

function LoanItem({ loan }) {
  const { title, author, dueDate, isOverdue, isDueSoon, isRecalled } = loan

  let statusBadge = null
  if (isRecalled) {
    statusBadge = <span className="badge text-bg-warning">recalled</span>
  } else if (isOverdue) {
    statusBadge = <span className="badge text-bg-danger">overdue</span>
  } else if (isDueSoon) {
    statusBadge = <span className="badge text-bg-info">due in 24h</span>
  }

  return (
    <div className="list-group-item px-0">
      {statusBadge && <div className="small mb-1">{statusBadge}</div>}
      <div>
        <div className="fw-semibold">{title}</div>
        {author && <div className="small text-muted">{author}</div>}
        <div className="small">
          {isRecalled ? 'New Due Date:' : 'Due Date:'} {formatDate(dueDate)}
        </div>
      </div>
    </div>
  )
}

LoanItem.propTypes = {
  loan: PropTypes.shape({
    id: PropTypes.string.isRequired,
    title: PropTypes.string.isRequired,
    author: PropTypes.string,
    dueDate: PropTypes.string,
    isOverdue: PropTypes.bool,
    isDueSoon: PropTypes.bool,
    isRecalled: PropTypes.bool,
  }).isRequired,
}

export default LoanItem
