import type { Metadata } from "next";
import { Saira } from "next/font/google";
import "./globals.css";
import { cn } from "@/lib/utils";
import { RightSidebar } from "@/components/layout/RightSidebar";

const saira = Saira({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-sans",
});

export const metadata: Metadata = {
  title: "Quantlab.ai",
  description: "Smart Algorithmic Trading Simulation",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={cn("h-full", "antialiased", saira.variable, "font-sans")}
    >
      <body className="min-h-screen flex flex-row bg-canvas text-ink">
        {/* left: page content */}
        <div className="min-w-0 flex-1 flex flex-col">{children}</div>
        {/* right: persistent rail */}
        <RightSidebar />
      </body>
    </html>
  );
}
