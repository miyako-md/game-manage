"""Pinned NTE review snapshot. No candidate, account or default-setting imports."""

# role-scoring-nte-screening.md and guide sections "stats", 560562 / 561880.
# Within each group the categories tie. Lower groups step down by 0.2.
_SUB = {
    "暴": "critbase", "伤": "critdamagebase", "增": "damageupgeneralbase",
    "攻": "atkup", "力": "atkadd", "防": "defup", "甲": "defadd",
    "生": "hpmaxup", "血": "hpmaxadd", "环": "magbase", "陷": "unbalintensitybase",
}
_MAIN = {
    **_SUB, "治": "healup", "暗": "damageupchaosbase", "光": "damageupcosmosbase",
    "咒": "damageupincantationbase", "相": "damageuplakshanabase", "灵": "damageupnaturebase",
    "魂": "damageuppsychebase", "心": "damageuppsychicallybase",
}
_GROUPS = {
    "A": "暴伤 增 攻", "B": "暴伤 增 攻 力", "C": "暴伤 增攻 力", "C4": "暴伤 增攻",
    "D": "暴伤 增攻 陷", "E": "暴伤 增 攻 环", "F": "暴伤 攻增陷",
    "G": "防 甲 陷", "H": "生 血 环 陷", "I": "增 伤 暴攻", "J": "环 暴伤 增 攻",
    "K": "暴增 伤攻 力", "L": "陷暴伤 增攻", "M": "陷 暴伤 增", "N": "环 暴伤 增",
    "O": "生 血 增 暴伤", "P": "暴伤增 攻力",
}
# Definition -> name, stats page, routes (play, group code, first-choice mains, alternatives).
# Blank group means no substat policy. Blank main columns give no main judgement.
_ROWS = {
    "1003": ("早雾", 7, (("兼顾输出", "F", "暴", "陷伤"), ("纯辅助", "", "", ""))),
    "1004": ("安魂曲", 1, (("站场", "C4", "暗", "暴"),)),
    "1008": ("翳", 3, (("站场", "C", "相", "伤暴"),)),
    "1010": ("娜娜莉", 5, (("站场", "B", "灵", "伤攻暴"),)),
    "1019": ("薄荷", 6, (("站场", "B", "灵", "暴伤攻"),)),
    "1020": ("哈尼娅", 4, (("倾陷辅助", "M", "陷", "魂暴伤"), ("环合辅助", "N", "环", "魂暴伤"))),
    "1021": ("埃德嘉", 2, (("治疗", "H", "治", "生环陷"),)),
    "1023": ("白藏", 7, (("站场", "D", "咒", "暴伤攻"),)),
    "1025": ("哈索尔", 4, (("副输出", "C", "相", "伤暴"),)),
    "1033": ("阿德勒", 6, (("护盾", "G", "防", "陷"),)),
    "1036": ("残虹", 6, (("主输出", "A", "", ""), ("副输出", "A", "", ""))),
    "1039": ("法帝娅", 5, (("生命辅助", "O", "生", "心魂暴伤"), ("副输出", "", "", ""))),
    "1042": ("黑羽", 4, (("主输出", "E", "伤", "魂"), ("副输出", "E", "伤", "魂"),
                       ("纯辅助", "", "", ""))),
    "1046": ("主角·零", 3, (("环合", "J", "环", ""),)),
    "1051": ("主角·零", 3, (("环合", "J", "环", ""),)),
    "1052": ("浔", 2, (("副输出", "A", "暴", "光伤"),)),
    "1054": ("达芙蒂尔", 1, (("副输出", "L", "", "暴陷伤"),)),
    "1055": ("九原", 6, (("副输出", "C", "暴", "灵伤攻"),)),
    "1057": ("明音", 3, (("站场", "E", "", "相"),)),
    "1070": ("海月", 4, (("站场", "B", "暴", "魂攻伤"),)),
    "1071": ("卡厄斯", 3, (("站场", "K", "相攻", "伤"),)),
    "1072": ("灵可", 5, (("副输出", "A", "灵伤", ""),)),
    "1073": ("小吱", 2, (("固伤", "I", "光", ""),)),
    "1074": ("Exe", 1, (("站场", "A", "", ""),)),
    "1075": ("伊洛伊", 5, (("兼顾输出", "P", "", "攻治暴"), ("治疗", "", "", "攻治"))),
    "1076": ("真红", 2, (("站场", "B", "暴", ""),)),
    "1078": ("妮夏", 2, (("前台", "A", "", "暴"), ("后台", "A", "", "暴"))),
    "1090": ("曳尔沐", 1, (("盈蓄", "A", "伤", "光"), ("创生", "", "环", ""))),
}
DEFINITIONS = tuple(_ROWS)
_ALIASES = {
    "1020": ("哈妮娅",), "1039": ("法蒂娅",), "1057": ("明音凛",), "1074": ("EXE",),
    "1046": ("零", "主角", "异能者·零", "异能者·零(男)", "异能者(男)"),
    "1051": ("零", "主角", "异能者·零", "异能者·零(女)", "异能者(女)"),
}


# Exact active skill IDs from the rows in role-scoring-nte-fields.md.
# Spaces separate priority tiers, names are in normal / skill / ultimate / assist order.
_SKILLS = {
    "1003": ("ga_sagiri_", "极 变 普 援", "鬼郎丸头锤 一口吞食 千钧隆重的饕餮宴 砸扁你！"),
    "1004": ("ga_lacrimosa_", "普 极变 援", "酸甜口味的制裁 起床气加载中 工作日最终审判 紧急唤醒"),
    "1008": ("ga_skia_", "极 普变 援", "拘管格斗术 潜影追击 群犬吠形 缉令"),
    "1010": ("ga_nanally_", "普 极 变 援", "柯林斯秘传技法 柯林斯·嗷呜术 柯林斯·终极术 天降正义"),
    "1019": ("ga_mint019_", "普极 变 援", "满分收容术 奥义·超级连风爪 奥义·霹雳疾风斩 奥义·无敌飓风刃"),
    "1020": ("ga_haniel_", "变极 普 援", "盖罗塞克特术法 静默月林的守护者 名为「哈尼娅」的旋律 彩蛋时间"),
    "1021": ("ga_edgar_", "极 变 援普", "体术实战 狂流 芬尼根守灵夜 知识的重量"),
    "1023": ("ga_cang_", "普 极 变 援", "言行合一 不吝赐教 判予秋 摸鱼结束"),
    "1025": ("ga_hathor_", "变极 普 援", "高频送达 空中指令 铁骑速递 坠点标定"),
    "1033": ("ga_adler_", "变 极 普 援", "度恶 诛恶护持 万象澄寂 明镜本无尘"),
    "1036": ("ga_zankou_", "普极变 援", "燎原 绯影闪 焚天烬灭舞 饲火"),
    "1039": ("ga_fadia_", "极 变 普 援", "话语中断的否定 存在证明的体验 痛苦让位于狂喜 脱格者的嘲弄"),
    "1042": ("ga_blackbird_", "极变普 援", "掠影 葬羽冥 恳请众魂安息 断罪于我"),
    "1046": ("ga_female046_", "变极 援 普", "鉴痕 铭隙鉴刻 奇零除尽 绽裂"),
    "1051": ("ga_female051_", "变极 援 普", "鉴痕 铭隙鉴刻 奇零除尽 绽裂"),
    "1052": ("ga_jin_", "极 变 援 普", "胧月流 今景复映 浮世来潮 店主威势"),
    "1054": ("ga_daffodill_", "普极 变 援", "止水 同振 见此终幕 交仞"),
    "1055": ("ga_kuhara_", "极 普变 援", "秘密成型时 情报猎手 终局清账 秘闻锁定"),
    "1057": ("ga_akane_", "普极变 援", "弦刃 律动音浪 音障爆鸣 变奏和弦"),
    "1070": ("ga_mitsuki_", "普 极 变援", "清唱 华彩唱段 众声轮唱 不协和音"),
    "1071": ("ga_chaos071_", "普 极 变 援", "追猎 疑点锁定 罪业清偿 强袭"),
    "1072": ("ga_radio072_", "援 极 变 普", "恶灵CQC 瞬息全频振 超负荷共鸣 恶灵左直拳！"),
    "1073": ("ga_chiichan073_", "变 极 普 援", "失乡剑术 粉爪在上原则 零和博弈 临时入场"),
    "1074": ("ga_exe_", "普 变 极 援", "物理层侵入 数据穿透 失配拓扑 远程控制"),
    "1075": ("ga_oneiroi_", "极变普 援", "分工合作 未来自我连续性假设 三十八亿年的海市蜃楼 砰！"),
    "1076": ("ga_shinku_", "极 变 普 援", "普通攻击：特种格斗术 高速突破 极轨终结：沸血赤红 破袭战术"),
    "1078": ("ga_nitsa_", "变 极 普 援", "封锁 诱发恐惧 心渊的囚兽 最后的拼图"),
    "1090": ("ga_elyms_", "极 变 普 援", "即时故障 沉入电子梦 一如昨日光景 我在"),
}


def _skill_guide(definition, play):
    # Low-investment support and off-role routes have no matching priority guidance.
    if (definition, play) in {("1003", "纯辅助"), ("1042", "纯辅助"), ("1075", "兼顾输出")}:
        return None
    prefix, order, labels = _SKILLS[definition]
    slots = dict(zip("普变极援", ("普攻", "变轨", "终结", "援护"), strict=True))
    entries = zip(slots.values(), ("melee", "skill", "ultraskill", "qte"), labels.split(), strict=True)
    return {
        "priority": [[slots[k] for k in group] for group in order.split()],
        "ids": {prefix + suffix: [slot, label] for slot, suffix, label in entries},
    }


def _fixed_substats():
    # Percentages use displayed units. Sources and exclusions are in implementation §13.
    keys = ("hpmaxadd", "hpmaxup", "atkadd", "atkup", "defadd", "defup",
            "critbase", "critdamagebase", "damageupgeneralbase", "magbase", "unbalintensitybase")
    values = {
        "core:blue": (600, 7.5, 48, 7.5, 48, 10.5, 6, 12, 6, 36, 36),
        "core:purple": (800, 10, 64, 10, 64, 14, 8, 16, 8, 48, 48),
        "core:orange": (1000, 12.5, 80, 12.5, 80, 17.5, 10, 20, 10, 60, 60),
        "pie:orange:2": (200, 2.5, 16, 2.5, 16, 3.5, 2, 4, 2, 12, 12),
        "pie:orange:3": (300, 3.75, 24, 3.75, 24, 5.25, 3, 6, 3, 18, 18),
        # Type IV DEF% is disputed (7 vs 7.5). Do not choose either.
        "pie:orange:4": (400, 5, 32, 5, 32, None, 4, 8, 4, 24, 24),
    }
    return {spec: dict(zip(keys, row, strict=True)) for spec, row in values.items()}


def _option(definition, name, page, play, group, first, alternatives):
    version, post = ("V1.6", "单篇 561880") if definition == "1078" else ("V1.5", "合集 560562")
    identity = {"version": version, "form": definition, "play": play}
    base = {**identity, "game": "nte", "role_id": definition, "name": name, "status": "review"}
    training = {
        **base, "revision": f"nte-{definition}-levels-20261227-1",
        "source": "Prydwen Character Progression、异环角色评分第 82 轮",
        "level_targets": {"角色": 80, "弧盘": 80},
    }
    if guide := _skill_guide(definition, play):
        skill_page = 3 if definition == "1078" else page
        training["revision"] = f"nte-{definition}-levels-20261227-2"
        training["source"] += f"、轩儿Zero {version} {post} 第 {skill_page} 页、NteMeta 战技表"
        training["skill_guide"] = guide
    equipment = None
    if group or first or alternatives:
        equipment = {
            **base, "revision": f"nte-{definition}-gear-20261227-2",
            "source": f"轩儿Zero {version} {post} 第 {page} 页、异环信息站 空幕与{name}、Prydwen Modules Stats",
            "preferred_model": 2 if definition in ("1010", "1039", "1055", "1078") else 3,
            "main_fit": {**{_MAIN[c]: "优先" for c in first}, **{_MAIN[c]: "可选" for c in alternatives}},
        }
        if group:
            weights = dict.fromkeys(_SUB.values(), 0)
            for row, weight in zip(_GROUPS[group].split(), (1, .8, .6, .4)):
                weights.update({_SUB[c]: weight for c in row})
            equipment.update(weights=weights, fixed_substats=_fixed_substats(),
                             combinations={"core": "all", "pie": "all"}, unlock_every_five=["core", "pie"])
    evidence = {"display_aliases": list(_ALIASES[definition])} if definition in _ALIASES else {}
    return {**identity, "training": training, "equipment": equipment, "evidence": evidence}


def options_for(definition: str) -> tuple[dict, ...]:
    if not isinstance(definition, str) or definition not in _ROWS:
        return ()
    name, page, options = _ROWS[definition]
    return tuple(_option(definition, name, page, *route) for route in options)


def rules_for(definition: str) -> dict | None:
    options = options_for(definition)
    return options[0] if options else None
