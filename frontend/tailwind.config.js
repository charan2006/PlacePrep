const token = (name) => `rgb(var(--${name}) / <alpha-value>)`

// Neutral utilities on existing forms and data views follow the Sunrise surfaces.
const neutrals = Object.fromEntries(Object.entries({
  50: 'surface', 100: 'soft', 200: 'line', 300: 'outline', 400: 'faint',
  500: 'muted', 600: 'muted', 700: 'ink', 800: 'ink', 900: 'ink',
}).map(([shade, name]) => [shade, token(name)]))

const signals = { green: 'success', red: 'danger', blue: 'info', yellow: 'warning', orange: 'warning', purple: 'accent' }
const tints = Object.fromEntries(Object.entries(signals).map(([hue, role]) => [hue,
  Object.fromEntries([[50, 6], [100, 12], [200, 24]].map(([shade, amount]) =>
    [shade, `color-mix(in srgb, rgb(var(--${role})) ${amount}%, rgb(var(--elevated)))`])),
]))
const signalText = Object.fromEntries(Object.entries(signals).map(([hue, role]) => [hue,
  Object.fromEntries([500, 600, 700, 800, 900].map(shade => [shade, token(role)])),
]))

/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: { relative: true, files: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'] },
  theme: {
    extend: {
      colors: {
        gray: neutrals,
        success: token('success'), warning: token('warning'), danger: token('danger'), info: token('info'),
        primary: {
          50: 'rgb(var(--primary-50) / <alpha-value>)',
          100: 'rgb(var(--primary-100) / <alpha-value>)',
          200: 'rgb(var(--primary-200) / <alpha-value>)',
          300: 'rgb(var(--primary-300) / <alpha-value>)',
          400: 'rgb(var(--primary-400) / <alpha-value>)',
          500: 'rgb(var(--primary-500) / <alpha-value>)',
          600: 'rgb(var(--primary-600) / <alpha-value>)',
          700: 'rgb(var(--primary-700) / <alpha-value>)',
          800: 'rgb(var(--primary-800) / <alpha-value>)',
          900: 'rgb(var(--primary-900) / <alpha-value>)',
        },
        surface: 'rgb(var(--surface) / <alpha-value>)',
        elevated: 'rgb(var(--elevated) / <alpha-value>)',
        soft: 'rgb(var(--soft) / <alpha-value>)',
        ink: 'rgb(var(--ink) / <alpha-value>)',
        muted: 'rgb(var(--muted) / <alpha-value>)',
        faint: 'rgb(var(--faint) / <alpha-value>)',
        line: 'rgb(var(--line) / <alpha-value>)',
        accent: 'rgb(var(--accent) / <alpha-value>)',
      },
      backgroundColor: { white: token('elevated'), ...tints },
      textColor: signalText,
      borderColor: tints,
      fontFamily: {
        sans: ['"Segoe UI"', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Inter', 'sans-serif'],
      },
      boxShadow: {
        soft: 'var(--shadow)',
        lift: 'var(--shadow-lg)',
        glow: 'var(--glow)',
      },
      borderRadius: {
        card: 'var(--radius)',
      },
      animation: {
        'fade-in': 'fadeIn 0.35s ease both',
        'fade-up': 'fadeUp 0.55s cubic-bezier(0.22,1,0.36,1) both',
        'slide-up': 'slideUp 0.35s ease-out',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4,0,0.6,1) infinite',
        float: 'float 4.5s ease-in-out infinite',
        'float-slow': 'floatSlow 12s ease-in-out infinite',
        shimmer: 'shimmer 1.4s ease infinite',
        'gradient-shift': 'gradientShift 6s ease infinite',
        'bounce-in': 'bounceIn 0.6s cubic-bezier(0.22,1,0.36,1) both',
        spin: 'spin 0.9s linear infinite',
      },
      keyframes: {
        fadeIn: { '0%': { opacity: '0' }, '100%': { opacity: '1' } },
        fadeUp: {
          '0%': { opacity: '0', transform: 'translateY(18px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideUp: {
          '0%': { transform: 'translateY(10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        float: {
          '0%,100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-12px)' },
        },
        floatSlow: {
          '0%,100%': { transform: 'translate(0,0) scale(1)' },
          '33%': { transform: 'translate(18px,-22px) scale(1.05)' },
          '66%': { transform: 'translate(-14px,12px) scale(0.97)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        gradientShift: {
          '0%,100%': { backgroundPosition: '0% 50%' },
          '50%': { backgroundPosition: '100% 50%' },
        },
        bounceIn: {
          '0%': { opacity: '0', transform: 'scale(0.3)' },
          '50%': { transform: 'scale(1.08)' },
          '70%': { transform: 'scale(0.92)' },
          '100%': { opacity: '1', transform: 'scale(1)' },
        },
        spin: { to: { transform: 'rotate(360deg)' } },
      },
    },
  },
  plugins: [],
}
