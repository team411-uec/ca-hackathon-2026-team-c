// @msw/react-native は msw より先に読み込む（msw が使う URL などを補うため）
import { network } from '@msw/react-native';

import { accountHandlers } from './handlers/account';
import { catalogHandlers } from './handlers/catalog';
import { inventoryHandlers } from './handlers/inventory';
import { recommendationHandlers } from './handlers/recommendation';
import { registrationHandlers } from './handlers/registration';

export function enableMocking() {
  network.use(
    ...accountHandlers,
    ...registrationHandlers,
    ...catalogHandlers,
    ...inventoryHandlers,
    ...recommendationHandlers,
  );
  network.enable();
}
