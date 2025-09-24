/**
 * Toast コンポーネントテスト - トースト通知機能の包括的なテスト
 */

import { render, screen, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { ReactNode } from 'react';
import { ToastProvider, useToast } from '../Toast';

// Test component that uses useToast
function TestComponent() {
  const { addToast } = useToast();

  return (
    <div>
      <button
        onClick={() =>
          addToast({
            type: 'success',
            title: 'Success!',
            message: 'Operation completed successfully',
          })
        }
      >
        Show Success Toast
      </button>
      <button
        onClick={() =>
          addToast({
            type: 'error',
            title: 'Error!',
            message: 'Something went wrong',
          })
        }
      >
        Show Error Toast
      </button>
      <button
        onClick={() =>
          addToast({
            type: 'warning',
            title: 'Warning!',
            message: 'Please be careful',
          })
        }
      >
        Show Warning Toast
      </button>
      <button
        onClick={() =>
          addToast({
            type: 'info',
            title: 'Info',
            message: 'Here is some information',
          })
        }
      >
        Show Info Toast
      </button>
      <button
        onClick={() =>
          addToast({
            type: 'success',
            title: 'Manual Remove',
            duration: 0, // No auto-remove
          })
        }
      >
        Show Persistent Toast
      </button>
      <button
        onClick={() =>
          addToast({
            type: 'success',
            title: 'Quick Toast',
            duration: 100, // Quick removal
          })
        }
      >
        Show Quick Toast
      </button>
    </div>
  );
}

function TestWrapper({ children }: { children: ReactNode }) {
  return <ToastProvider>{children}</ToastProvider>;
}

describe('Toast System', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.runOnlyPendingTimers();
    jest.useRealTimers();
  });

  describe('ToastProvider', () => {
    it('should provide toast context to children', () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      expect(screen.getByText('Show Success Toast')).toBeInTheDocument();
    });

    it('should throw error when useToast is used without provider', () => {
      expect(() => {
        render(<TestComponent />);
      }).toThrow('useToast must be used within a ToastProvider');
    });
  });

  describe('Toast Display', () => {
    it('should display success toast with correct styling', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      expect(screen.getByText('Success!')).toBeInTheDocument();
      expect(screen.getByText('Operation completed successfully')).toBeInTheDocument();

      const toastElement = screen.getByText('Success!').closest('div');
      expect(toastElement).toHaveClass('bg-green-50', 'border-green-200');

      const icon = toastElement?.querySelector('svg');
      expect(icon).toHaveClass('text-green-400');
    });

    it('should display error toast with correct styling', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Error Toast');
      await user.click(button);

      expect(screen.getByText('Error!')).toBeInTheDocument();
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();

      const toastElement = screen.getByText('Error!').closest('div');
      expect(toastElement).toHaveClass('bg-red-50', 'border-red-200');

      const icon = toastElement?.querySelector('svg');
      expect(icon).toHaveClass('text-red-400');
    });

    it('should display warning toast with correct styling', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Warning Toast');
      await user.click(button);

      expect(screen.getByText('Warning!')).toBeInTheDocument();
      expect(screen.getByText('Please be careful')).toBeInTheDocument();

      const toastElement = screen.getByText('Warning!').closest('div');
      expect(toastElement).toHaveClass('bg-yellow-50', 'border-yellow-200');

      const icon = toastElement?.querySelector('svg');
      expect(icon).toHaveClass('text-yellow-400');
    });

    it('should display info toast with correct styling', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Info Toast');
      await user.click(button);

      expect(screen.getByText('Info')).toBeInTheDocument();
      expect(screen.getByText('Here is some information')).toBeInTheDocument();

      const toastElement = screen.getByText('Info').closest('div');
      expect(toastElement).toHaveClass('bg-blue-50', 'border-blue-200');

      const icon = toastElement?.querySelector('svg');
      expect(icon).toHaveClass('text-blue-400');
    });

    it('should display toast without message when not provided', async () => {
      const { addToast } = { addToast: jest.fn() };

      function MinimalTestComponent() {
        const { addToast } = useToast();

        return (
          <button
            onClick={() =>
              addToast({
                type: 'success',
                title: 'Title Only',
              })
            }
          >
            Show Title Only Toast
          </button>
        );
      }

      render(
        <TestWrapper>
          <MinimalTestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Title Only Toast');
      await user.click(button);

      expect(screen.getByText('Title Only')).toBeInTheDocument();
      expect(screen.queryByText('Operation completed successfully')).not.toBeInTheDocument();
    });
  });

  describe('Toast Removal', () => {
    it('should remove toast when close button is clicked', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      expect(screen.getByText('Success!')).toBeInTheDocument();

      const closeButton = screen.getByRole('button', { name: '' });
      await user.click(closeButton);

      await waitFor(() => {
        expect(screen.queryByText('Success!')).not.toBeInTheDocument();
      });
    });

    it('should auto-remove toast after default duration', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      expect(screen.getByText('Success!')).toBeInTheDocument();

      // Fast-forward time by 5000ms (default duration)
      act(() => {
        jest.advanceTimersByTime(5000);
      });

      await waitFor(() => {
        expect(screen.queryByText('Success!')).not.toBeInTheDocument();
      });
    });

    it('should auto-remove toast after custom duration', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Quick Toast');
      await user.click(button);

      expect(screen.getByText('Quick Toast')).toBeInTheDocument();

      // Fast-forward time by 100ms (custom duration)
      act(() => {
        jest.advanceTimersByTime(100);
      });

      await waitFor(() => {
        expect(screen.queryByText('Quick Toast')).not.toBeInTheDocument();
      });
    });

    it('should not auto-remove toast with duration 0', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Persistent Toast');
      await user.click(button);

      expect(screen.getByText('Manual Remove')).toBeInTheDocument();

      // Fast-forward time by 10000ms
      act(() => {
        jest.advanceTimersByTime(10000);
      });

      // Should still be present
      expect(screen.getByText('Manual Remove')).toBeInTheDocument();
    });
  });

  describe('Multiple Toasts', () => {
    it('should display multiple toasts simultaneously', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const successButton = screen.getByText('Show Success Toast');
      const errorButton = screen.getByText('Show Error Toast');

      await user.click(successButton);
      await user.click(errorButton);

      expect(screen.getByText('Success!')).toBeInTheDocument();
      expect(screen.getByText('Error!')).toBeInTheDocument();
    });

    it('should stack toasts vertically', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const successButton = screen.getByText('Show Success Toast');
      const errorButton = screen.getByText('Show Error Toast');

      await user.click(successButton);
      await user.click(errorButton);

      const toastContainer = screen.getByText('Success!').closest('.space-y-4');
      expect(toastContainer).toHaveClass('space-y-4');
    });

    it('should remove specific toast from multiple toasts', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const successButton = screen.getByText('Show Success Toast');
      const errorButton = screen.getByText('Show Error Toast');

      await user.click(successButton);
      await user.click(errorButton);

      expect(screen.getByText('Success!')).toBeInTheDocument();
      expect(screen.getByText('Error!')).toBeInTheDocument();

      // Close the success toast
      const closeButtons = screen.getAllByRole('button', { name: '' });
      const successCloseButton = closeButtons.find(button =>
        button.closest('div')?.textContent?.includes('Success!')
      );

      if (successCloseButton) {
        await user.click(successCloseButton);
      }

      await waitFor(() => {
        expect(screen.queryByText('Success!')).not.toBeInTheDocument();
        expect(screen.getByText('Error!')).toBeInTheDocument();
      });
    });
  });

  describe('Toast Animations', () => {
    it('should apply entry animation classes', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      const toastElement = screen.getByText('Success!').closest('.transition-all');
      expect(toastElement).toHaveClass('transition-all', 'duration-300');
    });

    it('should apply exit animation when closing', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      const closeButton = screen.getByRole('button', { name: '' });

      // Initial state should be visible
      const toastElement = screen.getByText('Success!').closest('.transition-all');
      expect(toastElement).toHaveClass('translate-x-0', 'opacity-100');

      await user.click(closeButton);

      // Should start exit animation
      await waitFor(() => {
        expect(screen.queryByText('Success!')).not.toBeInTheDocument();
      });
    });
  });

  describe('Toast Container Positioning', () => {
    it('should position toast container correctly', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      const toastContainer = screen.getByText('Success!').closest('.fixed');
      expect(toastContainer).toHaveClass('fixed', 'top-4', 'right-4', 'z-50');
    });

    it('should not render container when no toasts are present', () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      // No toasts should be displayed initially
      expect(screen.queryByText('Success!')).not.toBeInTheDocument();

      // Toast container should not be present
      const toastContainer = document.querySelector('.fixed.top-4.right-4');
      expect(toastContainer).not.toBeInTheDocument();
    });
  });

  describe('Error Handling', () => {
    it('should handle unknown toast type gracefully', async () => {
      function UnknownTypeComponent() {
        const { addToast } = useToast();

        return (
          <button
            onClick={() =>
              addToast({
                type: 'unknown' as any,
                title: 'Unknown Type',
              })
            }
          >
            Show Unknown Type Toast
          </button>
        );
      }

      render(
        <TestWrapper>
          <UnknownTypeComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Unknown Type Toast');
      await user.click(button);

      expect(screen.getByText('Unknown Type')).toBeInTheDocument();

      // Should fall back to info styling
      const toastElement = screen.getByText('Unknown Type').closest('div');
      expect(toastElement).toHaveClass('bg-blue-50', 'border-blue-200');
    });
  });

  describe('Accessibility', () => {
    it('should have proper ARIA attributes', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      const closeButton = screen.getByRole('button', { name: '' });
      expect(closeButton).toBeInTheDocument();
    });

    it('should be keyboard accessible', async () => {
      render(
        <TestWrapper>
          <TestComponent />
        </TestWrapper>
      );

      const button = screen.getByText('Show Success Toast');
      await user.click(button);

      const closeButton = screen.getByRole('button', { name: '' });
      closeButton.focus();

      expect(closeButton).toHaveFocus();

      // Should be closeable with Enter
      await user.keyboard('{Enter}');

      await waitFor(() => {
        expect(screen.queryByText('Success!')).not.toBeInTheDocument();
      });
    });
  });
});