/**
 * MyAccountSidebar - My Account section with profile, fines, recalled items, and links.
 */
import React from 'react'
import PropTypes from 'prop-types'
import { formatCurrency } from '../hooks'

function LoadingPlaceholder({ width = '80%' }) {
  return (
    <span className="placeholder-glow" aria-hidden="true">
      <span className="placeholder" style={{ width: width || '80%' }} />
    </span>
  )
}

LoadingPlaceholder.propTypes = {
  width: PropTypes.string,
}

function MyAccountSidebar({
  profile = null,
  profileLoading = false,
  finesTotal = 0,
  finesLoading = false,
  recalledCount = 0,
  accountsFaqUrl = '',
}) {
  const catalogBase = 'https://catalog.lib.uchicago.edu'
  const extIcon = (
    <i
      className="fa-solid fa-arrow-up-right-from-square fa-xs"
      aria-hidden="true"
    />
  )

  return (
    <aside
      className="col-lg-4"
      aria-label="My account"
      data-ga-category="Sidebar"
      data-ga-subcategory="My Account Sidebar"
    >
      <div className="sidebar p-4 rounded d-flex flex-column gap-4">
        {/* My Account */}
        <div>
          <h2 className="h5">My Account</h2>
          <ul className="list-unstyled mb-0">
            {/* Profile */}
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-user fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              {profileLoading ? (
                <LoadingPlaceholder width="100px" />
              ) : (
                <a
                  href={`${catalogBase}/vufind/MyResearch/Profile`}

                  data-ga-label="Profile"
                >
                  {profile?.displayName || 'Profile'} {extIcon}
                </a>
              )}
            </li>

            {/* Saved Items */}
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-star fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href={`${catalogBase}/vufind/MyResearch/Favorites`}

                data-ga-label="Saved Items"
              >
                Saved Items {extIcon}
              </a>
            </li>

            {/* Checked Out Items */}
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-book fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href={`${catalogBase}/vufind/MyResearch/CheckedOut`}

                data-ga-label="Checked Out Items"
              >
                Checked Out Items {extIcon}
              </a>
            </li>

            {/* Fines */}
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-dollar-sign fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              {finesLoading ? (
                <LoadingPlaceholder width="120px" />
              ) : finesTotal > 0 ? (
                <a
                  href={`${catalogBase}/vufind/MyResearch/Fines`}
                  className="text-danger"
                  data-ga-label="Fines"
                >
                  You have {formatCurrency(finesTotal)} in fines. {extIcon}
                </a>
              ) : (
                <a
                  href={`${catalogBase}/vufind/MyResearch/Fines`}

                  data-ga-label="Fines"
                >
                  Fines {extIcon}
                </a>
              )}
            </li>

            {/* Search History */}
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-magnifying-glass fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href={`${catalogBase}/vufind/Search/History`}

                data-ga-label="Search History"
              >
                Search History {extIcon}
              </a>
            </li>

            {/* Recalled Items */}
            {recalledCount > 0 && (
              <li className="d-flex gap-2 mb-2">
                <i
                  className="fa-solid fa-circle-exclamation fa-fw text-muted mt-1"
                  aria-hidden="true"
                />
                <span className="text-danger">
                  You have {recalledCount} item{recalledCount !== 1 ? 's' : ''}{' '}
                  recalled
                </span>
              </li>
            )}

            {/* Department Affiliation - Expandable */}
            {profile?.department && (
              <li className="d-flex gap-2 mb-2">
                <i
                  className="fa-solid fa-building-columns fa-fw text-muted mt-1"
                  aria-hidden="true"
                />
                <details>
                  <summary data-ga-label="My Lib department affiliation">
                    Department affiliation
                  </summary>
                  <span className="small text-muted">{profile.department}</span>
                </details>
              </li>
            )}

            {/* Accounts FAQ */}
            {accountsFaqUrl && (
              <li className="d-flex gap-2 mb-2">
                <i
                  className="fa-solid fa-circle-question fa-fw text-muted mt-1"
                  aria-hidden="true"
                />
                <a
                  href={accountsFaqUrl}

                  data-ga-label="Accounts FAQ"
                >
                  Accounts FAQ {extIcon}
                </a>
              </li>
            )}
          </ul>
        </div>

        {/* Manage Requests */}
        <div>
          <h2 className="h5">Manage Requests</h2>
          <ul className="list-unstyled mb-0">
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-flag fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href={`${catalogBase}/vufind/Requests/List`}

                data-ga-label="Requested Items"
              >
                Requested Items {extIcon}
              </a>
            </li>
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-regular fa-file-lines fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href="https://requests.lib.uchicago.edu/illiad/illiad.dll"

                data-ga-label="Interlibrary Loan"
              >
                Interlibrary Loan {extIcon}
              </a>
            </li>
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-folder-open fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href="https://forms2.lib.uchicago.edu/lib/aon/aeon.php"

                data-ga-label="Special Collections"
              >
                Special Collections {extIcon}
              </a>
            </li>
          </ul>
        </div>

        {/* Course Reserves */}
        <div>
          <h2 className="h5">Course Reserves</h2>
          <ul className="list-unstyled mb-0">
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-regular fa-note-sticky fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href="https://acadtech-res.uchicago.edu/canvas/whichlogin/"

                data-ga-label="Canvas"
              >
                Canvas {extIcon}
              </a>
            </li>
          </ul>
        </div>

        {/* Your Lists */}
        <div>
          <h2 className="h5">Your Lists</h2>
          <ul className="list-unstyled mb-0">
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-star fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href={`${catalogBase}/vufind/MyResearch/Favorites`}

                data-ga-label="Saved Items"
              >
                Saved Items {extIcon}
              </a>
            </li>
            <li className="d-flex gap-2 mb-2">
              <i
                className="fa-solid fa-circle-plus fa-fw text-muted mt-1"
                aria-hidden="true"
              />
              <a
                href={`${catalogBase}/vufind/MyResearch/EditList/NEW`}

                data-ga-label="Create a List"
              >
                Create a List {extIcon}
              </a>
            </li>
          </ul>
        </div>
      </div>
    </aside>
  )
}

MyAccountSidebar.propTypes = {
  profile: PropTypes.shape({
    displayName: PropTypes.string,
    department: PropTypes.string,
    patronGroup: PropTypes.string,
  }),
  profileLoading: PropTypes.bool,
  finesTotal: PropTypes.number,
  finesLoading: PropTypes.bool,
  recalledCount: PropTypes.number,
  accountsFaqUrl: PropTypes.string,
}

export default MyAccountSidebar
