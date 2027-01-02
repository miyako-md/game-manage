// Shared by navigation, search, the Windows dashboard and the archive views.
// Only the archive page needs the much larger portrait indexes.
export const archiveTabs = { gacha: '抽卡统计', records: '逐抽明细', plan: '攒抽规划', import: '导入与备份' }
export const archives = {
  arknights: {
    mark: '舟', icon: '/game-icons/arknights-mark.svg', resource: '理智',
    title: '明日方舟', english: 'ARKNIGHTS', action: '寻访', high: 6, currency: '合成玉', unit: 600, ticket: '单抽寻访凭证',
    pools: { normal: '标准寻访', classic: '中坚寻访' }, priority: ['normal','classic'],
    formats: '官网助手、ArkRecord、arklog 或寻访 JSON',
    intro: '登录鹰角通行证可直接刷新。更早的记录可以从备份导入，也可以从截图补录。',
  },
  star_rail: {
    mark: '穹', icon: '/game-icons/star_rail-mark.svg', resource: '开拓力', short: '星穹铁道',
    title: '崩坏：星穹铁道', english: 'HONKAI: STAR RAIL', action: '跃迁', high: 5, currency: '星琼', unit: 160, ticket: '星轨专票',
    pools: { 1:'群星跃迁', 2:'始发跃迁', 11:'角色活动跃迁', 12:'光锥活动跃迁', 21:'角色联动跃迁', 22:'光锥联动跃迁' },
    priority: ['11','12','1','2','21','22'], formats: 'UIGF 4、SRGF 1.0 或跃迁 JSON',
    intro: '官方统计可直接查看五星和垫抽。要逐抽筛选或长期备份，可另外导入跃迁明细。',
  },
}
export const archiveCovers = Object.freeze({
  arknights: 'https://web.hycdn.cn/arknights/official/pic/20210401/cd5d7b09e0ed9271cda2b66e1c9c74b3.png',
  star_rail: 'https://upload-os-bbs.hoyolab.com/upload/2023/04/26/3ecce5eb55ca6366beb92889d1767022_8192434772537792411.png',
})
export const archiveIcons = Object.freeze({
  arknights: 'https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/c7/05/61/c705618e-f3b5-ccfc-9373-80d2bdf9a48b/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
  star_rail: 'https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/30/f3/ef/30f3ef58-5d14-ee27-ccfa-afa20ff6f1d5/AppIcon-0-0-1x_U007emarketing-0-8-0-85-220.png/512x512bb.jpg',
})
