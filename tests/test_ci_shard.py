import pytest

from scripts.ci_shard import shard


@pytest.mark.parametrize(('path', 'expected'), [
    ('tests/test_accounts.py', 'accounts'),
    ('tests/test_bot.py', 'cloud'),
    ('tests/test_cloud.py', 'cloud'),
    ('tests/test_deadline.py', 'accounts'),
    ('tests/test_qp.py', 'accounts'),
    ('tests/test_qq.py', 'cloud'),
    ('tests/test_qq_wa.py', 'cloud'),
    ('tests/test_qq_web.py', 'remaining'),
    ('tests/test_qq_web_login.py', 'remaining'),
    ('tests/test_sync.py', 'remaining'),
])
def test_shard_keeps_module_together(path, expected):
    for module in (path, path.replace('/', '\\')):
        assert shard(module) == expected
        assert shard(f'{module}::test_one') == expected
        assert shard(f'{module}::TestGroup::test_two[tests/test_qq_web.py::case]') == expected
