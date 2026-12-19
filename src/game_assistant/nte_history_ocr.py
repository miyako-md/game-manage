"""Offline recognition of user-selected NTE history screenshots. No paths or URLs."""
import io
import re
import threading
import unicodedata
from functools import lru_cache

from .nte_gacha import GachaError

_LOCK = threading.Lock()
_TIME = re.compile(r'(20\d\d)[./-](\d{1,2})[./-](\d{1,2})(\d{2}):(\d\d):(\d\d)')
_POOLS = {'限定棋盘': 'Lottery_LimitedCharacter', '限定角色棋盘': 'Lottery_LimitedCharacter',
          '标准棋盘': 'Lottery_Permanent', '常驻棋盘': 'Lottery_Permanent', '弧盘研募': 'Arc_MiracleBox'}
_BONUS = {'集点赠礼': 'points_gift', '沉眠地': 'sleeping_land', '额外奖励': 'chase_reward'}


@lru_cache(maxsize=1)
def _engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


def recognize(raw):
    if not _LOCK.acquire(blocking=False):
        raise GachaError('正在识别另一张图片，请稍后重试', 429)
    try:
        from PIL import Image, ImageOps
        import numpy as np
        with Image.open(io.BytesIO(raw), formats=['PNG', 'JPEG', 'WEBP']) as image:
            if image.width * image.height > 12_000_000 or max(image.size) > 6000 or image.is_animated:
                raise GachaError('请使用单帧截图，最多 1200 万像素', 413)
            image.thumbnail((1920, 1440))
            pixels = np.asarray(ImageOps.exif_transpose(image).convert('RGB'))
        result, _ = _engine()(pixels[:, :, ::-1].copy(), use_cls=False)
        return parse(result or [], pixels.shape[1], pixels.shape[0])
    except ImportError:
        raise GachaError('本机未安装离线识别组件，请安装项目的 ocr 可选依赖', 503) from None
    except GachaError:
        raise
    except Exception:
        raise GachaError('无法识别图片，请选用清晰的 PNG、JPEG 或 WebP 截图') from None
    finally:
        _LOCK.release()


def parse(result, width, height):
    """Use timestamp anchors, then align columns by header or screen position."""
    cells = []
    for box, text, score in result:
        x = sum(p[0] for p in box) / (4 * width)
        y = sum(p[1] for p in box) / (4 * height)
        value = ''.join(unicodedata.normalize('NFKC', text).split())
        cells.append((x, y, value, float(score)))
    cells.sort(key=lambda item: item[1])
    pool, page, total = '', None, None
    name_x = None
    for x, y, text, _ in cells:
        if y < .5:
            pool = next((v for k, v in _POOLS.items() if k in text), pool)
            if text in ('道具名称', '道具名', '弧盘名称', '物品名称', '奖励名称'):
                name_x = x
        if y > .65:
            m = re.fullmatch(r'第?(\d{1,4})(?:页)?(?:/|共)(\d{1,4})页?', text)
            if m:
                page, total = map(int, m.groups())
            elif not page and .38 < x < .62 and re.fullmatch(r'第?\d{1,4}页?', text):
                page = int(re.search(r'\d+', text)[0])
    arc = pool == 'Arc_MiracleBox'
    name_x = name_x or (.31 if arc else .41)
    rows = []
    for x, y, text, score in cells:
        if x < .5 or not .18 < y < .92 or not re.search(r'20\d\d[./-]', text):
            continue
        nearby = sorted(c for c in cells if abs(c[1] - y) < .024)
        right = [c for c in nearby if c[0] > .55]
        match = _TIME.search(''.join(c[2] for c in right))
        timestamp = ''
        if match:
            yr, mo, day, hr, minute, sec = match.groups()
            timestamp = f'{yr}-{mo.zfill(2)}-{day.zfill(2)} {hr}:{minute}:{sec}'
        left = [c for c in nearby if .12 < c[0] < .62 and c[2] and not c[2].isdigit()]
        item = min(left, key=lambda c: abs(c[0]-name_x), default=None)
        name = item[2] if item else ''
        rank = re.search(r'[\[(]([SAB])[\])]', name)
        kind, roll, quantity = ('single_pull' if arc else ''), None, None
        for cx, _, value, _ in nearby:
            if not arc and cx < name_x - .07:
                if value in _BONUS:
                    kind = _BONUS[value]
                elif re.fullmatch('[1-6]点?', value):
                    kind, roll = 'dice', int(value[0])
            if not arc and name_x + .06 < cx < .66 and re.fullmatch(r'[xX×]?\d{1,5}', value):
                quantity = int(re.search(r'\d+', value)[0])
        confidence = min((c[3] for c in nearby), default=score)
        rows.append(dict(name=(name.replace(rank[0], '') if rank else name)[:100], timestamp=timestamp,
                         rank=rank[1] if rank else '', kind=kind, roll=roll, quantity=quantity,
                         confidence=round(confidence, 3) if item and match and kind else 0))
    return dict(pool=pool, page=page, total=total, rows=rows[:20])
