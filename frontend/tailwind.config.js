/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        railway: {
          darkest: '#070b12',
          base: '#0b111e',
          surface: '#111a2e',
          card: '#16223b',
          border: '#20304f',
          muted: '#334155',
          amber: '#f59e0b',
          amberGlow: '#d97706',
          orange: '#ea580c',
          emerald: '#10b981',
          rose: '#ef4444',
          sky: '#0284c7',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      }
    },
  },
  plugins: [],
}
