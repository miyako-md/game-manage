# 将本机抽卡档案迁到云端

适用于离线迁移到**新目录**。只迁几份抽卡记录时，也可以在本机导出备份，登录本人网站账号后导入。常规云端整库备份和恢复沿用原流程。

## 按游戏和 UID 指定归属

停止本机服务，准备一致的 SQLite 离线备份。将源数据库放在单独目录。已开通用户的站点身份库备份、映射文件和输出目录都应放在源目录外。每个游戏 UID 在原有 v1 映射的 `datasets` 中单列一项，保留其他游戏原有的映射和排除说明。

```json
{
  "version": 1,
  "identity_database": "identity-backup.db",
  "datasets": [
    {"database": "assistant.db", "kind": "draw_archive", "owner": "local", "game": "arknights", "uid": "00123456", "user_id": "site-user-a"},
    {"database": "assistant.db", "kind": "draw_archive", "owner": "local", "game": "star_rail", "uid": "100000001", "user_id": "site-user-b"}
  ]
}
```

`database` 相对源目录，`identity_database` 相对映射文件。用实际的游戏 UID 字符串和本人网站的 `user_id` 替换示例值，保留前导零。来源必须是 `local`，无需填写社区授权或角色 ID。空档案表无需映射。请妥善保管含 UID 的映射文件。

## 先预览再写入

在已安装本项目的 Python 环境中运行。预览报告文件和目标目录应使用尚未占用的路径。

```sh
python -m game_assistant.migrations.cli preview --source legacy --mapping mapping.json --output preview.json
python -m game_assistant.migrations.cli apply --source legacy --mapping mapping.json --destination cloud-new
```

只有预览的 `ready` 为 `true` 且归属已核对时才执行第二条命令。缺失或重复的映射、停用的用户、来源冲突、未知表和校验失败的档案都会阻止发布。相同备份按档案去重，报告按 UID 档案行计数。每位用户每款游戏最多 20 个 UID。

核对 `cloud-new/report.json` 中的 `checks.reconciled`。记录和攒抽规划保存在 `snapshots.db`，网站登录后按归属读取。迁移不会自动切换线上服务。原有登录会话和社区授权按原迁移流程失效，启用新目录前仍需配置密钥并重新授权。
