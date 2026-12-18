import { ActivityIndicator, Text, View } from 'react-native';

import colors from '@/theme/colors';

import { UnderlineButton } from './underline-button';

type QueryStateProps = {
  isLoading: boolean;
  /** 失敗したとき。null なら出さない */
  error: unknown;
  onRetry: () => void;
  className?: string;
};

/** 読み込み中と、読み込めなかったときの表示。どちらでもなければ何も出さない */
export function QueryState({ isLoading, error, onRetry, className = '' }: QueryStateProps) {
  if (isLoading) {
    return (
      <View className={`items-center py-10 ${className}`}>
        <ActivityIndicator color={colors.ink} accessibilityLabel="読み込み中" />
      </View>
    );
  }
  if (error) {
    return (
      <View className={`items-center gap-4 py-10 ${className}`} accessibilityLiveRegion="polite">
        <Text className="text-center font-mincho text-body text-ink">
          読み込めませんでした。{'\n'}通信できるところで、もう一度試してください
        </Text>
        <View className="flex-row justify-center">
          <UnderlineButton title="もう一度試す" onPress={onRetry} />
        </View>
      </View>
    );
  }
  return null;
}
