import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { OtherCandidates } from './other-candidates';

const meta = {
  component: OtherCandidates,
  args: {
    candidates: [
      { id: 'b', label: 'アールグレイ（B社）' },
      { id: 'c', label: 'アールグレイ（C社）' },
    ],
    onSelect: fn(),
  },
} satisfies Meta<typeof OtherCandidates>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const One: Story = {
  args: { candidates: [{ id: 'b', label: 'アールグレイ（B社）' }] },
};
