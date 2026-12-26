"""Opt-in Windows CI partition. Keep each module and its fixtures together."""

import pytest

SHARDS = ('accounts', 'cloud', 'remaining')


def pytest_addoption(parser):
    parser.addoption('--ci-shard', choices=SHARDS, required=True)


def shard(nodeid):
    # Boundaries chosen from the Windows timing profile. Any new path falls
    # into exactly one range, including modules outside the tests directory.
    path = nodeid.partition('::')[0].replace('\\', '/')
    if path < 'tests/test_bot':
        return 'accounts'
    if path < 'tests/test_deadline':
        return 'cloud'
    if path < 'tests/test_qq':
        return 'accounts'
    if path < 'tests/test_qq_web':
        return 'cloud'
    return 'remaining'


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    selected = config.getoption('--ci-shard')
    keep, other = [], []
    for item in items:
        (keep if shard(item.nodeid) == selected else other).append(item)
    config.hook.pytest_deselected(items=other)
    items[:] = keep
