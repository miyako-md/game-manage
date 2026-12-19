"""Administrator-only operational checks. No account identifiers or notification bodies."""
import asyncio
import os
import subprocess
import time
from datetime import datetime, timezone, timedelta

from fastapi import Depends, HTTPException
from .identity.dependencies import require_user


def backup_status(props, now):
    values = dict(row.split('=', 1) for row in props.splitlines() if '=' in row)
    try:
        stamp = datetime.strptime(values['ExecMainExitTimestamp'].split(' ', 1)[1],
                                  '%Y-%m-%d %H:%M:%S UTC').replace(tzinfo=timezone.utc)
    except (ValueError, KeyError, IndexError):
        return dict(state='unknown', message='未取得备份任务记录')
    if values.get('Result') != 'success' or values.get('ExecMainStatus') != '0':
        return dict(state='warning', message='上次备份失败，请核对任务日志与备份程序版本', checked_at=stamp)
    if now - stamp > timedelta(hours=27):
        return dict(state='warning', message='超过 27 小时未完成备份，请检查定时器', checked_at=stamp)
    return dict(state='ok', message='最近一次任务成功', checked_at=stamp)


def _backup():
    try:
        props = subprocess.run(
            ['/usr/bin/systemctl', 'show', 'game-manage-cloud-trial-backup.service',
             '-p', 'Result', '-p', 'ExecMainExitTimestamp', '-p', 'ExecMainStatus'],
            env={'LC_ALL':'C', 'TZ':'UTC'}, capture_output=True, text=True, timeout=3, check=True,
        ).stdout if os.name == 'posix' else ''
    except (OSError, subprocess.SubprocessError):
        props = ''
    return backup_status(props, datetime.now(timezone.utc))


def queue_status(count, oldest, last, now):
    late = oldest is not None and now.timestamp() - oldest >= 600
    silent = last is not None and now - last > timedelta(minutes=5)
    if late or silent:
        msg = '队列积压超过 10 分钟' if late else '超过 5 分钟未拉取'
        return dict(state='warning', message=f'{msg}，检查插件和隧道', checked_at=last, pending=count)
    return dict(state='ok' if last else 'unknown', message=f'待发送 {count} 条' if last else '等待首次拉取',
                checked_at=last, pending=count)


def install_dashboard_status(app, public, store, settings):
    from .cloud_app import allow_cloud_route
    created = datetime.now(timezone.utc)
    lock = asyncio.Lock()
    expires = 0
    cached = None

    @app.get('/api/admin/dashboard-status')
    async def dashboard_status(principal=Depends(require_user)):
        nonlocal expires, cached
        if not principal.is_admin:
            raise HTTPException(403, 'admin_required')
        async with lock:
            if cached is not None and time.monotonic() < expires:
                return cached
            from .sources.calendar_health import calendar_health
            games = {}
            for game in public.sources:
                try:
                    games[game] = calendar_health(public, game)
                except Exception:
                    games[game] = dict(state='unknown', issues=['暂时无法核对日历'])
            now = datetime.now(timezone.utc)
            if str(settings.qq_app_id).startswith('onebot:'):
                with store.lock:
                    count, oldest = store.db.execute(
                        "SELECT count(*), min(created_at) FROM bot_notices WHERE status='pending'").fetchone()
                last = getattr(app.state, 'last_notice_pull', None)
                queue = queue_status(count, oldest, last, now)
                if not last and now - created > timedelta(minutes=5):
                    queue.update(state='warning', message='服务启动后未收到拉取，请检查插件和隧道')
            else:
                queue = dict(state='disabled', message='未启用群通知')
            cached = dict(games=games, queue=queue, backup=await asyncio.to_thread(_backup))
            expires = time.monotonic() + 30
            return cached

    allow_cloud_route(app, '/api/admin/dashboard-status', ['GET'])
