/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/**/*.{ts,tsx}'],
  presets: [require('nativewind/preset')],
  theme: {
    // 色・余白・文字の大きさは Figma の値を入れる。画面に色の値を直接書かない
    extend: {},
  },
  plugins: [],
};
