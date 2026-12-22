/**
 * DownloadItem - A single electronic copy ready for download.
 */
import React from 'react'
import PropTypes from 'prop-types'
import { formatDate } from '../hooks'

function DownloadItem({ copy }) {
  const { articleTitle, sourceTitle, downloadUrl, dueDate } = copy

  return (
    <div className="list-group-item px-0">
      <div className="fw-semibold">{articleTitle || 'Untitled'}</div>
      {sourceTitle && <div className="small text-muted">{sourceTitle}</div>}
      {dueDate && (
        <div className="small">Available until {formatDate(dueDate)}</div>
      )}
      {downloadUrl && (
        <a
          href={downloadUrl}
          className="small"
          target="_blank"
          rel="noopener noreferrer"
          data-ga-label="Download PDF"
        >
          Download PDF{' '}
          <i
            className="fa-solid fa-arrow-up-right-from-square fa-xs"
            aria-hidden="true"
          />
        </a>
      )}
    </div>
  )
}

DownloadItem.propTypes = {
  copy: PropTypes.shape({
    id: PropTypes.string.isRequired,
    articleTitle: PropTypes.string,
    sourceTitle: PropTypes.string,
    downloadUrl: PropTypes.string,
    dueDate: PropTypes.string,
  }).isRequired,
}

export default DownloadItem
