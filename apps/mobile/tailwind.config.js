/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{ts,tsx}'],
  presets: [require('nativewind/preset')],
  theme: {
    // 色・余白・文字の大きさは Figma の値を入れる。画面に色の値を直接書かない
    extend: {
      colors: {
        cream: '#FFF9F5',
        ink: '#191919',
      },
      fontSize: {
        title: '36px',
        subtitle: '24px',
        button: '32px',
      },
      fontFamily: {
        mincho: ['ZenOldMincho_400Regular', 'serif'],
        'mincho-bold': ['ZenOldMincho_700Bold', 'serif'],
      },
    },
  },
  plugins: [],
};
