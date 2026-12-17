/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{ts,tsx}'],
  presets: [require('nativewind/preset')],
  theme: {
    // 色・余白・文字の大きさは Figma の値を入れる。画面に色の値を直接書かない
    extend: {
      // 色は src/theme/colors.js に置き、SVG からも同じ値を使う
      colors: require('./src/theme/colors'),
      fontSize: {
        title: '36px',
        subtitle: '24px',
        button: '32px',
        // 本文（Tips・お茶の情報一覧など）
        body: ['20px', '24px'],
        // 小さい補足（タイマーの STEEPING など）
        caption: '15px',
      },
      fontFamily: {
        mincho: ['ZenOldMincho_400Regular', 'serif'],
        'mincho-bold': ['ZenOldMincho_700Bold', 'serif'],
      },
    },
  },
  plugins: [],
};
