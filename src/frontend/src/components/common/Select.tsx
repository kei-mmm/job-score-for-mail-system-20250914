'use client';

import { forwardRef, SelectHTMLAttributes, ReactNode } from 'react';
import { ChevronDownIcon, ExclamationCircleIcon } from '@heroicons/react/24/outline';

interface SelectOption {
  value: string | number;
  label: string;
  disabled?: boolean;
}

interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'size'> {
  label?: string;
  error?: string;
  helperText?: string;
  options: SelectOption[];
  placeholder?: string;
  size?: 'sm' | 'md' | 'lg';
  variant?: 'default' | 'outline' | 'filled';
}

const Select = forwardRef<HTMLSelectElement, SelectProps>(
  (
    {
      label,
      error,
      helperText,
      options,
      placeholder,
      size = 'md',
      variant = 'default',
      className = '',
      id,
      disabled,
      ...props
    },
    ref
  ) => {
    const selectId = id || `select-${Math.random().toString(36).substr(2, 9)}`;

    const sizeClasses = {
      sm: 'px-3 py-1.5 text-sm',
      md: 'px-3 py-2 text-sm',
      lg: 'px-4 py-3 text-base',
    };

    const variantClasses = {
      default: `
        border border-gray-300 bg-white
        focus:ring-2 focus:ring-primary-500 focus:border-primary-500
        ${error ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : ''}
      `,
      outline: `
        border-2 border-gray-300 bg-transparent
        focus:ring-0 focus:border-primary-500
        ${error ? 'border-red-300 focus:border-red-500' : ''}
      `,
      filled: `
        border-0 bg-gray-100
        focus:ring-2 focus:ring-primary-500 focus:bg-white
        ${error ? 'bg-red-50 focus:ring-red-500' : ''}
      `,
    };

    const disabledClasses = disabled
      ? 'bg-gray-50 text-gray-500 cursor-not-allowed opacity-75'
      : '';

    return (
      <div className="space-y-1">
        {label && (
          <label
            htmlFor={selectId}
            className="block text-sm font-medium text-gray-700"
          >
            {label}
          </label>
        )}

        <div className="relative">
          <select
            ref={ref}
            id={selectId}
            disabled={disabled}
            className={`
              block w-full rounded-md transition-colors appearance-none
              ${sizeClasses[size]}
              ${variantClasses[variant]}
              ${error ? 'pr-10' : 'pr-8'}
              ${disabledClasses}
              ${className}
            `}
            {...props}
          >
            {placeholder && (
              <option value="" disabled>
                {placeholder}
              </option>
            )}
            {options.map((option) => (
              <option
                key={option.value}
                value={option.value}
                disabled={option.disabled}
              >
                {option.label}
              </option>
            ))}
          </select>

          <div className="absolute inset-y-0 right-0 flex items-center pointer-events-none">
            {error ? (
              <div className="pr-8">
                <ExclamationCircleIcon className="h-5 w-5 text-red-400" />
              </div>
            ) : null}
            <div className="pr-3">
              <ChevronDownIcon className="h-4 w-4 text-gray-400" />
            </div>
          </div>
        </div>

        {(error || helperText) && (
          <div className="text-sm">
            {error ? (
              <p className="text-red-600">{error}</p>
            ) : (
              <p className="text-gray-500">{helperText}</p>
            )}
          </div>
        )}
      </div>
    );
  }
);

Select.displayName = 'Select';

export default Select;