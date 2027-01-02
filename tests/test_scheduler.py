import json
from datetime import datetime, timezone

from game_assistant.adapters.base import BaseGameAdapter
from game_assistant.config import Settings
from game_assistant.models import Capability, FetchResult, StaminaInfo
from game_assistant.registry import build_default_registry
from game_assistant.reminder import ReminderEngine
from game_assistant.reminder_store import ReminderDedup
from game_assistant.scheduler import interval_for, PollingScheduler
from game_assistant.snapshots import SnapshotStore
from tests.test_reminder import FakeNotify


class WuwaLike(BaseGameAdapter):
    game_id = "wuwa"
    display_name = "鸣潮"
    section = "mobile"
    capabilities = [Capability.STAMINA, Capability.PROGRESS]

    def __init__(self):
        self.credentials_configured = True

    async def fetch_stamina(self) -> FetchResult:
        return FetchResult(ok=True, payload=StaminaInfo(
            current=240, maximum=240, expected_full_at=None,
            updated_at=datetime.now(timezone.utc)))

    async def fetch_progress(self) -> FetchResult:
        return FetchResult(ok=False, error="接口挂了")


def _sched(tmp_path, settings=None, reminder=None):
    reg = type("R", (), {"all": lambda self: [WuwaLike()],
                         "get": lambda self, gid: WuwaLike()})()
    store = SnapshotStore(str(tmp_path / "t.db"))
    s = settings or Settings()
    sched = PollingScheduler(reg, store, s, reminder=reminder)
    return sched, store


async def test_poll_once_saves_snapshot_and_notifies_full(tmp_path):
    eng = ReminderEngine(ReminderDedup(str(tmp_path / "r.db")),
                         FakeNotify(), Settings(notify_send_key=""))
    sched, store = _sched(tmp_path, reminder=eng)
    r = await sched.poll_once("wuwa", Capability.STAMINA)
    assert r.ok is True
    payload = json.loads(store.get("wuwa", "stamina")["payload"])
    assert payload["current"] == 240
    assert any("体力已满" in t for t, _ in eng.notifier.sent)  # 经引擎触发
    await sched.poll_once("wuwa", Capability.STAMINA)          # 同日去重
    assert len(eng.notifier.sent) == 1


async def test_poll_once_survives_reminder_engine_error(tmp_path):
    class RaisingEngine:
        async def handle_poll(self, *args, **kwargs):
            raise RuntimeError("提醒引擎炸了")

    sched, store = _sched(tmp_path, reminder=RaisingEngine())
    r = await sched.poll_once("wuwa", Capability.STAMINA)
    assert r.ok is True
    snap = store.get("wuwa", "stamina")
    assert snap is not None
    assert json.loads(snap["payload"])["current"] == 240


async def test_poll_failure_keeps_old_snapshot(tmp_path):
    sched, store = _sched(tmp_path)
    await sched.poll_once("wuwa", Capability.PROGRESS)  # 失败
    assert store.get("wuwa", "progress") is None


def test_build_jobs_uses_intervals(tmp_path):
    sched, _ = _sched(tmp_path, Settings(stamina_seconds=0, activity_seconds=60))
    jobs = {cap: secs for _, cap, secs in sched.build_jobs()}
    assert Capability.STAMINA not in jobs      # 间隔<=0 不调度
    assert jobs[Capability.PROGRESS] == 60


def test_automatic_jobs_keep_community_draws_and_skip_manual_archives(tmp_path):
    settings = Settings(db_path=str(tmp_path / 'local.db'), news_seconds=60)
    registry = build_default_registry(settings)
    jobs = PollingScheduler(registry, None, settings).build_jobs()
    assert ('nte', Capability.GACHA, 60) in jobs
    assert not any(game in {'arknights', 'star_rail'} for game, _, _ in jobs)


async def test_explicit_archive_reads_leave_snapshots_and_poll_status_unchanged(tmp_path):
    settings = Settings(db_path=str(tmp_path / 'local.db'))
    store = SnapshotStore(settings.db_path)
    try:
        scheduler = PollingScheduler(build_default_registry(settings), store, settings)
        for game in ('arknights', 'star_rail'):
            result = await scheduler.poll_once(game, Capability.GACHA)
            assert result.ok and result.payload['profiles'] == 0
            assert store.get(game, 'gacha') is None
            assert store.get_poll_status(game, 'gacha') is None
    finally:
        store._conn.close()


def test_every_capability_polls_on_its_interval_setting():
    settings = Settings(stamina_seconds=1, activity_seconds=2,
                        announcement_seconds=3, news_seconds=4)
    stamina, activity, announcement, news = 1, 2, 3, 4
    expected = {
        Capability.STAMINA: stamina,
        Capability.ACCOUNT: activity, Capability.PROGRESS: activity,
        Capability.ROLES: activity, Capability.COMBAT: activity,
        Capability.ACTIVITIES: activity,
        Capability.ANNOUNCEMENT: announcement, Capability.EVENTS: announcement,
        Capability.NEWS: news, Capability.EXPLORATION: news,
        Capability.CALABASH: news, Capability.RESOURCES: news,
        Capability.GACHA: news, Capability.RECORD: news,
        Capability.REALESTATE: news, Capability.VEHICLES: news,
        Capability.TEAMS: news,
    }
    assert {cap: interval_for(cap, settings) for cap in Capability} == expected
