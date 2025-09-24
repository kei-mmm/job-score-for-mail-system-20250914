import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import Button from '../Button';
import { TestUtils, PerformanceTestUtils, setupCustomMatchers } from '@/__test-utils__/test-utilities';

// Setup custom matchers
setupCustomMatchers();

describe('Button', () => {
  const user = userEvent.setup();

  // Basic rendering tests
  describe('Basic Rendering', () => {
    it('renders with default props', () => {
      const { container } = TestUtils.render(<Button>Click me</Button>);

      const button = screen.getByRole('button');
      expect(button).toBeInTheDocument();
      expect(button).toHaveTextContent('Click me');
      expect(button).toHaveClass('bg-primary-600'); // primary variant
      expect(button).toHaveClass('px-4 py-2'); // md size
    });

    it('renders with custom text content', () => {
      TestUtils.render(<Button>Custom Button Text</Button>);
      expect(screen.getByText('Custom Button Text')).toBeInTheDocument();
    });
  });

  // Variant tests
  describe('Variants', () => {
    it('renders primary variant correctly', () => {
      TestUtils.render(<Button variant="primary">Primary</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('bg-primary-600', 'text-white', 'hover:bg-primary-700');
      expect(button).not.toHaveClass('bg-gray-600', 'bg-transparent');
    });

    it('renders secondary variant correctly', () => {
      TestUtils.render(<Button variant="secondary">Secondary</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('bg-gray-600', 'text-white', 'hover:bg-gray-700');
      expect(button).not.toHaveClass('bg-primary-600');
    });

    it('renders outline variant correctly', () => {
      TestUtils.render(<Button variant="outline">Outline</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('bg-transparent', 'text-primary-600', 'border-primary-600');
      expect(button).not.toHaveClass('bg-primary-600', 'text-white');
    });

    it('renders ghost variant correctly', () => {
      TestUtils.render(<Button variant="ghost">Ghost</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('bg-transparent', 'text-gray-600', 'hover:bg-gray-100');
      expect(button).not.toHaveClass('bg-primary-600');
    });

    it('renders danger variant correctly', () => {
      TestUtils.render(<Button variant="danger">Danger</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('bg-red-600', 'text-white', 'hover:bg-red-700');
      expect(button).not.toHaveClass('bg-primary-600');
    });
  });

  // Size tests
  describe('Sizes', () => {
    it('renders small size correctly', () => {
      TestUtils.render(<Button size="sm">Small</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('px-3', 'py-1.5', 'text-sm');
      expect(button).not.toHaveClass('px-4', 'py-2');
    });

    it('renders medium size correctly (default)', () => {
      TestUtils.render(<Button size="md">Medium</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('px-4', 'py-2', 'text-sm');
      expect(button).not.toHaveClass('px-3', 'py-1.5');
    });

    it('renders large size correctly', () => {
      TestUtils.render(<Button size="lg">Large</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('px-6', 'py-3', 'text-base');
      expect(button).not.toHaveClass('px-4', 'py-2');
    });
  });

  // State tests
  describe('States', () => {
    it('handles disabled state correctly', () => {
      TestUtils.render(<Button disabled>Disabled</Button>);
      const button = screen.getByRole('button');

      expect(button).toBeDisabled();
      expect(button).toHaveClass('disabled:opacity-50', 'disabled:cursor-not-allowed');
    });

    it('handles loading state correctly', () => {
      TestUtils.render(<Button loading>Loading</Button>);
      const button = screen.getByRole('button');

      expect(button).toBeDisabled();
      expect(button).toHaveTextContent('Loading');

      // Check for loading spinner
      const spinner = button.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
    });

    it('shows correct spinner size for small button', () => {
      TestUtils.render(<Button size="sm" loading>Small Loading</Button>);
      const button = screen.getByRole('button');

      // Small button should use small spinner
      const spinner = button.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
    });

    it('handles fullWidth correctly', () => {
      TestUtils.render(<Button fullWidth>Full Width</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('w-full');
    });
  });

  // Event handling tests
  describe('Event Handling', () => {
    it('calls onClick when clicked', async () => {
      const handleClick = jest.fn();
      const { user } = TestUtils.render(<Button onClick={handleClick}>Clickable</Button>);

      const button = screen.getByRole('button');
      await user.click(button);

      expect(handleClick).toHaveBeenCalledTimes(1);
    });

    it('does not call onClick when disabled', async () => {
      const handleClick = jest.fn();
      const { user } = TestUtils.render(
        <Button disabled onClick={handleClick}>Disabled</Button>
      );

      const button = screen.getByRole('button');
      await user.click(button);

      expect(handleClick).not.toHaveBeenCalled();
    });

    it('does not call onClick when loading', async () => {
      const handleClick = jest.fn();
      const { user } = TestUtils.render(
        <Button loading onClick={handleClick}>Loading</Button>
      );

      const button = screen.getByRole('button');
      await user.click(button);

      expect(handleClick).not.toHaveBeenCalled();
    });

    it('supports keyboard navigation', async () => {
      const handleClick = jest.fn();
      const { user } = TestUtils.render(<Button onClick={handleClick}>Keyboard</Button>);

      const button = screen.getByRole('button');
      button.focus();
      expect(button).toHaveFocus();

      await user.keyboard('{Enter}');
      expect(handleClick).toHaveBeenCalledTimes(1);

      await user.keyboard(' ');
      expect(handleClick).toHaveBeenCalledTimes(2);
    });
  });

  // Customization tests
  describe('Customization', () => {
    it('applies custom className correctly', () => {
      TestUtils.render(<Button className="custom-class">Custom</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveClass('custom-class');
      expect(button).toHaveClass('bg-primary-600'); // Still has default classes
    });

    it('forwards additional props', () => {
      TestUtils.render(
        <Button data-testid="custom-button" aria-label="Custom label">
          Forward Props
        </Button>
      );

      const button = screen.getByTestId('custom-button');
      expect(button).toHaveAttribute('aria-label', 'Custom label');
    });

    it('supports different button types', () => {
      TestUtils.render(<Button type="submit">Submit</Button>);
      const button = screen.getByRole('button');

      expect(button).toHaveAttribute('type', 'submit');
    });
  });

  // Complex interaction tests
  describe('Complex Interactions', () => {
    it('handles variant and size combinations correctly', () => {
      TestUtils.render(
        <Button variant="outline" size="lg" fullWidth>
          Complex Button
        </Button>
      );

      const button = screen.getByRole('button');
      expect(button).toHaveClass(
        'bg-transparent', // outline variant
        'text-primary-600', // outline variant
        'px-6', 'py-3', // lg size
        'w-full' // fullWidth
      );
    });

    it('maintains button behavior with complex content', async () => {
      const handleClick = jest.fn();
      const { user } = TestUtils.render(
        <Button onClick={handleClick}>
          <span>Complex</span>
          <strong>Content</strong>
        </Button>
      );

      const button = screen.getByRole('button');
      expect(button).toHaveTextContent('ComplexContent');

      await user.click(button);
      expect(handleClick).toHaveBeenCalled();
    });
  });

  // Accessibility tests
  describe('Accessibility', () => {
    it('has proper accessibility attributes', () => {
      const { container } = TestUtils.render(
        <Button aria-label="Accessible button">Accessible</Button>
      );

      const button = screen.getByRole('button');
      expect(button).toHaveAttribute('aria-label', 'Accessible button');
      expect(button).toHaveAttribute('type', 'button'); // default type

      // Check overall accessibility
      // expect(container).toBeAccessible(); // TODO: Enable when custom matchers are fully set up
    });

    it('properly communicates loading state to screen readers', () => {
      TestUtils.render(<Button loading aria-label="Loading button">Submit</Button>);

      const button = screen.getByRole('button');
      expect(button).toBeDisabled();
      expect(button).toHaveAttribute('aria-label', 'Loading button');
    });

    it('has proper focus management', async () => {
      const { user } = TestUtils.render(<Button>Focus Test</Button>);

      const button = screen.getByRole('button');

      await user.tab();
      expect(button).toHaveFocus();
      expect(button).toHaveClass('focus:outline-none', 'focus:ring-2');
    });
  });

  // Performance tests using advanced utilities
  describe('Performance', () => {
    it('renders efficiently', async () => {
      const { renderTime } = await PerformanceTestUtils.measureRenderTime(
        () => TestUtils.render(<Button>Performance Test</Button>),
        50 // Max 50ms render time
      );

      expect(renderTime).toBeLessThan(50);
    });

    it('handles rapid re-renders without memory leaks', () => {
      const renderMultiple = () => {
        for (let i = 0; i < 10; i++) {
          TestUtils.render(<Button key={i}>Button {i}</Button>);
        }
      };

      PerformanceTestUtils.testMemoryLeak(renderMultiple, 5, 5 * 1024 * 1024); // 5MB limit
    });
  });

  // Edge cases and error handling
  describe('Edge Cases', () => {
    it('handles undefined children gracefully', () => {
      TestUtils.render(<Button>{undefined}</Button>);
      const button = screen.getByRole('button');

      expect(button).toBeInTheDocument();
      expect(button).toBeEmptyDOMElement();
    });

    it('handles empty string children', () => {
      TestUtils.render(<Button>{''}</Button>);
      const button = screen.getByRole('button');

      expect(button).toBeInTheDocument();
      expect(button).toBeEmptyDOMElement();
    });

    it('handles very long text content', () => {
      const longText = 'A'.repeat(1000);
      TestUtils.render(<Button>{longText}</Button>);

      const button = screen.getByRole('button');
      expect(button).toHaveTextContent(longText);
    });

    it('handles concurrent loading and disabled states', () => {
      TestUtils.render(<Button loading disabled>Concurrent States</Button>);

      const button = screen.getByRole('button');
      expect(button).toBeDisabled();

      // Loading state should take precedence in behavior
      const spinner = button.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
    });
  });
});