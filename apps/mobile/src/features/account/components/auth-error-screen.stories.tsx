import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { AuthErrorScreen } from './auth-error-screen';

const meta = {
  component: AuthErrorScreen,
  args: { onRetry: fn() },
} satisfies Meta<typeof AuthErrorScreen>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};
