import '../src/global.css';

import type { Preview } from '@storybook/react-native-web-vite';

import { decorators } from '../src/storybook/decorators';

const preview: Preview = {
  decorators,
};

export default preview;
