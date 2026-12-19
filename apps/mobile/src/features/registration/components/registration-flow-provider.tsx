import { useState, type ReactNode } from 'react';

import {
  RegistrationFlowContext,
  type RegistrationFlowState,
} from '../hooks/use-registration-flow';

/** 登録の流れの途中の状態を持つ。stock/add/_layout.tsx に置き、流れを抜けると消える */
export function RegistrationFlowProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<RegistrationFlowState>({});
  const value = {
    state,
    update: (patch: Partial<RegistrationFlowState>) => setState((prev) => ({ ...prev, ...patch })),
    reset: () => setState({}),
  };
  return <RegistrationFlowContext value={value}>{children}</RegistrationFlowContext>;
}
