// 色の正本。tailwind.config.js のテーマと、className を使えない所（SVG の fill など）の両方で使う
/** @type {const} */
module.exports = {
  cream: '#FFF9F5',
  ink: '#191919',
  // 矢印ボタンの面と影（Figma の Arrow shadow）
  paper: '#FFF7F1',
  shade: '#00000040',
  // シートの後ろを暗くする幕（Figma の保存容器の選択。黒の 36%）
  scrim: '#0000005C',
  // 色の付いた面の上の白い文字
  white: '#FFFFFF',
  // 区切り線・タイマーの円の下地・増減ボタンの枠（Figma の 操作の区切り）
  line: '#D4CCC4',
  // 補足の文字（登録方法の番号・説明など。Figma の新規茶葉追加画面）
  muted: '#6B5E54',
  // 一覧の区切り線（Figma の 区切り。ink の 48%）
  divider: '#1919197A',
  // スライダーの線の下地・選んでいない形状の下線（Figma の スライダー全体）
  track: '#E0D9CF',
  // カメラの映像の下地と、その上の撮影ガイド・文字（Figma のカメラ撮影画面）
  viewfinder: '#3B3836',
  guide: '#FCF7F0',
  // 入力欄・選択肢の区切り線（Figma の保存容器の選択）
  rule: '#A6998C',
  // 劣化注意のスタンプ（Figma の 落ち着いた赤茶の印章）
  rust: '#6E4029',
  // 在庫一覧で残り杯数を直接補正するボタンの枠と文字
  stockControl: '#946E4A',
  stockCount: '#3D3026',
  // 泡の影（黒の 15%）とつやの光（白の 45%）
  bubbleShadow: '#00000026',
  bubbleShine: '#FFFFFF73',
  // 気分を選ぶの泡の色（Figma のリコメンド画面 STEP1〜3）
  bubble: {
    refreshing: '#A9C4B8',
    relaxing: '#D9A88A',
    energizing: '#E3C27A',
    leisurely: '#B8A9C9',
    elegant: '#D8A0A8',
    adventurous: '#7894AE',
    hot: '#CD7C52',
    iced: '#489BB9',
    withMilk: '#EFE3D0',
    noMilk: '#B0806A',
  },
  // 好きな香りの色の帯（Figma の設定画面「香り」）
  aroma: {
    floral: '#E7B9C9',
    fruity: '#EAC48C',
    honey: '#E7D38B',
    green: '#B5C9A2',
    roasty: '#D3B29A',
    smoky: '#C4BFC8',
    spicy: '#DDB0A0',
    woody: '#BFB2A0',
  },
};
