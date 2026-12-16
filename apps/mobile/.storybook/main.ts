import type { StorybookConfig } from '@storybook/react-native-web-vite';

const config: StorybookConfig = {
  stories: ['../src/**/*.stories.@(ts|tsx)'],
  framework: {
    name: '@storybook/react-native-web-vite',
    options: {
      // NativeWind の className を react-native-web で効かせる
      pluginReactOptions: {
        jsxImportSource: 'nativewind',
      },
    },
  },
};

export default config;
