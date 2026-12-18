import type { Meta, StoryObj } from '@storybook/react-native';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { ScreenHeader } from '@/components/ui/screen-header';
import { UnderlineButton } from '@/components/ui/underline-button';

import { CapturedPhotoSummary } from './captured-photo-summary';
import { OtherCandidates } from './other-candidates';
import { TopCandidate } from './top-candidate';

const meta = {
  component: TopCandidate,
  args: {
    name: 'アールグレイ',
    maker: 'A社（例）',
    aroma: 'ベルガモット',
    feature: '柑橘系の爽やかな香り',
    onPressDetail: fn(),
    onSelect: fn(),
  },
} satisfies Meta<typeof TopCandidate>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

/** メーカー・特徴が分からず、詳しく見るもないとき */
export const Minimal: Story = {
  args: { maker: null, feature: null, onPressDetail: undefined },
};

/** 候補の選択画面と同じ並び */
export const CandidatesScreenLayout: Story = {
  render: (args) => (
    <View>
      <ScreenHeader title="候補の選択" onBack={fn()} />
      <CapturedPhotoSummary className="mt-3.5" />
      <TopCandidate {...args} className="mt-3" />
      <OtherCandidates
        className="mt-2.5"
        candidates={[
          { id: 'b', label: 'アールグレイ（B社）' },
          { id: 'c', label: 'アールグレイ（C社）' },
        ]}
        onSelect={fn()}
      />
      <UnderlineButton title="この中にはない ›" onPress={fn()} className="mt-3.5" />
    </View>
  ),
};
