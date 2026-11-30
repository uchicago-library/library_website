import React from 'react'
import ReactDOM from 'react-dom/client'
import htmr from 'htmr'
import PropTypes from 'prop-types'

import {
  Input,
  TextArea,
  Select,
  Label,
  Legend,
  RequiredFieldsText,
  FormFieldHelpText,
  DefinitionListItem,
} from './index'

import schema from './CGIMailFormSchema'

const DOM_ELEMENT = document.getElementById('cgi-mail-form')
const CGI_MAIL_SERVICE = DOM_ELEMENT?.getAttribute('data-cgi-mail') || ''
const ITEM_SERVLET = DOM_ELEMENT?.getAttribute('data-item-servlet') || ''
const SPRINGSHARE_PP = DOM_ELEMENT?.getAttribute('data-springshare-pp') || ''
const FORM_JSON = DOM_ELEMENT
  ? JSON.parse(DOM_ELEMENT.getAttribute('data-json'))
  : null
const THANK_YOU_TXT = DOM_ELEMENT?.getAttribute('data-thank-you') || ''
const QUERYSTRING = window.location.search
const URLPARAMS = new URLSearchParams(QUERYSTRING)

const validator = require('is-my-json-valid')

function getType(e) {
  if (e.type === 'text' || e.type === 'email' || e.type === 'hidden') {
    return 'input'
  }
  if (e.type === 'select') {
    return 'select'
  }
  if (e.type === 'textarea') {
    return 'textarea'
  }
  if (e.type === 'checkbox') {
    return 'checkbox'
  }
  if (e.type === 'radio') {
    return 'radio'
  }
  return 'unknown'
}

function getLabel(e, className = 'form-label') {
  const id = e.id || e.name || null
  const required = e.required || null
  const labelText = e.label || null
  if (labelText) {
    return (
      <Label
        htmlFor={id}
        text={htmr(labelText)}
        required={required}
        className={className}
      />
    )
  }
  return ''
}

function getHelpText(e) {
  const helpText = e.helpText || null
  if (helpText) {
    const id = e.helpText.id || null
    const text = e.helpText.text || null
    if (id && text) {
      return [id, <FormFieldHelpText id={id} text={text} />]
    }
  }
  return [null, null]
}

function getLegend(e, muted = false) {
  const text = e.legend || null
  if (text) {
    return <Legend text={text} muted={muted} />
  }
  return ''
}

// TODO - This should be passed down from the container and update state
function defaultFieldMappings(e, state) {
  if (e.map && !(e.name in state)) {
    const src = e.map.src || null
    if (src === 'itemServlet') {
      if (Array.isArray(e.map.fields)) {
        return e.map.fields
          .map(v => state.itemInfo[v])
          .filter(Boolean)
          .join(' ')
      }
      return state.itemInfo[e.map.fields]
    }
    if (src === 'GET') {
      if (Array.isArray(e.map.fields)) {
        return e.map.fields
          .map(v => URLPARAMS.get(v))
          .filter(Boolean)
          .join(' ')
      }
      // Handle both regular params and array params with [] notation
      const fieldName = e.map.fields
      let value = URLPARAMS.get(fieldName)
      if (!value && fieldName.indexOf('[') === -1) {
        // Try with array notation
        const allValues = URLPARAMS.getAll(`${fieldName}[]`)
        if (allValues.length > 0) {
          value = allValues.join(', ')
        }
      }
      return value || null
    }
  }
  return ''
}

const SpringsharePPText = () => (
  <p className="springshare-pp small text-muted">
    This form is powered by Springshare and complies with its{' '}
    <a href={SPRINGSHARE_PP}>privacy policy</a>.
  </p>
)

const ErrorMessage = props => {
  const { field, msg } = props
  return (
    <p>
      {field} {msg}
    </p>
  )
}

ErrorMessage.propTypes = {
  field: PropTypes.string.isRequired,
  msg: PropTypes.string.isRequired,
}

const InvalidJSON = props => {
  const { errors } = props
  return (
    <div className="alert alert-danger" role="alert">
      <h2>There is a problem with the form JSON</h2>
      {errors.map(e => (
        <ErrorMessage field={e.field} msg={e.message} />
      ))}
    </div>
  )
}

InvalidJSON.propTypes = {
  errors: PropTypes.arrayOf(
    PropTypes.shape({
      field: PropTypes.string,
      message: PropTypes.string,
    }),
  ).isRequired,
}

const buildField = (elm, state, handleChange, isDisabled = false) => {
  const id = elm.id || elm.name || null
  const value =
    elm.value || state[id] || defaultFieldMappings(elm, state) || null
  const type = elm.type || null
  const name = elm.name || null
  const placeholder = elm.placeholder || null
  const required = isDisabled ? false : elm.required || null
  const options = elm.options || null
  const htl = getHelpText(elm)
  const ariaDescribedBy = htl[0]
  const helpText = htl[1]

  if (getType(elm) === 'input') {
    return (
      <div className="mb-3 form-group">
        {getLabel(elm)}
        <Input
          id={id}
          value={value}
          type={type}
          name={name}
          placeholder={placeholder}
          required={required}
          disabled={isDisabled}
          ariaDescribedBy={ariaDescribedBy}
          onChange={e => {
            handleChange(e)
          }}
        />
        {helpText}
      </div>
    )
  }
  if (getType(elm) === 'select') {
    return (
      <div className="mb-3 form-group">
        {getLabel(elm)}
        <Select
          id={id}
          value={value}
          type={type}
          name={name}
          placeholder={placeholder}
          required={required}
          disabled={isDisabled}
          ariaDescribedBy={ariaDescribedBy}
          onChange={e => {
            handleChange(e)
          }}
          options={options}
        />
        {helpText}
      </div>
    )
  }
  if (getType(elm) === 'textarea') {
    return (
      <div className="mb-3 form-group">
        {getLabel(elm)}
        <TextArea
          id={id}
          type={type}
          name={name}
          required={required}
          disabled={isDisabled}
          value={value}
          ariaDescribedBy={ariaDescribedBy}
          onChange={e => {
            handleChange(e)
          }}
        />
        {helpText}
      </div>
    )
  }
  if (getType(elm) === 'checkbox') {
    return (
      <div className="form-check mb-2">
        <input
          className="form-check-input"
          id={id}
          type={type}
          name={name}
          required={required}
          disabled={isDisabled}
          value={value}
        />
        {getLabel(elm, 'form-check-label')}
      </div>
    )
  }
  if (getType(elm) === 'radio') {
    return (
      <div className="form-check mb-2">
        <input
          className="form-check-input"
          id={id}
          type={type}
          name={name}
          required={required}
          disabled={isDisabled}
          value={value}
          onChange={e => {
            handleChange(e)
          }}
        />
        {getLabel(elm, 'form-check-label')}
      </div>
    )
  }
  return '[Unknown Field Type]'
}

const buildGroup = (elm, state, handleChange, isDisabled) => {
  const len = elm.group.elements.length
  const colNum = 12 / len
  const divClassName = `col-sm-${String(colNum)}`
  return (
    <div className="row">
      {elm.group.elements.map(e => (
        <div className={divClassName} key={e.id || e.name}>
          {buildField(e, state, handleChange, isDisabled)}
        </div>
      ))}
    </div>
  )
}

const buildDefinitionListItem = (elm, state) => {
  const label = elm.label || elm.name || ''
  const value =
    elm.value || state[elm.id] || defaultFieldMappings(elm, state) || ''

  // Only render if value is not empty
  if (!value || value.trim() === '') {
    return null
  }

  return <DefinitionListItem term={label} definition={value} />
}

const buildHiddenInput = (elm, state) => {
  const id = elm.id || elm.name || null
  const name = elm.name || null
  const value = elm.value || state[id] || defaultFieldMappings(elm, state) || ''
  return <input type="hidden" id={id} name={name} value={value} />
}

// Helper function to evaluate if a fieldset/group/element should be disabled
const evaluateDisabled = (element, state) => {
  // Start with the element's own disabled state
  let isDisabled = element.disabled || false

  // Check enabledWhen condition
  if (element.enabledWhen) {
    const { field, value } = element.enabledWhen
    const currentValue = state[field]
    // If enabledWhen condition is not met, element should be disabled
    if (currentValue !== value) {
      isDisabled = true
    } else {
      isDisabled = false
    }
  }

  // Check disabledWhen condition
  if (element.disabledWhen) {
    const { field, value } = element.disabledWhen
    const currentValue = state[field]
    // If disabledWhen condition is met, element should be disabled
    if (currentValue === value) {
      isDisabled = true
    } else {
      isDisabled = false
    }
  }

  return isDisabled
}

const FormElements = props => {
  const { elements, handleChange, state, hiddenButVisible } = props

  if (hiddenButVisible) {
    // Render as definition list with hidden inputs
    return (
      <>
        {/* .panel-default and .panel-body give Loop's Bootstrap 3 a box. */}
        <div className="panel panel-default mb-4">
          <div className="panel-body">
            <dl className="row mb-0">
              {elements.map(elm => buildDefinitionListItem(elm, state))}
            </dl>
          </div>
        </div>
        {elements.map(elm => buildHiddenInput(elm, state))}
      </>
    )
  }

  // Keyed by position: the form JSON doesn't change while it's shown.
  /* eslint-disable react/no-array-index-key */
  return elements.map((elm, index) => {
    if (Object.keys(elm).includes('fieldset')) {
      const isDisabled = evaluateDisabled(elm.fieldset, state)
      const fieldsetClassName = isDisabled ? 'disabled' : ''
      return (
        <fieldset className={fieldsetClassName} key={index}>
          {getLegend(elm.fieldset, isDisabled)}
          {elm.fieldset.elements.map(e =>
            Object.keys(e).includes('group')
              ? buildGroup(e, state, handleChange, isDisabled)
              : buildField(e, state, handleChange, isDisabled),
          )}
        </fieldset>
      )
    }
    if (Object.keys(elm).includes('group')) {
      const isDisabled = evaluateDisabled(elm.group, state)
      return (
        <React.Fragment key={index}>
          {buildGroup(elm, state, handleChange, isDisabled)}
        </React.Fragment>
      )
    }
    const isDisabled = evaluateDisabled(elm, state)
    return (
      <React.Fragment key={index}>
        {buildField(elm, state, handleChange, isDisabled)}
      </React.Fragment>
    )
  })
  /* eslint-enable react/no-array-index-key */
}

FormElements.propTypes = {
  elements: PropTypes.arrayOf(PropTypes.object).isRequired, // eslint-disable-line react/forbid-prop-types
  handleChange: PropTypes.func.isRequired,
  state: PropTypes.object.isRequired, // eslint-disable-line react/forbid-prop-types
  hiddenButVisible: PropTypes.bool,
}

FormElements.defaultProps = {
  hiddenButVisible: false,
}

const SectionTitle = props => {
  const { title } = props
  return <h2>{title}</h2> || ''
}

SectionTitle.propTypes = {
  title: PropTypes.string.isRequired,
}

const Section = props => {
  const {
    title,
    description,
    elements,
    handleChange,
    state,
    hidden,
    hiddenButVisible,
  } = props

  if (hidden) {
    return (
      <FormElements
        elements={elements}
        handleChange={null}
        state={state}
        hiddenButVisible={false}
      />
    )
  }

  if (hiddenButVisible) {
    // Check if any elements have values
    const hasVisibleFields = elements.some(elm => {
      const value =
        elm.value || state[elm.id] || defaultFieldMappings(elm, state) || ''
      return value && value.trim() !== ''
    })

    // Don't render section if no fields have values
    if (!hasVisibleFields) {
      // Still render hidden inputs for form submission
      return <>{elements.map(elm => buildHiddenInput(elm, state))}</>
    }

    return (
      <section className="hidden-but-visible">
        {title ? <SectionTitle title={title} /> : ''}
        {description ? <p>{description}</p> : ''}
        <FormElements
          elements={elements}
          handleChange={handleChange}
          state={state}
          hiddenButVisible
        />
      </section>
    )
  }

  return (
    <section>
      {title ? <SectionTitle title={title} /> : ''}
      {description ? <p>{description}</p> : ''}
      <FormElements
        elements={elements}
        handleChange={handleChange}
        state={state}
        hiddenButVisible={false}
      />
    </section>
  )
}

Section.defaultProps = {
  title: null,
  description: null,
  hidden: null,
  hiddenButVisible: null,
}

Section.propTypes = {
  title: PropTypes.string,
  description: PropTypes.string,
  elements: PropTypes.arrayOf(PropTypes.object).isRequired, // eslint-disable-line react/forbid-prop-types
  handleChange: PropTypes.func.isRequired,
  state: PropTypes.object.isRequired, // eslint-disable-line react/forbid-prop-types
  hidden: PropTypes.bool,
  hiddenButVisible: PropTypes.bool,
}

const Sections = props => {
  const { data, handleChange, state } = props
  return data.map(d => (
    <Section
      title={d.title}
      description={d.description}
      elements={d.elements}
      handleChange={handleChange}
      state={state}
      hidden={d.hidden || null}
      hiddenButVisible={d.hiddenButVisible || null}
    />
  ))
}

const LoadingItemInfo = props => {
  const { loading } = props
  if (loading === true) {
    return (
      <p className="text-muted" role="status">
        Getting the item’s details…
      </p>
    )
  }
  return ''
}

LoadingItemInfo.propTypes = {
  loading: PropTypes.bool,
}

LoadingItemInfo.defaultProps = {
  loading: false,
}

class FormContainer extends React.Component {
  constructor(props) {
    super(props)
    this.handleChange = this.handleChange.bind(this)
    this.state = {
      submitted: false,
      response: false,
      itemInfo: false, // eslint-disable-line react/no-unused-state
      isLoadingItemInfo: false,
      sending: false,
      sendError: false,
    }
    this.thankYou = React.createRef()
  }

  componentDidMount() {
    let itemServlet = ITEM_SERVLET
    const bib = URLPARAMS.get('bib') || null
    const barcode = URLPARAMS.get('barcode') || null
    let itemInfo = false
    if (bib || barcode) {
      itemInfo = true
      this.setState({
        isLoadingItemInfo: true,
      })
      if (bib) {
        itemServlet = `${itemServlet}&bib=${bib}`
      }
      if (barcode) {
        itemServlet = `${itemServlet}&barcode=${barcode}`
      }
    }
    if (itemInfo) {
      return fetch(`${itemServlet}`)
        .then(res => res.json())
        .then(res => {
          this.setState({
            itemInfo: res, // eslint-disable-line react/no-unused-state
            isLoadingItemInfo: false,
          })
        })
        .catch(error => {
          console.error(error) // eslint-disable-line no-console
          this.setState({ isLoadingItemInfo: false })
        })
    }
    return null
  }

  componentDidUpdate(prevProps, prevState) {
    const { submitted } = this.state
    // Move focus to the thank-you message, which replaces the form.
    if (submitted && !prevState.submitted && this.thankYou.current) {
      this.thankYou.current.focus()
    }
  }

  handleRedirect = res => {
    if (res.status === 200) {
      // Returned so a failed read reaches handleSubmit's catch.
      return res.text().then(body => {
        this.setState({
          submitted: true,
          response: body,
          sending: false,
        })
      })
    }
    this.setState({ sending: false, sendError: true })
    return null
  }

  handleSubmit = e => {
    e.preventDefault()
    const form = document.forms.cgimail
    const data = new FormData(form)
    this.setState({ sending: true, sendError: false })
    fetch(CGI_MAIL_SERVICE, {
      method: 'POST',
      body: data,
    })
      .then(this.handleRedirect)
      .catch(error => {
        console.error(error) // eslint-disable-line no-console
        this.setState({ sending: false, sendError: true })
      })
  }

  handleChange(e) {
    const { value } = e.target
    this.setState({
      [e.target.name]: value,
    })
  }

  render() {
    const validate = validator(schema)
    validate(FORM_JSON)
    if (validate.errors) {
      return <InvalidJSON errors={validate.errors} />
    }
    const { submitted, response, isLoadingItemInfo, sending, sendError } =
      this.state
    const { form } = FORM_JSON
    const formId = form.id || null
    const hasRequiredFields = form.hasRequiredFields || null
    const hasSpringsharePP = form.hasSpringsharePP || null

    if (submitted) {
      return (
        <div className="form-container" ref={this.thankYou} tabIndex="-1">
          <div className="ty-message">{htmr(THANK_YOU_TXT)}</div>

          {response && <div className="cgi-message">{htmr(response)}</div>}
        </div>
      )
    }
    return (
      <div className="form-container">
        {hasRequiredFields ? <RequiredFieldsText /> : ''}
        <LoadingItemInfo loading={isLoadingItemInfo} />
        <form id={formId} name="cgimail" onSubmit={this.handleSubmit}>
          <Sections
            data={form.sections}
            handleChange={this.handleChange}
            state={this.state}
          />
          {sendError && (
            <div className="alert alert-danger" role="alert">
              Your form couldn’t be sent. Please try again, or ask a librarian
              if it keeps happening.
            </div>
          )}
          <button type="submit" className="btn btn-primary" disabled={sending}>
            {sending ? 'Sending…' : 'Submit'}
          </button>
        </form>
        {hasSpringsharePP ? <SpringsharePPText /> : ''}
      </div>
    )
  }
}

if (DOM_ELEMENT) {
  const root = ReactDOM.createRoot(DOM_ELEMENT)
  root.render(<FormContainer />)
}

export { evaluateDisabled, Section, FormElements, Sections }
