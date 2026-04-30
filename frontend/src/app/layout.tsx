import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({
  subsets: ["latin"],
  display: 'swap',
  variable: '--font-inter',
});

export const metadata: Metadata = {
  title: "Stoicism | AI-Powered Financial Research",
  description: "Enterprise-grade platform for financial research and data analysis. Get comprehensive stock analysis, sentiment insights, and AI-powered recommendations.",
  keywords: ["financial analysis", "stock research", "AI trading", "sentiment analysis", "market data"],
  authors: [{ name: "Stoicism" }],
  openGraph: {
    title: "Stoicism",
    description: "AI-Powered Financial Research & Analysis Platform",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={inter.variable} suppressHydrationWarning>
      <body className={`${inter.className} antialiased bg-slate-950 text-white`} suppressHydrationWarning>
        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  );
}
