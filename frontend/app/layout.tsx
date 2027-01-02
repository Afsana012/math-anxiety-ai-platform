import type { Metadata } from "next";
import SiteHeader from "@/components/SiteHeader";
import "./globals.css";

export const metadata: Metadata = {
  title: "Math Anxiety Platform — Diagnose & Overcome Math Anxiety (Class 8–12)",
  description:
    "AI-powered platform to diagnose and overcome math anxiety and deficiency for STEM success (Class 8-12).",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <SiteHeader />
        <main>{children}</main>
        <footer className="footer">
          <p style={{ margin: "0 0 6px" }}>
            An AI-Powered Platform to Diagnose and Overcome Math Anxiety and Deficiency for STEM Success — Team4Ever, UIU.
          </p>
          <p style={{ margin: 0 }}>
            Educational screening only — this platform does not provide a clinical diagnosis.
          </p>
        </footer>
      </body>
    </html>
  );
}
