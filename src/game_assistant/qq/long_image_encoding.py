"""Encode at original dimensions. Preserve text geometry and never rescale fonts."""
import io
from PIL import Image
MAX_BYTES=1048576
# The server's uplink to QQ can drop to tens of KB/s; larger renders take the
# JPEG path at original dimensions so the upload fits its time limit.
LOSSLESS_BYTES=400*1024


def encode_sheet(png,max_bytes=MAX_BYTES):
    """The pictures are mostly photographs: JPEG 4:2:0, or the lossless PNG when it is small."""
    max_bytes=max(1,min(int(max_bytes),MAX_BYTES))
    if len(png)<=min(LOSSLESS_BYTES,max_bytes):
        return png,{'format':'png','quality':None,'palette':None,'method':'lossless'}
    with Image.open(io.BytesIO(png)) as image:rgb=image.convert('RGB')
    for quality in (82,78,74):
        buffer=io.BytesIO();rgb.save(buffer,'JPEG',quality=quality,optimize=True,progressive=True,subsampling=2)
        if buffer.tell()<=max_bytes:
            return buffer.getvalue(),{'format':'jpeg','quality':quality,'palette':None,'method':'JPEG 4:2:0; original dimensions'}
    raise ValueError('Image cannot meet current transport bytes without reducing dimensions')
