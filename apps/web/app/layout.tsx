import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "Barkod Arama", description: "ERP öncelikli barkod arama" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="tr"><body>{children}</body></html>;
}
