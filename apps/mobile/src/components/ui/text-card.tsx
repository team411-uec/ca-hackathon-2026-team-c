import type { ReactNode } from 'react';
import { Text, View } from 'react-native';

import { SectionHeading } from './section-heading';

type TextCardProps = {
  title: string;
  /** 本文 */
  children: ReactNode;
  headingSize?: 'large' | 'medium';
  className?: string;
};

/** 見出しと本文だけのカード（Tips/お茶の情報一覧） */
export function TextCard({
  title,
  children,
  headingSize = 'large',
  className = '',
}: TextCardProps) {
  return (
    <View className={`gap-2 ${className}`}>
      <SectionHeading title={title} size={headingSize} />
      <View className="pl-6 pr-4">
        {typeof children === 'string' ? (
          <Text className="font-mincho text-body text-ink">{children}</Text>
        ) : (
          children
        )}
      </View>
    </View>
  );
}
