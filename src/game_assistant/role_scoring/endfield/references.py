"""Frozen training references. See docs/role-scoring-endfield-screening.md."""

# Name, form, play, page, six targets, four weights, priority indices,
# English name, four upgrade groups, optional ArkLines identifiers.
PROFILES = {
    'chr_0002_endminm': (
        '管理员', '男', '输出', 4, (90, 90, 9, 12, 9, 12), (11, 19, 11, 19), (), 'Endministrator',
        (
            'chr_0002_endminm_NormalAttack',
            'chr_0002_endminm_NormalSkill',
            'chr_0002_endminm_ComboSkill',
            'chr_0002_endminm_UltimateSkill',
        ),
        (),
    ),
    'chr_0003_endminf': (
        '管理员', '女', '输出', 4, (90, 90, 9, 12, 9, 12), (11, 19, 11, 19), (), 'Endministrator',
        (
            'chr_0003_endminf_NormalAttack',
            'chr_0003_endminf_NormalSkill',
            'chr_0003_endminf_ComboSkill',
            'chr_0003_endminf_UltimateSkill',
        ),
        (
            'chr_0003_endminf_attack',
            'chr_0003_endminf_normal_skill',
            'chr_0003_endminf_combo_skill',
            'chr_0003_endminf_ultimate_skill',
        ),
    ),
    'chr_0004_pelica': (
        '佩丽卡', '常规', '易伤', 14, (80, 90, 1, 9, 6, 6), (6, 26, 14, 14), (), 'Perlica',
        (
            'chr_0004_pelica_NormalAttack',
            'chr_0004_pelica_NormalSkill',
            'chr_0004_pelica_ComboSkill',
            'chr_0004_pelica_UltimateSkill',
        ),
        (
            'chr_0004_pelica_attack',
            'chr_0004_pelica_normal_skill',
            'chr_0004_pelica_combo_skill',
            'chr_0004_pelica_ultimate_skill',
        ),
    ),
    'chr_0005_chen': (
        '陈千语', '常规', '主控', 5, (90, 90, 9, 6, 9, 12), (14, 8, 14, 24), (), 'Chen Qianyu',
        (
            'chr_0005_chen_NormalAttack',
            'chr_0005_chen_NormalSkill',
            'chr_0005_chen_ComboSkill',
            'chr_0005_chen_UltimateSkill',
        ),
        (
            'chr_0005_chen_attack',
            'chr_0005_chen_normal_skill',
            'chr_0005_chen_combo_skill',
            'chr_0005_chen_ultimate_skill',
        ),
    ),
    'chr_0006_wolfgd': (
        '狼卫', '常规', '副输出', 9, (90, 90, 1, 9, 6, 9), (6, 21, 12, 21), (), 'Wulfgard',
        (
            'chr_0006_wolfgd_NormalAttack',
            'chr_0006_wolfgd_NormalSkill',
            'chr_0006_wolfgd_ComboSkill',
            'chr_0006_wolfgd_UltimateSkill',
        ),
        (
            'chr_0006_wolfgd_attack',
            'chr_0006_wolfgd_normal_skill',
            'chr_0006_wolfgd_combo_skill',
            'chr_0006_wolfgd_ultimate_skill',
        ),
    ),
    'chr_0007_ikut': (
        '弧光', '常规', '回技', 15, (80, 90, 1, 1, 10, 9), (8, 8, 24, 20), (), 'Arclight',
        (
            'chr_0007_ikut_NormalAttack',
            'chr_0007_ikut_NormalSkill',
            'chr_0007_ikut_ComboSkill',
            'chr_0007_ikut_UltimateSkill',
        ),
        (
            'chr_0007_ikut_attack',
            'chr_0007_ikut_normal_skill',
            'chr_0007_ikut_combo_skill',
            'chr_0007_ikut_ultimate_skill',
        ),
    ),
    'chr_0009_azrila': (
        '余烬', '常规', '生存', 8, (80, 90, 1, 6, 12, 9), (6, 12, 24, 18), (), 'Ember',
        (
            'chr_0009_azrila_NormalAttack',
            'chr_0009_azrila_NormalSkill',
            'chr_0009_azrila_ComboSkill',
            'chr_0009_azrila_UltimateSkill',
        ),
        (
            'chr_0009_azrila_attack',
            'chr_0009_azrila_normal_skill',
            'chr_0009_azrila_combo_skill',
            'chr_0009_azrila_ultimate_skill',
        ),
    ),
    'chr_0011_seraph': (
        '赛希', '常规', '增幅', 12, (80, 90, 1, 9, 6, 12), (6, 18, 12, 24), (), 'Xaihi',
        (
            'chr_0011_seraph_NormalAttack',
            'chr_0011_seraph_NormalSkill',
            'chr_0011_seraph_ComboSkill',
            'chr_0011_seraph_UltimateSkill',
        ),
        (
            'chr_0011_seraph_attack',
            'chr_0011_seraph_normal_skill',
            'chr_0011_seraph_combo_skill',
            'chr_0011_seraph_ultimate_skill',
        ),
    ),
    'chr_0012_avywen': (
        '艾维文娜', '常规', '全能', 15, (80, 90, 6, 12, 6, 10), (10, 22, 10, 18), (), 'Avywenna',
        (
            'chr_0012_avywen_NormalAttack',
            'chr_0012_avywen_NormalSkill',
            'chr_0012_avywen_ComboSkill',
            'chr_0012_avywen_UltimateSkill',
        ),
        (
            'chr_0012_avywen_attack',
            'chr_0012_avywen_normal_skill',
            'chr_0012_avywen_combo_skill',
            'chr_0012_avywen_ultimate_skill',
        ),
    ),
    'chr_0013_aglina': (
        '洁尔佩塔', '常规', '辅助', 1, (80, 90, 1, 6, 6, 10), (6, 14, 14, 26), (), 'Gilberta',
        (
            'chr_0013_aglina_NormalAttack',
            'chr_0013_aglina_NormalSkill',
            'chr_0013_aglina_ComboSkill',
            'chr_0013_aglina_UltimateSkill',
        ),
        (
            'chr_0013_aglina_attack',
            'chr_0013_aglina_normal_skill',
            'chr_0013_aglina_combo_skill',
            'chr_0013_aglina_ultimate_skill',
        ),
    ),
    'chr_0014_aurora': (
        '昼雪', '常规', '治疗', 13, (80, 90, 1, 6, 9, 6), (6, 14, 26, 14), (), 'Snowshine',
        (
            'chr_0014_aurora_NormalAttack',
            'chr_0014_aurora_NormalSkill',
            'chr_0014_aurora_ComboSkill',
            'chr_0014_aurora_UltimateSkill',
        ),
        (
            'chr_0014_aurora_attack',
            'chr_0014_aurora_normal_skill',
            'chr_0014_aurora_combo_skill',
            'chr_0014_aurora_ultimate_skill',
        ),
    ),
    'chr_0015_lifeng': (
        '黎风', '常规', '辅助', 5, (80, 90, 1, 12, 6, 9), (6, 24, 12, 18), (), 'Lifeng',
        (
            'chr_0015_lifeng_NormalAttack',
            'chr_0015_lifeng_NormalSkill',
            'chr_0015_lifeng_ComboSkill',
            'chr_0015_lifeng_UltimateSkill',
        ),
        (
            'chr_0015_lifeng_attack',
            'chr_0015_lifeng_normal_skill',
            'chr_0015_lifeng_combo_skill',
            'chr_0015_lifeng_ultimate_skill',
        ),
    ),
    'chr_0016_laevat': (
        '莱万汀', '常规', '主控', 8, (90, 90, 9, 12, 6, 12), (12, 20, 8, 20), (), 'Laevatain',
        (
            'chr_0016_laevat_NormalAttack',
            'chr_0016_laevat_NormalSkill',
            'chr_0016_laevat_ComboSkill',
            'chr_0016_laevat_UltimateSkill',
        ),
        (
            'chr_0016_laevat_attack',
            'chr_0016_laevat_normal_skill',
            'chr_0016_laevat_combo_skill',
            'chr_0016_laevat_ultimate_skill',
        ),
    ),
    'chr_0017_yvonne': (
        '伊冯', '常规', '主控', 1, (90, 90, 9, 12, 9, 12), (11, 19, 11, 19), (1, 3), 'Yvonne',
        (
            'chr_0017_yvonne_NormalAttack',
            'chr_0017_yvonne_NormalSkill',
            'chr_0017_yvonne_ComboSkill',
            'chr_0017_yvonne_UltimateSkill',
        ),
        (
            'chr_0017_yvonne_attack',
            'chr_0017_yvonne_normal_skill',
            'chr_0017_yvonne_combo_skill',
            'chr_0017_yvonne_ultimate_skill',
        ),
    ),
    'chr_0018_dapan': (
        '大潘', '常规', '输出', 6, (90, 90, 6, 6, 12, 9), (10, 10, 24, 16), (), 'Da Pan',
        (
            'chr_0018_dapan_NormalAttack',
            'chr_0018_dapan_NormalSkill',
            'chr_0018_dapan_ComboSkill',
            'chr_0018_dapan_UltimateSkill',
        ),
        (
            'chr_0018_dapan_attack',
            'chr_0018_dapan_normal_skill',
            'chr_0018_dapan_combo_skill',
            'chr_0018_dapan_ultimate_skill',
        ),
    ),
    'chr_0019_karin': (
        '秋栗', '常规', '回技', 9, (80, 90, 1, 1, 1, 12), (10, 10, 10, 30), (), 'Akekuri',
        (
            'chr_0019_karin_NormalAttack',
            'chr_0019_karin_NormalSkill',
            'chr_0019_karin_ComboSkill',
            'chr_0019_karin_UltimateSkill',
        ),
        (
            'chr_0019_karin_attack',
            'chr_0019_karin_normal_skill',
            'chr_0019_karin_combo_skill',
            'chr_0019_karin_ultimate_skill',
        ),
    ),
    'chr_0020_meurs': (
        '卡契尔', '常规', '格挡', 7, (80, 90, 1, 9, 6, 10), (6, 18, 12, 24), (), 'Catcher',
        (
            'chr_0020_meurs_NormalAttack',
            'chr_0020_meurs_NormalSkill',
            'chr_0020_meurs_ComboSkill',
            'chr_0020_meurs_UltimateSkill',
        ),
        (
            'chr_0020_meurs_attack',
            'chr_0020_meurs_normal_skill',
            'chr_0020_meurs_combo_skill',
            'chr_0020_meurs_ultimate_skill',
        ),
    ),
    'chr_0021_whiten': (
        '埃特拉', '常规', '辅助', 13, (80, 90, 1, 6, 10, 10), (6, 12, 21, 21), (), 'Estella',
        (
            'chr_0021_whiten_NormalAttack',
            'chr_0021_whiten_NormalSkill',
            'chr_0021_whiten_ComboSkill',
            'chr_0021_whiten_UltimateSkill',
        ),
        (
            'chr_0021_whiten_attack',
            'chr_0021_whiten_normal_skill',
            'chr_0021_whiten_combo_skill',
            'chr_0021_whiten_ultimate_skill',
        ),
    ),
    'chr_0022_bounda': (
        '萤石', '常规', '辅助', 3, (80, 90, 1, 6, 6, 9), (6, 14, 14, 26), (), 'Fluorite',
        (
            'chr_0022_bounda_NormalAttack',
            'chr_0022_bounda_NormalSkill',
            'chr_0022_bounda_ComboSkill',
            'chr_0022_bounda_UltimateSkill',
        ),
        (
            'chr_0022_bounda_attack',
            'chr_0022_bounda_normal_skill',
            'chr_0022_bounda_combo_skill',
            'chr_0022_bounda_ultimate_skill',
        ),
    ),
    'chr_0023_antal': (
        '安塔尔', '常规', '增幅', 15, (80, 90, 1, 9, 6, 12), (6, 18, 12, 24), (), 'Antal',
        (
            'chr_0023_antal_NormalAttack',
            'chr_0023_antal_NormalSkill',
            'chr_0023_antal_ComboSkill',
            'chr_0023_antal_UltimateSkill',
        ),
        (
            'chr_0023_antal_attack',
            'chr_0023_antal_normal_skill',
            'chr_0023_antal_combo_skill',
            'chr_0023_antal_ultimate_skill',
        ),
    ),
    'chr_0024_deepfin': (
        '阿列什', '常规', '回技', 12, (80, 90, 1, 6, 9, 10), (6, 12, 18, 24), (), 'Alesh',
        (
            'chr_0024_deepfin_NormalAttack',
            'chr_0024_deepfin_NormalSkill',
            'chr_0024_deepfin_ComboSkill',
            'chr_0024_deepfin_UltimateSkill',
        ),
        (
            'chr_0024_deepfin_attack',
            'chr_0024_deepfin_normal_skill',
            'chr_0024_deepfin_combo_skill',
            'chr_0024_deepfin_ultimate_skill',
        ),
    ),
    'chr_0025_ardelia': (
        '艾尔黛拉', '常规', '治疗', 2, (80, 90, 1, 9, 6, 9), (6, 21, 12, 21), (), 'Ardelia',
        (
            'chr_0025_ardelia_NormalAttack',
            'chr_0025_ardelia_NormalSkill',
            'chr_0025_ardelia_ComboSkill',
            'chr_0025_ardelia_UltimateSkill',
        ),
        (
            'chr_0025_ardelia_attack',
            'chr_0025_ardelia_normal_skill',
            'chr_0025_ardelia_combo_skill',
            'chr_0025_ardelia_ultimate_skill',
        ),
    ),
    'chr_0026_lastrite': (
        '别礼', '常规', '主控', 11, (90, 90, 9, 9, 6, 12), (14, 14, 8, 24), (), 'Last Rite',
        (
            'chr_0026_lastrite_NormalAttack',
            'chr_0026_lastrite_NormalSkill',
            'chr_0026_lastrite_ComboSkill',
            'chr_0026_lastrite_UltimateSkill',
        ),
        (
            'chr_0026_lastrite_attack',
            'chr_0026_lastrite_normal_skill',
            'chr_0026_lastrite_combo_skill',
            'chr_0026_lastrite_ultimate_skill',
        ),
    ),
    'chr_0027_tangtang': (
        '汤汤', '常规', '主控', 11, (90, 90, 6, 12, 6, 9), (10, 24, 10, 16), (), 'Tangtang',
        (
            'chr_0027_tangtang_NormalAttack',
            'chr_0027_tangtang_NormalSkill',
            'chr_0027_tangtang_ComboSkill',
            'chr_0027_tangtang_UltimateSkill',
        ),
        (),
    ),
    'chr_0028_wulfa': (
        '洛茜', '常规', '输出', 4, (90, 90, 9, 9, 9, 12), (12, 12, 12, 24), (), 'Rossi',
        (
            'chr_0028_wulfa_NormalAttack',
            'chr_0028_wulfa_NormalSkill',
            'chr_0028_wulfa_ComboSkill',
            'chr_0028_wulfa_UltimateSkill',
        ),
        (),
    ),
    'chr_0029_pograni': (
        '骏卫', '常规', '辅助', 4, (80, 90, 6, 10, 9, 10), (8, 19, 14, 19), (), 'Pogranichnik',
        (
            'chr_0029_pograni_NormalAttack',
            'chr_0029_pograni_NormalSkill',
            'chr_0029_pograni_ComboSkill',
            'chr_0029_pograni_UltimateSkill',
        ),
        (
            'chr_0029_pograni_attack',
            'chr_0029_pograni_normal_skill',
            'chr_0029_pograni_combo_skill',
            'chr_0029_pograni_ultimate_skill',
        ),
    ),
    'chr_0030_zhuangfy': (
        '庄方宜', '常规', '主控', 14, (90, 90, 9, 12, 9, 12), (11, 19, 11, 19), (), 'Zhuang Fangyi',
        (
            'chr_0030_zhuangfy_NormalAttack',
            'chr_0030_zhuangfy_NormalSkill',
            'chr_0030_zhuangfy_ComboSkill',
            'chr_0030_zhuangfy_UltimateSkill',
        ),
        (),
    ),
    'chr_0031_mifu': (
        '弭弗', '常规', '输出', 3, (90, 90, 9, 12, 9, 9), (12, 24, 12, 12), (), 'Mifu',
        (
            'chr_0031_mifu_NormalAttack',
            'chr_0031_mifu_NormalSkill',
            'chr_0031_mifu_ComboSkill',
            'chr_0031_mifu_UltimateSkill',
        ),
        (),
    ),
    'chr_0032_lizhiyan': (
        '诀', '通用培养', '辅助目标', 2, (80, 90, 6, 9, 9, 12), (8, 15, 15, 22), (), 'Arcane',
        (
            'chr_0032_lizhiyan_NormalAttack',
            'chr_0032_lizhiyan_NormalSkill',
            'chr_0032_lizhiyan_ComboSkill',
            'chr_0032_lizhiyan_UltimateSkill',
        ),
        (),
    ),
    'chr_0033_camille': (
        '卡缪', '常规', '辅助', 7, (80, 90, 6, 7, 10, 12), (8, 12, 18, 22), (), 'Camille',
        (
            'chr_0033_camille_NormalAttack',
            'chr_0033_camille_NormalSkill',
            'chr_0033_camille_ComboSkill',
            'chr_0033_camille_UltimateSkill',
        ),
        (),
    ),
    'chr_0034_typhoea': (
        '提弗洛斯', '常规', '主控', 1, (90, 90, 9, 12, 12, 9), (11, 19, 19, 11), (), 'Typhoeus',
        (
            'chr_0034_typhoea_NormalAttack',
            'chr_0034_typhoea_NormalSkill',
            'chr_0034_typhoea_ComboSkill',
            'chr_0034_typhoea_UltimateSkill',
        ),
        (),
    ),
    'chr_0035_liino': (
        '梨诺', '常规', '增幅', 14, (80, 90, 1, 12, 9, 12), (6, 20, 14, 20), (), 'Liino',
        (
            'chr_0035_liino_NormalAttack',
            'chr_0035_liino_NormalSkill',
            'chr_0035_liino_ComboSkill',
            'chr_0035_liino_UltimateSkill',
        ),
        (),
    ),
    'chr_0036_jsspsi': (
        '祀', '常规', '主控', 10, (90, 90, 9, 9, 12, 12), (11, 11, 19, 19), (), 'Si',
        (
            'chr_0036_jsspsi_NormalAttack',
            'chr_0036_jsspsi_NormalSkill',
            'chr_0036_jsspsi_ComboSkill',
            'chr_0036_jsspsi_UltimateSkill',
        ),
        (),
    ),
    'chr_0037_minghe': (
        '明河', '常规', '主控', 13, (90, 90, 9, 9, 12, 12), (11, 11, 19, 19), (), 'Argent Flow',
        (
            'chr_0037_minghe_NormalAttack',
            'chr_0037_minghe_NormalSkill',
            'chr_0037_minghe_ComboSkill',
            'chr_0037_minghe_UltimateSkill',
        ),
        (),
    ),
    'chr_0038_purrche': (
        '噗切娜', '常规', '辅助', 6, (80, 90, 6, 9, 6, 12), (10, 16, 10, 24), (), 'Purrchena',
        (
            'chr_0038_purrche_NormalAttack',
            'chr_0038_purrche_NormalSkill',
            'chr_0038_purrche_ComboSkill',
            'chr_0038_purrche_UltimateSkill',
        ),
        (),
    ),
    'chr_0039_mimino': (
        '米米诺', '常规', '辅助', 5, (80, 90, 6, 9, 9, 12), (8, 15, 15, 22), (), 'Mimino',
        (
            'chr_0039_mimino_NormalAttack',
            'chr_0039_mimino_NormalSkill',
            'chr_0039_mimino_ComboSkill',
            'chr_0039_mimino_UltimateSkill',
        ),
        (),
    ),
    'chr_0040_sweetpie': (
        '小刻', '常规', '辅助', 1, (80, 90, 6, 9, 12, 12), (8, 12, 20, 20), (), 'Kay',
        (
            'chr_0040_sweetpie_NormalAttack',
            'chr_0040_sweetpie_NormalSkill',
            'chr_0040_sweetpie_ComboSkill',
            'chr_0040_sweetpie_UltimateSkill',
        ),
        (),
    ),
}
