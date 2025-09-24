import type { Metadata, Viewport } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import Header from '@/components/layout/Header';
import Footer from '@/components/layout/Footer';
import { AuthProvider } from '@/hooks/useAuth';
import { ToastProvider } from '@/components/common/Toast';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3000'),
  title: 'Job Matching System',
  description: 'バイト求人マッチングシステム',
  keywords: ['求人', 'バイト', 'アルバイト', 'マッチング'],
  authors: [{ name: 'Job Matching Team' }],
  creator: 'Job Matching System',
  publisher: 'Job Matching System',
  robots: {
    index: true,
    follow: true,
  },
  openGraph: {
    type: 'website',
    locale: 'ja_JP',
    url: 'https://job-matching-system.com',
    title: 'Job Matching System',
    description: 'バイト求人マッチングシステム',
    siteName: 'Job Matching System',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Job Matching System',
    description: 'バイト求人マッチングシステム',
  },
};

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body className={inter.className}>
        <ToastProvider>
          <AuthProvider>
            <div id="app" className="min-h-screen flex flex-col">
              <Header />
              <main className="flex-1">
                {children}
              </main>
              <Footer />
            </div>
          </AuthProvider>
        </ToastProvider>
      </body>
    </html>
  );
}