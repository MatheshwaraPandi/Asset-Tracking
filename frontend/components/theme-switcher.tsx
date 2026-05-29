"use client";

import { useEffect, useState } from "react";

import {
  Laptop,
  Moon,
  Sun,
} from "lucide-react";

const STORAGE_KEY = "asset-rmm-theme";

export type ThemeOption =
  | "system"
  | "light"
  | "dark";

const options: Array<{
  value: ThemeOption;
  label: string;
  icon: typeof Sun;
}> = [
  {
    value: "system",
    label: "System",
    icon: Laptop,
  },
  {
    value: "light",
    label: "Light",
    icon: Sun,
  },
  {
    value: "dark",
    label: "Dark",
    icon: Moon,
  },
];

function getSystemTheme(): "light" | "dark" {
  return window.matchMedia(
    "(prefers-color-scheme: dark)"
  ).matches
    ? "dark"
    : "light";
}

function applyTheme(theme: ThemeOption) {
  const resolvedTheme =
    theme === "system"
      ? getSystemTheme()
      : theme;

  const root = document.documentElement;

  root.setAttribute(
    "data-theme",
    resolvedTheme
  );

  root.setAttribute(
    "data-theme-mode",
    theme
  );

  root.classList.toggle(
    "dark",
    resolvedTheme === "dark"
  );
}

export default function ThemeSwitcher() {
  const [mounted, setMounted] =
    useState(false);

  const [theme, setTheme] =
    useState<ThemeOption>("system");

  useEffect(() => {
    const savedTheme =
      (window.localStorage.getItem(
        STORAGE_KEY
      ) as ThemeOption | null) ||
      "system";

    setTheme(savedTheme);

    applyTheme(savedTheme);

    setMounted(true);
  }, []);

  useEffect(() => {
    if (!mounted) {
      return;
    }

    window.localStorage.setItem(
      STORAGE_KEY,
      theme
    );

    applyTheme(theme);
  }, [theme, mounted]);

  useEffect(() => {
    const mediaQuery = window.matchMedia(
      "(prefers-color-scheme: dark)"
    );

    const handleChange = () => {
      const storedTheme =
        (window.localStorage.getItem(
          STORAGE_KEY
        ) as ThemeOption | null) ||
        "system";

      if (storedTheme === "system") {
        applyTheme("system");
      }
    };

    mediaQuery.addEventListener(
      "change",
      handleChange
    );

    return () => {
      mediaQuery.removeEventListener(
        "change",
        handleChange
      );
    };
  }, []);

  if (!mounted) {
    return null;
  }

  return (
    <div
      suppressHydrationWarning
      className="
        rounded-full
        border
        p-1.5
        backdrop-blur-xl
      "
      style={{
        borderColor: "var(--border)",
        background: "var(--surface)",
        boxShadow:
          "0 18px 60px rgba(15,23,42,0.28)",
      }}
    >
      <div className="flex items-center gap-1">
        {options.map(
          ({
            value,
            label,
            icon: Icon,
          }) => {
            const active =
              theme === value;

            return (
              <button
                key={value}
                type="button"
                onClick={() =>
                  setTheme(value)
                }
                className="
                  flex
                  h-10
                  w-10
                  items-center
                  justify-center
                  rounded-full
                  transition-all
                  duration-200
                "
                style={
                  active
                    ? {
                        background:
                          "var(--button-active-bg)",
                        color:
                          "var(--button-active-text)",
                        boxShadow:
                          "0 2px 8px rgba(15,23,42,0.18)",
                        transform:
                          "scale(1.02)",
                      }
                    : {
                        color:
                          "var(--button-idle-text)",
                      }
                }
                aria-pressed={active}
                aria-label={`Switch to ${label.toLowerCase()} theme`}
                title={label}
              >
                <Icon size={18} />
              </button>
            );
          }
        )}
      </div>
    </div>
  );
}
