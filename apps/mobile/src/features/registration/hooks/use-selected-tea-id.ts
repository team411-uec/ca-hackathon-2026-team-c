import { useLocalSearchParams } from 'expo-router';

import { useRegistrationFlow } from './use-registration-flow';

/**
 * 登録で在庫を足す茶葉の id。
 * 茶葉の詳細の「ストックに追加」から直接入ったときは、ルートの teaId を使う。
 * 手入力・候補の選択を通ったときは、登録の流れの状態に入っている。
 * Provider の初期値で渡さないのは、茶葉を探す → 詳細と進んだとき stock/add のレイアウトが残っていて、初期値が効かないため
 */
export function useSelectedTeaId(): string | undefined {
  const { teaId } = useLocalSearchParams<{ teaId?: string }>();
  const flow = useRegistrationFlow();
  return teaId ?? flow.state.selectedTeaId;
}
