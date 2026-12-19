import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { View } from 'react-native';
import { fn } from 'storybook/test';

import { ScreenHeader } from '@/components/ui/screen-header';
import { UnderlineButton } from '@/components/ui/underline-button';

import { TeaSearchBar } from './tea-search-bar';
import { TeaSearchResults } from './tea-search-results';

const RESULTS = [
  { id: 'a', name: 'アールグレイ', maker: 'A社（例）' },
  { id: 'b', name: 'アールグレイ', maker: 'B社（例）' },
  { id: 'c', name: 'アールグレイ', maker: 'C社（例）' },
];

const meta = {
  component: TeaSearchResults,
  args: { results: RESULTS, onPressDetail: fn() },
} satisfies Meta<typeof TeaSearchResults>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const Loading: Story = { args: { isLoading: true } };

export const Empty: Story = { args: { results: [] } };

/** 茶葉検索画面と同じ並び。検索を押すと結果を出す */
export const SearchScreenLayout: Story = {
  render: function Render(args) {
    const [query, setQuery] = useState('アールグレイ');
    const [searched, setSearched] = useState(true);
    return (
      <View>
        <ScreenHeader title="茶葉を探す" onBack={fn()} />
        <TeaSearchBar
          className="mt-4"
          value={query}
          onChangeText={(text) => {
            setQuery(text);
            setSearched(false);
          }}
          onSubmit={() => setSearched(true)}
        />
        <UnderlineButton className="mt-4" title="写真から探す ›" onPress={fn()} />
        <View className="mt-3 h-px bg-divider" />
        {searched && <TeaSearchResults {...args} className="mt-3" />}
        <UnderlineButton className="mt-6" title="該当する商品がない ›" onPress={fn()} />
      </View>
    );
  },
};
