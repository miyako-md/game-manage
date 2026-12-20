"""Page-level OCR evidence shared by the guide editors, website and QQ export."""
from functools import lru_cache
import json
from pathlib import Path
import re

KEYS = ('weapons','teams','sets','stats','skills')
WW_KEYS = ('weapons','teams','echo_sets','echo_stats','skill_priority')
EF_LABELS = dict(zip(KEYS, ('武器选择','配队分工','装备套装','装备属性','技能优先级')))


@lru_cache(maxsize=1)
def batch():
    return json.loads(Path(__file__).with_name('guide_batch.json').read_text(encoding='utf8'))


def check_batch(data):
    """Fail the export if a released block loses its reviewed page or post."""
    seen = set()
    for game in ('nte', 'endfield', 'wuthering_waves'):
        for row in data[game]:
            identity = (game, row['id'])
            if identity in seen or not row['name'].strip() or not row['blocks']:
                raise ValueError('重复或空的核对记录')
            seen.add(identity)
            for key, block in row['blocks'].items():
                if key not in (WW_KEYS if game=='wuthering_waves' else KEYS) or not block['summary'].strip():
                    raise ValueError('攻略区块缺少正文')
                source = data['sources'][block['post']]
                pid = block['post']
                page = source['pages'][str(block['page'])]
                if (source['game'] != game or not source['title'] or not source['author']
                        or not pid.isdecimal() or type(block['page']) is not int or block['page'] < 1
                        or not re.fullmatch('[0-9a-f]{64}', page['sha256']) or page['lines'] < 1):
                    raise ValueError('原图页证据不完整')
                if game == 'nte' and (row['post'] != pid or block['page'] not in row['originalPages']):
                    raise ValueError('异环条目须来自本角色对应原帖页')
                prefix = {'nte':'https://www.tajiduo.com/bbs/index.html#/post?postId=',
                          'wuthering_waves':'https://www.kurobbs.com/forum/post/',
                          'endfield':'https://www.taptap.cn/moment/'}[game]
                if source['url'] != prefix + pid + ('&id=2' if game=='nte' else ''):
                    raise ValueError('非规范来源地址')
            if game == 'nte':
                if set(row['blocks']) != set(KEYS) or not row.get('teams') or not row.get('weapons'):
                    raise ValueError('异环完整摘要缺项')
                for team in row['teams']:
                    if (len(set(team)) != 4 or row['name'] not in team
                            or any(name not in row['blocks']['teams']['summary'] for name in team)):
                        raise ValueError('配队与原图摘要不一致')


def nte_editions():
    for row in batch()['nte']:
        post = batch()['sources'][row['post']]
        yield {**post, **row, 'checked': batch()['checked']}


def endfield_sections(row):
    sheet = next((r for r in batch()['endfield'] if r['id']==row['id'] and r['name']==row['name']), None)
    if not sheet:
        return [], []
    sources = {}
    sections = []
    for key in KEYS:
        block = sheet['blocks'].get(key)
        if not block:
            continue
        pid = block['post']
        post = batch()['sources'][pid]
        version = post['version']
        sources[pid] = dict(id=pid, author=post['author'], title=post['title'], version=version, url=post['url'])
        locator = f"第 {block['page']} 页 · {post['author']} · " + ('V'+version if version else '版本未确认')
        sections.append(dict(key='sheet_'+key, title='一图流 · '+EF_LABELS[key],
                             text=block['summary'], sourceId=pid, locator=locator))
    return list(sources.values()), sections
