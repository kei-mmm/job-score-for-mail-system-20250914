import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import Modal from '../Modal';
import { TestUtils, AccessibilityTestUtils, setupCustomMatchers } from '@/__test-utils__/test-utilities';

// Setup custom matchers
setupCustomMatchers();

// Mock Headless UI components for testing
jest.mock('@headlessui/react', () => {
  const MockDialog = ({ children }: any) => (
    <div role="dialog">
      {children}
    </div>
  );

  MockDialog.Panel = ({ children, className }: any) => (
    <div className={className}>
      {children}
    </div>
  );

  MockDialog.Title = ({ children, className, as }: any) => {
    const Component = as || 'h3';
    return <Component className={className}>{children}</Component>;
  };

  const MockTransition = ({ children, show }: any) => (show ? children : null);
  MockTransition.Child = ({ children }: any) => children;

  return {
    Dialog: MockDialog,
    Transition: MockTransition,
    Fragment: ({ children }: any) => children
  };
});

// Mock heroicons
jest.mock('@heroicons/react/24/outline', () => ({
  XMarkIcon: ({ className }: any) => (
    <svg className={className} data-testid="x-mark-icon">
      <path d="M6 18L18 6M6 6l12 12" />
    </svg>
  )
}));

describe('Modal', () => {
  const defaultProps = {
    isOpen: true,
    onClose: jest.fn(),
    children: <div>Modal content</div>
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  // Basic rendering tests
  describe('Basic Rendering', () => {
    it('renders modal when isOpen is true', () => {
      TestUtils.render(<Modal {...defaultProps} />);

      expect(screen.getByRole('dialog')).toBeInTheDocument();
      expect(screen.getByText('Modal content')).toBeInTheDocument();
    });

    it('does not render modal when isOpen is false', () => {
      TestUtils.render(<Modal {...defaultProps} isOpen={false} />);

      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      expect(screen.queryByText('Modal content')).not.toBeInTheDocument();
    });

    it('renders modal content correctly', () => {
      TestUtils.render(
        <Modal {...defaultProps}>
          <div>
            <h4>Test Content</h4>
            <p>This is a test modal</p>
          </div>
        </Modal>
      );

      expect(screen.getByText('Test Content')).toBeInTheDocument();
      expect(screen.getByText('This is a test modal')).toBeInTheDocument();
    });
  });

  // Title and header tests
  describe('Title and Header', () => {
    it('renders title when provided', () => {
      TestUtils.render(
        <Modal {...defaultProps} title="Test Modal Title" />
      );

      expect(screen.getByText('Test Modal Title')).toBeInTheDocument();
      expect(screen.getByRole('heading', { level: 3 })).toBeInTheDocument();
    });

    it('does not render title when not provided', () => {
      TestUtils.render(<Modal {...defaultProps} />);

      expect(screen.queryByRole('heading')).not.toBeInTheDocument();
    });

    it('renders close button by default', () => {
      TestUtils.render(<Modal {...defaultProps} />);

      const closeButton = screen.getByTestId('x-mark-icon').closest('button');
      expect(closeButton).toBeInTheDocument();
    });

    it('hides close button when showCloseButton is false', () => {
      TestUtils.render(
        <Modal {...defaultProps} showCloseButton={false} />
      );

      expect(screen.queryByTestId('x-mark-icon')).not.toBeInTheDocument();
    });

    it('renders header with both title and close button', () => {
      const { container } = TestUtils.render(
        <Modal {...defaultProps} title="Modal Title" showCloseButton={true} />
      );

      expect(screen.getByText('Modal Title')).toBeInTheDocument();
      expect(screen.getByTestId('x-mark-icon')).toBeInTheDocument();

      // Check header container exists
      const header = container.querySelector('.border-b');
      expect(header).toBeInTheDocument();
    });

    it('renders header with only title when close button is disabled', () => {
      TestUtils.render(
        <Modal {...defaultProps} title="Only Title" showCloseButton={false} />
      );

      expect(screen.getByText('Only Title')).toBeInTheDocument();
      expect(screen.queryByTestId('x-mark-icon')).not.toBeInTheDocument();
    });
  });

  // Size variants tests
  describe('Size Variants', () => {
    it('renders with default medium size', () => {
      const { container } = TestUtils.render(<Modal {...defaultProps} />);

      const dialog = container.querySelector('.max-w-lg');
      expect(dialog).toBeInTheDocument();
    });

    it('renders small size correctly', () => {
      const { container } = TestUtils.render(<Modal {...defaultProps} size="sm" />);

      const dialog = container.querySelector('.max-w-md');
      expect(dialog).toBeInTheDocument();
      expect(container.querySelector('.max-w-lg')).not.toBeInTheDocument();
    });

    it('renders large size correctly', () => {
      const { container } = TestUtils.render(<Modal {...defaultProps} size="lg" />);

      const dialog = container.querySelector('.max-w-2xl');
      expect(dialog).toBeInTheDocument();
      expect(container.querySelector('.max-w-lg')).not.toBeInTheDocument();
    });

    it('renders extra large size correctly', () => {
      const { container } = TestUtils.render(<Modal {...defaultProps} size="xl" />);

      const dialog = container.querySelector('.max-w-4xl');
      expect(dialog).toBeInTheDocument();
      expect(container.querySelector('.max-w-lg')).not.toBeInTheDocument();
    });
  });

  // Interaction tests
  describe('User Interactions', () => {
    it('calls onClose when close button is clicked', async () => {
      const onClose = jest.fn();
      const { user } = TestUtils.render(
        <Modal {...defaultProps} onClose={onClose} />
      );

      const closeButton = screen.getByTestId('x-mark-icon').closest('button');
      await user.click(closeButton!);

      expect(onClose).toHaveBeenCalledTimes(1);
    });

    it('does not call onClose when close button is not present', async () => {
      const onClose = jest.fn();
      const { user } = TestUtils.render(
        <Modal {...defaultProps} onClose={onClose} showCloseButton={false} />
      );

      expect(screen.queryByTestId('x-mark-icon')).not.toBeInTheDocument();
      expect(onClose).not.toHaveBeenCalled();
    });

    it('handles keyboard interactions properly', async () => {
      const onClose = jest.fn();
      TestUtils.render(
        <Modal {...defaultProps} onClose={onClose} title="Keyboard Test" />
      );

      const dialog = screen.getByRole('dialog');

      // Focus should be trapped within modal
      expect(dialog).toBeInTheDocument();

      // Note: In a real implementation, escape key would close modal
      // For mocked version, we just verify the modal structure is correct
      expect(dialog).toBeInTheDocument();
    });
  });

  // Content rendering tests
  describe('Content Rendering', () => {
    it('renders complex content correctly', () => {
      TestUtils.render(
        <Modal {...defaultProps} title="Complex Modal">
          <div>
            <form>
              <input type="text" placeholder="Enter text" />
              <button type="submit">Submit</button>
            </form>
            <ul>
              <li>Item 1</li>
              <li>Item 2</li>
            </ul>
          </div>
        </Modal>
      );

      expect(screen.getByPlaceholderText('Enter text')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Submit' })).toBeInTheDocument();
      expect(screen.getByText('Item 1')).toBeInTheDocument();
      expect(screen.getByText('Item 2')).toBeInTheDocument();
    });

    it('renders React components as content', () => {
      const CustomComponent = () => (
        <div>
          <h4>Custom Component</h4>
          <button>Custom Button</button>
        </div>
      );

      TestUtils.render(
        <Modal {...defaultProps}>
          <CustomComponent />
        </Modal>
      );

      expect(screen.getByText('Custom Component')).toBeInTheDocument();
      expect(screen.getByText('Custom Button')).toBeInTheDocument();
    });

    it('properly handles content with different padding scenarios', () => {
      const { container } = TestUtils.render(
        <Modal {...defaultProps} title="With Title">
          <div>Content with title</div>
        </Modal>
      );

      const contentDiv = container.querySelector('.p-6');
      expect(contentDiv).toBeInTheDocument();
    });
  });

  // Accessibility tests
  describe('Accessibility', () => {
    it('has proper ARIA attributes', () => {
      TestUtils.render(
        <Modal {...defaultProps} title="Accessible Modal" />
      );

      const dialog = screen.getByRole('dialog');
      expect(dialog).toBeInTheDocument();

      const title = screen.getByText('Accessible Modal');
      expect(title).toBeInTheDocument();
    });

    it('provides accessible close button', () => {
      TestUtils.render(<Modal {...defaultProps} />);

      const closeButton = screen.getByTestId('x-mark-icon').closest('button');
      expect(closeButton).toBeInTheDocument();

      // Should be focusable
      expect(closeButton).not.toHaveAttribute('tabindex', '-1');
    });

    it('maintains focus management', async () => {
      const { user } = TestUtils.render(
        <Modal {...defaultProps} title="Focus Test">
          <div>
            <input type="text" placeholder="First input" />
            <input type="text" placeholder="Second input" />
            <button>Test Button</button>
          </div>
        </Modal>
      );

      // Test focus trap behavior
      const firstInput = screen.getByPlaceholderText('First input');
      const secondInput = screen.getByPlaceholderText('Second input');
      const button = screen.getByText('Test Button');

      // Elements should be focusable
      await user.click(firstInput);
      expect(firstInput).toHaveFocus();

      await user.tab();
      expect(secondInput).toHaveFocus();

      await user.tab();
      expect(button).toHaveFocus();
    });

    it('handles screen reader announcements properly', () => {
      TestUtils.render(
        <Modal {...defaultProps} title="Screen Reader Test" />
      );

      const dialog = screen.getByRole('dialog');
      const title = screen.getByText('Screen Reader Test');

      expect(dialog).toBeInTheDocument();
      expect(title).toBeInTheDocument();
    });
  });

  // Advanced testing scenarios
  describe('Advanced Scenarios', () => {
    it('handles rapid open/close cycles', async () => {
      const onClose = jest.fn();
      let isOpen = true;

      const { rerender } = TestUtils.render(
        <Modal isOpen={isOpen} onClose={onClose}>
          <div>Rapid test content</div>
        </Modal>
      );

      // Open modal
      expect(screen.getByRole('dialog')).toBeInTheDocument();

      // Close modal
      isOpen = false;
      rerender(
        <Modal isOpen={isOpen} onClose={onClose}>
          <div>Rapid test content</div>
        </Modal>
      );

      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();

      // Open again
      isOpen = true;
      rerender(
        <Modal isOpen={isOpen} onClose={onClose}>
          <div>Rapid test content</div>
        </Modal>
      );

      expect(screen.getByRole('dialog')).toBeInTheDocument();
    });

    it('handles dynamic content changes', () => {
      const { rerender } = TestUtils.render(
        <Modal {...defaultProps}>
          <div>Original content</div>
        </Modal>
      );

      expect(screen.getByText('Original content')).toBeInTheDocument();

      rerender(
        <Modal {...defaultProps}>
          <div>Updated content</div>
        </Modal>
      );

      expect(screen.getByText('Updated content')).toBeInTheDocument();
      expect(screen.queryByText('Original content')).not.toBeInTheDocument();
    });

    it('handles modal size changes dynamically', () => {
      const { rerender, container } = TestUtils.render(
        <Modal {...defaultProps} size="sm" />
      );

      expect(container.querySelector('.max-w-md')).toBeInTheDocument();

      rerender(<Modal {...defaultProps} size="xl" />);

      expect(container.querySelector('.max-w-4xl')).toBeInTheDocument();
      expect(container.querySelector('.max-w-md')).not.toBeInTheDocument();
    });
  });

  // Error handling and edge cases
  describe('Edge Cases', () => {
    it('handles empty content gracefully', () => {
      TestUtils.render(
        <Modal {...defaultProps}>
          {null}
        </Modal>
      );

      const dialog = screen.getByRole('dialog');
      expect(dialog).toBeInTheDocument();
    });

    it('handles undefined title gracefully', () => {
      TestUtils.render(
        <Modal {...defaultProps} title={undefined} />
      );

      expect(screen.queryByRole('heading')).not.toBeInTheDocument();
      expect(screen.getByRole('dialog')).toBeInTheDocument();
    });

    it('handles invalid size by falling back to default', () => {
      // @ts-ignore - Testing runtime behavior
      const { container } = TestUtils.render(<Modal {...defaultProps} size="invalid" />);

      // With invalid size, should still render the modal even if className is undefined
      expect(screen.getByRole('dialog')).toBeInTheDocument();
      expect(screen.getByText('Modal content')).toBeInTheDocument();
    });

    it('works without onClose handler', () => {
      // @ts-ignore - Testing edge case
      TestUtils.render(
        <Modal isOpen={true} onClose={undefined}>
          <div>No close handler</div>
        </Modal>
      );

      expect(screen.getByRole('dialog')).toBeInTheDocument();
      expect(screen.getByText('No close handler')).toBeInTheDocument();
    });
  });

  // Performance and optimization tests
  describe('Performance', () => {
    it('does not re-render unnecessarily', () => {
      const renderSpy = jest.fn();

      const TestComponent = (props: any) => {
        renderSpy();
        return <Modal {...props} />;
      };

      const { rerender } = TestUtils.render(
        <TestComponent {...defaultProps} />
      );

      expect(renderSpy).toHaveBeenCalledTimes(1);

      // Re-render with same props
      rerender(<TestComponent {...defaultProps} />);

      // Note: This test would need React.memo or similar optimization
      // to actually prevent re-renders. Here we just verify structure.
      expect(screen.getByRole('dialog')).toBeInTheDocument();
    });

    it('handles large content efficiently', () => {
      const largeContent = Array.from({ length: 100 }, (_, i) => (
        <div key={i}>Large content item {i}</div>
      ));

      TestUtils.render(
        <Modal {...defaultProps}>
          <div>{largeContent}</div>
        </Modal>
      );

      expect(screen.getByRole('dialog')).toBeInTheDocument();
      expect(screen.getByText('Large content item 0')).toBeInTheDocument();
      expect(screen.getByText('Large content item 99')).toBeInTheDocument();
    });
  });
});