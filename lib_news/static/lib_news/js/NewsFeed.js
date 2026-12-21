import React from 'react'
import ReactDOM from 'react-dom/client'
import PropTypes from 'prop-types'

/*
 * Library News story feed, drawn into #news-feed on the news index
 * (lib_news_index_page.html). Each story is a card, as in the story page's
 * "More news" (Components › Cards); "Load more" shows the next stories
 * and moves focus to the first of them.
 */

const DOM_ELEMENT = document.getElementById('news-feed')

const DEFAULT_VISIBLE = Math.trunc(
  DOM_ELEMENT.getAttribute('data-default-visible'),
)

const INCREMENT_VISIBLE = Math.trunc(
  DOM_ELEMENT.getAttribute('data-increment-visible'),
)

const API_URL = DOM_ELEMENT.getAttribute('data-api-url')

const CATEGORY = DOM_ELEMENT.getAttribute('data-category')

const FALLBACK_IMG = DOM_ELEMENT.getAttribute('data-fallback-img') || ''

const FFID = Math.trunc(DOM_ELEMENT.getAttribute('data-first-feature-id'))

// The same colours, in the same order, as lib_news_tags.BADGE_COLORS.
const BADGE_COLORS = ['info', 'success', 'warning', 'secondary']

const CRC_TABLE = [...Array(256).keys()].map(n => {
  let c = n
  for (let k = 0; k < 8; k += 1) {
    c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1 // eslint-disable-line no-bitwise
  }
  return c >>> 0 // eslint-disable-line no-bitwise
})

// zlib.crc32 of the UTF-8 name, so a category has the colour the
// badge_color template filter gives it on every other page.
const badgeColor = category => {
  let crc = 0xffffffff
  new TextEncoder().encode(category).forEach(byte => {
    crc = CRC_TABLE[(crc ^ byte) & 0xff] ^ (crc >>> 8) // eslint-disable-line no-bitwise
  })
  return BADGE_COLORS[((crc ^ 0xffffffff) >>> 0) % BADGE_COLORS.length] // eslint-disable-line no-bitwise
}

// The story's path, not its full URL: the static feed file is built with
// the site's root URL, which can name another server (production's, on a
// copy of its database).
const storyPath = url => {
  try {
    const { pathname, search, hash } = new URL(url, window.location.origin)
    return `${pathname}${search}${hash}`
  } catch (error) {
    return url
  }
}

// The story page's card images are 358x200.
const IMAGE_STYLE = { aspectRatio: '358 / 200' }

// A thumbnail whose file has gone shows the fallback, once.
const useFallback = event => {
  const img = event.currentTarget
  if (FALLBACK_IMG && !img.dataset.fallback) {
    img.dataset.fallback = 'true'
    img.src = FALLBACK_IMG
  }
}

const filterItems = res =>
  CATEGORY
    ? res.items.filter(i => i.categories.includes(CATEGORY))
    : res.items.filter(i => i.id !== FFID)

const Placeholder = () => (
  <li className="col" aria-hidden="true">
    <div className="card h-100 placeholder-glow">
      <div className="card-img-top placeholder" style={IMAGE_STYLE} />
      <div className="card-body">
        <span className="placeholder col-3 mb-2" />
        <span className="placeholder col-10" />
        <span className="placeholder col-7" />
      </div>
    </div>
  </li>
)

const Article = ({ item, position }) => (
  <li className="col">
    <article className="card h-100">
      <img
        src={(item.thumbnail && item.thumbnail.url) || FALLBACK_IMG}
        className="card-img-top object-fit-cover"
        style={IMAGE_STYLE}
        alt=""
        loading="lazy"
        onError={useFallback}
      />
      <div className="card-body">
        {item.categories.length > 0 && (
          <ul
            className="list-unstyled d-flex flex-wrap gap-1 mb-2"
            aria-label="Categories"
          >
            {item.categories.slice(0, 3).map(name => {
              const color = badgeColor(name)
              return (
                <li
                  className={`badge bg-${color}-subtle text-${color}-emphasis border border-${color}-subtle`}
                  key={name}
                >
                  {name}
                </li>
              )
            })}
          </ul>
        )}
        <h2 className="h5 card-title mb-0">
          <a
            className="stretched-link"
            href={storyPath(item.meta.html_url)}
            data-ga-position={position}
          >
            {item.title}
          </a>
        </h2>
      </div>
    </article>
  </li>
)

Article.propTypes = {
  item: PropTypes.shape({
    meta: PropTypes.shape({
      html_url: PropTypes.string,
    }),
    categories: PropTypes.arrayOf(PropTypes.string),
    title: PropTypes.string,
    thumbnail: PropTypes.shape({
      url: PropTypes.string,
    }),
  }).isRequired,
  position: PropTypes.number.isRequired,
}

class NewsFeed extends React.Component {
  constructor(props) {
    super(props)

    this.state = {
      items: [],
      visible: DEFAULT_VISIBLE,
      isLoading: true,
      hasError: false,
      // The status region renders empty first, so screen readers announce
      // the loading text when it's added.
      announce: false,
    }

    this.list = React.createRef()
    this.loadMore = this.loadMore.bind(this)
  }

  componentDidMount() {
    // After the first paint, so the empty region is in the page first.
    setTimeout(() => this.setState({ announce: true }), 100)
    fetch(`${API_URL}`)
      .then(res => {
        if (!res.ok) {
          throw new Error(`News feed: ${res.status}`)
        }
        return res.json()
      })
      .then(res => {
        this.setState({
          items: filterItems(res),
          isLoading: false,
        })
      })
      .catch(error => {
        console.error(error) // eslint-disable-line no-console
        this.setState({ isLoading: false, hasError: true })
      })
  }

  componentDidUpdate(prevProps, prevState) {
    const { visible } = this.state
    if (visible > prevState.visible && this.list.current) {
      const links = this.list.current.querySelectorAll('.card-title a')
      if (links[prevState.visible]) {
        links[prevState.visible].focus()
      }
    }
  }

  loadMore() {
    this.setState(prev => ({ visible: prev.visible + INCREMENT_VISIBLE }))
  }

  render() {
    const { items, visible, isLoading, hasError, announce } = this.state
    if (hasError) {
      return (
        <div className="alert alert-warning" role="alert">
          News stories can’t be shown right now. Please try again later.
        </div>
      )
    }
    if (!isLoading && items.length === 0) {
      return <p>There are no stories here yet.</p>
    }
    return (
      <>
        <ul
          className="row row-cols-1 row-cols-sm-2 g-4 list-unstyled"
          data-ga-subcategory="News Feed"
          aria-busy={isLoading}
          ref={this.list}
        >
          {isLoading
            ? [...Array(DEFAULT_VISIBLE || 6).keys()].map(n => (
                <Placeholder key={n} />
              ))
            : items
                .slice(0, visible)
                .map((item, index) => (
                  <Article item={item} position={index + 1} key={item.id} />
                ))}
        </ul>
        <p className="visually-hidden" role="status">
          {isLoading && announce ? 'Loading stories' : ''}
        </p>
        {visible < items.length && (
          <div className="mt-4 text-center">
            <button
              onClick={this.loadMore}
              type="button"
              className="btn btn-default"
              data-ga-label="Load more"
            >
              Load more stories
            </button>
          </div>
        )}
      </>
    )
  }
}

const root = ReactDOM.createRoot(DOM_ELEMENT)
root.render(<NewsFeed />)
