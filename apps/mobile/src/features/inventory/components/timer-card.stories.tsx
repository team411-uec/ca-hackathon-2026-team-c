import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { TimerCard } from './timer-card';

const meta = {
  component: TimerCard,
  args: {
    teaName: 'アールグレイ',
    remaining: 170,
    total: 180,
    status: 'STEEPING',
    onPause: fn(),
    onCancel: fn(),
  },
} satisfies Meta<typeof TimerCard>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Steeping: Story = {};

export const Half: Story = { args: { remaining: 90 } };

export const Paused: Story = { args: { status: 'PAUSED', pauseLabel: '再開' } };

export const Done: Story = { args: { remaining: 0, status: 'DONE' } };
