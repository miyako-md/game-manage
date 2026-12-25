"""Keep the addresses of private requests out of every log.

HTTPX INFO records carry the whole address (QR key, one-time ticket, grant token) and httpcore DEBUG
records may carry Set-Cookie. Only the records of the calling task are dropped, so concurrent
collectors and other applications keep their logging.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import logging

_private = ContextVar('private_request', default=False)


class _PrivateRequestFilter(logging.Filter):
    def filter(self, record):
        return not _private.get()


for _name in ('httpx', 'httpcore.connection', 'httpcore.http11', 'httpcore.http2', 'httpcore.proxy', 'httpcore.socks'):
    logging.getLogger(_name).addFilter(_PrivateRequestFilter())


@contextmanager
def private_requests():
    """For the requests made inside, and by tasks started inside."""
    token = _private.set(True)
    try:
        yield
    finally:
        _private.reset(token)
