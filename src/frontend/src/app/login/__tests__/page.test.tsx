import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import LoginPage from '../page';

// Mock Next.js Link
jest.mock('next/link', () => {
  return function MockLink({ children, href, ...props }: any) {
    return (
      <a href={href} {...props}>
        {children}
      </a>
    );
  };
});

// Mock LoginForm component
jest.mock('@/components/auth/LoginForm', () => {
  return function MockLoginForm() {
    return <div data-testid="login-form">Login Form</div>;
  };
});

describe('LoginPage', () => {
  it('renders login page with correct structure', () => {
    render(<LoginPage />);

    // Check header with logo and title
    expect(screen.getByText('Job Matching System')).toBeInTheDocument();

    // Check LoginForm is rendered
    expect(screen.getByTestId('login-form')).toBeInTheDocument();

    // Check navigation links
    expect(screen.getByText('ホームに戻る')).toBeInTheDocument();
    expect(screen.getByText('ログインでお困りの方はこちら')).toBeInTheDocument();

    // Check footer links
    expect(screen.getByText('利用規約')).toBeInTheDocument();
    expect(screen.getByText('プライバシーポリシー')).toBeInTheDocument();
    expect(screen.getByText('お問い合わせ')).toBeInTheDocument();

    // Check copyright
    expect(screen.getByText('© 2024 Job Matching System. All rights reserved.')).toBeInTheDocument();
  });

  it('has correct link attributes', () => {
    render(<LoginPage />);

    // Check home link
    const homeLink = screen.getByText('ホームに戻る');
    expect(homeLink.closest('a')).toHaveAttribute('href', '/');

    // Check help link
    const helpLink = screen.getByText('ログインでお困りの方はこちら');
    expect(helpLink.closest('a')).toHaveAttribute('href', '/help');

    // Check footer links
    const termsLink = screen.getByText('利用規約');
    expect(termsLink.closest('a')).toHaveAttribute('href', '/terms');

    const privacyLink = screen.getByText('プライバシーポリシー');
    expect(privacyLink.closest('a')).toHaveAttribute('href', '/privacy');

    const contactLink = screen.getByText('お問い合わせ');
    expect(contactLink.closest('a')).toHaveAttribute('href', '/contact');
  });

  it('has proper page styling and layout', () => {
    const { container } = render(<LoginPage />);

    // Check main container classes
    const mainDiv = container.firstChild as HTMLElement;
    expect(mainDiv).toHaveClass('min-h-screen', 'bg-gray-50', 'flex', 'flex-col', 'justify-center');

    // Check responsive container
    const responsiveContainer = container.querySelector('.sm\\:mx-auto');
    expect(responsiveContainer).toHaveClass('sm:mx-auto', 'sm:w-full', 'sm:max-w-md');
  });

  it('renders logo with correct styling', () => {
    const { container } = render(<LoginPage />);

    // Check SVG icon is present
    const icon = container.querySelector('svg');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveClass('h-8', 'w-8', 'text-primary-600');
  });

  it('has accessible structure', () => {
    render(<LoginPage />);

    // Check that all links are properly accessible
    const links = screen.getAllByRole('link');
    expect(links.length).toBeGreaterThan(0);

    // Ensure no heading structure issues
    const logoLink = screen.getByText('Job Matching System').closest('a');
    expect(logoLink).toBeInTheDocument();
  });
});