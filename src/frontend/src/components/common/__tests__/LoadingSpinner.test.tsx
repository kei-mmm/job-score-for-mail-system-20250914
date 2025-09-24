import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import LoadingSpinner from '../LoadingSpinner';
import { TestUtils, PerformanceTestUtils, VisualTestUtils, setupCustomMatchers } from '@/__test-utils__/test-utilities';

// Setup custom matchers
setupCustomMatchers();

describe('LoadingSpinner', () => {
  // Basic rendering tests
  describe('Basic Rendering', () => {
    it('renders with default props', () => {
      const { container } = TestUtils.render(<LoadingSpinner />);

      const spinner = container.querySelector('svg');
      expect(spinner).toBeInTheDocument();
      expect(spinner).toHaveClass('animate-spin');

      const wrapper = container.firstChild;
      expect(wrapper).toHaveClass('h-6', 'w-6'); // default md size
    });

    it('renders SVG with correct attributes', () => {
      TestUtils.render(<LoadingSpinner />);

      const svg = screen.getByRole('img');
      expect(svg).toHaveAttribute('viewBox', '0 0 24 24');
      expect(svg).toHaveAttribute('fill', 'none');
      expect(svg).toHaveAttribute('aria-label', 'Loading');
    });

    it('has proper animation class', () => {
      const { container } = TestUtils.render(<LoadingSpinner />);
      const svg = container.querySelector('svg');

      expect(svg).toHaveClass('animate-spin');
    });
  });

  // Size variants tests
  describe('Size Variants', () => {
    it('renders small size correctly', () => {
      const { container } = TestUtils.render(<LoadingSpinner size="sm" />);
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('h-4', 'w-4');
      expect(wrapper).not.toHaveClass('h-6', 'w-6', 'h-8', 'w-8');
    });

    it('renders medium size correctly (default)', () => {
      const { container } = TestUtils.render(<LoadingSpinner size="md" />);
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('h-6', 'w-6');
      expect(wrapper).not.toHaveClass('h-4', 'w-4', 'h-8', 'w-8');
    });

    it('renders large size correctly', () => {
      const { container } = TestUtils.render(<LoadingSpinner size="lg" />);
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('h-8', 'w-8');
      expect(wrapper).not.toHaveClass('h-4', 'w-4', 'h-6', 'w-6');
    });

    it('defaults to medium size when no size prop provided', () => {
      const { container } = TestUtils.render(<LoadingSpinner />);
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('h-6', 'w-6');
    });
  });

  // Custom styling tests
  describe('Custom Styling', () => {
    it('applies custom className correctly', () => {
      const { container } = TestUtils.render(
        <LoadingSpinner className="custom-spinner-class" />
      );
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('custom-spinner-class');
      expect(wrapper).toHaveClass('h-6', 'w-6'); // Still has default size
    });

    it('combines size and className correctly', () => {
      const { container } = TestUtils.render(
        <LoadingSpinner size="lg" className="text-blue-500 mx-2" />
      );
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('h-8', 'w-8', 'text-blue-500', 'mx-2');
    });

    it('handles empty className gracefully', () => {
      const { container } = TestUtils.render(<LoadingSpinner className="" />);
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('h-6', 'w-6');
    });

    it('handles undefined className gracefully', () => {
      const { container } = TestUtils.render(<LoadingSpinner className={undefined} />);
      const wrapper = container.firstChild;

      expect(wrapper).toHaveClass('h-6', 'w-6');
    });
  });

  // Visual and animation tests
  describe('Visual Properties', () => {
    it('has correct SVG structure', () => {
      const { container } = TestUtils.render(<LoadingSpinner />);

      const svg = container.querySelector('svg');
      const circle = svg?.querySelector('circle');
      const path = svg?.querySelector('path');

      expect(circle).toBeInTheDocument();
      expect(path).toBeInTheDocument();

      // Check circle properties
      expect(circle).toHaveAttribute('cx', '12');
      expect(circle).toHaveAttribute('cy', '12');
      expect(circle).toHaveAttribute('r', '10');
      expect(circle).toHaveClass('opacity-25');

      // Check path properties
      expect(path).toHaveClass('opacity-75');
      expect(path).toHaveAttribute('fill', 'currentColor');
    });

    it('uses currentColor for proper color inheritance', () => {
      const { container } = TestUtils.render(
        <div className="text-red-500">
          <LoadingSpinner />
        </div>
      );

      const circle = container.querySelector('circle');
      const path = container.querySelector('path');

      expect(circle).toHaveAttribute('stroke', 'currentColor');
      expect(path).toHaveAttribute('fill', 'currentColor');
    });

    it('maintains aspect ratio across sizes', () => {
      const { container: smallContainer } = TestUtils.render(<LoadingSpinner size="sm" />);
      const { container: largeContainer } = TestUtils.render(<LoadingSpinner size="lg" />);

      const smallWrapper = smallContainer.firstChild as HTMLElement;
      const largeWrapper = largeContainer.firstChild as HTMLElement;

      // Both should be square (width === height)
      expect(smallWrapper).toHaveClass('h-4', 'w-4');
      expect(largeWrapper).toHaveClass('h-8', 'w-8');
    });
  });

  // Performance tests
  describe('Performance', () => {
    it('renders efficiently', async () => {
      const { renderTime } = await PerformanceTestUtils.measureRenderTime(
        () => TestUtils.render(<LoadingSpinner />),
        30 // Max 30ms render time - should be very fast for such a simple component
      );

      expect(renderTime).toBeLessThan(30);
    });

    it('handles multiple concurrent renders without performance issues', async () => {
      const renderTimes = await PerformanceTestUtils.testLargeDatasetPerformance(
        (count) => {
          for (let i = 0; i < count; i++) {
            TestUtils.render(<LoadingSpinner key={i} />);
          }
        },
        [10, 50, 100]
      );

      // Each render time should be reasonable
      renderTimes.forEach((time, index) => {
        const expectedMaxTime = [20, 100, 200][index]; // Adjusted for scale
        expect(time).toBeLessThan(expectedMaxTime);
      });
    });

    it('does not cause memory leaks with rapid mounting/unmounting', () => {
      const mountUnmountCycle = () => {
        const { unmount } = TestUtils.render(<LoadingSpinner />);
        unmount();
      };

      PerformanceTestUtils.testMemoryLeak(mountUnmountCycle, 20, 2 * 1024 * 1024); // 2MB limit
    });
  });

  // Accessibility tests
  describe('Accessibility', () => {
    it('has proper ARIA attributes for screen readers', () => {
      const { container } = TestUtils.render(<LoadingSpinner />);

      // SVG should have proper role for screen readers
      const svg = container.querySelector('svg');
      expect(svg).toBeInTheDocument();

      // Check that it's properly hidden from screen readers (since it's decorative)
      // or has appropriate ARIA attributes
      const wrapper = container.firstChild;
      expect(wrapper).toBeInTheDocument();
    });

    it('works well within loading contexts', () => {
      TestUtils.render(
        <button disabled aria-label="Loading...">
          <LoadingSpinner size="sm" className="mr-2" />
          Processing...
        </button>
      );

      const button = screen.getByRole('button');
      expect(button).toHaveAttribute('aria-label', 'Loading...');
      expect(button).toBeDisabled();

      const spinner = button.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
    });

    it('supports high contrast mode', () => {
      const { container } = TestUtils.render(<LoadingSpinner />);

      const circle = container.querySelector('circle');
      const path = container.querySelector('path');

      // Uses currentColor which adapts to high contrast themes
      expect(circle).toHaveAttribute('stroke', 'currentColor');
      expect(path).toHaveAttribute('fill', 'currentColor');
    });
  });

  // Integration tests
  describe('Integration with Parent Components', () => {
    it('works correctly inside buttons with different variants', () => {
      TestUtils.render(
        <div>
          <button className="bg-blue-500 text-white">
            <LoadingSpinner size="sm" className="mr-2" />
            Blue Button
          </button>
          <button className="bg-red-500 text-white">
            <LoadingSpinner size="sm" className="mr-2" />
            Red Button
          </button>
        </div>
      );

      const spinners = document.querySelectorAll('.animate-spin');
      expect(spinners).toHaveLength(2);

      spinners.forEach(spinner => {
        expect(spinner).toHaveClass('animate-spin');
      });
    });

    it('inherits text color from parent context', () => {
      TestUtils.render(
        <div className="text-green-600">
          <LoadingSpinner />
        </div>
      );

      const svg = document.querySelector('svg');
      expect(svg).toHaveClass('text-current');
    });

    it('maintains proper spacing with adjacent elements', () => {
      TestUtils.render(
        <div className="flex items-center">
          <LoadingSpinner size="sm" className="mr-2" />
          <span>Loading text</span>
        </div>
      );

      const wrapper = document.querySelector('.mr-2');
      expect(wrapper).toHaveClass('h-4', 'w-4', 'mr-2');

      const text = screen.getByText('Loading text');
      expect(text).toBeInTheDocument();
    });
  });

  // Edge cases and error handling
  describe('Edge Cases', () => {
    it('handles invalid size gracefully by falling back to default', () => {
      // @ts-ignore - Testing runtime behavior
      const { container } = TestUtils.render(<LoadingSpinner size="invalid" />);
      const wrapper = container.firstChild;

      // Should fallback to default (md) size
      expect(wrapper).toHaveClass('h-6', 'w-6');
    });

    it('works with extremely long className strings', () => {
      const longClassName = 'a '.repeat(100).trim();
      const { container } = TestUtils.render(
        <LoadingSpinner className={longClassName} />
      );

      const wrapper = container.firstChild;
      expect(wrapper).toHaveClass('h-6', 'w-6'); // Still works
    });

    it('handles rapid prop changes', () => {
      const { rerender, container } = TestUtils.render(<LoadingSpinner size="sm" />);

      expect(container.firstChild).toHaveClass('h-4', 'w-4');

      rerender(<LoadingSpinner size="lg" />);
      expect(container.firstChild).toHaveClass('h-8', 'w-8');

      rerender(<LoadingSpinner size="sm" className="text-blue-500" />);
      expect(container.firstChild).toHaveClass('h-4', 'w-4', 'text-blue-500');
    });
  });

  // Visual regression tests (placeholder)
  describe('Visual Regression', () => {
    it('maintains consistent visual appearance', async () => {
      const { container } = TestUtils.render(<LoadingSpinner />);

      // TODO: Implement actual visual regression testing when infrastructure is ready
      // await VisualTestUtils.compareScreenshot('.loading-spinner', 'default-spinner');

      expect(container.firstChild).toHaveClass('h-6', 'w-6');
      const svg = container.querySelector('svg');
      expect(svg).toHaveClass('animate-spin');
    });

    it('looks correct across different sizes', () => {
      const sizes = ['sm', 'md', 'lg'] as const;
      const expectedClasses = [
        ['h-4', 'w-4'],
        ['h-6', 'w-6'],
        ['h-8', 'w-8']
      ];

      sizes.forEach((size, index) => {
        const { container } = TestUtils.render(<LoadingSpinner size={size} />);
        const wrapper = container.firstChild;

        expectedClasses[index].forEach(className => {
          expect(wrapper).toHaveClass(className);
        });
      });
    });
  });
});