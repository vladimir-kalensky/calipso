import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Calipso — Corporate AI Platform",
  description: "Individual and collaborative AI workspace with RAG, multi-LLM, and custom skills",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
