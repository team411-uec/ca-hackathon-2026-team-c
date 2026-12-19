import { Stack } from 'expo-router';

export default function HomeLayout() {
  // ホームも気分選択も、見出しは画面の中に自分で出すので、Stack の見出しは消す
  return <Stack screenOptions={{ headerShown: false }} />;
}
