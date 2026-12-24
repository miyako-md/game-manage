from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256

import pytest

from game_assistant import guide_ocr as ocr
from game_assistant.nte_guides_catalog import guide_catalog
from game_assistant.qq.guides import reply
from game_assistant.qq.browser_rendering import validate_snapshot
from game_assistant.qq.cards import card_to_text


@pytest.mark.parametrize('game,role,expected', [
    ('nte','妮夏',['e8=Q#','达芙蒂尔','恶魔之血','攻击力百分比','变轨技能']),
    ('wuthering_waves','穗穗',['栖霞饮露','千咲','羽落空尘','260%','解放＞变奏']),
    ('endfield','伊冯',['领航者','阿列什','工具组','智识','专三']),
])
def test_reviewed_cards_no_ocr_or_external_links(monkeypatch,game,role,expected):
    monkeypatch.setattr(ocr,'load_ocr_engine',lambda: pytest.fail('OCR in QQ request'))
    ocr.check_reviews(ocr.reviews())
    card,snapshot=reply(game,role,datetime.now(timezone.utc))
    text=card_to_text(card)
    guide=validate_snapshot(snapshot)['display_data']['guide']
    sheet=next(r for r in ocr.reviews() if r['game']==game)
    sections=[s for s in guide['sections'] if s['sourceId']==sheet['post']]
    assert len(sections)==5
    assert all(s['text'] and '第 ' in s['note'] for s in sections)
    assert all(value in text for value in expected)
    assert 'http' not in text and '补充资料' not in text
    if game=='endfield':
        assert all('版本未确认' in s['note'] for s in sections)
    if game=='nte':
        assert len(guide['sources'])==1 and guide['sources'][0]['version']=='1.6'
        assert not any('查看原图' in s['text'] for s in sections)


def test_low_confidence_missing_page_changed_version_and_layout(tmp_path,monkeypatch):
    row = deepcopy(ocr.reviews()[0])
    before=deepcopy(row)
    spec=row['pages']['1']
    meta={k:row[k] for k in ('game','post','version','name','url')}
    class Picture:
        shape=(spec['height'],spec['width'],3)
        def __getitem__(self, key):
            return self
    monkeypatch.setattr(ocr,'load_image',lambda _:Picture())
    engine=lambda image: [([[0,0]],'识别结果',0.37)]
    assert ocr.stage(row,tmp_path,engine,meta)['pages']['1']['status']=='missing'
    (tmp_path/spec['file']).write_bytes(b'changed')
    result=ocr.stage(row,tmp_path,engine,meta)
    assert result['pages']['1']['status']=='layout_pending'
    assert not result['pages']['1']['blocks']
    assert row==before
    spec['sha256']=sha256(b'changed').hexdigest()
    for change in [dict(version='1.7'),dict(name='黑羽'),dict(post='999')]:
        result=ocr.stage(row,tmp_path,engine,dict(meta,**change))
        assert result['reason']=='source_conflict' and not result['pages']['1']['blocks']
    result=ocr.stage(row,tmp_path,engine,meta)
    assert result['status']=='pending'
    assert result['pages']['1']['blocks']['identity']['status']=='uncertain'
    row['blocks']['teams']['verified']=False
    with pytest.raises(ValueError):
        ocr.check_reviews([row])


def test_new_post_does_not_relabel_reviewed_summary():
    new=dict(id=561881,role='妮夏',version='1.7',url='https://www.tajiduo.com/',author='作者',
             title='新版',published_at='2026-12-20',images=2)
    catalog=guide_catalog([new])
    role=next(r for r in catalog['guides'] if r['name']=='妮夏')
    assert role['newer_source']['version']=='1.7'
    assert role['source_id']==561880
    assert next(s for s in catalog['sources'] if s['id']==role['source_id'])['version']=='1.6'
    card,_=reply('nte','安魂曲',datetime.now(timezone.utc))
    assert len(card['sections'])==5 and '还没有整理出文字' not in card_to_text(card)


def test_blank_sections_are_not_counted_as_advice(monkeypatch):
    from game_assistant.qq import guides
    catalog = deepcopy(guides.catalog())
    row = next(g for g in catalog['guides']['nte'] if g['name']=='安魂曲')
    for part in row['sections'][-2:]:
        part.update(text='', items=[], note='待核验')
    monkeypatch.setattr(guides, 'catalog', lambda:catalog)
    card,_=reply('nte','安魂曲',datetime.now(timezone.utc))
    assert len(card['sections'])==3 and '还没有整理出文字：卡带词条、技能加点' in card_to_text(card)
