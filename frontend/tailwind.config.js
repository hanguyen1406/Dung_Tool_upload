/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        display: ['Syne', 'sans-serif'],
        mono:    ['JetBrains Mono', 'monospace'],
        body:    ['DM Sans', 'sans-serif'],
      },
      colors: {
        // Dark mode
        dark: {
          base:    '#0a0f1e',
          surface: '#0f172a',
          card:    '#131c32',
          border:  '#1e293b',
          hover:   '#1a2744',
        },
        // Light mode
        light: {
          base:    '#f0f4ff',
          surface: '#ffffff',
          card:    '#f8faff',
          border:  '#dbeafe',
          hover:   '#eff6ff',
        },
        // Brand blue
        blue: {
          50:  '#eff6ff',
          100: '#dbeafe',
          200: '#bfdbfe',
          300: '#93c5fd',
          400: '#60a5fa',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
          800: '#1e40af',
          900: '#1e3a8a',
        },
        accent: {
          green:  '#10b981',
          amber:  '#f59e0b',
          red:    '#ef4444',
          purple: '#8b5cf6',
          cyan:   '#06b6d4',
        },
      },
      animation: {
        'fade-up':     'fade-up 0.3s ease-out',
        'slide-in':    'slide-in 0.2s ease-out',
        'pulse-blue':  'pulse-blue 2s ease-in-out infinite',
        'grid-move':   'grid-move 20s linear infinite',
        'shimmer':     'shimmer 2s linear infinite',
      },
      keyframes: {
        'fade-up':    { from: { transform: 'translateY(8px)', opacity: 0 }, to: { transform: 'translateY(0)', opacity: 1 } },
        'slide-in':   { from: { transform: 'translateX(-8px)', opacity: 0 }, to: { transform: 'translateX(0)', opacity: 1 } },
        'pulse-blue': { '0%,100%': { opacity: 1 }, '50%': { opacity: 0.4 } },
        'shimmer':    { from: { backgroundPosition: '-200% 0' }, to: { backgroundPosition: '200% 0' } },
      },
      backdropBlur: { xs: '2px' },
    },
  },
  plugins: [],
}
