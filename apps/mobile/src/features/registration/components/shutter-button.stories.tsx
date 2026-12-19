import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { ShutterButton } from './shutter-button';

const meta = {
  component: ShutterButton,
  args: { onPress: fn() },
} satisfies Meta<typeof ShutterButton>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Disabled: Story = { args: { disabled: true } };
