/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        industrial: {
          900: '#0b1120',
          800: '#111827',
          700: '#1e293b',
          600: '#334155',
          amber: '#f59e0b',
          danger: '#ef4444',
          success: '#10b981',
          cyan: '#06b6d4',
          blue: '#3b82f6'
        }
      }
    },
  },
  plugins: [],
}

