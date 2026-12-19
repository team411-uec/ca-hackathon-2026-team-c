import { useState, type ReactNode } from 'react';

import {
  RegistrationFlowContext,
  type RegistrationFlowState,
} from '../hooks/use-registration-flow';

/**
 * 登録の流れの途中の状態を持つ。stock/add/_layout.tsx に置き、流れを抜けると消える。
 * 流れの途中に入るとき（茶葉の詳細から「ストックに追加」）は、initialState で選んだ茶葉などを渡す
 */
export function RegistrationFlowProvider({
  children,
  initialState = {},
}: {
  children: ReactNode;
  initialState?: RegistrationFlowState;
}) {
  const [state, setState] = useState<RegistrationFlowState>(initialState);
  const value = {
    state,
    update: (patch: Partial<RegistrationFlowState>) => setState((prev) => ({ ...prev, ...patch })),
    reset: () => setState({}),
  };
  return <RegistrationFlowContext value={value}>{children}</RegistrationFlowContext>;
}
