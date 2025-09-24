/**
 * Input コンポーネントテスト - 入力フィールド機能の包括的なテスト
 */

import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { createRef } from 'react';
import Input from '../Input';

describe('Input', () => {
  const user = userEvent.setup();

  describe('Basic Rendering', () => {
    it('should render input with label', () => {
      render(<Input label="Test Label" />);

      expect(screen.getByLabelText('Test Label')).toBeInTheDocument();
      expect(screen.getByText('Test Label')).toBeInTheDocument();
    });

    it('should render input without label', () => {
      render(<Input placeholder="Enter text" />);

      expect(screen.getByPlaceholderText('Enter text')).toBeInTheDocument();
    });

    it('should render with placeholder', () => {
      render(<Input placeholder="Enter your name" />);

      expect(screen.getByPlaceholderText('Enter your name')).toBeInTheDocument();
    });

    it('should render with default value', () => {
      render(<Input defaultValue="Default text" />);

      const input = screen.getByDisplayValue('Default text');
      expect(input).toBeInTheDocument();
    });
  });

  describe('Input Sizes', () => {
    it('should apply small size classes', () => {
      render(<Input size="sm" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('px-3', 'py-1.5', 'text-sm');
    });

    it('should apply medium size classes (default)', () => {
      render(<Input data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('px-3', 'py-2', 'text-sm');
    });

    it('should apply large size classes', () => {
      render(<Input size="lg" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('px-4', 'py-3', 'text-base');
    });
  });

  describe('Input Variants', () => {
    it('should apply default variant classes', () => {
      render(<Input data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('border', 'border-gray-300', 'bg-white');
    });

    it('should apply outline variant classes', () => {
      render(<Input variant="outline" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('border-2', 'border-gray-300', 'bg-transparent');
    });

    it('should apply filled variant classes', () => {
      render(<Input variant="filled" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('border-0', 'bg-gray-100');
    });
  });

  describe('Error State', () => {
    it('should display error message', () => {
      render(<Input label="Email" error="Invalid email address" />);

      expect(screen.getByText('Invalid email address')).toBeInTheDocument();
    });

    it('should apply error styling', () => {
      render(<Input error="Error message" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('border-red-300');
    });

    it('should show error icon when error is present', () => {
      render(<Input error="Error message" data-testid="input" />);

      const input = screen.getByTestId('input');
      const errorIcon = input.parentElement?.querySelector('svg');
      expect(errorIcon).toBeInTheDocument();
    });

    it('should apply error focus styling', () => {
      render(<Input error="Error message" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('focus:ring-red-500', 'focus:border-red-500');
    });
  });

  describe('Helper Text', () => {
    it('should display helper text', () => {
      render(<Input helperText="This is helper text" />);

      expect(screen.getByText('This is helper text')).toBeInTheDocument();
    });

    it('should prioritize error message over helper text', () => {
      render(
        <Input
          helperText="Helper text"
          error="Error message"
        />
      );

      expect(screen.getByText('Error message')).toBeInTheDocument();
      expect(screen.queryByText('Helper text')).not.toBeInTheDocument();
    });
  });

  describe('Icons', () => {
    it('should render left icon', () => {
      const leftIcon = <span data-testid="left-icon">📧</span>;
      render(<Input leftIcon={leftIcon} data-testid="input" />);

      expect(screen.getByTestId('left-icon')).toBeInTheDocument();

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('pl-10');
    });

    it('should render right icon', () => {
      const rightIcon = <span data-testid="right-icon">🔍</span>;
      render(<Input rightIcon={rightIcon} data-testid="input" />);

      expect(screen.getByTestId('right-icon')).toBeInTheDocument();

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('pr-10');
    });

    it('should render both left and right icons', () => {
      const leftIcon = <span data-testid="left-icon">📧</span>;
      const rightIcon = <span data-testid="right-icon">🔍</span>;
      render(
        <Input
          leftIcon={leftIcon}
          rightIcon={rightIcon}
          data-testid="input"
        />
      );

      expect(screen.getByTestId('left-icon')).toBeInTheDocument();
      expect(screen.getByTestId('right-icon')).toBeInTheDocument();

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('pl-10', 'pr-10');
    });

    it('should prioritize error icon over right icon', () => {
      const rightIcon = <span data-testid="right-icon">🔍</span>;
      render(
        <Input
          rightIcon={rightIcon}
          error="Error message"
          data-testid="input"
        />
      );

      expect(screen.queryByTestId('right-icon')).not.toBeInTheDocument();

      const input = screen.getByTestId('input');
      const errorIcon = input.parentElement?.querySelector('svg');
      expect(errorIcon).toBeInTheDocument();
    });
  });

  describe('Disabled State', () => {
    it('should apply disabled styling', () => {
      render(<Input disabled data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('bg-gray-50', 'text-gray-500', 'cursor-not-allowed', 'opacity-75');
      expect(input).toBeDisabled();
    });

    it('should not be focusable when disabled', async () => {
      render(<Input disabled data-testid="input" />);

      const input = screen.getByTestId('input');
      await user.click(input);

      expect(input).not.toHaveFocus();
    });
  });

  describe('User Interaction', () => {
    it('should handle user input', async () => {
      render(<Input data-testid="input" />);

      const input = screen.getByTestId('input');
      await user.type(input, 'Hello World');

      expect(input).toHaveValue('Hello World');
    });

    it('should call onChange when value changes', async () => {
      const handleChange = jest.fn();
      render(<Input onChange={handleChange} data-testid="input" />);

      const input = screen.getByTestId('input');
      await user.type(input, 'Test');

      expect(handleChange).toHaveBeenCalledTimes(4); // Called for each character
    });

    it('should handle focus and blur events', async () => {
      const handleFocus = jest.fn();
      const handleBlur = jest.fn();
      render(
        <Input
          onFocus={handleFocus}
          onBlur={handleBlur}
          data-testid="input"
        />
      );

      const input = screen.getByTestId('input');

      await user.click(input);
      expect(handleFocus).toHaveBeenCalledTimes(1);

      await user.tab();
      expect(handleBlur).toHaveBeenCalledTimes(1);
    });
  });

  describe('Custom Styling', () => {
    it('should apply custom className', () => {
      render(<Input className="custom-class" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('custom-class');
    });

    it('should merge custom className with default classes', () => {
      render(<Input className="custom-class" data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toHaveClass('custom-class', 'block', 'w-full', 'rounded-md');
    });
  });

  describe('Form Integration', () => {
    it('should work with form submission', async () => {
      const handleSubmit = jest.fn(e => e.preventDefault());
      render(
        <form onSubmit={handleSubmit}>
          <Input name="email" data-testid="input" />
          <button type="submit">Submit</button>
        </form>
      );

      const input = screen.getByTestId('input');
      const submitButton = screen.getByText('Submit');

      await user.type(input, 'test@example.com');
      await user.click(submitButton);

      expect(handleSubmit).toHaveBeenCalledTimes(1);
    });

    it('should support required attribute', () => {
      render(<Input required data-testid="input" />);

      const input = screen.getByTestId('input');
      expect(input).toBeRequired();
    });
  });

  describe('Ref Forwarding', () => {
    it('should forward ref to input element', () => {
      const inputRef = createRef<HTMLInputElement>();
      render(<Input ref={inputRef} />);

      expect(inputRef.current).toBeInstanceOf(HTMLInputElement);
    });

    it('should allow focusing via ref', () => {
      const inputRef = createRef<HTMLInputElement>();
      render(<Input ref={inputRef} />);

      inputRef.current?.focus();
      expect(inputRef.current).toHaveFocus();
    });
  });

  describe('Accessibility', () => {
    it('should associate label with input', () => {
      render(<Input label="Email Address" />);

      const input = screen.getByLabelText('Email Address');
      expect(input).toBeInTheDocument();
    });

    it('should have proper ARIA attributes for error state', () => {
      render(<Input error="Invalid input" data-testid="input" />);

      const input = screen.getByTestId('input');
      const errorMessage = screen.getByText('Invalid input');

      expect(input).toHaveAttribute('aria-invalid', 'true');
      expect(errorMessage).toHaveAttribute('id');
    });

    it('should generate unique IDs when not provided', () => {
      render(
        <div>
          <Input label="First Input" />
          <Input label="Second Input" />
        </div>
      );

      const firstInput = screen.getByLabelText('First Input');
      const secondInput = screen.getByLabelText('Second Input');

      expect(firstInput.id).not.toBe(secondInput.id);
      expect(firstInput.id).toMatch(/^input-/);
      expect(secondInput.id).toMatch(/^input-/);
    });
  });

  describe('Input Types', () => {
    it('should support different input types', () => {
      render(
        <div>
          <Input type="email" data-testid="email-input" />
          <Input type="password" data-testid="password-input" />
          <Input type="number" data-testid="number-input" />
        </div>
      );

      expect(screen.getByTestId('email-input')).toHaveAttribute('type', 'email');
      expect(screen.getByTestId('password-input')).toHaveAttribute('type', 'password');
      expect(screen.getByTestId('number-input')).toHaveAttribute('type', 'number');
    });
  });
});