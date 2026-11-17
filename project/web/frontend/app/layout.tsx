import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import { TooltipProvider } from "@/components/ui/tooltip";
import "./globals.css";

// Plus Jakarta Sans (Tokotype, Indonesia; SIL Open Font License) — dibuat untuk identitas kota Jakarta.
const fontUtama = Plus_Jakarta_Sans({
  variable: "--font-utama",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Oelas · Dari ulasan ke aksi",
  description:
    "Ubah ulasan Google Maps usaha Anda menjadi urutan aksi perbaikan yang sesuai dengan biaya dan tenaga Anda.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="id" className={`${fontUtama.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col font-sans">
        {/* delay 80ms = nilai tooltip transitions.dev; label berikutnya dalam grup langsung muncul (pola WarmTooltip) */}
        <TooltipProvider delay={80}>{children}</TooltipProvider>
      </body>
    </html>
  );
}
