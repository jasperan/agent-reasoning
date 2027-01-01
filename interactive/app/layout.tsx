import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

const URL = "https://jasperan.github.io/agent-reasoning/";
const TITLE = "agent-reasoning: reasoning strategies for any Ollama model";
const DESCRIPTION =
  "Add a reasoning strategy to any Ollama model by changing its name. Point your app at the gateway, ask for qwen3.5:4b+consistency, and read how the answer was reached.";
const CARD = {
  url: `${URL}social-card.png`,
  width: 1280,
  height: 640,
  alt: "qwen3.5:4b+cot. Add a reasoning strategy to any Ollama model by changing its name.",
};

export const metadata: Metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: { canonical: URL },
  openGraph: {
    type: "website",
    url: URL,
    siteName: "agent-reasoning",
    title: TITLE,
    description: DESCRIPTION,
    images: [CARD],
  },
  twitter: { card: "summary_large_image", title: TITLE, description: DESCRIPTION, images: [CARD] },
};

export const viewport: Viewport = { themeColor: "#0e1013", colorScheme: "dark" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
