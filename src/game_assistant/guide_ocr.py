"""Offline editorial step. Only committed reviews are visible to the apps."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from .nte_ocr import load_image, load_ocr_engine, ocr_lines


@lru_cache(maxsize=1)
def reviews():
    return json.loads(Path(__file__).with_name('guide_image_reviews.json').read_text(encoding='utf8'))


def review_digest(row):
    # A change to any page, crop, version or wording requires fresh sign-off.
    scope = {k:v for k,v in row.items() if k != 'approval'}
    return sha256(json.dumps(scope, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def check_reviews(rows):
    identities = set()
    for row in rows:
        identity = (row['game'], row['id'])
        keys = {'teams', 'weapons', 'sets', 'stats', 'skills'}
        if row['game'] == 'wuthering_waves':
            keys = {'teams', 'weapons', 'echo_sets', 'echo_stats', 'skill_priority'}
        if (identity in identities or row['game'] not in ('nte','endfield','wuthering_waves')
                or row['name'] not in row['title'] or not row['author'] or not row['checked']
                or not row['url'].startswith('https://') or row['post'] not in row['url']
                or not row['pages'] or row['version'] and 'V'+row['version'] not in row['title']):
            raise ValueError('核对角色、原帖和版本')
        prefix = {'nte':'https://www.tajiduo.com/bbs/index.html#/post?postId=',
                  'wuthering_waves':'https://www.kurobbs.com/forum/post/',
                  'endfield':'https://www.taptap.cn/moment/'}[row['game']]
        url = prefix + row['post'] + ('&id=2' if row['game']=='nte' else '')
        if not row['post'].isdigit() or row['url'] != url or review_digest(row) != row.get('approval'):
            raise ValueError('原帖或核验记录已变化，需重新核对')
        identities.add(identity)
        for key, block in row['blocks'].items():
            page = row['pages'][str(block['page'])]
            x, y, right, bottom = block['box']
            if (block.get('ocr') not in ('uncertain','review') or key not in keys | {'identity'} or not block.get('verified') or not block['summary'].strip()
                    or len(page['sha256']) != 64 or not (0 <= x < right <= page['width']
                    and 0 <= y < bottom <= page['height'])):
                raise ValueError('区块未核验或定位异常')
        if set(row['blocks']) != keys | {'identity'}:
            raise ValueError('缺少核验区块')


def stage(row, folder, engine, metadata):
    """Compare the source at intake, OCR known regions, quarantine any changed layout."""
    expected = ('game', 'name', 'post', 'version', 'url')
    same = all(k in metadata and metadata[k] == row[k] for k in expected)
    result = {'source': {k:metadata.get(k) for k in expected}, 'previous': row['post'],
              'status':'pending', 'reason':None if same else 'source_conflict', 'pages':{}}
    for number, spec in row['pages'].items():
        record = result['pages'][number] = {'blocks':{}, 'status':'missing'}
        path = (folder / spec['file']).resolve()
        if path.parent != folder.resolve():
            raise ValueError('原图必须位于审核目录')
        try:
            if not 0 < path.stat().st_size <= 24 * 1024**2:
                continue
            digest = sha256(path.read_bytes()).hexdigest()
            record['sha256'] = digest
            image = load_image(str(path))
            height, width = image.shape[:2]
            record.update(width=width, height=height)
            if not same or digest != spec['sha256'] or (height,width) != (spec['height'],spec['width']):
                record.update(status='layout_pending', unassigned=ocr_lines(engine,image))
                continue
            record['status'] = 'matched'
            for key, block in row['blocks'].items():
                if str(block['page']) != number:
                    continue
                x,y,right,bottom = block['box']
                lines = ocr_lines(engine, image[y:bottom,x:right])
                # Even a confident OCR hit is a candidate. Icons, order signs and
                # equipment names require a separate check against the post.
                status = 'review' if lines and all(score >= .92 for _,score in lines) else 'uncertain'
                record['blocks'][key] = dict(box=block['box'], lines=lines, status=status)
        except FileNotFoundError:
            continue
        except (OSError, ValueError, RuntimeError) as error:
            record['status'] = 'unreadable'
            record['error'] = type(error).__name__
    return result


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--game', required=True)
    parser.add_argument('--id', required=True)
    parser.add_argument('--template', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    templates = json.loads(args.template.read_text(encoding='utf8')) if args.template else reviews()
    row = next(r for r in templates if r['game']==args.game and r['id']==args.id)
    metadata = json.loads((args.folder/'metadata.json').read_text(encoding='utf8'))
    result = stage(row, args.folder, load_ocr_engine(), metadata)
    with args.out.open('x',encoding='utf8') as dest:
        json.dump(result,dest,ensure_ascii=False,indent=2)


if __name__ == '__main__':
    main()
