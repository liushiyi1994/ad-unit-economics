import type { Metadata } from "next";
import "./globals.css";

const title = "Unit Economics Command Center";
const description =
  "A transparent growth intelligence workflow for paid-ad unit economics, recommendations, and verified actions.";
const siteUrl = "https://liushiyi1994.github.io/newsbreak-ad-unit-economics";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title,
  description,
  openGraph: {
    description,
    title,
    type: "website",
    url: siteUrl,
    images: [{ url: `${siteUrl}/og.png`, width: 1694, height: 960, alt: title }],
  },
  twitter: {
    card: "summary_large_image",
    title,
    description,
    images: [`${siteUrl}/og.png`],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
