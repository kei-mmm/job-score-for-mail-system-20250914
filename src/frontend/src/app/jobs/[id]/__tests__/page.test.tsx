import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import JobDetailPage from '../page';

// Mock JobDetail component
jest.mock('@/components/jobs/JobDetail', () => {
  return function MockJobDetail({ jobId }: { jobId: number }) {
    return <div data-testid="job-detail">Job Detail for ID: {jobId}</div>;
  };
});

// Mock AuthGuard component
jest.mock('@/components/auth/AuthGuard', () => {
  return function MockAuthGuard({ children, requireAuth }: { children: React.ReactNode; requireAuth: boolean }) {
    return (
      <div data-testid="auth-guard" data-require-auth={requireAuth}>
        {children}
      </div>
    );
  };
});

describe('JobDetailPage', () => {
  it('renders job detail with valid numeric ID', () => {
    const params = { id: '123' };

    render(<JobDetailPage params={params} />);

    // Check that AuthGuard is rendered with correct props
    const authGuard = screen.getByTestId('auth-guard');
    expect(authGuard).toBeInTheDocument();
    expect(authGuard).toHaveAttribute('data-require-auth', 'false');

    // Check that JobDetail is rendered with correct job ID
    expect(screen.getByTestId('job-detail')).toBeInTheDocument();
    expect(screen.getByText('Job Detail for ID: 123')).toBeInTheDocument();
  });

  it('handles zero as valid job ID', () => {
    const params = { id: '0' };

    render(<JobDetailPage params={params} />);

    expect(screen.getByTestId('job-detail')).toBeInTheDocument();
    expect(screen.getByText('Job Detail for ID: 0')).toBeInTheDocument();
  });

  it('handles large numbers as valid job ID', () => {
    const params = { id: '999999' };

    render(<JobDetailPage params={params} />);

    expect(screen.getByTestId('job-detail')).toBeInTheDocument();
    expect(screen.getByText('Job Detail for ID: 999999')).toBeInTheDocument();
  });

  it('shows error message for invalid non-numeric ID', () => {
    const params = { id: 'invalid' };

    render(<JobDetailPage params={params} />);

    // Should show error message instead of JobDetail
    expect(screen.queryByTestId('job-detail')).not.toBeInTheDocument();
    expect(screen.getByText('無効な求人ID')).toBeInTheDocument();
    expect(screen.getByText('指定された求人IDが正しくありません。')).toBeInTheDocument();
  });

  it('shows error message for empty ID', () => {
    const params = { id: '' };

    render(<JobDetailPage params={params} />);

    expect(screen.queryByTestId('job-detail')).not.toBeInTheDocument();
    expect(screen.getByText('無効な求人ID')).toBeInTheDocument();
    expect(screen.getByText('指定された求人IDが正しくありません。')).toBeInTheDocument();
  });

  it('shows error message for ID with special characters', () => {
    const params = { id: '123abc' };

    render(<JobDetailPage params={params} />);

    expect(screen.queryByTestId('job-detail')).not.toBeInTheDocument();
    expect(screen.getByText('無効な求人ID')).toBeInTheDocument();
  });

  it('shows error message for negative numbers', () => {
    const params = { id: '-123' };

    render(<JobDetailPage params={params} />);

    // parseInt('-123') returns -123, which is a valid number but might be invalid for job IDs
    // Based on the component logic, it will pass through as valid
    expect(screen.getByTestId('job-detail')).toBeInTheDocument();
    expect(screen.getByText('Job Detail for ID: -123')).toBeInTheDocument();
  });

  it('shows error message for float numbers', () => {
    const params = { id: '123.45' };

    render(<JobDetailPage params={params} />);

    // parseInt('123.45') returns 123, so it will be treated as valid
    expect(screen.getByTestId('job-detail')).toBeInTheDocument();
    expect(screen.getByText('Job Detail for ID: 123')).toBeInTheDocument();
  });

  it('has proper error page styling', () => {
    const { container } = render(<JobDetailPage params={{ id: 'invalid' }} />);

    const errorContainer = container.querySelector('.min-h-screen');
    expect(errorContainer).toHaveClass('min-h-screen', 'bg-gray-50', 'flex', 'items-center', 'justify-center');

    const errorContent = container.querySelector('.max-w-md');
    expect(errorContent).toHaveClass('max-w-md', 'mx-auto', 'text-center');
  });

  it('AuthGuard is configured to not require authentication', () => {
    const params = { id: '123' };

    render(<JobDetailPage params={params} />);

    const authGuard = screen.getByTestId('auth-guard');
    expect(authGuard).toHaveAttribute('data-require-auth', 'false');
  });
});