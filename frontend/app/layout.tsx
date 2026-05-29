import type { Metadata } from "next";

import { orgConfig } from "@/lib/org";
import ThemeSwitcher from "@/components/theme-switcher";

import "./globals.css";

export const metadata: Metadata = {
  title: `${orgConfig.name} | Asset Operations`,
  description:
    "Asset inventory, HR visibility, and repair tracking console",
};

const themeInitScript = `
(function () {
  try {
    const storageKey = "asset-rmm-theme";

    const storedTheme =
      localStorage.getItem(storageKey) || "system";

    const prefersDark =
      window.matchMedia(
        "(prefers-color-scheme: dark)"
      ).matches;

    const resolvedTheme =
      storedTheme === "system"
        ? (prefersDark ? "dark" : "light")
        : storedTheme;

    const root = document.documentElement;

    root.setAttribute(
      "data-theme",
      resolvedTheme
    );

    root.setAttribute(
      "data-theme-mode",
      storedTheme
    );

    if (resolvedTheme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  } catch (err) {
    console.error("Theme init failed", err);
  }
})();
`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className="h-full"
    >
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: themeInitScript,
          }}
        />
      </head>

      <body
        suppressHydrationWarning
        className="
          min-h-screen
          bg-[var(--background)]
          text-[var(--foreground)]
        "
      >
        <main className="min-h-screen">
          {children}
        </main>

        <div className="fixed bottom-5 left-5 z-[9999]">
          <ThemeSwitcher />
        </div>
      </body>
    </html>
  );
}
