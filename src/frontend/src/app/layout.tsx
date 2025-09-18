import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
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
  viewport: {
    width: 'device-width',
    initialScale: 1,
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body className={inter.className}>
        <div id="app">
          {children}
        </div>
      </body>
    </html>
  );
}