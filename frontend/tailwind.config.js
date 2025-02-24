/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
      './app/**/*.{js,ts,jsx,tsx,mdx}',
      './components/**/*.{js,ts,jsx,tsx,mdx}',
    ],
    theme: {
      extend: {
        colors: {
          'custom-black': '#000000',
          'custom-gray': '#1A1A1A',
          'custom-dark-gray': '#2D2D2A',
          'custom-light-gray': '#A0A0A0',
        },
        fontFamily: {
          sans: ['Arial', 'sans-serif'],
          serif: ['Times New Roman', 'serif'],
        },
        borderRadius: {
          '3xl': '1.5rem',
        },
      },
    },
    plugins: [],
  }