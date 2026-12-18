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
  // react-native-svg の Image は、react-native 0.87 から入らなくなった @react-native/assets-registry を
  // ブラウザで読み込むので、react-native-web の同じ役割のモジュールに置き換える
  viteFinal: (config) => ({
    ...config,
    resolve: {
      ...config.resolve,
      alias: [
        ...toAliasArray(config.resolve?.alias),
        {
          find: '@react-native/assets-registry/registry',
          replacement: 'react-native-web/dist/modules/AssetRegistry',
        },
      ],
    },
  }),
};

type Alias = { find: string | RegExp; replacement: string };

function toAliasArray(alias: unknown): Alias[] {
  if (!alias) return [];
  if (Array.isArray(alias)) return alias as Alias[];
  return Object.entries(alias as Record<string, string>).map(([find, replacement]) => ({
    find,
    replacement,
  }));
}

export default config;
