"""Conditional configuration references from fit tables. Never select by observed score."""
from copy import deepcopy


def ref(minimum, upper=None, *, approx=False, strict=False, chains=None):
    return dict(minimum=minimum, upper=upper, approx=approx, strict=strict, chains=chains)


REFERENCES = {
    ("1103", "治疗续航"): {
        "治疗参考": ref(220, 230, approx=True),
    },
    ("1104", "舞狮站场"): {
        "折枝＋守岸人": ref(120, 125, approx=True),
    },
    ("1105", "后台协同"): {
        "珂莱塔＋守岸人高天": ref(128, approx=True),
        "珂莱塔＋守岸人轻云": ref(116, approx=True),
    },
    ("1106", "治疗与协同辅助"): {
        "六链外部参考": ref(100, chains=(6, 6)),
    },
    ("1107", "远程爆发"): {
        "项目": ref(120),
        "折枝＋守岸人": ref(108, approx=True),
        "坎特蕾拉＋守岸人": ref(125, approx=True),
    },
    ("1108", "霜渐输出"): {
        "霜渐": ref(120, approx=True),
    },
    ("1202", "持续射击"): {
        "项目": ref(130, strict=True),
        "外部": ref(115, approx=True),
    },
    ("1203", "站场输出"): {
        "优化手法": ref(105, approx=True),
        "简化手法": ref(130, approx=True),
    },
    ("1204", "协同副输出"): {
        "二链多数队": ref(120, approx=True, chains=(2, 2)),
        "二链奥古斯塔队": ref(113, approx=True, chains=(2, 2)),
    },
    ("1207", "热熔队接力"): {
        "项目": ref(120),
        "长离＋布兰特": ref(115, approx=True),
        "安可＋守岸人": ref(130, approx=True),
    },
    ("1208", "声骸输出"): {
        "纯热熔": ref(110, approx=True),
        "泛用": ref(125, approx=True),
    },
    ("1210", "震谐或聚爆输出"): {
        "琳奈＋莫宁": ref(115, approx=True),
        "鉴心＋莫宁": ref(125, approx=True),
    },
    ("1211", "聚爆或集谐辅助输出"): {
        "爱弥斯＋露帕": ref(108, approx=True),
        "爱弥斯＋守岸人": ref(122, approx=True),
    },
    ("1212", "双形态输出"): {
        "布兰特＋露帕": ref(110, approx=True),
        "尤诺＋守岸人": ref(120, approx=True),
    },
    ("1301", "解放站场"): {
        "零链琳奈＋守岸人": ref(120, approx=True, chains=(0, 0)),
        "零链相里要＋守岸人速切": ref(160, approx=True, chains=(0, 0)),
    },
    ("1302", "后台协同"): {
        "相里要＋守岸人": ref(128, approx=True),
    },
    ("1303", "今汐队挂协同"): {
        "不放解放": ref(100),
    },
    ("1304", "共鸣技能爆发"): {
        "折枝＋守岸人": ref(100, approx=True),
        "吟霖＋守岸人": ref(125, approx=True),
    },
    ("1305", "解放爆发"): {
        "琳奈＋守岸人": ref(120, approx=True),
    },
    ("1306", "站场爆发"): {
        "莫特斐＋守岸人": ref(116, approx=True),
        "尤诺＋守岸人": ref(125, approx=True),
    },
    ("1307", "治疗辅助"): {
        "二链前珂莱塔队": ref(160, approx=True, chains=(0, 1)),
        "二链前弗洛洛队": ref(180, approx=True, chains=(0, 1)),
        "二链后珂莱塔队": ref(125, approx=True, chains=(2, 6)),
        "二链后弗洛洛队": ref(135, approx=True, chains=(2, 6)),
    },
    ("1308", "重击接力"): {
        "项目": ref(120, 125, approx=True),
        "外部": ref(117, 118, approx=True),
    },
    ("1309", "导电接力"): {
        "心＋穗穗": ref(117, approx=True),
        "心＋卜灵": ref(120, approx=True),
    },
    ("1310", "导电接力"): {
        "心＋穗穗": ref(117, approx=True),
        "心＋卜灵": ref(120, approx=True),
    },
    ("1311", "同奏"): {
        "今汐＋守岸人": ref(115, approx=True),
    },
    ("1311", "电磁"): {
        "导电漂泊者＋穗穗": ref(110, approx=True),
    },
    ("1312", "同奏副输出"): {
        "心＋守岸人": ref(115, approx=True),
    },
    ("1312", "站场输出"): {
        "站场": ref(100, approx=True),
    },
    ("1402", "聚怪回能"): {
        "相里要＋守岸人轻云": ref(107, approx=True),
    },
    ("1403", "气动接力"): {
        "尤诺＋守岸人": ref(145, approx=True),
        "忌炎＋守岸人": ref(160, approx=True),
    },
    ("1404", "站场输出"): {
        "尤诺＋夏空": ref(117, approx=True),
    },
    ("1405", "聚怪与护盾"): {
        "尤诺＋守岸人": ref(155, approx=True),
        "相里要＋守岸人": ref(175, approx=True),
    },
    ("1406", "风蚀治疗"): {
        "卡提希娅＋夏空": ref(138, approx=True),
    },
    ("1406", "气动副输出"): {
        "尤诺＋夏空": ref(128, approx=True),
    },
    ("1407", "风蚀接力"): {
        "风蚀": ref(115, approx=True),
    },
    ("1408", "风蚀治疗"): {
        "卡提希娅＋夏空": ref(138, approx=True),
    },
    ("1408", "气动副输出"): {
        "尤诺＋夏空": ref(128, approx=True),
    },
    ("1409", "双形态站场"): {
        "双形态": ref(110, approx=True),
    },
    ("1410", "重击辅助"): {
        "奥古斯塔队": ref(120, 130, approx=True),
    },
    ("1410", "站场输出"): {
        "琳奈＋守岸人": ref(100, approx=True),
    },
    ("1411", "声骸队接力"): {
        "嘉贝莉娜＋守岸人": ref(115, approx=True),
        "弗洛洛＋坎特蕾拉": ref(130, approx=True),
    },
    ("1412", "符文输出"): {
        "仇远＋夏空或弗洛洛": ref(109, approx=True),
        "仇远＋守岸人": ref(119, approx=True),
    },
    ("1413", "站场输出"): {
        "项目": ref(115, 120, approx=True),
        "外部达妮娅＋莫宁": ref(110, approx=True),
        "琳奈＋莫宁": ref(115, approx=True),
    },
    ("1501", "光噪辅助"): {
        "菲比＋琳奈": ref(120, approx=True),
        "赞妮＋菲比": ref(123, approx=True),
    },
    ("1501", "个人输出"): {
        "EVC通用": ref(125),
    },
    ("1502", "光噪辅助"): {
        "菲比＋琳奈": ref(120, approx=True),
        "赞妮＋菲比": ref(123, approx=True),
    },
    ("1502", "个人输出"): {
        "EVC通用": ref(125),
    },
    ("1503", "治疗增益"): {
        "解放取消技能": ref(220, 230, approx=True),
        "技能命中": ref(200, approx=True),
    },
    ("1504", "切换形态副输出"): {
        "项目": ref(130),
        "珂莱塔＋守岸人": ref(142, approx=True),
        "弗洛洛＋守岸人": ref(150, approx=True),
    },
    ("1506", "光噪辅助"): {
        "EVC告解": ref(125),
    },
    ("1507", "光噪站场"): {
        "攻略": ref(115),
        "EVC": ref(120),
    },
    ("1508", "负面效应接力"): {
        "EVC卡提希娅或绯雪或赞妮": ref(115),
        "EVC爱弥斯＋达妮娅": ref(110),
    },
    ("1509", "接力增益"): {
        "项目": ref(120),
        "EVC尤诺＋夏空": ref(110),
    },
    ("1510", "空中输出"): {
        "散华＋莫宁": ref(118, approx=True),
        "琳奈＋莫宁": ref(125, approx=True),
    },
    ("1511", "站场输出"): {
        "项目": ref(125, approx=True),
        "莫宁队全命中": ref(121, approx=True),
    },
    ("1601", "低投入护盾"): {
        "EVC辅助": ref(175),
        "五链前珂莱塔＋守岸人轻云": ref(126, approx=True, chains=(0, 4)),
    },
    ("1601", "护盾兼副输出"): {
        "EVC副输出": ref(125),
    },
    ("1602", "重击输出"): {
        "弗洛洛＋坎特蕾拉": ref(100, approx=True),
        "湮灭漂泊者＋守岸人": ref(110, approx=True),
    },
    ("1603", "红发站场"): {
        "EVC琳奈＋守岸人": ref(115),
        "EVC洛可可＋守岸人": ref(125),
        "攻略洛可可＋守岸人": ref(128, approx=True),
    },
    ("1604", "湮灭站场"): {
        "EVC琳奈＋守岸人": ref(125),
        "攻略洛可可或丹瑾＋守岸人": ref(140, approx=True),
    },
    ("1604", "湮灭速切"): {
        "弗洛洛＋坎特蕾拉": ref(140, approx=True),
    },
    ("1605", "湮灭站场"): {
        "EVC琳奈＋守岸人": ref(125),
        "攻略洛可可或丹瑾＋守岸人": ref(140, approx=True),
    },
    ("1605", "湮灭速切"): {
        "弗洛洛＋坎特蕾拉": ref(140, approx=True),
    },
    ("1606", "聚怪接力"): {
        "EVC弗洛洛＋坎特蕾拉": ref(115),
        "EVC椿＋守岸人": ref(125),
    },
    ("1607", "协同与声骸伤害"): {
        "弗洛洛＋洛可可幽夜": ref(120, approx=True),
        "珂莱塔＋守岸人轻云": ref(140, approx=True),
    },
    ("1610", "湮灭效应输出"): {
        "项目": ref(120, 125),
        "EVC丽贝卡＋千咲": ref(110),
        "EVC千咲＋莫宁": ref(120),
    },
}

CAPS = {
    "1110": ("芳菲信条件增益", 260),
    "1206": ("效率转攻击", 280),
    "1209": ("干涉标记条件增伤", 260),
    "1505": ("星域双暴", 250),
    "1512": ("效率转化", 260),
}


def add_energy(t):
    key = t["form"], t["mode"]
    if key in REFERENCES:
        t["energy"] = {label: dict(deepcopy(rule), label=label + "配置")
                       for label, rule in REFERENCES[key].items()}
    if t["form"] in CAPS:
        label, limit = CAPS[t["form"]]
        if key == ("1209", "速切补伤"):
            label = "临界协议单招增益"
        t["cap"] = dict(label=label, limit=limit)
    if key in (("1102", "协奏速切"), ("1403", "低投入输出"), ("1506", "赦罪输出")):
        t["checkpoint"] = "所引手法未设额外共鸣效率目标"
