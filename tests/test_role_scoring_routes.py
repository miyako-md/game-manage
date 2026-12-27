"""Offline acceptance through real app composition, cache reads and QQ selection."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from game_assistant.api import create_app
from game_assistant.cloud_app import create_cloud_app
from game_assistant.config import Settings
from game_assistant.identity.models import Principal
from game_assistant.models import FetchResult
from game_assistant.qq.query_routes import QqQueryService
from game_assistant.role_scoring.catalog import build_lookup
from tests.test_account_queries import cloud_settings
from tests.test_qq_character_pictures import samples
from tests.test_role_scoring_catalog import BOARD, ENABLED, GAMES, PERLICA, STAMP, reading
from tests.test_role_scoring_endfield_release import INSTANCE, parse_operator, payload

NAMES = {"nte": "浔", "wuthering_waves": "长离", "endfield": "佩丽卡"}
PROVIDERS = {"nte": "tajiduo", "wuthering_waves": "kuro", "endfield": "skland"}
SCORES = {"nte": "99.41", "wuthering_waves": "250.00", "endfield": "60.28"}


def test_cloud_runtime_reads_only_the_requested_profiles(tmp_path, monkeypatch):
    from game_assistant.cloud_runtime import load_runtime
    from game_assistant.role_scoring.projection import progress_for
    from tests.test_cloud_operations import fixture

    _, _, _, config = fixture(tmp_path)
    source = config.read_text(encoding="utf-8")

    def active():
        lookup = build_lookup(load_runtime(config).settings.role_scoring_profiles)
        return [game for game in GAMES if progress_for(lookup, **reading(game))]

    monkeypatch.delenv("GA_ROLE_SCORING_PROFILES", raising=False)
    assert active() == []
    monkeypatch.setenv("GA_ROLE_SCORING_PROFILES", BOARD)
    assert active() == ["nte"]
    monkeypatch.setenv("GA_ROLE_SCORING_PROFILES", BOARD + ",obsolete")
    assert active() == []
    monkeypatch.setenv("GA_ROLE_SCORING_PROFILES", ENABLED)
    assert active() == list(GAMES)
    # A pinned top-level setting takes precedence over the service environment.
    config.write_text('role_scoring_profiles=""\n' + source, encoding="utf-8")
    assert active() == []


def qq_case(game, profiles=ENABLED):
    args = reading(game)
    data, character, name = args["data"], args["character"], NAMES[game]
    part = dict(state="ok", read=STAMP)
    if game == "nte":
        part["roles"] = dict(schema_version=1, entries=[data])
    elif game == "endfield":
        part["account"] = dict(operators=[dict(id=character, char_id=PERLICA, name=name, level=1)])
        part["details"] = {character: data}
    else:
        part["roles"] = [dict(role_id=character, name=name, level=1)]
        part["details"] = {character: data["data"]}
    accounts = samples.SampleAccounts()
    accounts.use({PROVIDERS[game]: part})
    accounts.accounts.describe = lambda scope: dict(args["info"], version=1, provider=PROVIDERS[game])
    accounts.role_progress = build_lookup(profiles)
    if game == "wuthering_waves":
        accounts.history = lambda scope, subject: {"items": [
            {"subject": subject, "observed_at": STAMP, "payload": deepcopy(data)}]}
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=accounts.principal), accounts,
                             SimpleNamespace(), clock=lambda: datetime.fromisoformat(STAMP))

    def ask(context):
        return service.query(samples.GROUP, "roles", game, role_name=name, image_context=context)["text"]
    return part, accounts, service, ask


@pytest.mark.parametrize("game", GAMES)
def test_qq_role_images_text_and_rollback(game):
    part, accounts, service, ask = qq_case(game, "")
    before = {}
    legacy = ask(before)
    assert "role_progress" not in before["render_snapshot"]["display_data"]
    accounts.role_progress = build_lookup(ENABLED)
    context = {}
    message = ask(context)
    data = context["render_snapshot"]["display_data"]
    assert SCORES[game] in message and SCORES[game] in ask(None)
    assert SCORES[game] in service._text_fallback(context["card"])["text"]
    assert SCORES[game] in str(data["role_progress"]["picture"])
    assert "ACCOUNT" not in json.dumps(data) and "SERVER" not in json.dumps(data)
    if game in ("wuthering_waves", "endfield"):
        assert before["render_snapshot"]["display_data"]["entry"]["level"] == 1
        assert data["entry"]["level"] == (90 if game == "wuthering_waves" else 80)
        profile = next(section for section in context["card"]["sections"]
                       if section["title"] in ("干员资料", "角色资料"))
        assert all(f["label"] != "等级" for f in profile["fields"])
    if game == "wuthering_waves":
        assert "角色和武器 37.75 / 40" in message
    if game == "endfield":
        assert "武器 60 级，目标 90 级" in message
        assert "战技 8 级，目标 9 级" in message
    accounts.role_progress = build_lookup("")
    after = {}
    assert ask(after) == legacy
    assert before["render_snapshot"] == after["render_snapshot"]
    accounts.role_progress = build_lookup(ENABLED)
    if game == "nte":
        part["roles"]["entries"].append(dict(part["roles"]["entries"][0], name="重复"))
    elif game == "wuthering_waves":
        accounts.accounts.describe = lambda scope: dict(game=game, version=1, game_uid="other", server="SERVER")
    else:
        part["details"][INSTANCE]["char_id"] = "another"
    assert SCORES[game] not in ask({})


@pytest.mark.parametrize("field", ["char_id", "name"])
def test_qq_conflicting_operator_does_not_merge_details(field):
    part, _, _, ask = qq_case("endfield")
    detail = part["details"][INSTANCE]
    detail[field] = "other"
    detail["weapon"]["name"] = "不应出现的配装"
    context = {}
    text = ask(context)
    display = context["render_snapshot"]["display_data"]
    assert "role_progress" not in display
    assert "不应出现的配装" not in text and "不应出现的配装" not in str(display)


@pytest.mark.parametrize("alternate", [INSTANCE, PERLICA, "another-definition"])
def test_inconsistent_definition_cannot_earn_operator_score(alternate):
    from game_assistant.role_scoring.projection import progress_for
    args = reading("endfield")
    args["data"] = parse_operator(dict(payload(), charId=alternate))
    assert bool(progress_for(build_lookup(ENABLED), **args)) == (alternate != "another-definition")


@pytest.mark.parametrize("profiles", ["", ENABLED])
def test_desktop_startup_with_synthetic_snapshot(tmp_path, profiles):
    args = reading("nte")
    settings = Settings(role_scoring_profiles=profiles, db_path=str(tmp_path / "local.db"),
                        nte_role_id="77", nte_access_token="test", nte_device_id="test")
    app = create_app(settings=settings, start_scheduler=False)
    body = dict(schema_version=1, entries=[args["data"]])
    app.state.store.save("nte", "roles", json.dumps(body))
    with TestClient(app, base_url="http://127.0.0.1:8010") as client:
        result = client.get("/api/games/nte/snapshot/roles").json()
        assert result["payload"] == body
        assert ("role_progress" in result) == bool(profiles)
        if profiles:
            assert SCORES["nte"] in str(result["role_progress"]["1052"])
        assert "role_progress" not in app.state.store.get("nte", "roles")["payload"]


@pytest.mark.parametrize("profiles", ["", BOARD])
def test_cloud_startup_is_scoped_and_does_not_store_reports(tmp_path, profiles):
    from tests.test_identity import write

    settings = cloud_settings(tmp_path, role_scoring_profiles=profiles)
    app = create_cloud_app(settings, start_scheduler=False)
    admin = app.state.identity.bootstrap_admin("admin", "Admin-password-123")
    invite = app.state.identity.create_invite(admin)
    with TestClient(app, base_url="https://cloud.example") as client:
        uid = write(client, "/api/identity/register", dict(username="alice", password="Password-alice-123",
                                                           invite=invite)).json()["user_id"]
        body = dict(schema_version=1, entries=[reading("nte")["data"]])
        def seed():
            owner = Principal(uid, False)
            row = app.state.accounts.save_verified(owner, "tajiduo", dict(center_uid="test", role_id="77",
                                                     access_token="test", device_id="test"))
            scope = app.state.accounts.require_scope(owner, row["account_id"], row["role_id"])
            app.state.store.save_scoped(scope, "roles", json.dumps(body), row["version"])
            app.state.store.record_poll_scoped(scope, "roles", FetchResult(ok=True, payload=body), row["version"])
            return scope
        scope = client.portal.call(seed)
        path = f"/api/accounts/{scope.account_id}/roles/{scope.role_id}/snapshot/roles"
        response = client.get(path)
        assert response.status_code == 200
        result = response.json()
        assert result["payload"] == body
        assert ("role_progress" in result) == bool(profiles)
        if profiles:
            assert SCORES["nte"] in str(result["role_progress"]["1052"])
        original = client.portal.call(app.state.account_query.read, scope, "roles")
        assert original.payload == body
        assert client.get(path.replace(scope.account_id, "other")).status_code in (403, 404, 422)
        client.cookies.clear()
        assert client.get(path).status_code == 401


def test_desktop_detail_entrypoints_use_approved_rules_only(tmp_path, monkeypatch):
    settings = Settings(role_scoring_profiles=ENABLED, db_path=str(tmp_path / "test.db"),
                        wuwa_role_id="ACCOUNT", wuwa_server_id="SERVER", wuwa_user_id="fixture",
                        wuwa_b_at="synthetic", wuwa_dev_code="synthetic", wuwa_did="synthetic",
                        wuwa_token="synthetic")
    app = create_app(settings=settings, start_scheduler=False)
    now = datetime.now(timezone.utc).isoformat()
    wuwa = reading("wuthering_waves")["data"]
    operator = reading("endfield")["data"]
    skland = app.state.endfield_skland
    monkeypatch.setattr(skland, "status", lambda: dict(connected=True, selected_role_id="ACCOUNT",
                                                     selected_server_id="SERVER"))
    monkeypatch.setattr(skland, "read_operator", AsyncMock(return_value=dict(operator=operator, fetched_at=now)))
    adapter = app.state.registry.get("wuthering_waves")
    monkeypatch.setattr(adapter, "fetch_role_detail", AsyncMock(return_value=FetchResult(ok=True, payload=wuwa)))
    with TestClient(app, base_url="http://127.0.0.1:8010") as client:
        for path, game, field, original in (
            ("/api/wuwa/roles/1205", "wuthering_waves", "payload", wuwa),
            (f"/api/endfield/skland/operators/{INSTANCE}", "endfield", "operator", operator),
        ):
            response = client.get(path)
            assert response.status_code == 200, response.text[:100]
            result = response.json()
            assert result[field] == original and SCORES[game] in str(result["role_progress"])
            assert "role_progress" not in client.get(path.rsplit("/", 1)[0] + "/1111").json()
        monkeypatch.setattr(skland, "status", lambda: dict(connected=False))
        assert "role_progress" not in client.get(f"/api/endfield/skland/operators/{INSTANCE}").json()


@pytest.mark.parametrize("game", ["wuthering_waves", "endfield"])
def test_cloud_detail_reads_use_the_existing_grant_and_unchanged_payload(tmp_path, monkeypatch, game):
    from tests.test_identity import write
    app = create_cloud_app(cloud_settings(tmp_path, role_scoring_profiles=ENABLED), start_scheduler=False)
    admin = app.state.identity.bootstrap_admin("admin", "Admin-password-123")
    invite = app.state.identity.create_invite(admin)
    data = reading(game)["data"]
    provider = PROVIDERS[game]
    with TestClient(app, base_url="https://cloud.example") as client:
        uid = write(client, "/api/identity/register", dict(username="demo", password="Password-demo-123",
                                                           invite=invite)).json()["user_id"]
        def seed():
            owner = Principal(uid, False)
            creds = dict(user_id="fixture", role_id="ACCOUNT", server_id="SERVER",
                         **({"cred": "synthetic"} if game == "endfield" else {"token": "synthetic"}))
            row = app.state.accounts.save_verified(owner, provider, creds)
            return app.state.accounts.require_scope(owner, row["account_id"], row["role_id"])
        scope = client.portal.call(seed)
        if game == "endfield":
            service = client.portal.call(app.state.private_routes.skland, scope)
            received = dict(operator=data, fetched_at=datetime.now(timezone.utc).isoformat())
            monkeypatch.setattr(service, "read_operator", AsyncMock(return_value=received))
            path, field = f"endfield/skland/operators/{INSTANCE}", "operator"
        else:
            registry = client.portal.call(app.state.account_runtime.for_scope, scope)
            adapter = registry.get(game)
            received = FetchResult(ok=True, payload=data, credential_version=1)
            monkeypatch.setattr(adapter._auth, "fetch", AsyncMock(return_value=received))
            path, field = "wuwa/roles/1205", "payload"
        url = f"/api/accounts/{scope.account_id}/roles/{scope.role_id}/{path}"
        response = client.get(url)
        assert response.status_code == 200, response.text[:100]
        result = response.json()
        assert SCORES[game] in str(result.get("role_progress")) and result[field] == data
        assert "role_progress" not in str(received)
        if game == "wuthering_waves":
            history = client.portal.call(app.state.private_routes.ledger, scope, "wuwa_history")
            rows = client.portal.call(lambda: history.read(scope, "role_detail", 1, 0, subject="1205"))
            assert rows["items"][0]["payload"] == data
            received.credential_version = 2
            assert client.get(url).status_code == 409
        else:
            received["stale"] = True
            assert "role_progress" not in client.get(url).json()
        assert client.get(url.replace(scope.role_id, "another-role")).status_code in (403, 404, 422)
