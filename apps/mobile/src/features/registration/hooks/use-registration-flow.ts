import { createContext, use } from 'react';

// TODO: /v1/registrations/analyze が openapi.json に入ったら、analyze の結果と直した下書きの型を足す
export type RegistrationFlowState = {
  photoUri?: string;
  janCode?: string;
  selectedTeaId?: string;
  recognizedTeaName?: string;
};

export type RegistrationFlowValue = {
  state: RegistrationFlowState;
  update: (patch: Partial<RegistrationFlowState>) => void;
  reset: () => void;
};

export const RegistrationFlowContext = createContext<RegistrationFlowValue | null>(null);

export function useRegistrationFlow(): RegistrationFlowValue {
  const value = use(RegistrationFlowContext);
  if (!value) throw new Error('useRegistrationFlow は RegistrationFlowProvider の中で使う');
  return value;
}
