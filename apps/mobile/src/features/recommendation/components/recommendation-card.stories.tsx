import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';

import { RecommendationCard } from './recommendation-card';

const meta = {
  component: RecommendationCard,
  args: {
    teas: [
      { id: '1', name: '正論ティー' },
      { id: '2', name: '反論ティー' },
      { id: '3', name: '異論ティー' },
    ],
    onPressTea: fn(),
    className: '-ml-4',
  },
} satisfies Meta<typeof RecommendationCard>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};
