/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#101828',
        brand: {
          50: '#eef4ff',
          100: '#dce8ff',
          500: '#4f6df5',
          600: '#3e5ae0',
          700: '#3347bd',
        },
        safety: {
          50: '#f0fdf7',
          500: '#14b8a6',
          600: '#0f9488',
        },
      },
      boxShadow: {
        panel: '0 20px 50px rgba(16, 24, 40, 0.07)',
        glow: '0 16px 40px rgba(79, 109, 245, 0.2)',
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
