const { getDefaultConfig } = require('expo/metro-config');
const { withNativeWind } = require('nativewind/metro');
const { withStorybook } = require('@storybook/react-native/withStorybook');

const config = getDefaultConfig(__dirname);

// STORYBOOK_ENABLED=true のときだけ、アプリの代わりに Storybook（.rnstorybook/）を開く
module.exports = withStorybook(withNativeWind(config, { input: './src/global.css' }), {
  liteMode: true,
});
