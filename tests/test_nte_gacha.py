import copy

import pytest

from game_assistant.nte_gacha import GachaError, GachaStore


def document():
    def row(uid, ordinal, rank='B', kind='item', result='dice'):
        return dict(uid=uid, pool_group_id='Lottery_LimitedCharacter',
                    timestamp='2026-09-16 12:00:00', timestamp_group_ordinal=ordinal,
                    reward_id=uid, reward_rank=rank, reward_type=kind,
                    result_type=result, quantity=1)
    return dict(format='nte-history-export', format_version=1, user_uid='77',
                banner={'id': 'Lottery_LimitedCharacter'}, scan={'warnings': [], 'skipped_records': 0},
                records=[row('new', 0), row('fashion', 1, 'S', 'item'),
                         row('gift', 2, 'S', 'character', 'points_gift'),
                         row('old-s', 3, 'S', 'character')])


def commit(store, doc, **options):
    options = dict(latest_confirmed=True, continuity_confirmed=True, **options)
    p = store.preview('77', doc, **options)
    return store.import_document('77', doc, preview_id=p['preview_id'], **options)


def test_counts_order_gifts_and_roundtrip(tmp_path):
    store = GachaStore(tmp_path / 'g.db')
    result = commit(store, document())
    assert result['imported'] == 4
    pity = result['summary']['pools'][0]['pity']
    assert (pity['status'], pity['count']) == ('exact', 2)
    assert pity['hard_pity_remaining'] is None
    assert [r['uid'] for r in store.records('77')['records']] == ['new', 'fashion', 'gift', 'old-s']
    assert commit(store, document())['duplicates'] == 4
    store.set_rule('77', dict(pool_id='Lottery_LimitedCharacter', s_hard_pity=90,
                            reset_reward_type='character', source_note='游戏内规则，用户录入', confirmed=True))
    assert store.summary('77')['pools'][0]['pity']['hard_pity_remaining'] == 88
    other = GachaStore(tmp_path / 'other.db')
    assert commit(other, store.export('77'))['imported'] == 4
    assert other.summary('77')['pools'][0]['pity']['count'] == 2


def test_conflict_atomicity_and_role_isolation(tmp_path):
    store = GachaStore(tmp_path / 'g.db')
    commit(store, document())
    bad = document()
    bad['records'][0]['reward_id'] = 'changed'
    bad['records'].append(dict(bad['records'][0], uid='additional', timestamp_group_ordinal=4))
    with pytest.raises(GachaError):
        commit(store, bad)
    assert store.summary('77')['total_records'] == 4
    assert store.summary('88')['total_records'] == 0
    with pytest.raises(GachaError):
        store.preview('88', document())


def test_missing_latest_gap_and_unknown_type_cannot_be_confirmed_away(tmp_path):
    for index, alteration in enumerate(('gap', 'type', 'ordinal')):
        store = GachaStore(tmp_path / f'{index}.db')
        doc = document()
        if alteration == 'gap':
            doc['scan']['warnings'] = ['DID_NOT_START_AT_PAGE_1']
        elif alteration == 'type':
            doc['records'][0]['result_type'] = 'future_kind'
        else:
            doc['records'][0]['timestamp_group_ordinal'] = 10
        commit(store, doc)
        assert store.summary('77')['pools'][0]['pity']['status'] == 'unknown'
        archive = store.export('77')
        other = GachaStore(tmp_path / f'restored{index}.db')
        commit(other, archive)
        assert other.summary('77')['pools'][0]['pity']['status'] == 'unknown'


def test_lower_bound_identity_preview_and_input_rejection(tmp_path):
    store = GachaStore(tmp_path / 'g.db')
    doc = document()
    doc['records'] = doc['records'][:2]
    assert commit(store, doc)['summary']['pools'][0]['pity']['status'] == 'lower_bound'
    missing = document()
    del missing['user_uid']
    p = store.preview('77', missing)
    assert p['identity_confirmation_required']
    with pytest.raises(GachaError):
        store.import_document('77', missing, preview_id=p['preview_id'])
    for invalid in ({'gachaDetails': []}, dict(document(), format_version=True)):
        with pytest.raises(GachaError):
            store.preview('77', invalid)
    tampered = copy.deepcopy(doc)
    preview = store.preview('77', doc)
    tampered['records'][0]['reward_name'] = 'changed'
    with pytest.raises(GachaError):
        store.import_document('77', tampered, preview_id=preview['preview_id'])


def test_real_export_optional_nulls_dice_and_scan_gaps(tmp_path):
    doc = document()
    doc['records'][0].update(roll_result=6, quantity=None, reward_name=None, reward_rank=None)
    store = GachaStore(tmp_path/'null.db')
    commit(store, doc)
    row = store.records('77')['records'][0]
    assert row['roll_result'] == 6
    assert row['quantity'] is None
    assert store.summary('77')['pools'][0]['pity']['status'] == 'unknown'
    gap = document()
    gap['scan']['pages_seen'] = [1, 3]
    other = GachaStore(tmp_path/'pages.db')
    assert commit(other, gap)['summary']['pools'][0]['pity']['status'] == 'unknown'


def test_arc_missing_identity_confirmed_and_limits(tmp_path):
    doc = document()
    doc.pop('user_uid')
    pool = 'Arc_MiracleBox'
    doc['banner']['id'] = pool
    doc['records'] = [dict(r, pool_group_id=pool, source_type='miracle_box', reward_type='arc')
                      for r in doc['records'][:2]]
    for row in doc['records']:
        row.pop('result_type')
    doc['records'][1]['reward_rank'] = 'S'
    store = GachaStore(tmp_path/'arc.db')
    assert commit(store, doc, identity_confirmed=True)['summary']['pools'][0]['pity']['count'] == 1
    with pytest.raises(GachaError):
        store.preview('77', dict(document(), records=[document()['records'][0]] * 50_001))


def test_unknown_archive_cannot_override_known_gap_by_dropping_coverage(tmp_path):
    store = GachaStore(tmp_path/'archive.db')
    commit(store, document())
    archive = store.export('77')
    archive['coverage'][0]['record_uids'] = ['new']
    other = GachaStore(tmp_path/'restored.db')
    with pytest.raises(GachaError):
        commit(other, archive)


def test_source_dates_regions_rules_preserved_and_conflicts_rejected(tmp_path):
    store = GachaStore(tmp_path/'source.db')
    doc = dict(document(), server_id='23003', account_region='EU')
    result = commit(store, doc)
    pity = result['summary']['pools'][0]['pity']
    assert pity['as_of'] == pity['latest_record_at'] == '2026-09-16 12:00:00'
    assert pity['confirmed_at'].endswith('+00:00')
    store.set_rule('77', dict(pool_id='Lottery_LimitedCharacter', s_hard_pity=90,
                            reset_reward_type='character', source_note='用户确认', confirmed=True))
    archive = store.export('77')
    assert archive['server_id'] == '23003'
    assert archive['account_region'] == 'EU'
    restored = GachaStore(tmp_path/'restored.db')
    assert restored.preview('77', archive)['imported_rules'][0]['s_hard_pity'] == 90
    commit(restored, archive)
    assert restored.summary('77')['pools'][0]['pity']['hard_pity_remaining'] == 88
    with pytest.raises(GachaError):
        store.preview('77', dict(doc, server_id='23004'))


def test_known_ledger_rows_missing_inside_claimed_segment_block_exactness(tmp_path):
    store = GachaStore(tmp_path/'overlap.db')
    full = document()
    commit(store, full)
    # A later "complete" file silently loses a known newest timestamp row.
    partial = document()
    partial['records'] = [r for r in partial['records'] if r['uid'] != 'fashion']
    assert commit(store, partial)['summary']['pools'][0]['pity']['status'] == 'unknown'


def test_commit_conflict_after_preview_rolls_back_earlier_inserts(tmp_path):
    store = GachaStore(tmp_path/'race.db')
    doc = document()
    p = store.preview('77', doc)
    racing = document()
    racing['records'] = [dict(racing['records'][1], reward_id='changed-after-preview')]
    commit(store, racing)
    with pytest.raises(GachaError):
        store.import_document('77', doc, preview_id=p['preview_id'])
    assert store.records('77')['total'] == 1


def test_fifty_thousand_rows_and_source_time_order(tmp_path, monkeypatch):
    import game_assistant.nte_gacha as module
    store = GachaStore(tmp_path/'large.db')
    base = document()['records'][0]
    rows = [dict(base, uid=f'row-{i}', timestamp_group_ordinal=i) for i in range(50_000)]
    doc = dict(document(), records=list(reversed(rows)))
    result = commit(store, doc)
    assert result['imported'] == 50_000
    assert result['summary']['pools'][0]['pity']['count'] == 50_000
    decode = module.json.loads
    decoded = []
    def track(raw):
        decoded.append(raw)
        return decode(raw)
    monkeypatch.setattr(module.json, 'loads', track)
    page = store.records('77', limit=2)
    assert page['total'] == 50_000
    assert [row['uid'] for row in page['records']] == ['row-0', 'row-1']
    assert len(decoded) == 2


def test_existing_ledger_pagination_keeps_order_pool_and_role_boundaries(tmp_path):
    import json
    import sqlite3
    path = tmp_path/'existing.db'
    rows = document()['records']
    extra = dict(rows[0], uid='other-pool', pool_group_id='Arc_MiracleBox')
    rows += [extra, dict(rows[0], uid='older', timestamp='2026-09-15 12:00:00')]
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE records (role TEXT, pool TEXT, uid TEXT, payload TEXT, PRIMARY KEY(role,pool,uid))')
        for role in ('77', '88'):
            db.executemany('INSERT INTO records VALUES(?,?,?,?)', [
                (role, row['pool_group_id'], row['uid'], json.dumps(row)) for row in reversed(rows)])
    store = GachaStore(path)
    assert [row['uid'] for row in store.records('77', limit=3, offset=1)['records']] == [
        'new', 'fashion', 'gift']
    page = store.records('77', 'Lottery_LimitedCharacter', limit=2, offset=3)
    assert page['total'] == 5
    assert [row['uid'] for row in page['records']] == ['old-s', 'older']
    assert store.records('missing')['total'] == 0
    assert GachaStore(path).records('77') == store.records('77')


def test_mystery_box_counts_single_pulls_not_reward_quantity(tmp_path):
    store = GachaStore(tmp_path/'mystery.db')
    doc = document()
    pool = 'Gashapon_MysteryBox'
    doc['banner']['id'] = pool
    doc['records'] = [dict(row, pool_group_id=pool, result_type='single_pull',
                           source_type='mystery_box', quantity=20) for row in doc['records'][:2]]
    result = commit(store, doc)['summary']['pools'][0]
    assert result['total_pulls'] == 2
    assert result['pity']['status'] == 'unknown'


def test_multi_batch_archive_requires_segments_and_restores_without_upgrading(tmp_path, monkeypatch):
    import game_assistant.nte_gacha as module
    monkeypatch.setattr(module, 'MAX_RECORDS', 5)
    store = GachaStore(tmp_path/'multi.db')
    commit(store, document())
    older = document()
    older['records'] = [dict(row, uid='older-'+row['uid'], timestamp='2026-09-15 12:00:00') for row in older['records']]
    commit(store, older)
    with pytest.raises(GachaError, match='分段'):
        store.export('77')
    restored = GachaStore(tmp_path/'pages.db')
    offset = 0
    while offset is not None:
        page = store.export('77', offset=offset, limit=3)
        assert len(page['records']) <= 3
        assert page['export_page']['total'] == 8
        assert all(not c['latest_confirmed'] and not c['continuity_confirmed'] for c in page['coverage'])
        commit(restored, page)
        offset = page['export_page']['next_offset']
    assert restored.summary('77')['total_records'] == 8
    assert restored.summary('77')['pools'][0]['pity']['status'] == 'unknown'


def test_export_page_shrinks_to_fit_real_json_bytes(tmp_path, monkeypatch):
    import json
    import game_assistant.nte_gacha as module
    store = GachaStore(tmp_path/'bytes.db')
    doc = document()
    for row in doc['records']:
        row['reward_name'] = '物' * 200
    commit(store, doc)
    monkeypatch.setattr(module, 'MAX_EXPORT_BYTES', 2200)
    with pytest.raises(GachaError, match='分段'):
        store.export('77')
    page = store.export('77', offset=0, limit=4)
    assert 0 < page['export_page']['limit'] < 4
    assert page['export_page']['next_offset'] == page['export_page']['limit']
    assert len(json.dumps(page, ensure_ascii=False, separators=(',', ':')).encode()) <= 2200


def rejection(call):
    with pytest.raises(GachaError) as error:
        call()
    return error.value.status, str(error.value)


@pytest.mark.parametrize('spot', ['banner', 'record', 'rule', 'archive_rule', 'archive_coverage'])
@pytest.mark.parametrize('bad', [['Lottery_LimitedCharacter'], {'id': 'Lottery_LimitedCharacter'}, 7])
def test_wrongly_typed_pool_id_is_rejected_like_an_unknown_pool(tmp_path, spot, bad):
    source = GachaStore(tmp_path/'source.db')
    commit(source, document())
    rule = dict(pool_id='Lottery_LimitedCharacter', s_hard_pity=90, reset_reward_type='character',
                source_note='n', confirmed=True)
    source.set_rule('77', rule)
    archive = source.export('77')

    def attempt(value):
        store = GachaStore(tmp_path/'target.db')
        doc, restored = document(), copy.deepcopy(archive)
        if spot == 'banner':
            doc['banner']['id'] = value
        elif spot == 'record':
            doc['records'][0]['pool_group_id'] = value
        elif spot == 'rule':
            return store.set_rule('77', dict(rule, pool_id=value))
        elif spot == 'archive_rule':
            restored['rules'][0]['pool_id'] = value
            doc = restored
        else:
            restored['coverage'][0]['pool_id'] = value
            doc = restored
        return store.preview('77', doc)

    unknown = rejection(lambda: attempt('Unknown_Pool'))
    assert unknown[0] == 422
    assert rejection(lambda: attempt(bad)) == unknown


@pytest.mark.parametrize('preview_id', ['é', '预览', 'abcé'])
def test_non_ascii_preview_id_is_a_changed_preview_not_a_crash(tmp_path, preview_id):
    store = GachaStore(tmp_path/'g.db')
    status, message = rejection(lambda: store.import_document('77', document(), preview_id=preview_id))
    assert status == 409
    assert (status, message) == rejection(lambda: store.import_document('77', document(), preview_id='abc'))


def test_analytics_same_second_full_ledger_months_duplicates_and_isolation(tmp_path):
    store = GachaStore(tmp_path / 'analytics.db')
    doc = document()
    newest, _, _, oldest = doc['records']
    doc['records'] += [dict(newest, uid=str(i), timestamp_group_ordinal=i) for i in range(4, 60)]
    doc['records'].append(dict(oldest, uid='aug', timestamp='2026-08-31 23:59:59',
                               timestamp_group_ordinal=0, reward_name='测试角色'))
    newest.update(reward_rank='S', reward_type='character')
    analytics = commit(store, doc)['summary']['analytics']
    assert analytics == commit(store, doc)['summary']['analytics']
    assert analytics['updated_at'].endswith('+00:00')
    pool, = analytics['pools']
    assert (pool['total'], pool['coverage']) == (60, 'lower_bound')
    assert pool['months'] == {'2026-09': 59, '2026-08': 1}
    assert pool['pity'] == 0 and pool['pity_status'] == 'exact'
    assert [e['interval'] for e in pool['events']] == [2, 57, None]
    assert pool['events'][-1]['name'] == '测试角色'
    assert all(e['up'] is None for e in pool['events'])
    assert store.summary('88')['analytics']['pools'] == []


@pytest.mark.parametrize('gap', ['warning', 'ocr', 'unknown', 'order', 'split', 'omission'])
def test_analytics_never_bridges_unproven_segments(tmp_path, gap):
    store = GachaStore(tmp_path / 'gaps.db')
    doc = document()
    rows = doc['records']
    rows[0].update(reward_rank='S', reward_type='character')
    if gap == 'warning':
        doc['scan']['pages_seen'] = [1, 3]
    elif gap == 'ocr':
        for row in rows:
            row['uid'] = 'ocr:' + row['uid']
    elif gap == 'unknown':
        rows[1]['reward_rank'] = 'future'
    elif gap == 'order':
        rows[-1]['timestamp_group_ordinal'] = 4
    else:
        rows[-1].update(timestamp='2026-09-01 00:00:00', timestamp_group_ordinal=0)
        if gap == 'split':
            commit(store, dict(doc, records=[rows.pop()]))
        else:
            extra = dict(rows[1], uid='extra', timestamp='2026-09-02 00:00:00', timestamp_group_ordinal=0)
            commit(store, dict(doc, records=[extra]))
    pool, = commit(store, doc)['summary']['analytics']['pools']
    assert [e['interval'] for e in pool['events']] == [None, None]


def test_analytics_arc_and_box_do_not_mix(tmp_path):
    store = GachaStore(tmp_path / 'arc.db')
    for pool, source in [('Arc_MiracleBox', 'miracle_box'), ('Gashapon_MysteryBox', 'mystery_box')]:
        doc = document()
        doc['banner']['id'] = pool
        for row in doc['records']:
            row.update(pool_group_id=pool, source_type=source, result_type='single_pull',
                       reward_type='arc', quantity=9)
        result = commit(store, doc)
    arc, box = result['summary']['analytics']['pools']
    assert arc['total'] == box['total'] == 4
    assert [e['interval'] for e in arc['events']] == [1, 1, None]
    assert box['pity'] is None and not box['events']


def test_analytics_distinguishes_zero_from_unknown(tmp_path):
    for kind, expected in [('points_gift', 0), ('future', None)]:
        store = GachaStore(tmp_path / f'{kind}.db')
        doc = document()
        doc['records'] = [dict(doc['records'][0], result_type=kind)]
        pool, = commit(store, doc)['summary']['analytics']['pools']
        assert pool['total'] == expected
        assert pool['pity'] == expected
        assert pool['pity_status'] != 'exact'
        assert pool['coverage'] == ('unknown' if expected is None else 'lower_bound')
