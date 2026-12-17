import { Link, type Href } from 'expo-router';
import type { ReactNode } from 'react';
import { ScrollView, Text } from 'react-native';

type Props = {
  title: string;
  links?: { label: string; href: Href }[];
  children?: ReactNode;
};

/** 画面を作るまでの仮の表示。画面遷移だけを確かめられるようにする。全部の画面を作ったら消す */
export function PlaceholderScreen({ title, links = [], children }: Props) {
  return (
    <ScrollView contentContainerClassName="gap-4 p-6" contentInsetAdjustmentBehavior="automatic">
      <Text className="text-xl font-bold">{title}</Text>
      <Text className="text-neutral-500">まだ作っていない画面です</Text>
      {children}
      {links.map((link) => (
        <Link key={link.label} href={link.href}>
          <Text className="text-base text-blue-600">{link.label} →</Text>
        </Link>
      ))}
    </ScrollView>
  );
}
