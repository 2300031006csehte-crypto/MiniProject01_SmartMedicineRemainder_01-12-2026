/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        pastel: {
          bg: '#F8F7FF',
          secondaryBg: '#EEF5FF',
          accent: '#A99BEA',
          secondaryAccent: '#A9C9F5',
          highlight: '#F5DDF0',
          text: '#26344A',
          card: '#FFFFFF',
        },
      },
      fontFamily: {
        sans: ['Nunito', 'Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        soft: '0 8px 28px rgba(38, 52, 74, 0.06)',
        card: '0 4px 18px rgba(169, 155, 234, 0.12)',
      },
    },
  },
  plugins: [],
};
