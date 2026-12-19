import type { ImageSourcePropType } from 'react-native';

/** ストックの一覧に出す在庫1件。API の形（lot-mapper.ts で直す）から、画面で使う形にしたもの */
export type StockItem = {
  id: string;
  teaId: string;
  name: string;
  /**
   * 残り杯数（ティーバッグは個数）。リーフの1杯未満の端数は切り捨てて出す。
   * リーフで1杯分の使用量が未設定のときは、杯数が分からないので null（0 ではない）
   */
  remainingCups: number | null;
  capacity: number;
  unit: '杯' | '個';
  deteriorated: boolean;
  /** 蒸らし時間（秒）の初期値 */
  steepSeconds: number;
  image?: ImageSourcePropType;
};
