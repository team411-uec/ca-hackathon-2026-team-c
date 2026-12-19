import { Pressable, Text, View } from 'react-native';

export type OtherCandidate = {
  id: string;
  /** 一覧に出す名前（例: アールグレイ（B社）） */
  label: string;
};

type OtherCandidatesProps = {
  candidates: OtherCandidate[];
  onSelect: (id: string) => void;
  className?: string;
};

/** 最有力候補のほかの候補の一覧
 * 候補がなければ何も出さない
 */
export function OtherCandidates({ candidates, onSelect, className = '' }: OtherCandidatesProps) {
  if (candidates.length === 0) return null;

  return (
    <View className={className}>
      <Text className="font-mincho-bold text-option text-ink" accessibilityRole="header">
        その他の候補
      </Text>
      <View className="mt-2">
        {candidates.map((candidate, i) => (
          <View key={candidate.id}>
            {/* 行の間は薄い線、最後は区切りの線 */}
            {i > 0 && <View className="h-px bg-ink/25" />}
            <Pressable
              onPress={() => onSelect(candidate.id)}
              accessibilityRole="button"
              accessibilityLabel={candidate.label}
              className="min-h-11 flex-row items-center justify-between active:opacity-60"
            >
              <Text className="flex-1 font-mincho text-body text-ink" numberOfLines={1}>
                {candidate.label}
              </Text>
              <Text className="ml-2 font-mincho text-subtitle text-ink">›</Text>
            </Pressable>
          </View>
        ))}
        <View className="h-px bg-divider" />
      </View>
    </View>
  );
}
