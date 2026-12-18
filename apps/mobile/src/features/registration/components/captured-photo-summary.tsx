import { Image, type ImageSourcePropType, Text, View } from 'react-native';

type CapturedPhotoSummaryProps = {
  /** 撮った写真。渡さなければ「撮影写真」の仮の表示を出す */
  photo?: ImageSourcePropType;
  title?: string;
  description?: string;
  className?: string;
};

/** 撮った写真の小さな表示と、その横の説明 */
export function CapturedPhotoSummary({
  photo,
  title = '写真から見つかった候補',
  description = '商品を確認してください',
  className = '',
}: CapturedPhotoSummaryProps) {
  return (
    <View className={className}>
      <View className="flex-row items-center gap-4">
        {photo ? (
          <Image
            source={photo}
            className="h-[78px] w-[82px] bg-track"
            resizeMode="cover"
            accessibilityLabel="撮影した写真"
          />
        ) : (
          <View className="h-[78px] w-[82px] items-center justify-center bg-track">
            <Text className="font-mincho text-[17px] text-muted">撮影写真</Text>
          </View>
        )}
        <View className="flex-1">
          <Text className="font-mincho text-body text-ink">{title}</Text>
          <Text className="mt-2 font-mincho text-note text-muted">{description}</Text>
        </View>
      </View>
      <View className="mt-3.5 h-px bg-divider" />
    </View>
  );
}
