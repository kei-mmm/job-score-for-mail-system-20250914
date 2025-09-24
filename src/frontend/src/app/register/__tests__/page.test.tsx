import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import RegisterPage from '../page';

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

// Mock RegisterForm component
jest.mock('@/components/auth/RegisterForm', () => {
  return function MockRegisterForm() {
    return <div data-testid="register-form">Register Form</div>;
  };
});

describe('RegisterPage', () => {
  it('renders register page with correct structure', () => {
    render(<RegisterPage />);

    // Check header with logo and title
    expect(screen.getByText('Job Matching System')).toBeInTheDocument();

    // Check benefits section
    expect(screen.getByText('登録すると利用できる機能')).toBeInTheDocument();
    expect(screen.getByText('AIによるパーソナライズされた求人推薦')).toBeInTheDocument();
    expect(screen.getByText('応募履歴の管理')).toBeInTheDocument();
    expect(screen.getByText('お気に入り求人の保存')).toBeInTheDocument();
    expect(screen.getByText('新着求人の通知')).toBeInTheDocument();

    // Check RegisterForm is rendered
    expect(screen.getByTestId('register-form')).toBeInTheDocument();

    // Check additional information
    expect(screen.getByText('登録は無料です。いつでも退会できます。')).toBeInTheDocument();

    // Check security note
    expect(screen.getByText('セキュリティについて:')).toBeInTheDocument();
    expect(screen.getByText(/お客様の個人情報は暗号化されて保護されます/)).toBeInTheDocument();

    // Check navigation link
    expect(screen.getByText('ホームに戻る')).toBeInTheDocument();

    // Check footer links
    expect(screen.getByText('© 2024 Job Matching System. All rights reserved.')).toBeInTheDocument();
  });

  it('has correct link attributes', () => {
    render(<RegisterPage />);

    // Check logo link
    const logoLink = screen.getByText('Job Matching System').closest('a');
    expect(logoLink).toHaveAttribute('href', '/');

    // Check home link
    const homeLink = screen.getByText('ホームに戻る');
    expect(homeLink.closest('a')).toHaveAttribute('href', '/');

    // Check privacy policy links
    const privacyLinks = screen.getAllByText('プライバシーポリシー');
    privacyLinks.forEach(link => {
      expect(link.closest('a')).toHaveAttribute('href', '/privacy');
    });

    // Check footer links
    const termsLink = screen.getByText('利用規約');
    expect(termsLink.closest('a')).toHaveAttribute('href', '/terms');

    const contactLink = screen.getByText('お問い合わせ');
    expect(contactLink.closest('a')).toHaveAttribute('href', '/contact');
  });

  it('displays all registration benefits', () => {
    render(<RegisterPage />);

    const benefits = [
      'AIによるパーソナライズされた求人推薦',
      '応募履歴の管理',
      'お気に入り求人の保存',
      '新着求人の通知'
    ];

    benefits.forEach(benefit => {
      expect(screen.getByText(benefit)).toBeInTheDocument();
    });
  });

  it('has proper page styling and layout', () => {
    const { container } = render(<RegisterPage />);

    // Check main container classes
    const mainDiv = container.firstChild as HTMLElement;
    expect(mainDiv).toHaveClass('min-h-screen', 'bg-gray-50', 'flex', 'flex-col', 'justify-center', 'py-12');

    // Check benefits section styling
    const benefitsSection = screen.getByText('登録すると利用できる機能').closest('div');
    expect(benefitsSection).toHaveClass('bg-white', 'shadow-sm', 'rounded-lg', 'p-6', 'mb-6');

    // Check security note styling
    const securityNote = container.querySelector('.bg-blue-50');
    expect(securityNote).toHaveClass('bg-blue-50', 'border', 'border-blue-200', 'rounded-md', 'p-4');
  });

  it('renders security information with proper styling', () => {
    const { container } = render(<RegisterPage />);

    // Check security section exists
    const securitySection = screen.getByText(/お客様の個人情報は暗号化されて保護されます/).closest('.bg-blue-50');
    expect(securitySection).toBeInTheDocument();

    // Check SVG icon is present in security section
    const securityIcon = securitySection?.querySelector('svg');
    expect(securityIcon).toBeInTheDocument();
    expect(securityIcon).toHaveClass('h-5', 'w-5', 'text-blue-400');
  });

  it('has accessible structure', () => {
    render(<RegisterPage />);

    // Check heading structure
    const mainHeading = screen.getByText('登録すると利用できる機能');
    expect(mainHeading).toBeInTheDocument();

    // Check all links are accessible
    const links = screen.getAllByRole('link');
    expect(links.length).toBeGreaterThan(0);

    // Check list structure for benefits
    const benefitsList = screen.getByText('AIによるパーソナライズされた求人推薦').closest('ul');
    expect(benefitsList).toBeInTheDocument();
  });

  it('renders logo with correct styling', () => {
    const { container } = render(<RegisterPage />);

    // Check SVG icon is present
    const icon = container.querySelector('svg');
    expect(icon).toBeInTheDocument();
    expect(icon).toHaveClass('h-8', 'w-8', 'text-primary-600');
  });
});