import { render } from '@testing-library/react';
import '@testing-library/jest-dom';
import RootLayout from '../layout';

// Mock Next.js font
jest.mock('next/font/google', () => ({
  Inter: () => ({
    className: 'inter-font-class'
  })
}));

// Mock Header and Footer components
jest.mock('@/components/layout/Header', () => {
  return function MockHeader() {
    return <header data-testid="header">Header</header>;
  };
});

jest.mock('@/components/layout/Footer', () => {
  return function MockFooter() {
    return <footer data-testid="footer">Footer</footer>;
  };
});

describe('RootLayout', () => {
  it('renders with correct structure', () => {
    const { container, getByTestId, getByText } = render(
      <RootLayout>
        <div>Test Content</div>
      </RootLayout>
    );

    // Check HTML structure
    const html = container.querySelector('html');
    expect(html).toHaveAttribute('lang', 'ja');

    // Check body has Inter font class
    const body = container.querySelector('body');
    expect(body).toHaveClass('inter-font-class');

    // Check main layout structure
    const app = container.querySelector('#app');
    expect(app).toHaveClass('min-h-screen', 'flex', 'flex-col');

    // Check Header is rendered
    expect(getByTestId('header')).toBeInTheDocument();

    // Check Footer is rendered
    expect(getByTestId('footer')).toBeInTheDocument();

    // Check main content area
    const main = container.querySelector('main');
    expect(main).toHaveClass('flex-1');
    expect(getByText('Test Content')).toBeInTheDocument();
  });

  it('renders children content correctly', () => {
    const testContent = (
      <div>
        <h1>Test Page</h1>
        <p>Test paragraph</p>
      </div>
    );

    const { getByText } = render(
      <RootLayout>{testContent}</RootLayout>
    );

    expect(getByText('Test Page')).toBeInTheDocument();
    expect(getByText('Test paragraph')).toBeInTheDocument();
  });

  it('has proper semantic structure', () => {
    const { container } = render(
      <RootLayout>
        <div>Content</div>
      </RootLayout>
    );

    // Check for semantic HTML elements
    expect(container.querySelector('html')).toBeInTheDocument();
    expect(container.querySelector('body')).toBeInTheDocument();
    expect(container.querySelector('main')).toBeInTheDocument();
  });
});