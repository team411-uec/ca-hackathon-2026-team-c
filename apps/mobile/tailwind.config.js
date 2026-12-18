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
        // シートの見出し（保存容器の選択など）
        lead: '26px',
        // 選択肢（保存容器など）
        option: '22px',
        // 大きな数値（残りの割合の 60% など）
        display: '48px',
        // スライダーの目盛り（0%・100%）
        note: '18px',
        // 数値の表示（在庫情報の残り杯数など）
        stat: '30px',
        // 一覧の項目名（登録方法など）
        heading: '28px',
        // 一覧の番号（登録方法の 01 など）
        numeral: '42px',
        // 本文（Tips・お茶の情報一覧など）
        body: ['20px', '24px'],
        // 小さい補足（タイマーの STEEPING など）
        caption: '15px',
        // 小さなラベル（気分を選ぶのステップ数・選んだ気分）
        tag: '14px',
        // 写真の下の見出し（候補の選択の「撮影写真」）
        label: '17px',
        // カメラの映像の上の文字・タイマーの円の中の茶葉名。色の guide と名前が重ならないようにする
        overlay: '21px',
        // 蒸らし時間の大きな数字（Figma の 03:00）
        clock: ['96px', '124px'],
        // 抽出タイマーの残り時間（Figma の蒸らしタイマー画面）
        countdown: ['80px', '96px'],
      },
      fontFamily: {
        mincho: ['ZenOldMincho_400Regular', 'serif'],
        'mincho-bold': ['ZenOldMincho_700Bold', 'serif'],
      },
    },
  },
  plugins: [],
};
