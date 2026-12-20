from copy import deepcopy
import csv
from datetime import datetime, timezone
from pathlib import Path

import pytest

from game_assistant.guide_batch import batch, check_batch, KEYS
from game_assistant.qq.guides import catalog, endfield_catalog, reply, _can_replace
from game_assistant.qq.assets import safe_public_url


def test_all_wiki_skill_images_reach_qq_including_both_passives():
    from game_assistant.qq.guides import _extra_icons, _wuwa_hints
    rows = {row['id']:row for row in catalog()['guides']['wuthering_waves']}
    for cid, entry in _extra_icons()['wikiSkills'].items():
        row = rows[cid]
        hints = set(_wuwa_hints(row))
        for kind, group in entry['skills'].items():
            assert len(group) == (2 if kind=='固有技能' else 1)
            for skill in group:
                assert skill['name'].strip()
                assert safe_public_url(skill['icon']) in hints.intersection(row['asset_hints'])


def test_all_reviewed_pages_resolve_for_both_catalogs():
    data = batch()
    check_batch(data)
    with (Path(__file__).parents[1]/'docs/guide-ocr-pages.csv').open(encoding='utf8') as stream:
        pages = {(p['post_id'], p['page']):(p['sha256'],int(p['ocr_lines'])) for p in csv.DictReader(stream)}
    for pid, source in data['sources'].items():
        for num, evidence in source['pages'].items():
            assert pages[pid,num] == (evidence['sha256'],evidence['lines'])
    rows = {**catalog()['guides'], 'endfield':endfield_catalog()}
    assert {game:len(items) for game,items in rows.items()} == {
        'nte':27, 'wuthering_waves':65, 'endfield':36}
    for game,items in rows.items():
        records = {item['id']:item for item in items}
        for item in items:
            assert safe_public_url(item.get('image')) and item['image'] in item['asset_hints']
        for record in data[game]:
            guide = records[record['id']]
            assert guide['name'] == record['name']
            if game != 'wuthering_waves':
                assert set(record['blocks']) == set(KEYS)
            for key, block in record['blocks'].items():
                wanted = 'sheet_'+key if game=='endfield' else key
                section, = [s for s in guide['sections'] if s['key']==wanted]
                assert section['text'] == block['summary']
                assert str(section['sourceId']) == block['post']
                assert any(str(s['id'])==block['post'] for s in guide['sources'])


def test_export_rejects_missing_evidence_or_cross_game_post():
    for change in ('duplicate', 'url', 'digest', 'lines', 'origin', 'empty'):
        data = deepcopy(batch())
        row = data['nte'][0]
        block = row['blocks']['weapons']
        source = data['sources'][row['post']]
        page = source['pages'][str(block['page'])]
        if change=='duplicate':
            data['nte'].append(row)
        elif change=='url':
            source['url'] += '?token=x'
        elif change=='digest':
            page['sha256'] = '0'
        elif change=='lines':
            page['lines'] = 0
        elif change=='origin':
            source['game'] = 'endfield'
        else:
            block['summary'] = ' '
        with pytest.raises(ValueError):
            check_batch(data)


def test_rover_ids_resolve_independently_and_stale_cache_cannot_replace():
    rovers = [r for r in catalog()['guides']['wuthering_waves'] if r['name']=='漂泊者']
    assert len(rovers)==8
    for row in rovers:
        name = '漂泊者·'+row['attribute']+'·'+row['id']
        _, snapshot = reply('wuthering_waves',name,datetime.now(timezone.utc))
        assert snapshot['display_data']['guide']['id']==row['id']
    original = {'sources':[{'version':'3.9'}, {'version':'3.10'}]}
    assert not _can_replace(original, {'sources':[{'version':'3.9'}]})
    assert not _can_replace(original, {'sources':[{'version':None}]})
    assert _can_replace(original, {'sources':[{'version':'3.11'}]})
