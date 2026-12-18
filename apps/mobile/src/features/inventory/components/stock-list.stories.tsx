import type { Meta, StoryObj } from '@storybook/react-native';
import { fn } from 'storybook/test';
import { useState } from 'react';
import { LotEditForm } from './lot-edit-form';
import { StockList } from './stock-list';
import { StockStoryFrame } from './stock-story-frame';
import { adjustedLot, editedLot, previewItems, previewBag } from '../preview-data';

function PreviewList(props: React.ComponentProps<typeof StockList>) {
  const [lots, setLots] = useState(previewItems);
  return (
    <StockList
      {...props}
      lots={props.lots.map((item) => lots.find((lot) => lot.id === item.id) ?? item)}
      onAdjust={(id, delta) => {
        props.onAdjust?.(id, delta);
        setLots((current) => current.map((lot) => (lot.id === id ? adjustedLot(lot, delta) : lot)));
      }}
    />
  );
}

const meta = {
  component: StockList,
  args: {
    lots: previewItems,
    onAdjust: fn(),
    onSearch: fn(),
    onAdd: fn(),
    onSelect: fn(),
    onDetails: fn(),
    onBrew: fn(),
  },
  render: (args) => (
    <StockStoryFrame>
      <PreviewList {...args} />
    </StockStoryFrame>
  ),
} satisfies Meta<typeof StockList>;

export default meta;
type Story = StoryObj<typeof meta>;
export const Default: Story = {};
export const Expanded: Story = { args: { initialExpandedId: 'sample' } };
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
        <StockList
          {...meta.args}
          lots={lots}
          onSelect={setEditingId}
          onAdjust={(id, delta) =>
            setLots((current) =>
              current.map((lot) => (lot.id === id ? adjustedLot(lot, delta) : lot)),
            )
          }
        />
      )}
    </StockStoryFrame>
  );
}
export const EditAndSave: Story = { render: () => <EditFlow /> };
