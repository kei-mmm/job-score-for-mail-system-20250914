'use client';

import { forwardRef, InputHTMLAttributes, ReactNode } from 'react';
import { ExclamationCircleIcon } from '@heroicons/react/24/outline';

interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label?: string;
  error?: string;
  helperText?: string;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  size?: 'sm' | 'md' | 'lg';
  variant?: 'default' | 'outline' | 'filled';
}

const Input = forwardRef<HTMLInputElement, InputProps>(
  (
    {
      label,
      error,
      helperText,
      leftIcon,
      rightIcon,
      size = 'md',
      variant = 'default',
      className = '',
      id,
      disabled,
      ...props
    },
    ref
  ) => {
    const inputId = id || `input-${Math.random().toString(36).substr(2, 9)}`;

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
            htmlFor={inputId}
            className="block text-sm font-medium text-gray-700"
          >
            {label}
          </label>
        )}

        <div className="relative">
          {leftIcon && (
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <div className="text-gray-400">{leftIcon}</div>
            </div>
          )}

          <input
            ref={ref}
            id={inputId}
            disabled={disabled}
            className={`
              block w-full rounded-md transition-colors
              ${sizeClasses[size]}
              ${variantClasses[variant]}
              ${leftIcon ? 'pl-10' : ''}
              ${rightIcon || error ? 'pr-10' : ''}
              ${disabledClasses}
              ${className}
            `}
            {...props}
          />

          {(rightIcon || error) && (
            <div className="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
              {error ? (
                <ExclamationCircleIcon className="h-5 w-5 text-red-400" />
              ) : (
                <div className="text-gray-400">{rightIcon}</div>
              )}
            </div>
          )}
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

Input.displayName = 'Input';

export default Input;