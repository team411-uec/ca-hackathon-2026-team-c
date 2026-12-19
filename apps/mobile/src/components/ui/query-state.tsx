import { ActivityIndicator, Text, View } from 'react-native';

import { toApiErrorKind } from '@/api/errors';
import colors from '@/theme/colors';

import { UnderlineButton } from './underline-button';

type QueryStateProps = {
  isLoading: boolean;
  /** 失敗したとき。null なら出さない */
  error: unknown;
  onRetry: () => void;
  className?: string;
};

/**
 * 読み込み中と、読み込めなかったときの表示。どちらでもなければ何も出さない。
 * 見つからない（404）ときは画面ごとに戻り先が違うので、ここでは扱わず、使う画面で分ける
 */
export function QueryState({ isLoading, error, onRetry, className = '' }: QueryStateProps) {
  if (isLoading) {
    return (
      <View className={`items-center py-10 ${className}`}>
        <ActivityIndicator color={colors.ink} accessibilityLabel="読み込み中" />
      </View>
    );
  }
  if (error) {
    // もう一度試して直るのは、通信できなかったときだけ（docs/frontend.md の「エラーと AI が使えないときの分岐」）
    const network = toApiErrorKind(error) === 'network';
    return (
      <View className={`items-center gap-4 py-10 ${className}`} accessibilityLiveRegion="polite">
        <Text className="text-center font-mincho text-body text-ink">
          {network
            ? '読み込めませんでした。\n通信できるところで、もう一度試してください'
            : '読み込めませんでした。'}
        </Text>
        {network && (
          <View className="flex-row justify-center">
            <UnderlineButton title="もう一度試す" onPress={onRetry} />
          </View>
        )}
      </View>
    );
  }
  return null;
}
