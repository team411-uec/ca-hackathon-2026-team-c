import type { Meta, StoryObj } from '@storybook/react-native';
import { useState } from 'react';
import { fn } from 'storybook/test';

import { editedLot, previewBag, previewItems } from '../preview-data';
import { LotEditForm } from './lot-edit-form';
import { StockList } from './stock-list';
import { StockStoryFrame } from './stock-story-frame';

const meta = {
  component: StockList,
  args: {
    lots: previewItems,
    onSearch: fn(),
    onAdd: fn(),
    onSelect: fn(),
    onDetails: fn(),
    onBrew: fn(),
  },
  render: (args) => (
    <StockStoryFrame>
      <StockList {...args} />
    </StockStoryFrame>
  ),
} satisfies Meta<typeof StockList>;

export default meta;
type Story = StoryObj<typeof meta>;
export const Default: Story = {};
export const Expanded: Story = { args: { initialExpandedId: 'sample' } };
/** 劣化注意のスタンプが付いたカードを開いたところ */
export const ExpandedStale: Story = { args: { initialExpandedId: 'sample-2' } };
export const Brewing: Story = { args: { initialExpandedId: 'sample', isBrewing: true } };
/** 1杯分の使用量が未設定で、残り杯数が分からない在庫 */
export const UnknownRemaining: Story = {
  args: {
    lots: [{ ...previewItems[0], remainingCups: null }, ...previewItems.slice(1)],
    initialExpandedId: 'sample',
  },
};
export const Empty: Story = { args: { lots: [] } };

function EditFlow() {
  const [lots, setLots] = useState([...previewItems, previewBag]);
  const [editingId, setEditingId] = useState<string>();
  const editing = lots.find((lot) => lot.id === editingId);
  return (
    <StockStoryFrame>
      {editing ? (
        <LotEditForm
          teaName={editing.name}
          initialValues={editing.editValues}
          onCancel={() => setEditingId(undefined)}
          onSave={(values) => {
            setLots((current) =>
              current.map((lot) => (lot.id === editing.id ? editedLot(lot, values) : lot)),
            );
            setEditingId(undefined);
          }}
        />
      ) : (
        <StockList {...meta.args} lots={lots} onSelect={setEditingId} />
      )}
    </StockStoryFrame>
  );
}
export const EditAndSave: Story = { render: () => <EditFlow /> };
