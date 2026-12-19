import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { Button } from './button';
import { CirclePlus } from 'lucide-react-native';
import colors from '@/theme/colors';

const meta = {
  component: Button,
  args: { title: '残り７杯', subTitle: 'アールグレイ', onPress: fn() },
} satisfies Meta<typeof Button>;

export default meta;

type Story = StoryObj<typeof meta>;

// 仮の写真。茶葉の写真が用意できたら差し替える
const teaPhoto = require('@/assets/images/icon.png');

/** ストックの茶葉（写真付き・アコーディオン） */
export const WithPicture: Story = { args: { leftImage: teaPhoto, isAccordion: true } };

/** アコーディオンを開いた状態 */
export const AccordionOpen: Story = {
  args: { leftImage: teaPhoto, isAccordion: true, isAccordionOpen: true },
};

/** 新規で追加（黒い帯と＋アイコン） */
export const AddNew: Story = {
  args: {
    title: '新規で追加',
    subTitle: undefined,
    showPicture: true,
    rightIcon: <CirclePlus size={30} color={colors.ink} />,
  },
};

/** ホームの「おすすめを変える」（文字だけ） */
export const TextOnly: Story = {
  args: { title: '今日の気分を選択', subTitle: 'おすすめを変える' },
};

export const Loading: Story = {
  args: { title: '今日のおすすめ再編中', subTitle: 'おすすめを変える', isLoading: true },
};

/** 劣化注意のスタンプ付き */
export const Stale: Story = {
  args: { title: '残り３杯', subTitle: 'ダージリン', leftImage: teaPhoto, isStale: true },
};

export const Disabled: Story = { args: { disabled: true } };
