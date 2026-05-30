import type { Metadata } from 'next';
import { Press_Start_2P, Exo_2 } from 'next/font/google';
import './globals.css';
import { Navbar } from '@/components/ui/Navbar';
import { BattleTransition } from '@/components/ui/BattleTransition';

const pressStart2P = Press_Start_2P({
  weight: '400',
  subsets: ['latin'],
  variable: '--font-pixel',
  display: 'swap',
});

const exo2 = Exo_2({
  subsets: ['latin'],
  variable: '--font-body',
  display: 'swap',
  weight: ['300', '400', '500', '600', '700', '800', '900'],
});

export const metadata: Metadata = {
  title: 'Pokémon Data Engine',
  description: 'Gym team generation, counter-picking, and battle prediction',
  icons: { icon: '/icon.svg' },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning className={`${pressStart2P.variable} ${exo2.variable}`}>
      <body suppressHydrationWarning style={{ display: 'flex', minHeight: '100dvh', background: 'var(--pk-bg)', color: 'var(--pk-text)', fontFamily: 'var(--font-body)' }}>
        {/* Global LCD/CRT scanline overlay */}
        <div className="global-scanlines" aria-hidden="true" />

        <a
          href="#main-content"
          style={{ position: 'absolute', left: '-9999px' }}
          className="focus:not-sr-only focus:left-2 focus:top-2 focus:z-50 focus:px-4 focus:py-2 focus:rounded"
        >
          Skip to main content
        </a>

        <Navbar />

        <main
          id="main-content"
          style={{ flex: 1, minWidth: 0, overflowX: 'hidden', position: 'relative', zIndex: 1 }}
        >
          <BattleTransition>{children}</BattleTransition>
        </main>
      </body>
    </html>
  );
}
