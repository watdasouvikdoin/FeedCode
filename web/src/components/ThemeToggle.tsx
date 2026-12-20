import { useEffect, useState } from "react";
import { cx } from "./ui";

type Theme = "light" | "dark";
const KEY = "feedcode.theme";

function current(): Theme {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

/** Switches between the light and dark themes and remembers the choice. */
export function ThemeToggle({ className }: { className?: string }) {
  const [theme, setTheme] = useState<Theme>(current);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  const next: Theme = theme === "dark" ? "light" : "dark";
  return (
    <button
      type="button"
      onClick={() => {
        setTheme(next);
        try {
          localStorage.setItem(KEY, next);
        } catch {
          /* private mode: the choice lasts for this visit only */
        }
      }}
      aria-label={`Switch to ${next} theme`}
      title={`Switch to ${next} theme`}
      className={cx("label underline-offset-4 hover:underline", className)}
    >
      {theme === "dark" ? "Light" : "Dark"}
    </button>
  );
}
