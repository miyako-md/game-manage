"""Local, synthetic checks for opt-in character progress. No account storage."""
from datetime import datetime, timezone

from game_assistant.qq import render_snapshot, role_sheet


NOW = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)
STAMP = NOW.isoformat()
SOURCE = {"state": "ok", "fetched_at": STAMP, "stale": False}
REPORT = {"title": "培养 · 浔", "lines": ["已知 0 分，资料不全", "弧盘 70 → 80，需先突破", "变轨、终结并列"]}


def test_character_sheet_keeps_only_separate_reviewed_progress():
    entry = {"id": "1001", "name": "浔", "role_progress": {"title": "伪造", "lines": ["满分"]},
             "weapon": {"role_progress": REPORT}, "assessment": {"value": 42}}
    legacy = role_sheet.role_content("nte", entry, SOURCE)
    assert "role_progress" not in str(legacy)
    content = role_sheet.role_content("nte", entry, SOURCE, progress=REPORT)
    assert content == {**legacy, "role_progress": REPORT}
    assert content["entry"]["assessment"]["value"] == 42
    picture = render_snapshot.character_snapshot("nte", content, NOW, command="异环 角色 浔")
    assert picture["display_data"] == content
    assert role_sheet.clean(content) == content


def test_unsafe_or_incomplete_report_is_omitted_as_a_whole():
    entry = {"name": "浔"}
    base = role_sheet.role_content("nte", entry, SOURCE)
    invalid = [None, {}, {"title": 3, "lines": ["a"]}, {**REPORT, "lines": []},
               {**REPORT, "title": "a" * 121}, {**REPORT, "lines": ["单行" * 1000]},
               {**REPORT, "lines": ["行"] * 501}]
    for value in (None, False, {"token": "x"}, "", "   ", "UID 123456789", "https://example.org/a",
                  r"C:\Users\private\file", "/home/user/abc", "<@123>", "\x00", "token=abc", "Bearer abc",
                  "第一行\n第二行", "角色 80\u202e99"):
        invalid.append({**REPORT, "lines": ["培养 100 分", value]})
    for report in invalid:
        assert role_sheet.clean({**base, "role_progress": report}) == base, report
    assert role_sheet.clean({**base, "role_progress": {**REPORT, "private": "x"}}) == {**base, "role_progress": REPORT}


def test_no_lookup_unless_reading_is_identified_and_matches_authorization():
    from game_assistant.accounts.models import AccountScope
    from game_assistant.role_scoring.projection import progress_for

    observed = []
    scope = AccountScope("reader", "account", "role")
    info = dict(game="nte", game_uid="player", server="official")
    data = dict(id="1052", training_template={"status": "approved"}, role_progress=REPORT)
    args = dict(game="nte", scope=scope, info=info, character="1052", observed_at=STAMP, data=data)
    assert progress_for(None, **args) is None
    for change in (dict(scope=None), dict(info=dict(info, game="endfield")), dict(info=dict(info, server="")),
                   dict(observed_at="2026-12-26"), dict(observed_at="wrong"), dict(character="1053"),
                   dict(character=True), dict(data=dict(data, skills=[{"observed_at": "2026-12-01"}])),
                   dict(data=dict(data, error="expired")), dict(data=dict(data, stale=True))):
        assert progress_for(observed.append, **(args | change)) is None
    assert not observed
    assert progress_for(observed.append, **args) is None
    assert len(observed) == 1
    key = observed[0]
    assert key.scope == scope and key.character == "1052" and key.observed_at == STAMP
    assert key.game == "nte" and key.uid == "player" and key.server == "official"
    assert not hasattr(key, "data")


def test_other_users_and_unreviewed_templates_never_produce_a_report():
    from dataclasses import replace
    from game_assistant.accounts.models import AccountScope
    from game_assistant.role_scoring.projection import Review, progress_for

    scope = AccountScope("reader", "account", "role")
    info = dict(game="endfield", game_uid="player", server="server")
    data = dict(id="123", char_id="def")
    args = dict(game="endfield", scope=scope, info=info, character="123", observed_at=STAMP, data=data)

    def review(key, **changes):
        return Review(replace(key, **changes), "test", "常规", "辅助", training={"status": "approved"})

    for change in (dict(scope=AccountScope("other", "account", "role")), dict(server="another"),
                   dict(character="124"), dict(definition="char2"), dict(observed_at="2026-12-01")):
        assert progress_for(lambda key: review(key, **change), **args) is None
    assert progress_for(lambda key: replace(review(key), training={"status": "candidate"}), **args) is None
    assert progress_for(lambda key: data, **args) is None
    assert progress_for(lambda key: review(key), **(args | dict(data={"id": "123", "char_id": "123"}))) is None


def test_public_web_version_and_source_are_not_raw_qq_ids():
    from game_assistant.role_scoring.display import clean_report, web_report
    notes = ["技能来源 · 库街区 1531013660918558720", "wuwa-substat-v1 · test · gold-96-v1 · draft-20261226"]
    sections = [{"heading": "声骸", "summary": ["声骸待核"], "details": ["资料不全"]},
                {"heading": "培养", "summary": ["练度待核"], "details": ["缺少技能"]}]
    view = {"title": "长离", "lines": notes, "schema": "wuwa-progress-v1", "notes": notes, "sections": sections}
    assert web_report(view) == view
    assert clean_report(view) is None
    for bad in ("账号 1531013660918558720", "draft-12345678", "wuwa-substat-v1 · token=abc · draft-20261226"):
        assert web_report(dict(view, notes=[bad])) is None


def test_picture_fields_survive_snapshot_only_as_one_valid_plan():
    picture = dict(play="速切输出", score="85.53", state="还能提升", summary="升到推荐等级后 90.00 分",
                   required=["武器 80 → 90"], optional=[], pending=[], gear="声骸品质 161.72 / 250",
                   equipment=["第 5 件换成攻击百分比"])
    base = role_sheet.role_content("wuthering_waves", {"name": "长离"}, SOURCE)
    view = dict(title="长离", lines=["练度 85.53 分"], picture=picture)
    content = role_sheet.clean(dict(base, role_progress=view))
    assert content["role_progress"] == view
    shot = render_snapshot.character_snapshot("wuthering_waves", content, NOW, command="鸣潮 角色 长离")
    assert shot["display_data"] == content
    for change in (dict(required=["UID 123456789"]), dict(gear="https://test.local"), dict(play="<@1>"),
                   dict(score="100.01"), dict(score=False), dict(score="85"), dict(state="强度排名"),
                   dict(optional="无"), dict(token="secret"), dict(pending=[{"word": "确认"}]),
                   dict(pending=["突破待核"]), dict(required=["不分先后，武器 80 → 90"]),
                   dict(equipment=["首位待核"]), dict(summary="并列，升级条件另核")):
        report = dict(view, picture={**picture, **change})
        assert role_sheet.clean(dict(base, role_progress=report)) == base


def test_text_keeps_the_whole_plan_or_refers_to_the_full_view():
    from game_assistant.qq.cards import card_to_text, MAX_TEXT
    from game_assistant.qq.presentation import document, long_document
    from game_assistant.qq.query_routes import QqQueryService

    card = document("detail", "nte", "早雾", sections=[{"title": "原有技能", "fields": [], "rows": []}])
    plan = dict(play="辅助", score="40.00", state="还能提升", summary="补节点即可，等级分不变",
                required=["点亮鬼把戏"], pending=[], optional=["普攻 1 → 10"],
                gear="空幕小计 113.56", equipment=["缺一件，不能给整盘总分"])
    report = {**REPORT, "picture": plan}
    enriched = long_document(role_sheet.with_progress(card, report))
    assert len(card["sections"]) == 1
    for text in (card_to_text(enriched), QqQueryService._text_fallback(None, enriched)["text"]):
        assert all(word in text for word in ("40.00", "点亮鬼把戏", "普攻 1 → 10",
                                               "空幕小计 113.56", "不能给整盘总分", "原有技能"))
        assert text.index("点亮鬼把戏") < text.index("普攻 1 → 10")
        assert not any(word in text for word in ("待确认", "待核", "不分先后", "推荐目标"))
    huge = {**report, "picture": dict(plan, equipment=["已知词条" * 25] * 20 + ["不能给整盘总分"])}
    text = card_to_text(long_document(role_sheet.with_progress(card, huge)))
    assert len(text) <= MAX_TEXT and "完整" in text and "113.56" not in text
    assert "缓存条目" not in text and "角色详情页" in text
    assert role_sheet.with_progress(card, None) == card


def test_player_text_groups_each_action_once_even_in_the_fallback():
    from game_assistant.qq.cards import card_to_text
    from game_assistant.qq.presentation import document, long_document
    from game_assistant.qq.query_routes import QqQueryService

    plan = dict(play="速切输出", score="85.53", state="还能提升", summary="升到推荐等级后 90.00 分",
                required=["武器 80 → 90", "共鸣技能 9 → 10"], pending=[],
                optional=["常态攻击 1 → 10", "变奏技能 1 → 10"], gear="声骸品质 161.72 / 250",
                equipment=["主属性 4/5 合适", "第 5 件换攻击百分比", "第 3 件保留双暴"])
    card = document("detail", "wuthering_waves", "长离")
    full = long_document(role_sheet.with_progress(card, {**REPORT, "picture": plan}, detail={"level": 90}))
    fallback = QqQueryService._text_fallback(None, full)["text"]
    assert fallback.endswith("图片暂不可用。")
    for text in (card_to_text(full), fallback):
        for part in ("当前练度", "85.53 / 100", "详情 90 级", "优先", "可选", plan["summary"],
                     plan["gear"], *plan["required"], *plan["optional"], *plan["equipment"]):
            assert text.count(part) == 1, (text, part)
        assert text.index("武器") < text.index("共鸣技能") < text.index("可选") < text.index("声骸")
        assert not any(s in text for s in ("接着练", "有余力再练", "还可以练", "还能提升", "培养依据", "配装："))
    node = dict(plan, play="辅助", score="100.00", summary="", required=["解锁「无底武器库」的精一效果"],
                optional=[], gear="", equipment=[])
    text = card_to_text(long_document(role_sheet.with_progress(
        document("detail", "endfield", "小刻"), {**REPORT, "picture": node})))
    assert "无底武器库" in text and "100.00" in text
    assert not any(s in text for s in ("可选", "还能提升", "已练满", "已达推荐"))


def test_advice_uses_only_the_levels_in_the_reading_that_was_scored():
    from game_assistant.qq.cards import card_to_text
    from game_assistant.qq.presentation import document, long_document

    report = dict(title="培养", lines=["已知小计 39.33 分"], picture=dict(play="", score=None, state="",
                  summary="已知小计 39.33 分", required=[], pending=[], optional=[], gear="", equipment=[]))
    for game, data, levels, expected in (
        ("wuthering_waves", {"role": {"level": 80}}, {"level": 80}, "详情 80 级"),
        ("wuthering_waves", {"role": {"level": 80}, "level": 70}, {"level": None}, ""),
        ("endfield", {"level": 65, "evolve_phase": 3}, {"level": 65, "evolve_phase": 3}, "详情 65 级，精英阶段 3"),
        ("endfield", {"level": True, "evolve_phase": 5}, {"level": None, "evolve_phase": None}, ""),
    ):
        assert role_sheet.training_levels(game, data) == levels
        card = document("detail", game, "合成")
        enriched = role_sheet.with_progress(card, report, detail=data)
        message = card_to_text(long_document(enriched))
        assert (expected in message if expected else "详情" not in message)
        assert message.count("已知小计 39.33 分") == 1
        assert not any(word in message for word in ("待核", "资料不全", "/ 100"))
        assert role_sheet.with_progress(card, None, detail=data) is card


def test_missing_optional_package_keeps_the_existing_page(monkeypatch):
    from game_assistant.accounts.models import AccountScope
    from game_assistant.role_scoring import projection

    def missing(name):
        raise ModuleNotFoundError(name, name=name)

    monkeypatch.setattr(projection, "import_module", missing)
    def review(key):
        return projection.Review(key, "demo", "默认", "输出", training={"status": "approved"})

    assert projection.progress_for(review, game="nte", scope=AccountScope("user", "account", "role"),
                                   info=dict(game="nte", game_uid="player", server="server"),
                                   character="1052", observed_at=STAMP, data={"id": "1052"}) is None


def test_wrong_game_or_mixed_source_never_selects_a_review():
    from game_assistant.accounts.models import AccountScope
    from game_assistant.role_scoring.projection import progress_for
    scope = AccountScope("person", "account", "role")
    info = dict(game="nte", game_uid="player", server="official", provider="tajiduo")
    args = dict(game="nte", scope=scope, info=info, character="1052", observed_at=STAMP)
    seen = []
    for bad in (dict(game="endfield"), dict(game_id="wuthering_waves"), dict(status="auth_expired"),
                dict(weapon=dict(scope=["another", "account"])), dict(weapon=dict(fetched_at="2020-01-01"))):
        assert progress_for(seen.append, **args, data=dict(id="1052", **bad)) is None
    assert progress_for(seen.append, **(args | dict(info=dict(info, provider="kuro"))), data={"id": "1052"}) is None
    assert seen == []


def test_untrusted_component_data_never_reaches_the_template_source():
    from game_assistant.accounts.models import AccountScope
    from game_assistant.role_scoring.projection import progress_for
    scope = AccountScope("person", "account", "role")
    args = dict(game="wuthering_waves", scope=scope, info=dict(game="wuthering_waves", game_uid="player", server="s"),
                character="1205", observed_at=STAMP)
    payload = dict(schema_version=1, role_id="player", server_id="s", character_id="1205",
                   data={"role": {"role_id": 1205}}, provenance={})
    seen = []
    for bad in (dict(role_id="someone"), dict(server_id="another"), dict(character_id="1104"),
                dict(data={"role": {"role_id": "1104"}}), dict(observed_at="yesterday"), dict(error="private")):
        assert progress_for(seen.append, **args, data={**payload, **bad}) is None
    assert seen == []


def test_web_only_attaches_a_review_to_its_original_response(monkeypatch):
    from copy import deepcopy
    from types import SimpleNamespace
    from game_assistant.accounts.models import AccountScope
    from game_assistant.role_scoring import projection, web

    scope = AccountScope("viewer", "account", "role")
    info = dict(game="nte", game_uid="player", server="s")
    payload = {"entries": [{"id": "1052"}]}
    response = dict(account_id="account", role_id="role", game_id="nte", capability="roles",
                    state="ok", payload=payload, fetched_at=STAMP)
    original = deepcopy(response)
    seen = []
    result = {"game": "nte", "training": {"revision": "A"}, "equipment": {}}
    picture = dict(play="输出", score="0.00", state="还能提升", summary="", required=["弧盘 1 → 80"],
                   pending=[], optional=[], gear="", equipment=[])

    def lookup(key):
        seen.append(key)
        return projection.Review(key, "demo", "默认", "输出", training={"status": "approved"})

    def project(data):
        return web.with_progress(data, lookup, game="nte", scope=scope, info=info)

    engine = SimpleNamespace(adapt_role=lambda data, **kw: data, evaluate=lambda obs, **kw: result,
                             present=lambda result, **kw: REPORT, picture=lambda result: picture)
    monkeypatch.setattr(projection, "import_module", lambda name: engine)
    # Training alone must also suppress unrelated equipment scores.
    assert project(response)["role_progress"] == {"1052": {**REPORT, "marks": []}}
    assert len(seen) == 1 and response == original
    for change in (dict(game_id="endfield"), dict(role_id="another"), dict(account_id="another"),
                   dict(capability="combat"), dict(stale=True), dict(state="error"),
                   dict(payload={"entries": [{"id": 1052}, {"id": "1052"}]})):
        assert "role_progress" not in project({**response, **change, "role_progress": {"fake": REPORT}})
    assert len(seen) == 1


def test_wuwa_archive_time_survives_for_legacy_but_cannot_date_a_training_report():
    from types import SimpleNamespace
    from game_assistant.qq.query_routes import QqQueryService

    payload = {"character_id": "1205", "data": {"role": {"level": 80}}}
    row = {"payload": payload, "subject": "1205", "archived_at": STAMP}
    ledger = SimpleNamespace(read=lambda *args, **kwargs: {"items": [row]})
    private = SimpleNamespace(ledger=lambda *args: ledger)
    service = SimpleNamespace(query_service=SimpleNamespace(private=private))
    read = QqQueryService._role_detail_snapshot
    existing = read(service, None, "1205")
    detail, retained = read(service, None, "1205", envelope=True)
    assert existing == detail and existing.fetched_at == STAMP
    assert retained.payload == payload and retained.fetched_at is None
    row["observed_at"] = "2026-12-25T00:00:00Z"
    detail, retained = read(service, None, "1205", envelope=True)
    assert detail.fetched_at == retained.fetched_at == row["observed_at"]


def test_piece_marks_are_a_separate_checked_view_and_survive_the_picture_pipeline():
    from game_assistant.role_scoring.display import clean_report, picture_report
    from game_assistant.qq.browser_rendering import validate_snapshot

    picture = dict(play="速切输出", score="85.53", state="还能提升", summary="升到推荐等级后 90.00 分",
                   required=["武器 80 → 90"], optional=[], pending=[], gear="声骸品质 161.72 / 250",
                   equipment=["第 1 件换成攻击百分比"])
    mark = dict(position=1, score="11.10", limit=50, main="change", tip="保留暴击伤害，补暴击和攻击百分比",
                tones=["high", "low", "none", "", "high"])
    detail = {"phantom_data": {"equip_phantom_list": [
        {"sub_props": [{"attribute_name": "暴击伤害", "attribute_value": "12.6%"}] * 5, "marks": [mark]}]}}
    original = role_sheet.role_content("wuthering_waves", {"name": "长离"}, SOURCE, detail=detail)
    assert "marks" not in str(original)
    report = picture_report(picture, [mark])
    assert report["marks"] == [mark] and "85.53" in str(report["lines"])
    clean = role_sheet.clean(dict(original, role_progress=report))
    snapshot = render_snapshot.character_snapshot("wuthering_waves", clean, NOW, command="鸣潮 角色 长离")
    assert validate_snapshot(snapshot)["display_data"]["role_progress"]["marks"] == [mark]
    for change in (dict(position=True), dict(position=0), dict(limit=99), dict(score="50.01"),
                   dict(score="100.00"), dict(tones=["high"] * 6), dict(tones=["effective"]),
                   dict(main="unchecked"), dict(tip="待核"), dict(tip="UID 123456789"),
                   dict(tip="https://example.org"), dict(instance_id="do not send")):
        assert clean_report(dict(report, marks=[{**mark, **change}])) is None
    assert clean_report(dict(report, marks=[mark, mark])) is None
    assert clean_report(dict(report, marks=[mark], picture=None)) is None
    assert picture_report({**picture, "score": None, "summary": "", "state": "", "required": [],
                           "gear": "", "equipment": []}, []) is None


def test_echo_grades_survive_the_safe_report_and_text_without_relabeling_missing_positions():
    from game_assistant.qq.cards import card_to_text
    from game_assistant.qq.presentation import document, long_document
    from game_assistant.role_scoring.display import picture_report

    plan = dict(play="速切输出", score=None, state="", summary="", required=[], optional=[], pending=[],
                gear="声骸品质 161.72 / 250（A）", equipment=[])
    mark = dict(position=4, score="50.00", limit=50, grade="ACE", main="ok", tip="", tones=["high"] * 5)
    marks = [dict(mark, position=1, score="39.21", grade="SS"), mark]
    report = picture_report(plan, marks)
    assert report and report["marks"] == marks
    card = document("detail", "wuthering_waves", "长离")
    text = card_to_text(long_document(role_sheet.with_progress(card, report)))
    assert "161.72 / 250（A）" in text and "第 1 件 SS" in text and "第 4 件 ACE" in text
    assert "第 2 件" not in text and "第 3 件" not in text
    for change in (dict(grade="ACE@"), dict(grade="SSSS"), dict(grade=""), dict(grade=["B"]),
                   dict(limit=100), dict(position=6), dict(score=None), dict(tones=["high"] * 3)):
        assert picture_report(plan, [{**mark, **change}]) is None


def test_nte_graded_cartridge_and_drives_use_four_rows_and_keep_source_numbers():
    from game_assistant.qq.cards import card_to_text
    from game_assistant.qq.presentation import document, long_document
    from game_assistant.role_scoring.display import picture_report

    plan = dict(play="兼顾输出", score=None, state="", summary="", required=[], optional=[], pending=[],
                gear="空幕词条潜力小计 113.56", equipment=[])
    core = dict(position=1, score="77.78", limit=100, grade="SSS", main="ok", tip="",
                tones=["high", "high", "high", "none"])
    pieces = [core, dict(core, position=3, score="23.33", limit=30, main=""),
              dict(core, position=4, score="12.44", limit=20, main="", grade="SS")]
    report = picture_report(plan, pieces)
    assert report and report["marks"] == pieces
    card = document("detail", "nte", "早雾")
    text = card_to_text(long_document(role_sheet.with_progress(card, report)))
    assert all(s in text for s in ["小计 113.56", "第 1 件 SSS", "第 3 件 SSS", "第 4 件 SS"])
    assert "/ 300" not in text and "第 2 件" not in text
    drive = dict(core, position=6, score="0.00", limit=40, grade="D", main="")
    assert picture_report(plan, [drive])
    for change in (dict(grade="E"), dict(grade=[]), dict(score=None), dict(limit=50),
                   dict(tones=["high"] * 5), dict(tones=["none", "high", "", "low"])):
        assert picture_report(plan, [dict(drive, **change)]) is None


def test_missing_details_do_not_erase_a_useful_verified_gear_result_or_make_up_a_score():
    from game_assistant.qq.cards import card_to_text
    from game_assistant.qq.presentation import document, long_document
    from game_assistant.role_scoring.display import picture_report

    plan = dict(play="输出", score=None, state="", summary="", required=[], optional=[], pending=[],
                gear="声骸品质 161.72 / 250", equipment=["第 5 件换成攻击百分比"])
    report = picture_report(plan, [])
    card = document("detail", "wuthering_waves", "长离")
    text = card_to_text(long_document(role_sheet.with_progress(card, report)))
    assert all(word in text for word in ("声骸品质", "161.72", "第 5 件"))
    assert not any(word in text for word in ("练度", "资料不全", "待核", "未知", "0.00"))


def test_reviewed_echo_units_are_displayed_once_without_changing_the_observation_or_legacy_sheet():
    from copy import deepcopy
    from game_assistant.role_scoring.display import picture_report

    plan = dict(play="输出", score=None, state="", summary="", required=[], optional=[], pending=[],
                gear="声骸品质 161.72 / 250", equipment=[])
    detail = {"phantom_data": {"equip_phantom_list": [None, {
        "main_props": [dict(attribute_name="攻击", attribute_value=0.18, unit="ratio")],
        "sub_props": [dict(attribute_name="攻击", attribute_value="10.1", unit="percent_points"), None,
                      dict(attribute_name="攻击", attribute_value=40, unit="flat"),
                      dict(name="暴击", value="8.1%", unit="percent_points")],
    }]}}
    before = deepcopy(detail)
    clean = role_sheet.role_content("wuthering_waves", {"name": "长离"}, SOURCE, detail=detail,
                                    progress=picture_report(plan, []))
    echo = clean["detail"]["phantom_data"]["equip_phantom_list"][1]
    assert echo["main_props"][0]["attribute_value"] == "18%"
    assert echo["sub_props"][0]["attribute_value"] == "10.1%"
    assert echo["sub_props"][2]["attribute_value"] == 40
    assert echo["sub_props"][3]["value"] == "8.1%"
    assert "unit" not in str(echo) and role_sheet.clean(clean) == clean
    legacy = role_sheet.role_content("wuthering_waves", {"name": "长离"}, SOURCE, detail=detail)
    assert legacy["detail"]["phantom_data"]["equip_phantom_list"][1]["main_props"][0]["attribute_value"] == 0.18
    assert detail == before
