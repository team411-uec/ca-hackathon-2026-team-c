"""システムの時計で今日の日付を返す、Clock のアダプタ。"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

_JST = ZoneInfo("Asia/Tokyo")


class SystemClock:
    """日本時間（Asia/Tokyo）の今日を返す。"""

    def today(self) -> date:
        """日本時間の今日の日付を返す。

        Returns
        -------
        date
            日本時間の今日。
        """
        return datetime.now(_JST).date()
