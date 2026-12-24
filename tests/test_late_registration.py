"""登錄截止晚於活動結束的活動，要留到登錄截止，不能在活動結束隔天整筆消失。"""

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
# 活動期間內就開放、登錄截止較晚（第一、兆豐、元大）；兌換期長達一年（玉山 U-POWER）
OVERLAP = act("overlap", at(2026, 12, 1, 10), at(2027, 1, 31, 23, 59))
YEARLONG = act("yearlong", at(2026, 11, 1, 12), at(2027, 12, 31, 23, 59))
CLOSED = act("closed", at(2026, 12, 1, 10), at(2026, 12, 31, 23, 59))
OPEN_ONLY = act("open-only", at(2026, 12, 1, 10), None)
EVERY = [LATE, OVERLAP, YEARLONG, CLOSED, OPEN_ONLY]


def carried(when: datetime, built: list[Activity] | None = None) -> list[str]:
    return [a.id for a in _carry_late_registration(built or [], EVERY, when)]


def test_kept_after_activity_end_until_registration_closes() -> None:
    assert carried(at(2027, 1, 1, 8, 20)) == ["late", "overlap", "yearlong"]
    assert carried(at(2027, 1, 25, 8, 20)) == ["late", "overlap", "yearlong"]
    assert carried(at(2027, 1, 26, 8, 20)) == ["overlap", "yearlong"]
    assert carried(at(2027, 2, 1, 8, 20)) == ["yearlong"]


def test_long_redemption_period_is_capped() -> None:
    assert carried(at(2027, 3, 3, 8, 20)) == ["yearlong"]  # 結束後第 62 天
    assert carried(at(2027, 3, 4, 8, 20)) == []


def test_not_carried_while_activity_is_running() -> None:
    # 期間內從列表消失＝官方下架，照原規則移除
    assert carried(datetime(2026, 12, 31, 8, 20, tzinfo=TAIPEI)) == []


def test_not_duplicated_when_already_present() -> None:
    assert carried(at(2027, 1, 2, 8, 20), [LATE]) == ["late", "overlap", "yearlong"]
