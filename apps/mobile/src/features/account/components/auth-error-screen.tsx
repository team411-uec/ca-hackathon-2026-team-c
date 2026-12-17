import { Pressable, Text, View } from 'react-native';

/** 起動時の匿名ログインか GET /me に失敗したときの表示 */
export function AuthErrorScreen({ onRetry }: { onRetry: () => void }) {
  return (
    <View className="flex-1 items-center justify-center gap-4 p-6">
      <Text className="text-base">通信できませんでした</Text>
      <Pressable onPress={onRetry} className="rounded-lg bg-neutral-900 px-6 py-3">
        <Text className="text-white">もう一度試す</Text>
      </Pressable>
    </View>
  );
}
