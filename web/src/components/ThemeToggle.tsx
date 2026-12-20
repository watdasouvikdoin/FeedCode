import { useEffect, useState } from "react";
import { cx } from "./ui";

type Theme = "light" | "dark";
const KEY = "feedcode.theme";

function current(): Theme {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

/** Light bulb: lit (yellow) in the light theme, an empty outline in the dark theme. */
function Bulb({ lit }: { lit: boolean }) {
  return (
    <svg aria-hidden width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" strokeLinecap="round">
      <path d="M9 17.5h6M10 21h4M12 3a6.5 6.5 0 0 0-3.9 11.7c.6.5.9 1.1.9 1.8v1h6v-1c0-.7.3-1.3.9-1.8A6.5 6.5 0 0 0 12 3Z" fill={lit ? "#facc15" : "none"} />
    </svg>
  );
}

/** Switches between the light and dark themes and remembers the choice. Light is the default. */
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
      className={cx("label inline-flex items-center gap-1.5 underline-offset-4 hover:underline", className)}
    >
      <Bulb lit={theme === "light"} />
      {theme === "dark" ? "Light" : "Dark"}
    </button>
  );
}
