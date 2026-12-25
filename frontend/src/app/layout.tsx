import type { Metadata } from "next";
import type { ReactNode } from "react";

import "./globals.css";
import "./premium.css";

export const metadata: Metadata = {
  title: "AutoStack Library",
  description: "Smart library management system",
  icons: { icon: "/logo.jpg" },
};

const FONTS =
  "https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@500;600&display=swap";

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <link rel="stylesheet" href={FONTS} />
      </head>
      <body>{children}</body>
    </html>
  );
}
