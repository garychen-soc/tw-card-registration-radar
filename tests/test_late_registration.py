"""活動結束後才登錄的活動，要留到登錄截止，不能在活動結束隔天整筆消失。"""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from radar.models import Activity, Evidence, Slot, SubActivity
from radar.pipeline import _carry_late_registration

TAIPEI = ZoneInfo("Asia/Taipei")


def act(aid: str, start: datetime, end: datetime | None) -> Activity:
    slot = Slot(
        start=start, end=end, kind="range" if end else "opens_at", origin="explicit",
        precision="minute", holiday_shifted=False, note="",
        evidence=Evidence(quote="原文引句", url="https://x"),
    )
    return Activity(
        id=aid, bank_id="dbs", bank_name="星展銀行", title=aid, url="https://x",
        period_end=date(2026, 12, 31), content_hash=aid, registration="required",
        subs=[SubActivity(name="", slots=[slot])],
        observed_at=datetime(2026, 12, 31, 8, 20, tzinfo=TAIPEI),
    )


def at(year: int, month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=TAIPEI)


LATE = act("late", at(2027, 1, 15, 15), at(2027, 1, 25, 23, 59))
NORMAL = act("normal", at(2026, 12, 1, 10), at(2027, 1, 31, 23, 59))


def carried(when: datetime, built: list[Activity] | None = None) -> list[str]:
    return [a.id for a in _carry_late_registration(built or [], [LATE, NORMAL], when)]


def test_kept_after_activity_end_until_registration_closes() -> None:
    assert carried(datetime(2027, 1, 1, 8, 20, tzinfo=TAIPEI)) == ["late"]
    assert carried(datetime(2027, 1, 25, 8, 20, tzinfo=TAIPEI)) == ["late"]
    assert carried(datetime(2027, 1, 26, 8, 20, tzinfo=TAIPEI)) == []


def test_not_carried_while_activity_is_running() -> None:
    # 期間內從列表消失＝官方下架，照原規則移除
    assert carried(datetime(2026, 12, 31, 8, 20, tzinfo=TAIPEI)) == []


def test_not_duplicated_when_already_present() -> None:
    assert carried(datetime(2027, 1, 2, 8, 20, tzinfo=TAIPEI), [LATE]) == ["late"]
