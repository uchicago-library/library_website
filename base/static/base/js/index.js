/* Global React components go here. */

import React from 'react'
import PropTypes from 'prop-types'

const Input = props => {
  const {
    id,
    value,
    onChange,
    type,
    name,
    placeholder,
    ariaDescribedBy,
    required,
    disabled,
  } = props
  return (
    <input
      id={id}
      type={type}
      onChange={onChange}
      name={name}
      placeholder={placeholder}
      value={value}
      required={required}
      disabled={disabled}
      aria-describedby={ariaDescribedBy}
      className="form-control"
    />
  )
}

Input.defaultProps = {
  id: null,
  value: null,
  onChange: null,
  type: null,
  name: null,
  placeholder: null,
  ariaDescribedBy: null,
  required: null,
  disabled: false,
}

Input.propTypes = {
  id: PropTypes.string,
  value: PropTypes.string,
  onChange: PropTypes.func,
  type: PropTypes.string,
  name: PropTypes.string,
  placeholder: PropTypes.string,
  ariaDescribedBy: PropTypes.string,
  required: PropTypes.string,
  disabled: PropTypes.bool,
}

const TextArea = props => {
  const { id, type, name, required, value, onChange, ariaDescribedBy, disabled } = props
  return (
    <textarea
      id={id}
      className="form-control"
      type={type}
      onChange={onChange}
      name={name}
      aria-describedby={ariaDescribedBy}
      required={required}
      disabled={disabled}
      value={value}
    />
  )
}

TextArea.defaultProps = {
  id: null,
  value: null,
  onChange: null,
  type: null,
  name: null,
  ariaDescribedBy: null,
  required: null,
  disabled: false,
}

TextArea.propTypes = {
  id: PropTypes.string,
  value: PropTypes.string,
  onChange: PropTypes.func,
  type: PropTypes.string,
  name: PropTypes.string,
  ariaDescribedBy: PropTypes.string,
  required: PropTypes.string,
  disabled: PropTypes.bool,
}

const Option = props => {
  const { disabled, selected, value, text } = props
  return (
    <option disabled={disabled} selected={selected} value={value}>
      {text}
    </option>
  )
}

Option.defaultProps = {
  disabled: null,
  selected: null,
  value: null,
  text: null,
}

Option.propTypes = {
  disabled: PropTypes.bool,
  selected: PropTypes.bool,
  value: PropTypes.string,
  text: PropTypes.string,
}

const makeOption = elm => {
  const disabled = elm.disabled || null
  const value = elm.value || ''
  const selected = elm.selected || null
  const text = elm.text || null
  return (
    <Option disabled={disabled} value={value} selected={selected} text={text} />
  )
}

const Select = props => {
  const {
    id,
    value,
    onChange,
    type,
    name,
    required,
    options,
    ariaDescribedBy,
    disabled,
  } = props
  return (
    <select
      className="form-control form-select"
      id={id}
      type={type}
      onChange={onChange}
      name={name}
      value={value}
      aria-describedby={ariaDescribedBy}
      required={required}
      disabled={disabled}
    >
      {options.map(e => makeOption(e))}
    </select>
  )
}

Select.defaultProps = {
  id: null,
  value: null,
  onChange: null,
  type: null,
  name: null,
  ariaDescribedBy: null,
  required: null,
  disabled: false,
}

Select.propTypes = {
  id: PropTypes.string,
  value: PropTypes.string,
  onChange: PropTypes.func,
  type: PropTypes.string,
  name: PropTypes.string,
  ariaDescribedBy: PropTypes.string,
  required: PropTypes.string,
  disabled: PropTypes.bool,
  options: PropTypes.arrayOf(
    PropTypes.shape({
      disabled: PropTypes.bool,
      value: PropTypes.string,
      selected: PropTypes.bool,
      text: PropTypes.string,
    }),
  ).isRequired,
}

// Class names work on Bootstrap 5 (the public site) and Bootstrap 3
// (Loop) until Loop moves to the design system.
const Label = props => {
  const { htmlFor, text, required, className } = props
  if (required) {
    return (
      <label htmlFor={htmlFor} className={className}>
        {text} <abbr title="required">*</abbr>
      </label>
    )
  }
  return (
    <label htmlFor={htmlFor} className={className}>
      {text}
    </label>
  )
}

Label.defaultProps = {
  required: null,
  className: 'form-label',
}

Label.propTypes = {
  htmlFor: PropTypes.string.isRequired,
  text: PropTypes.string.isRequired,
  required: PropTypes.bool,
  className: PropTypes.string,
}

const Legend = props => {
  const { text, muted } = props
  return <legend className={muted ? 'text-muted' : undefined}>{text}</legend>
}

Legend.defaultProps = {
  muted: false,
}

Legend.propTypes = {
  text: PropTypes.string.isRequired,
  muted: PropTypes.bool,
}

const RequiredFieldsText = () => (
  <p className="required-intro">
    Required fields are followed by <abbr title="required">*</abbr>
  </p>
)

const FormFieldHelpText = props => {
  const { id, text } = props
  return (
    <div id={id} className="form-text help-block">
      {text}
    </div>
  )
}

FormFieldHelpText.propTypes = {
  id: PropTypes.string.isRequired,
  text: PropTypes.string.isRequired,
}

const DefinitionListItem = props => {
  const { term, definition } = props
  return (
    <>
      <dt className="col-sm-4">{term}</dt>
      <dd className="col-sm-8 mb-1">{definition}</dd>
    </>
  )
}

DefinitionListItem.propTypes = {
  term: PropTypes.string.isRequired,
  definition: PropTypes.string.isRequired,
}

export {
  Input,
  TextArea,
  Select,
  Label,
  Legend,
  RequiredFieldsText,
  FormFieldHelpText,
  DefinitionListItem,
}
