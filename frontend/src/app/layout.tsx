import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Eval Platform',
  description: 'Hybrid human + AI evaluation platform',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
