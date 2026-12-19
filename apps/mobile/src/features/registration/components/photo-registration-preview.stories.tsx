import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { Text } from 'react-native';
import { fn } from 'storybook/test';

import { registrationFixture, resolvePhotoRegistration } from '../logic/registration-photo';
import { PhotoRegistrationPreview } from './photo-registration-preview';

const meta = {
  component: PhotoRegistrationPreview,
  args: { ready: true, onCapture: fn(), onChoose: fn(), onBack: fn(), onManual: fn() },
} satisfies Meta<typeof PhotoRegistrationPreview>;
export default meta;
type Story = StoryObj<typeof meta>;

function Demo({ jan }: { jan?: string }) {
  const [next, setNext] = useState<ReturnType<typeof resolvePhotoRegistration>>();
  if (next)
    return (
      <Text>
        {next.recognizedTeaName
          ? next.recognizedTeaName + '：個数・残りの割合の入力'
          : '候補の選択'}
      </Text>
    );
  return (
    <PhotoRegistrationPreview
      {...meta.args}
      onCapture={() => setNext(resolvePhotoRegistration(jan))}
    />
  );
}

export const Registered: Story = { render: () => <Demo jan={registrationFixture.jan} /> };
export const Unregistered: Story = { render: () => <Demo jan="4900000000016" /> };
export const Reading: Story = { args: { busy: true } };
export const Failed: Story = {
  args: { error: '写真を取得できませんでした。もう一度お試しください。' },
};
