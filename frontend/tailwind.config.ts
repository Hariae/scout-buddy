/**
 * Pattern: Tailwind CSS configuration with minimal custom theme
 * Why: Users spend most of their time reading and copying job text, so we keep
 *      the palette neutral, spacing generous, and font sizes legible. We avoid
 *      heavy colour customisation so the design stays out of the way.
 * Reference: https://tailwindcss.com/docs/configuration
 */

import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      /* A simple neutral colour ramp for text and borders */
      colors: {
        neutral: {
          50: "#fafafa",
          100: "#f5f5f5",
          200: "#e5e5e5",
          300: "#d4d4d4",
          400: "#a3a3a3",
          500: "#737373",
          600: "#525252",
          700: "#404040",
          800: "#262626",
          900: "#171717",
        },
        /* Brand accent — a calm blue that signals interactivity without
           shouting. Only used for links and primary action buttons. */
        brand: {
          DEFAULT: "#2563eb",
          light: "#3b82f6",
          dark: "#1d4ed8",
        },
      },
      /* Comfortable reading line-length */
      maxWidth: {
        prose: "68ch",
        feed: "56rem",
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "sans-serif",
        ],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
