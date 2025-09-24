/**
 * Dropdown コンポーネントテスト - ドロップダウン機能の包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import Dropdown from '../Dropdown';

const mockOptions = [
  { value: 'option1', label: 'Option 1' },
  { value: 'option2', label: 'Option 2' },
  { value: 'option3', label: 'Option 3', disabled: true },
  { value: 'option4', label: 'Option 4' },
];

const mockOnChange = jest.fn();

describe('Dropdown', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Basic Rendering', () => {
    it('should render with placeholder when no value is selected', () => {
      render(
        <Dropdown
          options={mockOptions}
          placeholder="Select an option"
          onChange={mockOnChange}
        />
      );

      expect(screen.getByText('Select an option')).toBeInTheDocument();
    });

    it('should render with selected value', () => {
      render(
        <Dropdown
          options={mockOptions}
          value="option2"
          onChange={mockOnChange}
        />
      );

      expect(screen.getByText('Option 2')).toBeInTheDocument();
    });

    it('should render with default placeholder when none provided', () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      expect(screen.getByText('選択してください')).toBeInTheDocument();
    });

    it('should render chevron icon', () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const chevronIcon = screen.getByRole('button').querySelector('svg');
      expect(chevronIcon).toBeInTheDocument();
    });
  });

  describe('Dropdown Functionality', () => {
    it('should open dropdown when button is clicked', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      expect(screen.getByText('Option 1')).toBeInTheDocument();
      expect(screen.getByText('Option 2')).toBeInTheDocument();
      expect(screen.getByText('Option 3')).toBeInTheDocument();
      expect(screen.getByText('Option 4')).toBeInTheDocument();
    });

    it('should close dropdown when clicking outside', async () => {
      render(
        <div>
          <Dropdown
            options={mockOptions}
            onChange={mockOnChange}
          />
          <div data-testid="outside">Outside element</div>
        </div>
      );

      const button = screen.getByRole('button');
      await user.click(button);

      expect(screen.getByText('Option 1')).toBeInTheDocument();

      const outsideElement = screen.getByTestId('outside');
      await user.click(outsideElement);

      await waitFor(() => {
        expect(screen.queryByText('Option 1')).not.toBeInTheDocument();
      });
    });

    it('should select option and call onChange when option is clicked', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const option2 = screen.getByText('Option 2');
      await user.click(option2);

      expect(mockOnChange).toHaveBeenCalledWith('option2');
    });

    it('should close dropdown after option selection', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const option2 = screen.getByText('Option 2');
      await user.click(option2);

      await waitFor(() => {
        expect(screen.queryByText('Option 1')).not.toBeInTheDocument();
      });
    });

    it('should toggle dropdown when button is clicked multiple times', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');

      // Open
      await user.click(button);
      expect(screen.getByText('Option 1')).toBeInTheDocument();

      // Close
      await user.click(button);
      await waitFor(() => {
        expect(screen.queryByText('Option 1')).not.toBeInTheDocument();
      });

      // Open again
      await user.click(button);
      expect(screen.getByText('Option 1')).toBeInTheDocument();
    });
  });

  describe('Disabled State', () => {
    it('should not open dropdown when disabled', async () => {
      render(
        <Dropdown
          options={mockOptions}
          disabled={true}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      expect(screen.queryByText('Option 1')).not.toBeInTheDocument();
    });

    it('should apply disabled styling', () => {
      render(
        <Dropdown
          options={mockOptions}
          disabled={true}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      expect(button).toHaveClass('bg-gray-50', 'text-gray-500', 'cursor-not-allowed');
    });

    it('should not call onChange for disabled options', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const disabledOption = screen.getByText('Option 3');
      await user.click(disabledOption);

      expect(mockOnChange).not.toHaveBeenCalled();
    });

    it('should apply disabled styling to disabled options', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const disabledOption = screen.getByText('Option 3');
      expect(disabledOption).toHaveClass('text-gray-400', 'cursor-not-allowed');
    });
  });

  describe('Error State', () => {
    it('should apply error styling when error prop is true', () => {
      render(
        <Dropdown
          options={mockOptions}
          error={true}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      expect(button).toHaveClass('border-red-300');
    });

    it('should apply normal styling when error prop is false', () => {
      render(
        <Dropdown
          options={mockOptions}
          error={false}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      expect(button).toHaveClass('border-gray-300');
    });
  });

  describe('Custom Styling', () => {
    it('should apply custom className', () => {
      render(
        <Dropdown
          options={mockOptions}
          className="custom-class"
          onChange={mockOnChange}
        />
      );

      const container = screen.getByRole('button').closest('.custom-class');
      expect(container).toHaveClass('custom-class');
    });
  });

  describe('Selected Option Display', () => {
    it('should show checkmark for selected option', async () => {
      render(
        <Dropdown
          options={mockOptions}
          value="option2"
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const selectedOption = screen.getByText('Option 2');
      const checkmark = selectedOption.parentElement?.querySelector('svg');
      expect(checkmark).toBeInTheDocument();
    });

    it('should apply selected styling to active option', async () => {
      render(
        <Dropdown
          options={mockOptions}
          value="option2"
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const selectedOption = screen.getByText('Option 2');
      expect(selectedOption).toHaveClass('font-medium');
      expect(selectedOption.parentElement).toHaveClass('bg-primary-100', 'text-primary-900');
    });
  });

  describe('Chevron Animation', () => {
    it('should rotate chevron when dropdown is open', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      const chevron = button.querySelector('svg');

      // Initially should not be rotated
      expect(chevron).not.toHaveClass('rotate-180');

      await user.click(button);

      // Should be rotated when open
      expect(chevron).toHaveClass('rotate-180');
    });
  });

  describe('Keyboard Navigation', () => {
    it('should be keyboard accessible', async () => {
      render(
        <Dropdown
          options={mockOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      button.focus();

      expect(button).toHaveFocus();

      // Should open with Enter
      await user.keyboard('{Enter}');
      expect(screen.getByText('Option 1')).toBeInTheDocument();
    });
  });

  describe('Empty Options', () => {
    it('should handle empty options array', async () => {
      render(
        <Dropdown
          options={[]}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      // Dropdown should open but be empty
      const dropdownContainer = document.querySelector('.absolute.z-10');
      expect(dropdownContainer).toBeInTheDocument();
    });
  });

  describe('Value Types', () => {
    it('should handle string values', async () => {
      const stringOptions = [
        { value: 'string1', label: 'String 1' },
        { value: 'string2', label: 'String 2' },
      ];

      render(
        <Dropdown
          options={stringOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const option = screen.getByText('String 1');
      await user.click(option);

      expect(mockOnChange).toHaveBeenCalledWith('string1');
    });

    it('should handle number values', async () => {
      const numberOptions = [
        { value: 1, label: 'Number 1' },
        { value: 2, label: 'Number 2' },
      ];

      render(
        <Dropdown
          options={numberOptions}
          onChange={mockOnChange}
        />
      );

      const button = screen.getByRole('button');
      await user.click(button);

      const option = screen.getByText('Number 1');
      await user.click(option);

      expect(mockOnChange).toHaveBeenCalledWith(1);
    });
  });
});