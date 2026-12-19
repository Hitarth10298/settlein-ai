import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SettleIn AI — A thoughtful start to your next chapter",
  description: "An agentic relocation planner that helps professionals organize their first days in a new city.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
