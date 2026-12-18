import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CommerceAI",
  description: "Intelligent e-commerce with AI shopping assistants",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-white text-neutral-900 antialiased">{children}</body>
    </html>
  );
}
