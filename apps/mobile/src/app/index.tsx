import { Redirect } from 'expo-router';

// タブのフォルダはどれも index ではないので、「/」で開いたときはホームのタブに送る
export default function Index() {
  return <Redirect href="/home" />;
}
