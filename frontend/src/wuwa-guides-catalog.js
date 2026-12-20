import batch from '../../src/game_assistant/guide_batch.json' with { type: 'json' }
// Public guide summaries checked against Kurobbs sources; see docs/wuwa-guides.md.
import checks from '../../src/game_assistant/guide_image_reviews.json' with { type: 'json' }
const catalog = {
  "updatedAt": "2026-09-25",
  "selection": "较新优先，旧版标注",
  "guides": [
    {
      "id": "1102",
      "name": "散华",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1482734021209260032",
          "title": "四星平民战神散华攻略",
          "url": "https://www.kurobbs.com/forum/post/1482734021209260032",
          "author": "蝉酱",
          "version": "3.1",
          "publishedAt": "2026-03-15 13:35",
          "kind": "candidate",
          "note": "版本攻略话题；包含武器、声骸、词条、技能和配队文字"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先千古洑流，次选赫奕流明；未到五链可考虑行进序曲补协奏。",
          "sourceId": "1482734021209260032",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "安可／散华／维里奈；湮灭漂泊者／散华／维里奈；椿／散华／维里奈。",
          "sourceId": "1482734021209260032",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "轻云出月五件套，43311；首位无常凶鹭。",
          "sourceId": "1482734021209260032",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 冷凝伤害；1C 攻击。副词条：双暴＞攻击百分比＞重击伤害。",
          "sourceId": "1482734021209260032",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "优先共鸣回路、共鸣解放；其余可先到 6 级。",
          "sourceId": "1482734021209260032",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1408",
      "name": "漂泊者",
      "attribute": "气动",
      "sources": [
        {
          "id": "1354967413796749312",
          "title": "【鸣潮V2.2角色攻略】——《气动主培养攻略一图流》",
          "url": "https://www.kurobbs.com/forum/post/1354967413796749312",
          "author": "洋芋睡醒没",
          "version": "2.2",
          "publishedAt": "2025-03-27 23:56",
          "kind": "candidate",
          "note": "标题明确气动主与 V2.2；另附 3.6 套装比较。排除同名提问帖"
        },
        {
          "id": "1548585561032036352",
          "title": "文徐：#实战与解析！气动主带荣光套还是流云套？#鸣潮3.6",
          "url": "https://www.kurobbs.com/forum/post/1548585561032036352",
          "author": "丶文徐",
          "version": "3.6",
          "publishedAt": "2026-09-13 06:46",
          "kind": "supplement",
          "note": "声骸套装比较视频"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原帖首选血誓盟约，次选赫奕流明；裁春、千古洑流等为备选。",
          "sourceId": "1354967413796749312",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "气动漂泊者／散华／维里奈；菲比／气动漂泊者／维里奈。",
          "sourceId": "1354967413796749312",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "辅助方向用隐世回光、鸣钟之龟；主 C 方向用流云逝尽之空、共鸣回响·芙露德莉斯。",
          "sourceId": "1354967413796749312",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 气动伤害；1C 攻击。原帖列双暴、技能伤害、攻击百分比与解放伤害为副词条方向。",
          "sourceId": "1354967413796749312",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "共鸣回路＞共鸣解放＞共鸣技能＞变奏技能＞常态攻击。",
          "sourceId": "1354967413796749312",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1503",
      "name": "维里奈",
      "attribute": "衍射",
      "sources": [
        {
          "id": "1483653240678543360",
          "title": "维神(维里奈)平民攻略",
          "url": "https://www.kurobbs.com/forum/post/1483653240678543360",
          "author": "蝉酱",
          "version": "3.1",
          "publishedAt": "2026-03-18 02:28",
          "kind": "candidate",
          "note": "版本攻略话题；另附 3.6 队伍手法参考"
        },
        {
          "id": "1549791310566789120",
          "title": "【鸣潮3.6】冥歌海虚上半手法（景-莫-维） 主C景燃-增伤莫特斐-增伤维里奈",
          "url": "https://www.kurobbs.com/forum/post/1549791310566789120",
          "author": "清晨不易",
          "version": "3.6",
          "publishedAt": "2026-09-16 14:37",
          "kind": "supplement",
          "note": "景燃队伍手法视频"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先奇幻变奏；可选渊海回声、鸣动仪-25型。",
          "sourceId": "1483653240678543360",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "可作通用治疗位；原帖示例为安可／散华／维里奈、湮灭漂泊者／散华／维里奈。",
          "sourceId": "1483653240678543360",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "隐世回光五件套，43311；无归的谬误偏增益，鸣钟之龟偏容错。",
          "sourceId": "1483653240678543360",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 治疗；3C 共鸣效率；1C 攻击。副词条优先效率，其次攻击百分比、固定攻击。",
          "sourceId": "1483653240678543360",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "治疗方向优先共鸣解放和共鸣回路。",
          "sourceId": "1483653240678543360",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1603",
      "name": "椿",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1354908038546968576",
          "title": "鸣潮角色 | V2.2椿培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1354908038546968576",
          "author": "轩儿Xuaner",
          "version": "2.2",
          "publishedAt": "2025-03-27 20:00",
          "kind": "candidate",
          "note": "标题明确 V2.2；完整养成一图流优先于较新但局部的手法帖"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先裁春；千古洑流可作替代；心之锚、飞景、不归孤军为四星方案。",
          "sourceId": "1354908038546968576",
          "locator": "原帖第 4 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "椿／洛可可／守岸人；椿／散华／守岸人；治疗位可按情况换维里奈。",
          "sourceId": "1354908038546968576",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "沉日劫明五件套、梦魇·无冠者；过渡可用沉日劫明两件＋不绝余音两件。",
          "sourceId": "1354908038546968576",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 湮灭＋湮灭或攻击；1C 攻击。副词条双暴＞攻击百分比＞普攻伤害＞效率。",
          "sourceId": "1354908038546968576",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "共鸣技能＞共鸣回路＝共鸣解放＞常态攻击＞变奏技能。",
          "sourceId": "1354908038546968576",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1110",
      "name": "穗穗",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1533054619949035520",
          "title": "鸣潮角色 | V3.5穗穗培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1533054619949035520",
          "author": "轩儿Xuaner",
          "version": "3.5",
          "publishedAt": "2026-08-01 10:11",
          "kind": "candidate",
          "note": "标题明确 V3.5"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "可选栖霞饮露；原帖另比较星序协响、奇幻变奏、渊海回声等充能武器，需结合队伍与治疗需求。",
          "sourceId": "1533054619949035520",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "秧秧·玄翎／千咲／穗穗；绯雪／洛瑟菈／穗穗；爱弥斯／达妮娅／穗穗。",
          "sourceId": "1533054619949035520",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "羽落空尘之歌五件套；隐世回光五件套也是原帖提供的治疗方案。",
          "sourceId": "1533054619949035520",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "优先满足约 260% 效率；4C 治疗或生命，3C 补效率，1C 生命。低链治疗方向优先生命。",
          "sourceId": "1533054619949035520",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞变奏＞技能＞回路＞常态；原图建议解放、变奏 10 级，技能 8–10 级。",
          "sourceId": "1533054619949035520",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1304",
      "name": "今汐",
      "attribute": "衍射",
      "sources": [
        {
          "id": "1530127041751773184",
          "title": "今汐攻略",
          "url": "https://www.kurobbs.com/forum/post/1530127041751773184",
          "author": "蝉酱",
          "version": "3.5",
          "publishedAt": "2026-07-24 08:18",
          "kind": "candidate",
          "note": "正文说明 3.5 版本复刻；话题为 3.5 版本攻略"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先时和岁稔；没有时可用忌炎专武，常驻五星作为过渡。",
          "sourceId": "1530127041751773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "今汐／折枝／守岸人；可将折枝替换为长离、吟霖或坎特蕾拉。低成本示例：今汐／渊武／维里奈。",
          "sourceId": "1530127041751773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "浮星祛暗五件套，首位角。43311 为常规选择；原帖将 44111 限定为高链方案。",
          "sourceId": "1530127041751773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 衍射＋衍射或攻击；1C 攻击。副词条：双暴＞攻击百分比＞共鸣技能伤害＞效率。",
          "sourceId": "1530127041751773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "固有技能＞共鸣回路＞共鸣解放＞共鸣技能＞变奏技能＞常态攻击。",
          "sourceId": "1530127041751773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1505",
      "name": "守岸人",
      "attribute": "衍射",
      "sources": [
        {
          "id": "1535512133734244352",
          "title": "星序协响 守岸人 角色攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1535512133734244352",
          "author": "是立恒啊",
          "version": "3.5",
          "publishedAt": "2026-08-08 04:57",
          "kind": "candidate",
          "note": "话题明确 3.5 版本攻略；角色一图流，内容仍需逐项提炼"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "星序协响为专武选项；奇幻变奏、渊海回声可作替代。",
          "sourceId": "1535512133734244352",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "定位三号位通用治疗与增益；特定体系可有更合适的专用辅助。",
          "sourceId": "1535512133734244352",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "隐世回光；首位无归的谬误或鸣钟之龟，后者偏容错。",
          "sourceId": "1535512133734244352",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "先满足增益所需约 250% 效率；3C 效率，1C 生命，4C 按治疗或生命需求选择。",
          "sourceId": "1535512133734244352",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "治疗方向先固有技能，再解放、技能、变奏，最后常态与回路。",
          "sourceId": "1535512133734244352",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1209",
      "name": "莫宁",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1548505398750740480",
          "title": "莫宁复刻攻略",
          "url": "https://www.kurobbs.com/forum/post/1548505398750740480",
          "author": "七丘尤尤的诺",
          "version": "3.6",
          "publishedAt": "2026-09-13 01:27",
          "kind": "candidate",
          "note": "话题明确 3.6 版本攻略"
        },
        {
          "id": "1556120635056488448",
          "title": "鸣潮莫宁全方位培养攻略，武器/声骸/技能点/配队/毕业面板",
          "url": "https://www.kurobbs.com/forum/post/1556120635056488448",
          "author": "羊对月亮许愿",
          "version": null,
          "publishedAt": "2026-10-04 01:47",
          "kind": "version_unknown",
          "note": "2026-10-28 人工核对：补充专武宙算仪轨、明确的技能顺序与绯雪队；声骸与旧原帖一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "专武宙算仪轨为毕业首选；异响空灵为备选（旧原帖认为异响空灵已可满足需求）；另列远行者长刃·辟路、重破刃-41型。",
          "sourceId": "1556120635056488448",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "清宵／达妮娅／莫宁；清宵／琳奈／莫宁；爱弥斯／琳奈／莫宁；嘉贝莉娜／露帕／莫宁。",
          "sourceId": "1548505398750740480",
          "locator": "正文第 19—23 段",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "星构寻辉之环五件套、43311；首位炉芯机骸。",
          "sourceId": "1548505398750740480",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 防御、治疗或暴伤；3C 双效率，溢出可换防御；1C 防御。效率参考 260%，再堆防御。",
          "sourceId": "1548505398750740480",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "共鸣解放＞共鸣回路＞共鸣技能＞常态攻击＞变奏技能。",
          "sourceId": "1556120635056488448",
          "locator": "原帖第 4 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1205",
      "name": "长离",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1547532047974662144",
          "title": "【鸣潮】长离实用玩法一图流",
          "url": "https://www.kurobbs.com/forum/post/1547532047974662144",
          "author": "巡游天国FM",
          "version": "3.6",
          "publishedAt": "2026-09-10 08:59",
          "kind": "candidate",
          "note": "首图明确“攻略内容仅供当期（3.6版本）参考”；OCR 后人工看图确认"
        },
        {
          "id": "1531013660918558720",
          "title": "（忆旅回响）长离复刻攻略",
          "url": "https://www.kurobbs.com/forum/post/1531013660918558720",
          "author": "七丘尤尤的诺",
          "version": "3.5",
          "publishedAt": "2026-07-26 19:01",
          "kind": "supplement",
          "note": "用于补充主候选未明确提供的条目。"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "首选赫奕流明；次选千古洑流。",
          "sourceId": "1547532047974662144",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "今汐／长离／治疗；长离／露帕／布兰特或莫宁；爱弥斯／长离／莫宁。",
          "sourceId": "1547532047974662144",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "输出用熔山裂谷、梦魇·燎照之骑；辅助用轻云出月、无常凶鹭。",
          "sourceId": "1547532047974662144",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双热熔；1C 攻击。副词条先双暴、攻击百分比、效率，原图效率参考 120% 以上。",
          "sourceId": "1547532047974662144",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "优先技能、回路、解放；其他按需升级。",
          "sourceId": "1531013660918558720",
          "locator": "原帖正文",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1305",
      "name": "相里要",
      "attribute": "导电",
      "sources": [
        {
          "id": "1524562860087676928",
          "title": "鸣潮角色 | V3.5相里要培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1524562860087676928",
          "author": "轩儿Xuaner",
          "version": "3.5",
          "publishedAt": "2026-07-08 23:48",
          "kind": "candidate",
          "note": "标题 V3.5；话题另标 3.4，两者均在窗口内，保留标签冲突"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原图将万物持存的注释与诸方玄枢作为主要选择；非限定可考虑脉冲协臂，四星可考虑凌空。",
          "sourceId": "1524562860087676928",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "相里要／吟霖／守岸人；相里要／琳奈／莫宁；相里要／鉴心／守岸人。",
          "sourceId": "1524562860087676928",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "彻空冥雷五件套；首位梦魇·云闪之鳞。",
          "sourceId": "1524562860087676928",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 导电＋导电或攻击；1C 攻击。副词条双暴＞攻击百分比＞解放伤害＞效率。",
          "sourceId": "1524562860087676928",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＝解放＞技能＞变奏＝常态；回路和解放优先 10 级。",
          "sourceId": "1524562860087676928",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1107",
      "name": "珂莱塔",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1533111851147423744",
          "title": "【鸣潮】珂莱塔实用玩法教学，附一图流",
          "url": "https://www.kurobbs.com/forum/post/1533111851147423744",
          "author": "巡游天国FM",
          "version": "3.5",
          "publishedAt": "2026-08-01 13:59",
          "kind": "candidate",
          "note": "首图明确“攻略内容仅供当期（3.5版本）参考”；OCR 后人工看图确认"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先死与舞；次选停驻之烟。",
          "sourceId": "1533111851147423744",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "珂莱塔／折枝／守岸人；珂莱塔／琳奈／莫宁；低投入可选珂莱塔／灯灯／卜灵。",
          "sourceId": "1533111851147423744",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "凌冽决断之心；首位异构武装。",
          "sourceId": "1533111851147423744",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双冷凝；1C 攻击。双暴、攻击百分比优先，兼顾效率与技能伤害；效率参考 120% 以上。",
          "sourceId": "1533111851147423744",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "",
          "sourceId": "1533111851147423744",
          "locator": "原帖养成解析图",
          "status": "pending",
          "note": "当前 3.5 原帖侧重手法，没有明确技能升级顺序。"
        }
      ]
    },
    {
      "id": "1105",
      "name": "折枝",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1544118630462824448",
          "title": "【鸣潮】折枝玩法一图流",
          "url": "https://www.kurobbs.com/forum/post/1544118630462824448",
          "author": "巡游天国FM",
          "version": "3.6",
          "publishedAt": "2026-08-31 22:56",
          "kind": "candidate",
          "note": "首图明确“攻略内容仅供当期（3.6版本）参考”；OCR 后人工看图确认"
        },
        {
          "id": "1535802975850737664",
          "title": "折枝攻略",
          "url": "https://www.kurobbs.com/forum/post/1535802975850737664",
          "author": "蝉酱",
          "version": "3.5",
          "publishedAt": "2026-08-09 00:12",
          "kind": "supplement",
          "note": "用于补充主候选未明确提供的条目。"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先琼枝冰绡，次选掣傀之手；漪澜浮录和清音为备选。",
          "sourceId": "1544118630462824448",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "今汐／折枝／治疗；珂莱塔／折枝／治疗。治疗位可选守岸人、维里奈或卜灵。",
          "sourceId": "1544118630462824448",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "协同输出用高天共奏之曲，首位赫卡忒或梦魇·辉萤军势；辅助可用轻云出月、无常凶鹭。",
          "sourceId": "1544118630462824448",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双冷凝；1C 攻击。双暴＞攻击百分比＞普攻伤害＞效率＞固定攻击。",
          "sourceId": "1544118630462824448",
          "locator": "原帖养成解析图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "固有技能＞解放＞回路；技能、变奏与常态按需升级。",
          "sourceId": "1535802975850737664",
          "locator": "原帖正文",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1506",
      "name": "菲比",
      "attribute": "衍射",
      "sources": [
        {
          "id": "1489191279164276736",
          "title": "菲比攻略",
          "url": "https://www.kurobbs.com/forum/post/1489191279164276736",
          "author": "蝉酱",
          "version": "3.2",
          "publishedAt": "2026-04-02 09:14",
          "kind": "candidate",
          "note": "正文说明 3.2 复刻；版本攻略话题一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先和光回唱；次选掣傀之手；备选琼枝冰绡、海的呢喃。",
          "sourceId": "1489191279164276736",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "副 C 定位搭配赞妮，三号位可选治疗或千咲；原帖的衍射漂泊者方案操作要求较高。",
          "sourceId": "1489191279164276736",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "辅助赞妮：轻云出月五件套、首位无常凶鹭。主 C：此间永驻之光五件套，可首位荣光节使。",
          "sourceId": "1489191279164276736",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 衍射＋攻击或双衍射；1C 攻击。副词条：双暴＞攻击百分比＞重击伤害＞固定攻击＞效率。",
          "sourceId": "1489191279164276736",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "共鸣回路＞共鸣解放＞共鸣技能＞变奏技能＞常态攻击。",
          "sourceId": "1489191279164276736",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1607",
      "name": "坎特蕾拉",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1405488970391773184",
          "title": "坎特蕾拉角色攻略",
          "url": "https://www.kurobbs.com/forum/post/1405488970391773184",
          "author": "他爱喝椰子汁",
          "version": "2.5",
          "publishedAt": "2025-08-14 09:51",
          "kind": "candidate",
          "note": "版本攻略话题；角色培养长文"
        },
        {
          "id": "1448600033187901440",
          "title": "坎特蕾拉培养攻略",
          "url": "https://www.kurobbs.com/forum/post/1448600033187901440",
          "author": "果酱了个酱",
          "version": null,
          "publishedAt": "2025-12-11 08:59",
          "kind": "version_unknown",
          "note": "2026-10-28 人工核对：补充四星清音、输出与辅助声骸分法及柯莱塔队；技能顺序一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "海的呢喃＞琼枝冰绡＞掣傀之手＞漪澜浮录；四星可用清音。",
          "sourceId": "1405488970391773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "弗洛洛／坎特蕾拉／洛可可；今汐／坎特蕾拉／守岸人。",
          "sourceId": "1405488970391773184",
          "locator": "原帖第 10、11 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "辅助弗洛洛选幽夜隐匿之帷；搭配今汐选轻云出月；高链主 C 可用沉日劫明、梦魇·无冠者。",
          "sourceId": "1405488970391773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双湮灭或湮灭＋攻击；1C 攻击。副词条：双暴＞攻击百分比＞普攻伤害＞效率。",
          "sourceId": "1405488970391773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "共鸣回路＞共鸣解放＞共鸣技能＞常态攻击＞变奏技能。",
          "sourceId": "1405488970391773184",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1507",
      "name": "赞妮",
      "attribute": "衍射",
      "sources": [
        {
          "id": "1493224033373999104",
          "title": "鸣潮角色 | V3.2赞妮培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1493224033373999104",
          "author": "轩儿Xuaner",
          "version": "3.2",
          "publishedAt": "2026-04-13 12:19",
          "kind": "candidate",
          "note": "标题及正文明确 V3.2；另有发布时间较新但版本未确认的一图流"
        },
        {
          "id": "1507484908703453184",
          "title": "【鸣潮】赞妮实用玩法教一图流",
          "url": "https://www.kurobbs.com/forum/post/1507484908703453184",
          "author": "巡游天国FM",
          "version": null,
          "publishedAt": "2026-05-22 20:46",
          "kind": "version_unknown",
          "note": "发布时间较新的一图流；前两张图片未确认版本"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先焰光裁定；原帖也比较悲喜剧、万物持存的注释等；非限定可考虑脉冲协臂。",
          "sourceId": "1493224033373999104",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "赞妮／菲比／千咲或衍射漂泊者；也可用守岸人作治疗位。",
          "sourceId": "1493224033373999104",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "此间永驻之光五件套；首位荣光节使。",
          "sourceId": "1493224033373999104",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴，留意套装和队友带来的暴击避免溢出；3C 衍射＋衍射或攻击；1C 攻击。副词条双暴、攻击、重击优先。",
          "sourceId": "1493224033373999104",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＞解放＞技能＞变奏＝常态。",
          "sourceId": "1493224033373999104",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1407",
      "name": "夏空",
      "attribute": "气动",
      "sources": [
        {
          "id": "1415702358811144192",
          "title": "鸣潮角色 | V2.6夏空培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1415702358811144192",
          "author": "轩儿Xuaner",
          "version": "2.6",
          "publishedAt": "2025-09-11 14:15",
          "kind": "candidate",
          "note": "标题及正文明确 V2.6；另附 3.0 配队详解"
        },
        {
          "id": "1459132475412758528",
          "title": "鸣潮配队 | V3.0夏空配队详解",
          "url": "https://www.kurobbs.com/forum/post/1459132475412758528",
          "author": "轩儿Xuaner",
          "version": "3.0",
          "publishedAt": "2026-01-09 10:31",
          "kind": "supplement",
          "note": "配队详解"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "林间的咏叹调优先；可选死与舞、停驻之烟；四星可考虑叙别的罗曼史。",
          "sourceId": "1415702358811144192",
          "locator": "原帖第 4 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "卡提希娅／夏空／气动漂泊者；尤诺／夏空／气动漂泊者；菲比／夏空／衍射漂泊者。",
          "sourceId": "1415702358811144192",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "气动队用流云逝尽之空、梦魇·凯尔匹；其他队可用轻云出月、无常凶鹭。",
          "sourceId": "1415702358811144192",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 气动＋气动或攻击；1C 攻击。副词条双暴＞攻击百分比＞固定攻击＞效率。",
          "sourceId": "1415702358811144192",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞回路＝常态＞技能＝变奏。",
          "sourceId": "1415702358811144192",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1409",
      "name": "卡提希娅",
      "attribute": "气动",
      "sources": [
        {
          "id": "1520026067952447488",
          "title": "圣女卡提希娅复刻攻略",
          "url": "https://www.kurobbs.com/forum/post/1520026067952447488",
          "author": "七丘尤尤的诺",
          "version": "3.4",
          "publishedAt": "2026-06-26 11:20",
          "kind": "candidate",
          "note": "话题明确 3.4 版本攻略"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "不屈命定之冠。",
          "sourceId": "1520026067952447488",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "卡提希娅／夏空／千咲、气动漂泊者或守岸人。",
          "sourceId": "1520026067952447488",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "愿戴荣光之旅五件套；原帖采用 44111，首位芙露德莉斯。",
          "sourceId": "1520026067952447488",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "44111 方案：4C 一暴击一暴伤，1C 生命。副词条顺序未提供。",
          "sourceId": "1520026067952447488",
          "locator": "原帖正文／配图",
          "status": "partial",
          "note": "原帖只提供该 44111 方案的主词条，副词条排序未说明。"
        },
        {
          "key": "skill_priority",
          "text": "优先回路与解放，其次技能与常态。",
          "sourceId": "1520026067952447488",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1608",
      "name": "弗洛洛",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1506945498058407936",
          "title": "弗洛洛培养攻略（索拉里斯最忧郁之人）",
          "url": "https://www.kurobbs.com/forum/post/1506945498058407936",
          "author": "逛街区的小卡提",
          "version": "3.3",
          "publishedAt": "2026-05-21 09:03",
          "kind": "candidate",
          "note": "版本攻略话题为 3.3；原因版本门槛排除，现纳入旧版候选"
        },
        {
          "id": "1506968224575864832",
          "title": "3.3版本弗洛洛培养攻略",
          "url": "https://www.kurobbs.com/forum/post/1506968224575864832",
          "author": "果酱了个酱",
          "version": "3.3",
          "publishedAt": "2026-05-21 10:33",
          "kind": "supplement",
          "note": "2026-10-28 人工核对：同为 3.3；补充明确技能顺序、西格莉卡队与海的呢喃"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "幽冥的忘忧章＞掣傀之手＞漪澜浮录；原帖列高谐振清音为四星备选；另一原帖另列海的呢喃。",
          "sourceId": "1506945498058407936",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "弗洛洛／坎特蕾拉／守岸人。二号位可换仇远或湮灭漂泊者，三号位可换洛可可、卜灵或维里奈。",
          "sourceId": "1506945498058407936",
          "locator": "正文第 27 段",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "失序彼岸之梦三件＋沉日劫明或幽夜隐匿之帷两件；43311，首位梦魇·赫卡忒。",
          "sourceId": "1506945498058407936",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 湮灭或攻击；1C 攻击。副词条先双暴和攻击百分比。",
          "sourceId": "1506945498058407936",
          "locator": "原帖正文／配图",
          "status": "partial",
          "note": "原帖还列了共鸣技能伤害副词条；其适用性尚需复核，此处未作为确定建议展示。"
        },
        {
          "key": "skill_priority",
          "text": "原帖建议解放、回路、常态、变奏优先到 10 级；共鸣技能先 6 级过渡。",
          "sourceId": "1506945498058407936",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1509",
      "name": "琳奈",
      "attribute": "衍射",
      "sources": [
        {
          "id": "1529097394504499200",
          "title": "【鸣潮V3.5】[琳奈]角色图文攻略",
          "url": "https://www.kurobbs.com/forum/post/1529097394504499200",
          "author": "烛照灯台",
          "version": "3.5",
          "publishedAt": "2026-07-21 12:07",
          "kind": "candidate",
          "note": "标题明确 V3.5"
        },
        {
          "id": "1563374474371829760",
          "title": "琳奈复刻攻略",
          "url": "https://www.kurobbs.com/forum/post/1563374474371829760",
          "author": "七丘尤尤的诺",
          "version": null,
          "publishedAt": "2026-10-24 02:12",
          "kind": "version_unknown",
          "note": "2026-10-28 人工核对：复刻攻略；更新配队（陆·赫斯、清宵）与副词条顺序；武器只列溢彩荧辉、停驻之烟，未标先后"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "溢彩荧辉优先；备选相位涟漪、停驻之烟。",
          "sourceId": "1529097394504499200",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "集谐可选陆·赫斯或清宵搭配琳奈和莫宁。震谐可用爱弥斯／琳奈／莫宁，或绯雪／琳奈／千咲或穗穗。",
          "sourceId": "1563374474371829760",
          "locator": "正文第 17—22 段",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "逆光跃彩之约，43311；首位海维夏。",
          "sourceId": "1529097394504499200",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 暴击或暴伤；3C 双衍射或衍射＋攻击；1C 双攻击。副词条双暴＞攻击＞共鸣效率＞普攻伤害，共鸣效率最好 120%。",
          "sourceId": "1563374474371829760",
          "locator": "正文第 12—15 段",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＞常态＞解放＞技能＞变奏。",
          "sourceId": "1529097394504499200",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1410",
      "name": "尤诺",
      "attribute": "气动",
      "sources": [
        {
          "id": "1505188550595227648",
          "title": "尤诺攻略",
          "url": "https://www.kurobbs.com/forum/post/1505188550595227648",
          "author": "蝉酱",
          "version": "3.3",
          "publishedAt": "2026-05-16 12:41",
          "kind": "candidate",
          "note": "正文明确 3.3 复刻；另附 3.6 配队与 3.7 前瞻来源"
        },
        {
          "id": "1547939145237659648",
          "title": "景燃手法技巧教学，配队尤诺守岸人莫宁，鸣潮3.6攻略。",
          "url": "https://www.kurobbs.com/forum/post/1547939145237659648",
          "author": "一戈",
          "version": "3.6",
          "publishedAt": "2026-09-11 11:57",
          "kind": "supplement",
          "note": "景燃队伍手法视频"
        },
        {
          "id": "1551217393679818752",
          "title": "【鸣潮】尤诺的简单培养攻略",
          "url": "https://www.kurobbs.com/forum/post/1551217393679818752",
          "author": "暴走小宏",
          "version": "3.7",
          "publishedAt": "2026-09-20 13:04",
          "kind": "preview",
          "note": "正文面向尚未上线的 3.7；作为前瞻单列"
        },
        {
          "id": "1556123635801907200",
          "title": "鸣潮尤诺全方位培养攻略，武器/声骸/技能点/配队/毕业面板",
          "url": "https://www.kurobbs.com/forum/post/1556123635801907200",
          "author": "羊对月亮许愿",
          "version": null,
          "publishedAt": "2026-10-04 01:59",
          "kind": "version_unknown",
          "note": "2026-10-28 人工核对：补充两件套具体选择、辅助用轻云出月与景燃队；武器与技能顺序一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "万物持存的注释优先；诸方玄枢次选；脉冲协臂过渡。",
          "sourceId": "1505188550595227648",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "奥古斯塔／尤诺／守岸人；忌炎／尤诺／维里奈；尤诺／莫宁／琳奈；尤诺／鉴心／守岸人。",
          "sourceId": "1505188550595227648",
          "locator": "正文第 31—34 段",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "荣斗铸锋之冠三件＋愿戴荣光之旅或流云逝尽之空两件；43311，首位海之女。辅助可用轻云出月五件套。",
          "sourceId": "1556123635801907200",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双气动或气动＋攻击；1C 攻击。副词条：双暴＞攻击百分比＞共鸣解放伤害＞固定攻击＞效率。",
          "sourceId": "1505188550595227648",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "共鸣回路＞共鸣解放＞共鸣技能＞常态攻击＞变奏技能。",
          "sourceId": "1505188550595227648",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1210",
      "name": "爱弥斯",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1531919072346259456",
          "title": "【鸣潮】爱弥斯的简单培养攻略",
          "url": "https://www.kurobbs.com/forum/post/1531919072346259456",
          "author": "暴走小宏",
          "version": "3.5",
          "publishedAt": "2026-07-29 06:59",
          "kind": "candidate",
          "note": "话题明确 3.5 版本攻略"
        },
        {
          "id": "1532331890761547776",
          "title": "最新版本爱弥斯培养攻略",
          "url": "https://www.kurobbs.com/forum/post/1532331890761547776",
          "author": "果酱了个酱",
          "version": "3.5",
          "publishedAt": "2026-07-30 10:19",
          "kind": "supplement",
          "note": "2026-10-28 人工核对：同为 3.5；补充武器选项，副词条顺序略有不同；其余一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "永远的启明星优先；可选灼霜、天之苍苍、裁竹等；四星为翼锋；另一原帖另列裁春、千古洑流。",
          "sourceId": "1531919072346259456",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "震谐：爱弥斯／琳奈／莫宁；聚爆：爱弥斯／达妮娅／千咲或穗穗。",
          "sourceId": "1531919072346259456",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "长路启航之星；首位辛吉勒姆。",
          "sourceId": "1531919072346259456",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双热熔；1C 攻击。副词条双暴＞效率＞解放伤害＞攻击百分比＞固定攻击。",
          "sourceId": "1531919072346259456",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＞解放＞技能＞常态＞变奏。",
          "sourceId": "1531919072346259456",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1508",
      "name": "千咲",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1509863200259584000",
          "title": "千咲攻略",
          "url": "https://www.kurobbs.com/forum/post/1509863200259584000",
          "author": "蝉酱",
          "version": "3.3",
          "publishedAt": "2026-05-29 10:17",
          "kind": "candidate",
          "note": "正文明确 3.3 下半复刻；另附 3.5 配队与 3.7 主题来源"
        },
        {
          "id": "1533155625231806464",
          "title": "穗穗手机端合轴技巧，秧秧千咲绯雪洛瑟菈配队手法，鸣潮3.5攻略。",
          "url": "https://www.kurobbs.com/forum/post/1533155625231806464",
          "author": "一戈",
          "version": "3.5",
          "publishedAt": "2026-08-01 16:53",
          "kind": "supplement",
          "note": "穗穗队伍手法视频"
        },
        {
          "id": "1551719707960889344",
          "title": "【鸣潮】千咲的简单培养攻略",
          "url": "https://www.kurobbs.com/forum/post/1551719707960889344",
          "author": "暴走小宏",
          "version": "3.7",
          "publishedAt": "2026-09-21 22:20",
          "kind": "preview",
          "note": "挂 3.7 版本主题，适用内容待复核；前瞻单列"
        },
        {
          "id": "1556124394130145280",
          "title": "鸣潮千咲全方位培养攻略，武器/声骸/技能点/配队/毕业面板",
          "url": "https://www.kurobbs.com/forum/post/1556124394130145280",
          "author": "羊对月亮许愿",
          "version": null,
          "publishedAt": "2026-10-04 02:02",
          "kind": "version_unknown",
          "note": "2026-10-28 人工核对：补充四星调亡频移、辅助用隐世回光与洛瑟菈队；其余与现有攻略一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先昙切，次选焰痕；浩境粼光可作备选；四星可用调亡频移。",
          "sourceId": "1509863200259584000",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "千咲／卡提希娅／夏空；千咲／琳奈／绯雪；千咲／爱弥斯／达妮娅；千咲／赞妮／菲比。",
          "sourceId": "1509863200259584000",
          "locator": "正文第 22—25 段",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "命理崩毁之弦三件＋沉日劫明或幽夜隐匿之帷两件；43311，首位共鸣回响·鸣式·利维亚坦；辅助可用隐世回光五件套。",
          "sourceId": "1509863200259584000",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双湮灭或湮灭＋攻击；1C 攻击。副词条：双暴＞攻击百分比＞共鸣解放伤害＞固定攻击＞效率。",
          "sourceId": "1509863200259584000",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "固有技能＞共鸣回路＞共鸣解放＞常态攻击＞共鸣技能＝变奏技能。",
          "sourceId": "1509863200259584000",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1108",
      "name": "绯雪",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1547039061271998464",
          "title": "世一冰C绯雪复刻攻略",
          "url": "https://www.kurobbs.com/forum/post/1547039061271998464",
          "author": "七丘尤尤的诺",
          "version": "3.6",
          "publishedAt": "2026-09-09 00:20",
          "kind": "candidate",
          "note": "话题明确 3.6 版本攻略"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "灼霜。",
          "sourceId": "1547039061271998464",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "绯雪／洛瑟菈或琳奈／千咲或穗穗；原帖将鉴心替代方案限定为二链。",
          "sourceId": "1547039061271998464",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "雪落无声之愿五件套，43311；首位共鸣回响·鸣式·虚造神型。",
          "sourceId": "1547039061271998464",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双冷凝或冷凝＋攻击；1C 攻击。双暴＞攻击＞解放伤害；效率参考 120% 以上。",
          "sourceId": "1547039061271998464",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞回路＞常态＞技能；原帖未列变奏的优先级。",
          "sourceId": "1547039061271998464",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1211",
      "name": "达妮娅",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1539721954084659200",
          "title": "【鸣潮V3.6】达妮娅复刻攻略",
          "url": "https://www.kurobbs.com/forum/post/1539721954084659200",
          "author": "奈芙",
          "version": "3.6",
          "publishedAt": "2026-08-20 05:20",
          "kind": "candidate",
          "note": "标题明确 V3.6"
        },
        {
          "id": "1507001114122801152",
          "title": "达妮娅培养攻略（好女孩）",
          "url": "https://www.kurobbs.com/forum/post/1507001114122801152",
          "author": "逛街区的小卡提",
          "version": "3.3",
          "publishedAt": "2026-05-21 12:44",
          "kind": "supplement",
          "note": "用于补充主候选未明确提供的条目。"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "赝作的矮星＞掣傀之手＞漪澜浮录；高谐振清音可作四星备选。",
          "sourceId": "1507001114122801152",
          "locator": "原帖正文",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "清宵／达妮娅／莫宁；爱弥斯／达妮娅／千咲；陆·赫斯／达妮娅／莫宁。",
          "sourceId": "1539721954084659200",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "聚爆用斑驳粉饰之沫、共鸣回响·达妮娅；集谐用剪心辑梦之影、迷胧幻蛾。均为 43311。",
          "sourceId": "1507001114122801152",
          "locator": "原帖正文",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 热熔或攻击；1C 攻击。副词条双暴＞攻击百分比＞解放伤害＞效率。",
          "sourceId": "1507001114122801152",
          "locator": "原帖正文",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "原帖建议解放、回路、技能、常态优先到 10 级；变奏先到 6 级。",
          "sourceId": "1507001114122801152",
          "locator": "原帖正文",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1109",
      "name": "洛瑟菈",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1515309477273919488",
          "title": "鸣潮角色 | V3.4洛瑟菈培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1515309477273919488",
          "author": "轩儿Xuaner",
          "version": "3.4",
          "publishedAt": "2026-06-13 10:58",
          "kind": "candidate",
          "note": "标题明确 V3.4"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先存帧；原图亦比较琼枝冰绡、掣傀之手等，模态不同会影响收益。",
          "sourceId": "1515309477273919488",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "霜渐：绯雪／洛瑟菈／千咲；声骸：西格莉卡／洛瑟菈／守岸人。",
          "sourceId": "1515309477273919488",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "霜渐用雪落无声之愿、格洛犸图；低链声骸副 C 用轻云出月；六链声骸主 C 可考虑失序三件＋雪落两件。",
          "sourceId": "1515309477273919488",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 冷凝＋攻击或双冷凝；1C 攻击。双暴与攻击优先，霜渐可补普攻伤害。",
          "sourceId": "1515309477273919488",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞回路＞技能＞变奏＞常态。",
          "sourceId": "1515309477273919488",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1511",
      "name": "露西",
      "attribute": "衍射",
      "sources": [
        {
          "id": "1514667507295838208",
          "title": "鸣潮角色 | V3.4露西培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1514667507295838208",
          "author": "轩儿Xuaner",
          "version": "3.4",
          "publishedAt": "2026-06-11 16:27",
          "kind": "candidate",
          "note": "标题明确 V3.4"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先光影双生；原图也列碎骨、死与舞、相位涟漪等备选，需按谐振和加成覆盖选择。",
          "sourceId": "1514667507295838208",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "露西／丽贝卡／莫宁或守岸人；治疗位可替换为维里奈。",
          "sourceId": "1514667507295838208",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "原帖推荐碎梦一件＋两组两件套，首位梦魇亚当·重锤；两件套按武器选择衍射或攻击加成。",
          "sourceId": "1514667507295838208",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 衍射与攻击按武器搭配；1C 攻击。先保证约 125% 效率，再双暴、攻击百分比和重击伤害。",
          "sourceId": "1514667507295838208",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞常态＞技能＝回路＞变奏。",
          "sourceId": "1514667507295838208",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1610",
      "name": "秧秧·玄翎",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1525073254006886400",
          "title": "鸣潮角色 | V3.5秧秧玄翎培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1525073254006886400",
          "author": "轩儿Xuaner",
          "version": "3.5",
          "publishedAt": "2026-07-10 09:36",
          "kind": "candidate",
          "note": "标题明确 V3.5，角色明确为秧秧玄翎"
        },
        {
          "id": "1527454399835947008",
          "title": "秧秧·玄翎培养攻略 | 3.5版本虚湮主C，看这一篇就够了",
          "url": "https://www.kurobbs.com/forum/post/1527454399835947008",
          "author": "鹄耀",
          "version": "3.5",
          "publishedAt": "2026-07-16 23:18",
          "kind": "supplement",
          "note": "2026-10-28 人工核对：同为 3.5；仅补充三号位替代；技能顺序前后矛盾，未采用"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先天之苍苍；可选千古洑流、永远的启明星、裁春、裁竹等，需满足各自触发条件。",
          "sourceId": "1525073254006886400",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "秧秧·玄翎／丽贝卡／千咲；秧秧·玄翎／莫特斐／千咲；秧秧·玄翎／弗洛洛／千咲。",
          "sourceId": "1525073254006886400",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "羽落空尘之歌五件套；首位千傀重楼。",
          "sourceId": "1525073254006886400",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双湮灭；1C 攻击。先满足约 120–125% 效率，再双暴、攻击百分比和重击伤害。",
          "sourceId": "1525073254006886400",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＞解放＞常态＞变奏＞技能。",
          "sourceId": "1525073254006886400",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1413",
      "name": "清宵",
      "attribute": "气动",
      "sources": [
        {
          "id": "1539940888223977472",
          "title": "鸣潮角色 | V3.6清宵培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1539940888223977472",
          "author": "轩儿Xuaner",
          "version": "3.6",
          "publishedAt": "2026-08-20 10:15",
          "kind": "candidate",
          "note": "标题明确 V3.6"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先云琅；原图列天之苍苍、裁竹、裁春等备选，注意声骸技能触发条件。",
          "sourceId": "1539940888223977472",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "清宵／达妮娅／莫宁；清宵／琳奈／莫宁；治疗位可替换为守岸人。",
          "sourceId": "1539940888223977472",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "清邪荡煞之心五件套；以 43311 为主。44111 的比较仅限原图零链条件，不能推广到高链。",
          "sourceId": "1539940888223977472",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；1C 攻击。原图一阶专武、达妮娅＋莫宁组合用 3C 气动＋攻击；其他配置需重核。效率参考 115–120%。",
          "sourceId": "1539940888223977472",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＞解放＞常态＞技能＝变奏。",
          "sourceId": "1539940888223977472",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1103",
      "name": "白芷",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1501650748209541120",
          "title": "白芷攻略",
          "url": "https://www.kurobbs.com/forum/post/1501650748209541120",
          "author": "蝉酱",
          "version": "3.3",
          "publishedAt": "2026-05-06 18:23",
          "kind": "candidate",
          "note": "正文明确 3.3 上半卡池；版本话题一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先奇幻变奏；已有星序协响时可考虑使用，原帖不建议专门为白芷获取。",
          "sourceId": "1501650748209541120",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "定位通用治疗位；原帖没有给出具体三人阵容。",
          "sourceId": "1501650748209541120",
          "locator": "原帖正文／配图",
          "status": "partial",
          "note": "仅提炼通用治疗定位，未补写原帖没有的阵容。"
        },
        {
          "key": "echo_sets",
          "text": "隐世回光五件套，43311；无归的谬误用于增益，鸣钟之龟用于容错。",
          "sourceId": "1501650748209541120",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 治疗或生命；3C 双效率；1C 生命。副词条：生命百分比＞效率＞固定生命。",
          "sourceId": "1501650748209541120",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "固有技能＞共鸣解放＞共鸣技能＞共鸣回路＞变奏技能＞常态攻击。",
          "sourceId": "1501650748209541120",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1303",
      "name": "渊武",
      "attribute": "导电",
      "sources": [
        {
          "id": "1326375825708470272",
          "title": "萌新渊武攻略",
          "url": "https://www.kurobbs.com/forum/post/1326375825708470272",
          "author": "糯糯Neko",
          "version": "2.0",
          "publishedAt": "2025-01-08 02:24",
          "kind": "candidate",
          "note": "版本攻略话题；包含培养、配队与加点；另附版本未确认的主 C 专项攻略"
        },
        {
          "id": "1509928434955665408",
          "title": "渊武主C攻略——带你体验雷霆万钧，（非）专业教学",
          "url": "https://www.kurobbs.com/forum/post/1509928434955665408",
          "author": "29e34ige",
          "version": null,
          "publishedAt": "2026-05-29 14:36",
          "kind": "version_unknown",
          "note": "主 C 专项；未确认适用版本"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原帖文字建议防御属性武器；具体武器名称在图片中，尚未核实。",
          "sourceId": "1326375825708470272",
          "locator": "原帖正文／配图",
          "status": "partial",
          "note": "具体武器名称尚待核对图片。"
        },
        {
          "key": "teams",
          "text": "定位今汐队协同位；原帖未固定第三人。",
          "sourceId": "1326375825708470272",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "高天共奏之曲偏协同增益；隐世回光偏治疗套增益。",
          "sourceId": "1326375825708470272",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "协同方向：4C 暴击、3C 与 1C 防御。治疗套方向可全防御；需稳定解放时 3C 用效率。",
          "sourceId": "1326375825708470272",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "共鸣技能＞共鸣解放＞共鸣回路＞常态攻击＞变奏技能；低投入插柱子玩法可少投资源。",
          "sourceId": "1326375825708470272",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1203",
      "name": "安可",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1481734634795802624",
          "title": "小女儿羊咩(安可)攻略",
          "url": "https://www.kurobbs.com/forum/post/1481734634795802624",
          "author": "蝉酱",
          "version": "3.1",
          "publishedAt": "2026-03-12 19:24",
          "kind": "candidate",
          "note": "版本攻略话题；角色培养长文"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先掣傀之手；备选琼枝冰绡、海的呢喃。",
          "sourceId": "1481734634795802624",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "安可／散华／维里奈或守岸人；散华被占用时可换气动秧秧，但手法要求更高。",
          "sourceId": "1481734634795802624",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "熔山裂谷五件套，43311；原帖优先普通燎照之骑以适配普攻输出。",
          "sourceId": "1481734634795802624",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双热熔或热熔＋攻击；1C 攻击。副词条优先双暴、攻击百分比、普攻伤害。",
          "sourceId": "1481734634795802624",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "优先共鸣解放与共鸣技能，其次共鸣回路；变奏可先到 6 级。",
          "sourceId": "1481734634795802624",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1606",
      "name": "洛可可",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1399854338041167872",
          "title": "鸣潮角色 | V2.5洛可可培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1399854338041167872",
          "author": "轩儿Xuaner",
          "version": "2.5",
          "publishedAt": "2025-07-29 20:41",
          "kind": "candidate",
          "note": "标题与正文明确 V2.5"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先悲喜剧；原图列焰光裁定、诸方玄枢、擎渊怒涛为备选；四星可用尘云旋臂。",
          "sourceId": "1399854338041167872",
          "locator": "原帖第 4 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "椿／洛可可／守岸人；弗洛洛／洛可可／坎特蕾拉；湮灭漂泊者／洛可可／守岸人。",
          "sourceId": "1399854338041167872",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "湮灭队用幽夜隐匿之帷、梦魇·无常凶鹭；其他队用轻云出月、无常凶鹭。",
          "sourceId": "1399854338041167872",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 湮灭＋湮灭或攻击；1C 攻击。双暴＞攻击百分比＞重击伤害＞效率。",
          "sourceId": "1399854338041167872",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＝解放＞技能＞常态＝变奏。",
          "sourceId": "1399854338041167872",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1308",
      "name": "丽贝卡",
      "attribute": "导电",
      "sources": [
        {
          "id": "1513661661675110400",
          "title": "鸣潮角色 | V3.4丽贝卡培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1513661661675110400",
          "author": "轩儿Xuaner",
          "version": "3.4",
          "publishedAt": "2026-06-08 21:51",
          "kind": "candidate",
          "note": "标题明确 V3.4"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先碎骨；可用光影双生、相位涟漪等备选；四星可考虑阳焰。",
          "sourceId": "1513661661675110400",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "露西／丽贝卡／莫宁或守岸人；重击辅助定位也可搭奥古斯塔或忌炎。",
          "sourceId": "1513661661675110400",
          "locator": "原帖第 6 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "碎梦一件＋彻空冥雷两件＋不绝余音或剪心两件；首位梦魇亚当·重锤。重击辅助可用轻云，露西副 C 可用逆光。",
          "sourceId": "1513661661675110400",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双导电；1C 攻击。满足约 120–125% 效率后，优先双暴、普攻伤害、攻击百分比。",
          "sourceId": "1513661661675110400",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞回路＞常态＞变奏＝技能。",
          "sourceId": "1513661661675110400",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1202",
      "name": "炽霞",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1324908312188477440",
          "title": "萌新炽霞（马小芳）攻略",
          "url": "https://www.kurobbs.com/forum/post/1324908312188477440",
          "author": "糯糯Neko",
          "version": "2.0",
          "publishedAt": "2025-01-04 01:12",
          "kind": "candidate",
          "note": "通过别名“马小芳”检索；版本攻略话题；含武器、配装、词条和队友推荐"
        },
        {
          "id": "1348118333870927872",
          "title": "马小芳（炽霞），布兰特，散华配队详细攻略",
          "url": "https://www.kurobbs.com/forum/post/1348118333870927872",
          "author": "找点乐子",
          "version": "2.1",
          "publishedAt": "2025-03-09 02:20",
          "kind": "supplement",
          "note": "炽霞、布兰特、散华队伍攻略"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "死与舞＞停驻之烟。",
          "sourceId": "1324908312188477440",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "双 C 可搭长离；单 C 可搭气动秧秧补充能。原帖未固定第三人。",
          "sourceId": "1324908312188477440",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "熔山裂谷，优先 43311、首位梦魇·燎照之骑；44111 为备选。",
          "sourceId": "1324908312188477440",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "3C 攻击＋热熔，1C 攻击。副词条优先双暴、攻击；原帖建议效率超过 130%。",
          "sourceId": "1324908312188477440",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "",
          "sourceId": "1324908312188477440",
          "locator": "原帖正文／配图",
          "status": "pending",
          "note": "原帖分析了伤害来源，但没有明确的技能加点顺序。"
        }
      ]
    },
    {
      "id": "1602",
      "name": "丹瑾",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1482075267372335104",
          "title": "小西王丹瑾攻略",
          "url": "https://www.kurobbs.com/forum/post/1482075267372335104",
          "author": "蝉酱",
          "version": "3.1",
          "publishedAt": "2026-03-13 17:57",
          "kind": "candidate",
          "note": "版本攻略话题；另附 3.2 辅助位专项攻略"
        },
        {
          "id": "1491453479219949568",
          "title": "新编丹瑾辅助位攻略·湮灭队之超级替补·截止3.2版本",
          "url": "https://www.kurobbs.com/forum/post/1491453479219949568",
          "author": "请设计师听狡辩",
          "version": "3.2",
          "publishedAt": "2026-04-08 15:03",
          "kind": "supplement",
          "note": "丹瑾辅助位专项攻略"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "裁竹＞赫奕流明＞千古洑流。裁竹需要维持声骸相关增益，原帖不建议新手直接采用。",
          "sourceId": "1482075267372335104",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "湮灭漂泊者／丹瑾／维里奈；丹瑾／莫特斐／维里奈。单通属于高练度与高操作方案。",
          "sourceId": "1482075267372335104",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "沉日劫明五件套，43311；首位梦魇·无冠者。",
          "sourceId": "1482075267372335104",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 湮灭＋攻击或双湮灭；1C 攻击。副词条优先双暴、攻击百分比、固定攻击。",
          "sourceId": "1482075267372335104",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "优先回路、技能、解放；其次常态攻击；原帖认为变奏可少投资源。",
          "sourceId": "1482075267372335104",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1405",
      "name": "鉴心",
      "attribute": "气动",
      "sources": [
        {
          "id": "1483868648141094912",
          "title": "一鉴倾心，一念风起-鉴心大世界手残向攻略",
          "url": "https://www.kurobbs.com/forum/post/1483868648141094912",
          "author": "澪筱",
          "version": "3.1",
          "publishedAt": "2026-03-18 18:30",
          "kind": "candidate",
          "note": "版本攻略话题；侧重大世界玩法，不能当成全场景最优结论"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原帖的大世界方案偏向尘云旋臂；月卡拳套为替代方向。",
          "sourceId": "1483868648141094912",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "大世界主 C 方向可搭千咲或散华；原帖未固定第三人。",
          "sourceId": "1483868648141094912",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "大世界方案用荣斗铸锋之冠三件＋按需求选择两件套；原帖另列高天等方向，不能当作全场景最优。",
          "sourceId": "1483868648141094912",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "",
          "sourceId": "1483868648141094912",
          "locator": "原帖正文／配图",
          "status": "pending",
          "note": "大世界专项原帖未给出完整主副词条。"
        },
        {
          "key": "skill_priority",
          "text": "",
          "sourceId": "1483868648141094912",
          "locator": "原帖正文／配图",
          "status": "pending",
          "note": "原帖未给出明确加点顺序。"
        }
      ]
    },
    {
      "id": "1402",
      "name": "秧秧",
      "attribute": "气动",
      "sources": [
        {
          "id": "1484682135186546688",
          "title": "神秘写信女(秧秧)平民攻略",
          "url": "https://www.kurobbs.com/forum/post/1484682135186546688",
          "author": "蝉酱",
          "version": "3.2",
          "publishedAt": "2026-03-20 22:36",
          "kind": "candidate",
          "note": "版本攻略话题；正文为气动秧秧，不是玄翎；含五类培养条目"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先千古洑流；行进序曲补充能与协奏。",
          "sourceId": "1484682135186546688",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "安可／气动秧秧／维里奈；湮灭漂泊者／气动秧秧／维里奈。",
          "sourceId": "1484682135186546688",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "辅助用轻云出月五件套、43311、首位无常凶鹭；主 C 可考虑啸谷长风。",
          "sourceId": "1484682135186546688",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴，1C 攻击；副词条优先双暴和攻击百分比。",
          "sourceId": "1484682135186546688",
          "locator": "原帖正文／配图",
          "status": "partial",
          "note": "原帖将另一档主词条也写成 COST4，标签有冲突；3C 推荐暂不提炼。"
        },
        {
          "key": "skill_priority",
          "text": "优先共鸣解放与回路，其次技能；常态与变奏可先到 6 级。",
          "sourceId": "1484682135186546688",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1403",
      "name": "秋水",
      "attribute": "气动",
      "sources": [
        {
          "id": "1331326501964099584",
          "title": "萌新秋水攻略",
          "url": "https://www.kurobbs.com/forum/post/1331326501964099584",
          "author": "糯糯Neko",
          "version": "2.0",
          "publishedAt": "2025-01-21 18:16",
          "kind": "candidate",
          "note": "版本攻略话题；萌新培养攻略"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "输出用停驻之烟、死与舞；四星飞逝或悖论喷流。协奏方向优先华彩乐段。",
          "sourceId": "1331326501964099584",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "",
          "sourceId": "1331326501964099584",
          "locator": "原帖正文／配图",
          "status": "pending",
          "note": "原帖没有明确三人阵容，暂不从角色定位推演推荐。"
        },
        {
          "key": "echo_sets",
          "text": "输出用啸谷长风；协奏用轻云出月、无常凶鹭。",
          "sourceId": "1331326501964099584",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "输出 3C 气动或攻击、1C 攻击；协奏 3C 效率。双暴与攻击优先，协奏方向另重视效率。",
          "sourceId": "1331326501964099584",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "原帖的低投入输出方案优先常态攻击，其他技能少投资源。",
          "sourceId": "1331326501964099584",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1601",
      "name": "桃祈",
      "attribute": "湮灭",
      "sources": [
        {
          "id": "1489359480185950208",
          "title": "桃祈攻略",
          "url": "https://www.kurobbs.com/forum/post/1489359480185950208",
          "author": "蝉酱",
          "version": "3.2",
          "publishedAt": "2026-04-02 20:22",
          "kind": "candidate",
          "note": "正文说明 3.2 卡池；版本攻略话题一致"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原帖推荐异响空灵，主要用于补充能与协奏。",
          "sourceId": "1489359480185950208",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "珂莱塔／桃祈／治疗为缺少折枝时的替代；今汐／桃祈／治疗被原帖限定为核爆用途。",
          "sourceId": "1489359480185950208",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "轻云出月五件套，43311；首位无常凶鹭。",
          "sourceId": "1489359480185950208",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 防御；3C 双效率或效率＋防御；1C 防御。副词条先防御百分比、固定防御，再双暴。",
          "sourceId": "1489359480185950208",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞回路＞技能＞常态＞变奏；辅助定位可先到 6 级。",
          "sourceId": "1489359480185950208",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1204",
      "name": "莫特斐",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1414939414137597952",
          "title": "鸣潮角色 | V2.6莫特斐培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1414939414137597952",
          "author": "轩儿Xuaner",
          "version": "2.6",
          "publishedAt": "2025-09-09 11:44",
          "kind": "candidate",
          "note": "标题及首图明确莫特斐 V2.6；正文引言误写奥古斯塔，首图人工确认角色正确；另附 3.6 配队"
        },
        {
          "id": "1549791310566789120",
          "title": "【鸣潮3.6】冥歌海虚上半手法（景-莫-维） 主C景燃-增伤莫特斐-增伤维里奈",
          "url": "https://www.kurobbs.com/forum/post/1549791310566789120",
          "author": "清晨不易",
          "version": "3.6",
          "publishedAt": "2026-09-16 14:37",
          "kind": "supplement",
          "note": "景燃队伍手法视频"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原图比较死与舞、停驻之烟；四星备选悖论喷流、飞逝、奔雷。伤害与辅助收益需分开考虑。",
          "sourceId": "1414939414137597952",
          "locator": "原帖第 4 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "忌炎／莫特斐／守岸人；奥古斯塔／莫特斐／守岸人；丹瑾／莫特斐／守岸人。",
          "sourceId": "1414939414137597952",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "通用副 C 用轻云出月、无常凶鹭；高暴击率方案可用高天共奏之曲、赫卡忒。",
          "sourceId": "1414939414137597952",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双热熔；1C 攻击。双暴＞攻击百分比＞效率＞固定攻击。",
          "sourceId": "1414939414137597952",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "解放＞回路＞常态＞技能＝变奏。",
          "sourceId": "1414939414137597952",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1504",
      "name": "灯灯",
      "attribute": "导电",
      "sources": [
        {
          "id": "1334234745823367168",
          "title": "萌新灯灯攻略",
          "url": "https://www.kurobbs.com/forum/post/1334234745823367168",
          "author": "糯糯Neko",
          "version": "2.0",
          "publishedAt": "2025-01-29 18:52",
          "kind": "candidate",
          "note": "版本攻略话题；萌新培养攻略"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "输出方向可用今汐或忌炎专武，常驻五星备选；协奏方向选异响空灵。",
          "sourceId": "1334234745823367168",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "适合短轴配队；原帖没有列出具体三人组合。",
          "sourceId": "1334234745823367168",
          "locator": "原帖正文／配图",
          "status": "partial",
          "note": "只有短轴适配原则，没有具体阵容。"
        },
        {
          "key": "echo_sets",
          "text": "辅助优先轻云出月、无常凶鹭；输出可用彻空冥雷、梦魇·云闪之鳞。不推荐 44111。",
          "sourceId": "1334234745823367168",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双导电或导电＋攻击；1C 攻击。优先双暴与攻击，兼顾效率、普攻；原帖效率目标 130%。",
          "sourceId": "1334234745823367168",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "",
          "sourceId": "1334234745823367168",
          "locator": "原帖正文／配图",
          "status": "pending",
          "note": "原帖说明伤害主要来自回路与解放，未明确加点排序。"
        }
      ]
    },
    {
      "id": "1106",
      "name": "釉瑚",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1332056830633062400",
          "title": "【鸣潮2.0】全角色新版攻略之釉瑚——杂鱼杂鱼~",
          "url": "https://www.kurobbs.com/forum/post/1332056830633062400",
          "author": "姬游社",
          "version": "2.0",
          "publishedAt": "2025-01-23 18:38",
          "kind": "candidate",
          "note": "标题及正文明确 2.0；取代此前 1.3 来源"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原帖依次列擎渊怒涛、诸方玄枢、金掌；根据辅助或高链输出定位选择。",
          "sourceId": "1332056830633062400",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "可为折枝或吟霖提供协同攻击增益；示例为珂莱塔／折枝／釉瑚。",
          "sourceId": "1332056830633062400",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "辅助用轻云出月；治疗用隐世回光；高链副 C 可考虑凝夜白霜或凌冽决断之心。",
          "sourceId": "1332056830633062400",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "辅助优先共鸣效率；治疗堆攻击、兼顾效率。原帖未给全套 COST 主词条和统一副词条排序。",
          "sourceId": "1332056830633062400",
          "locator": "原帖正文／配图",
          "status": "partial",
          "note": "保留原帖能够确认的方向，缺失的主词条不补写。"
        },
        {
          "key": "skill_priority",
          "text": "共鸣技能＞共鸣回路＞共鸣解放。",
          "sourceId": "1332056830633062400",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1307",
      "name": "卜灵",
      "attribute": "导电",
      "sources": [
        {
          "id": "1485683009117618176",
          "title": "四星奶妈卜灵平民攻略",
          "url": "https://www.kurobbs.com/forum/post/1485683009117618176",
          "author": "蝉酱",
          "version": "3.2",
          "publishedAt": "2026-03-23 16:53",
          "kind": "candidate",
          "note": "版本攻略话题；另有发布时间较新但未明确版本的攻略"
        },
        {
          "id": "1496424004391882752",
          "title": "平民四星奶妈卜灵攻略",
          "url": "https://www.kurobbs.com/forum/post/1496424004391882752",
          "author": "七丘尤尤的诺",
          "version": null,
          "publishedAt": "2026-04-22 08:14",
          "kind": "version_unknown",
          "note": "发布时间较新的培养攻略；未确认适用版本"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "优先奇幻变奏；可选渊海回声、鸣动仪-25型。",
          "sourceId": "1485683009117618176",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "珂莱塔／折枝／卜灵；弗洛洛／坎特蕾拉／卜灵。",
          "sourceId": "1485683009117618176",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "隐世回光五件套，43311；无归的谬误偏增益，鸣钟之龟偏容错。",
          "sourceId": "1485683009117618176",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 治疗；3C 双效率或效率＋攻击；1C 攻击。副词条效率＞攻击百分比＞固定攻击。",
          "sourceId": "1485683009117618176",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "原帖优先常态攻击与变奏技能，以提升治疗；其余可先到 6 级。",
          "sourceId": "1485683009117618176",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1104",
      "name": "凌阳",
      "attribute": "冷凝",
      "sources": [
        {
          "id": "1387710826924425216",
          "title": "鸣潮角色 | V2.4凌阳培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1387710826924425216",
          "author": "轩儿Xuaner",
          "version": "2.4",
          "publishedAt": "2025-06-26 08:27",
          "kind": "candidate",
          "note": "标题及正文明确 V2.4；取代此前 2.1 来源"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "原图比较焰光裁定、诸方玄枢、悲喜剧、擎渊怒涛；四星可选尘云旋臂。",
          "sourceId": "1387710826924425216",
          "locator": "原帖第 4 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "凌阳／折枝／守岸人；凌阳／散华／维里奈；凌阳／气动秧秧／白芷。",
          "sourceId": "1387710826924425216",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "不绝余音五件套、聚械机偶；凌冽决断之心或凝夜白霜也可作替代。",
          "sourceId": "1387710826924425216",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 冷凝＋冷凝或攻击；1C 攻击。双暴＞攻击百分比＞效率＞固定攻击。",
          "sourceId": "1387710826924425216",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＞解放＞变奏＞常态＝技能。",
          "sourceId": "1387710826924425216",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1207",
      "name": "露帕",
      "attribute": "热熔",
      "sources": [
        {
          "id": "1392894646062997504",
          "title": "露帕角色攻略",
          "url": "https://www.kurobbs.com/forum/post/1392894646062997504",
          "author": "他爱喝椰子汁",
          "version": "2.4",
          "publishedAt": "2025-07-10 15:46",
          "kind": "candidate",
          "note": "版本攻略话题；另附 3.1 配队详解"
        },
        {
          "id": "1471193044155629568",
          "title": "鸣潮配队 | V3.1露帕配队详解",
          "url": "https://www.kurobbs.com/forum/post/1471193044155629568",
          "author": "轩儿Xuaner",
          "version": "3.1",
          "publishedAt": "2026-02-13 18:00",
          "kind": "supplement",
          "note": "配队详解"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "焰痕＞苍鳞千嶂＞时和岁稔＞浩境粼光。",
          "sourceId": "1392894646062997504",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "露帕／布兰特／长离；缺长离可用露帕／布兰特／守岸人。",
          "sourceId": "1392894646062997504",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "奔狼燎原之焰五件套。",
          "sourceId": "1392894646062997504",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双热熔或热熔＋攻击；1C 攻击。副词条双暴＞攻击百分比＞解放伤害＞效率；效率参考 120% 以上。",
          "sourceId": "1392894646062997504",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "变奏技能＞共鸣解放＞共鸣回路＞共鸣技能＞常态攻击。",
          "sourceId": "1392894646062997504",
          "locator": "原帖正文／配图",
          "status": "reviewed",
          "note": ""
        }
      ]
    },
    {
      "id": "1301",
      "name": "卡卡罗",
      "attribute": "导电",
      "sources": [
        {
          "id": "1350822799792644096",
          "title": "鸣潮角色 | V2.1卡卡罗培养攻略一图流",
          "url": "https://www.kurobbs.com/forum/post/1350822799792644096",
          "author": "轩儿Xuaner",
          "version": "2.1",
          "publishedAt": "2025-03-16 13:27",
          "kind": "candidate",
          "note": "标题明确 V2.1；另附版本未确认的详细文字攻略"
        },
        {
          "id": "1357783330626486272",
          "title": "卡卡罗攻略（非常详细，解释清晰）",
          "url": "https://www.kurobbs.com/forum/post/1357783330626486272",
          "author": "请求删除老卡返还资源",
          "version": null,
          "publishedAt": "2025-04-04 18:26",
          "kind": "version_unknown",
          "note": "详细文字攻略；未确认适用版本"
        }
      ],
      "sections": [
        {
          "key": "weapons",
          "text": "浩境粼光优先；原图比较时和岁稔、苍鳞千嶂；四星可考虑纹秋或凋亡频移。",
          "sourceId": "1350822799792644096",
          "locator": "原帖第 4 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "teams",
          "text": "卡卡罗／吟霖／守岸人或釉瑚；卡卡罗／鉴心／维里奈；卡卡罗／散华／守岸人。",
          "sourceId": "1350822799792644096",
          "locator": "原帖第 5 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_sets",
          "text": "彻空冥雷五件套，首位梦魇·云闪之鳞；新手可用冥雷两件＋余音两件过渡。",
          "sourceId": "1350822799792644096",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "echo_stats",
          "text": "4C 双暴；3C 双导电；1C 攻击。双暴＞攻击百分比＞解放伤害＞效率。",
          "sourceId": "1350822799792644096",
          "locator": "原帖第 2 张图",
          "status": "reviewed",
          "note": ""
        },
        {
          "key": "skill_priority",
          "text": "回路＞解放＞技能＞变奏＞常态。",
          "sourceId": "1350822799792644096",
          "locator": "原帖第 3 张图",
          "status": "reviewed",
          "note": ""
        }
      ]
    }
  ]
}

for (const review of checks.filter(r => r.game === 'wuthering_waves')) {
  const guide = catalog.guides.find(g => g.id === review.id && g.name === review.name)
  const source = guide?.sources.find(s => s.id === review.post && s.version === review.version && s.url === review.url)
  if (!source || !guide.sections.every(s => s.sourceId === source.id && review.blocks[s.key]?.verified)) continue
  guide.reviewedAt = review.checked
  for (const section of guide.sections) {
    const block = review.blocks[section.key]
    section.text = block.summary
    section.locator = '原帖第 ' + block.page + ' 张图'
  }
}

// A checked image can fill an unresolved field. Keep its own provenance even
// when the other four fields come from a newer edition.
const fields = ['weapons','teams','echo_sets','echo_stats','skill_priority']
catalog.updatedAt = batch.checked
for (const row of batch.wuthering_waves) {
  let guide = catalog.guides.find(g => g.id === row.id)
  if (guide && guide.name !== row.name) throw new Error('攻略角色不匹配')
  if (!guide) {
    guide = {id:row.id,name:row.name,attribute:row.attribute || '',sources:[],sections:[]}
    catalog.guides.push(guide)
  }
  const sections = new Map(guide.sections.map(section=>[section.key,section]))
  for (const key of fields) {
    const block = row.blocks[key]
    if (!block || sections.get(key)?.status==='reviewed') continue
    const source = batch.sources[block.post]
    if (!guide.sources.some(s=>s.id===block.post)) {
      guide.sources.push({id:block.post,title:source.title,author:source.author,url:source.url,
        version:source.version,kind:'article'})
    }
    sections.set(key,{key,text:block.summary,sourceId:block.post,status:'reviewed',
      locator:'原帖第 '+block.page+' 张图',note:source.version ? '' : '原帖未标版本，请留意适用条件。'})
  }
  guide.sections = fields.map(key=>sections.get(key) || {key,status:'pending',text:'',
    sourceId:guide.sources[0].id,note:'原图未能确认，待核验。'})
  guide.reviewedAt = batch.checked
}
export default catalog
