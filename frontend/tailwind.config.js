/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#06121c",
        steel: "#0d2030",
        cyan: "#67e8f9",
        mint: "#6ee7b7",
        amber: "#fbbf24",
        coral: "#fb7185"
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(103, 232, 249, 0.12), 0 20px 60px rgba(6, 18, 28, 0.45)"
      },
      fontFamily: {
        sans: ["Segoe UI", "ui-sans-serif", "sans-serif"]
      }
    }
  },
  plugins: []
};

