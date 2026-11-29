"""Trusted command API shared by the local development server and Vercel."""

import json
import math
import os
import secrets
import urllib.error
import urllib.request
from pathlib import Path
import time


ROOT = Path(__file__).resolve().parent
DEFAULT_AUTH_URL = 'https://ep-quiet-frost-b3acpcrp.neonauth.c-4.ap-southeast-1.aws.neon.tech/neondb/auth'
REALM_MAX_EXP = [
    100, 220, 380, 600, 900, 1300, 1800, 2500, 3400, 5000,
    8000, 13000, 20000, 32000, 50000, 78000, 120000, 180000,
    280000, 420000, 620000, 900000, 1400000, 2100000, 3100000, 4500000,
    6500000, 9200000, 13000000, 18000000, 26000000, 38000000, 55000000, 80000000,
    120000000, 180000000, 260000000, 400000000, 600000000, 900000000, 1400000000, 2200000000,
    3500000000, 5500000000, 8500000000, 14000000000, 22000000000, 35000000000,
    56000000000, 90000000000, 145000000000, 240000000000, 400000000000, 680000000000, 1200000000000
]
REALM_HP = [
    150, 200, 260, 340, 440, 560, 700, 860, 1050, 1300,
    2000, 3000, 4400, 6200, 9500, 14000, 20000, 28000,
    40000, 58000, 82000, 115000, 160000, 220000, 300000, 420000,
    580000, 780000, 1050000, 1400000, 1900000, 2600000, 3500000, 4800000,
    6500000, 8800000, 12000000, 16000000, 22000000, 30000000, 42000000, 60000000,
    90000000, 135000000, 200000000, 310000000, 470000000, 720000000,
    1100000000, 1700000000, 2600000000, 4100000000, 6500000000, 10500000000, 18000000000
]
REALM_MP = [
    60, 85, 110, 140, 180, 230, 290, 360, 450, 560,
    800, 1200, 1700, 2400, 3500, 5000, 7000, 9800,
    14000, 20000, 28000, 38000, 52000, 70000, 95000, 130000,
    180000, 240000, 320000, 420000, 560000, 750000, 1000000, 1350000,
    1800000, 2400000, 3200000, 4300000, 6000000, 8000000, 11000000, 16000000,
    24000000, 36000000, 54000000, 82000000, 125000000, 190000000,
    290000000, 450000000, 700000000, 1100000000, 1750000000, 2800000000, 5000000000
]
REALM_LIFESPAN = [
    100, 100, 100, 100, 105, 105, 110, 110, 115, 120,
    200, 220, 240, 260, 500, 550, 600, 650,
    1000, 1100, 1200, 1300, 2500, 2700, 2900, 3200,
    5000, 5500, 6000, 6500, 10000, 11000, 12000, 13000,
    30000, 33000, 36000, 40000, 100000, 120000, 150000, 200000,
    999999, 999999, 999999, 999999, 999999, 999999,
    999999, 999999, 999999, 999999, 999999, 999999, 999999
]
REALM_ATK = [
    25, 35, 48, 65, 85, 110, 140, 180, 230, 290,
    420, 600, 850, 1200, 1800, 2600, 3700, 5200,
    7500, 10500, 14500, 20000, 28000, 38000, 52000, 70000,
    95000, 128000, 170000, 225000, 300000, 400000, 530000, 700000,
    920000, 1220000, 1600000, 2150000, 2850000, 3800000, 5100000, 7000000,
    10500000, 15500000, 23000000, 35000000, 52000000, 78000000,
    120000000, 185000000, 280000000, 430000000, 680000000, 1080000000, 1800000000
]
REALM_DEF = [
    12, 18, 25, 34, 45, 58, 74, 95, 120, 155,
    230, 330, 470, 650, 980, 1400, 2000, 2800,
    4000, 5600, 7800, 10500, 14500, 20000, 27000, 36000,
    49000, 65000, 86000, 115000, 150000, 200000, 270000, 360000,
    480000, 640000, 850000, 1120000, 1500000, 2000000, 2700000, 3700000,
    5500000, 8200000, 12000000, 18500000, 28000000, 42000000,
    64000000, 98000000, 150000000, 230000000, 360000000, 580000000, 980000000
]
REALM_SPD = [
    15, 18, 22, 26, 30, 35, 40, 46, 52, 60,
    75, 90, 110, 135, 165, 200, 240, 290,
    350, 420, 500, 600, 720, 850, 1000, 1200,
    1450, 1750, 2100, 2500, 3000, 3600, 4300, 5100,
    6000, 7000, 8200, 9600, 11500, 13800, 16500, 20000,
    25000, 31000, 38000, 47000, 58000, 72000,
    90000, 112000, 140000, 175000, 220000, 280000, 360000
]
REALM_BREAK_RATE = [
    0.95, 0.92, 0.90, 0.88, 0.85, 0.82, 0.80, 0.76, 0.72, 0.60,
    0.70, 0.65, 0.60, 0.50, 0.60, 0.55, 0.50, 0.42,
    0.50, 0.46, 0.42, 0.35, 0.45, 0.40, 0.36, 0.30,
    0.40, 0.35, 0.32, 0.28, 0.35, 0.32, 0.28, 0.25,
    0.30, 0.28, 0.25, 0.20, 0.25, 0.22, 0.18, 0.15,
    0.22, 0.20, 0.16, 0.18, 0.16, 0.14,
    0.15, 0.13, 0.11, 0.12, 0.10, 0.08, 0.05
]
HEAVENS_ROOT_INDICES = {5, 6, 7, 8, 9}
IMMORTAL_LAW_TYPES = ('thoi_gian', 'khong_gian', 'luan_hoi', 'ngu_hanh', 'loi_dinh')
IMMORTAL_REALM_START = 26  # Từ Luyện Hư trở lên: không giới hạn thọ nguyên tự nhiên, chịu Thiên Kiếp định kỳ
ROOT_SPEED = [0.6, 0.8, 1.0, 1.35, 1.35, 1.8, 1.8, 1.8, 1.8, 1.8, 2.1, 2.0, 2.0, 2.1, 2.2]
PHYSIQUE_EXP_BONUS = [0, 0, 0.2, 0, 0, 0, 0.3]
PHYSIQUE_BREAK_BONUS = [0, 0.05, 0.10, 0.08, 0.08, 0.15, 0.25]
PATH_BASE_HP = {'the_tu': 250, 'dan_y_tu': 120, 'ma_tu': -50}
PATH_BASE_MP = {'phap_tu': 100, 'dan_y_tu': 80}
PATH_START_EQUIPMENT = {
    'kiem_tu': ('equippedWeapon', 'art_kiem_1'),
    'phap_tu': ('equippedArtifact', 'art_phap_1'),
    'the_tu': ('equippedArmor', 'art_the_1'),
    'dan_y_tu': ('equippedArtifact', 'art_dan_1'),
    'ma_tu': ('equippedWeapon', 'art_ma_1')
}
PHYSIQUE_HP_BONUS = [0, 0.15, 0.25, 0.40, 0, 0.60, 0.50]
ROOT_HP_BONUS = [0, 0, 0, 0, 0, 0, 0.25, 0, 0, 0, 0, 0, 0, 0, 0]
ROOT_MP_BONUS = [0, 0, 0, 0, 0, 0, 0, 0.35, 0, 0, 0, 0, 0, 0, 0]
ROOT_DAMAGE = [1.0, 1.05, 1.15, 1.25, 1.30, 1.45, 1.35, 1.35, 1.50, 1.30, 1.60, 1.40, 1.40, 1.50, 1.70]
PHYSIQUE_ATK = [0, 0, 0, 0, 0, 0.40, 0.50]
PHYSIQUE_DEF = [0, 0.10, 0.15, 0.30, 0, 0.35, 0.50]
PATH_ATK = {'kiem_tu': 25, 'phap_tu': 20, 'the_tu': 15, 'dan_y_tu': 0, 'ma_tu': 35}
PATH_DEF = {'kiem_tu': 0, 'phap_tu': 15, 'the_tu': 35, 'dan_y_tu': 0, 'ma_tu': 0}
EQUIPMENT_BATTLE_STATS = {
    'art_kiem_1': (35, 0), 'art_phap_1': (25, 0), 'art_the_1': (0, 40),
    'art_dan_1': (0, 0), 'art_ma_1': (45, 0),
    'wpn_thanhphong': (45, 0), 'wpn_xichtieu': (260, 0),
    'wpn_tramyeu': (1200, 0), 'wpn_tienkiem': (8500, 0),
    'arm_huyenthiet': (0, 35), 'arm_tinhvan': (0, 180),
    'arm_longlan': (0, 850), 'arm_hondon': (0, 4500),
    'art_guong': (0, 50), 'art_chuoi': (120, 0), 'art_dinh': (1500, 600)
}
PATH_SKILL = {
    'kiem_tu': (25, 2.2), 'phap_tu': (35, 2.0), 'the_tu': (20, 1.9),
    'dan_y_tu': (30, 1.8), 'ma_tu': (30, 2.0)
}
BREAKTHROUGH_PILLS = {
    9: ('pill_trucco', 0.35), 13: ('pill_kimdan', 0.30), 17: ('pill_ngungan', 0.25),
    21: ('pill_hoathan', 0.20), 25: ('pill_huthien', 0.18), 29: ('pill_hopnguyen', 0.18),
    33: ('pill_cankhon', 0.15), 37: ('pill_dokiep', 0.15),
    41: ('pill_tienlinh', 0.18), 44: ('pill_kimtien', 0.16),
    47: ('pill_thaiat', 0.15), 50: ('pill_daila', 0.14),
    53: ('pill_daoto', 0.12)
}
ITEM_PRICES = {
    'herb_linhchi': 15, 'herb_thanh_u': 20, 'herb_u_hon': 45, 'herb_hoaviem': 60,
    'herb_bachnien': 150, 'herb_huyen_bang': 280, 'herb_longhuyet': 400,
    'herb_cuuchuyen': 1200, 'herb_thienkiem': 3000, 'herb_ngo_dao': 300,
    'ore_huyenthiet': 20, 'ore_dong_tinh': 40, 'ore_tutinh': 75, 'ore_thienngoai': 300,
    'ore_huyettinh': 800, 'ore_thai_at': 1500, 'ore_hondon': 2500,
    'core_yeu_dan_1': 35, 'core_yeu_dan_2': 120, 'core_yeu_dan_3': 450,
    'core_yeu_dan_4': 1500, 'core_yeu_dan_5': 6000, 'mat_lang_nanh': 25,
    'mat_tru_nha': 30, 'mat_xa_noc': 30, 'mat_ho_bi': 100, 'mat_hung_dam': 120,
    'mat_dieu_vu': 130, 'mat_giao_lan': 1800, 'mat_hu_moc': 2200,
    'pill_hoixuan': 40, 'pill_tulinh': 50, 'pill_tukhi': 80, 'pill_bao_khi': 150,
    'pill_ngung_than': 120, 'pill_quy_nguyen': 800, 'pill_tay_tuy': 2500,
    'pill_trucco': 300, 'pill_kimdan': 1000, 'pill_ngungan': 3500,
    'pill_hoathan': 10000, 'pill_huthien': 25000, 'pill_hopnguyen': 60000,
    'pill_cankhon': 150000, 'pill_dokiep': 400000, 'pill_tienlinh': 800000,
    'pill_kimtien': 1800000, 'pill_thaiat': 4000000, 'pill_daila': 9000000,
    'pill_daoto': 25000000, 'pill_daotam': 800,
    'pill_tho_nguyen': 1500, 'talisman_don_dia': 120, 'talisman_kim_cuong': 180,
    'talisman_dan_loi': 250, 'talisman_liet_hoa': 220, 'talisman_bang_phong': 240,
    'talisman_than_hanh': 160, 'talisman_an_than': 200, 'talisman_thien_nhan': 300,
    'tea_ngo_dao': 350, 'chest_tu_tru_vat': 100, 'chest_bi_canh': 450,
    'chest_thien_co': 2000, 'map_tang_bao': 600, 'tome_cong_phap_tan_thien': 1800,
    'pet_linh_thu_noan': 2500, 'wpn_thanhphong': 150, 'wpn_xichtieu': 1200,
    'wpn_tramyeu': 5000, 'wpn_tienkiem': 30000, 'arm_huyenthiet': 150,
    'arm_tinhvan': 1200, 'arm_longlan': 6000, 'arm_hondon': 40000,
    'art_guong': 300, 'art_chuoi': 1500, 'art_dinh': 12000
}
STAT_ITEM_LIMITS = {
    'herb_u_hon': 3, 'herb_hoaviem': 3, 'herb_huyen_bang': 3,
    'herb_longhuyet': 1, 'herb_thienkiem': 1, 'pill_tay_tuy': 3,
    'pill_tho_nguyen': 2, 'talisman_than_hanh': 1,
    'tome_cong_phap_tan_thien': 1
}
EQUIPMENT_SLOTS = {
    'wpn_thanhphong': 'equippedWeapon', 'wpn_xichtieu': 'equippedWeapon',
    'wpn_tramyeu': 'equippedWeapon', 'wpn_tienkiem': 'equippedWeapon',
    'arm_huyenthiet': 'equippedArmor', 'arm_tinhvan': 'equippedArmor',
    'arm_longlan': 'equippedArmor', 'arm_hondon': 'equippedArmor',
    'art_guong': 'equippedArtifact', 'art_chuoi': 'equippedArtifact',
    'art_dinh': 'equippedArtifact'
}
EQUIPMENT_VITALS = {
    'art_kiem_1': (0, 0), 'art_phap_1': (0, 120), 'art_the_1': (150, 0),
    'art_dan_1': (100, 80), 'art_ma_1': (0, 0),
    'arm_huyenthiet': (200, 0), 'arm_tinhvan': (1200, 0),
    'arm_longlan': (6000, 0), 'arm_hondon': (35000, 0),
    'art_guong': (300, 100), 'art_chuoi': (0, 500), 'art_dinh': (8000, 0)
}
WORLD_GATHER_REGIONS = [
    {'id': 'region_1', 'reqRealm': 0, 'x': 0, 'y': 0, 'herbs': ['herb_linhchi', 'herb_thanh_u'], 'ores': ['ore_huyenthiet', 'ore_dong_tinh'], 'loot': ['herb_linhchi', 'herb_thanh_u', 'ore_huyenthiet', 'ore_dong_tinh'], 'stones': (10, 30), 'monsters': ['wolf_novice', 'boar_novice', 'snake_novice']},
    {'id': 'region_2', 'reqRealm': 10, 'x': 2, 'y': -1, 'herbs': ['herb_hoaviem', 'herb_bachnien', 'herb_u_hon'], 'ores': ['ore_tutinh', 'ore_huyenthiet', 'ore_dong_tinh'], 'loot': ['herb_hoaviem', 'herb_bachnien', 'herb_u_hon', 'ore_tutinh', 'ore_huyenthiet', 'ore_dong_tinh'], 'stones': (50, 150), 'monsters': ['tiger_fire', 'bear_black', 'eagle_blood']},
    {'id': 'region_3', 'reqRealm': 14, 'x': 4, 'y': 0, 'herbs': ['herb_bachnien', 'herb_longhuyet', 'herb_huyen_bang'], 'ores': ['ore_tutinh', 'ore_thienngoai'], 'loot': ['herb_bachnien', 'herb_longhuyet', 'herb_huyen_bang', 'ore_tutinh', 'ore_thienngoai'], 'stones': (200, 500), 'monsters': ['golem_sword', 'ghost_swordsman', 'cultist_dark']},
    {'id': 'region_4', 'reqRealm': 18, 'x': 5, 'y': -2, 'herbs': ['herb_longhuyet', 'herb_cuuchuyen'], 'ores': ['ore_thienngoai', 'ore_huyettinh'], 'loot': ['herb_longhuyet', 'herb_cuuchuyen', 'ore_thienngoai', 'ore_huyettinh'], 'stones': (600, 1500), 'monsters': ['cultist_elder', 'blood_fiend', 'wolf_demon_king']},
    {'id': 'region_5', 'reqRealm': 22, 'x': 3, 'y': -4, 'herbs': ['herb_cuuchuyen', 'herb_thienkiem', 'herb_ngo_dao'], 'ores': ['ore_huyettinh', 'ore_hondon', 'ore_thai_at'], 'loot': ['herb_cuuchuyen', 'herb_thienkiem', 'herb_ngo_dao', 'ore_huyettinh', 'ore_hondon', 'ore_thai_at'], 'stones': (2000, 5000), 'monsters': ['dragon_ancient', 'tree_ancient', 'golem_divine']}
]
WORLD_EVENT_IDS = ['event_di_hai', 'event_nu_tu', 'event_linh_tuyen', 'event_ta_tu']
SECT_DATA = {
    'sect_thanhvan': [(0, 10), (100, 30), (500, 80), (2000, 250), (6000, 700), (15000, 2000)],
    'sect_dandinh': [(0, 15), (100, 40), (500, 100), (2000, 300), (6000, 800), (15000, 2500)],
    'sect_thienma': [(0, 20), (100, 50), (500, 120), (2000, 350), (6000, 900), (15000, 3000)]
}
SECT_QUESTS = {
    'quest_herb': {'item': 'herb_linhchi', 'count': 3, 'contrib': 40, 'stone': 30, 'rank': 0},
    'quest_ore': {'item': 'ore_huyenthiet', 'count': 2, 'contrib': 45, 'stone': 35, 'rank': 0},
    'quest_patrol': {'kills': 3, 'contrib': 60, 'stone': 50, 'rank': 0},
    'quest_donate': {'stoneCost': 100, 'contrib': 120, 'stone': 0, 'rank': 0},
    'quest_mine_tutinh': {'item': 'ore_tutinh', 'count': 2, 'contrib': 80, 'stone': 65, 'rank': 1},
    'quest_patrol_snake': {'monster': 'snake_novice', 'kills': 2, 'contrib': 90, 'stone': 75, 'rank': 1},
    'quest_herb_hoaviem': {'item': 'herb_hoaviem', 'count': 2, 'contrib': 150, 'stone': 130, 'rank': 2},
    'quest_hunt_tiger': {'monster': 'tiger_fire', 'kills': 1, 'contrib': 180, 'stone': 160, 'rank': 2},
    'quest_submit_trucco': {'item': 'pill_trucco', 'count': 1, 'contrib': 350, 'stone': 300, 'rank': 3},
    'quest_clear_sword_ruins': {'monster': 'golem_sword', 'kills': 1, 'contrib': 400, 'stone': 360, 'rank': 3},
    'quest_elder_guard': {'mpCost': 300, 'contrib': 600, 'stone': 550, 'rank': 4},
    'quest_slay_elder_boss': {'monster': 'cultist_elder', 'kills': 1, 'contrib': 950, 'stone': 850, 'rank': 4}
}
SECT_MANUALS = {
    'sect_thanhvan': {
        'man_thanhvan_1': {'cost': 150, 'bonusAtk': 40},
        'man_thanhvan_2': {'cost': 800, 'bonusAtk': 150, 'bonusCrit': .1},
        'man_thanhvan_3': {'cost': 2500, 'bonusDef': 350, 'bonusHp': 1200},
        'man_thanhvan_active': {'cost': 1500, 'skill': {'id': 'sect_skill_van_kiem', 'name': 'Vạn Kiếm Quy Tông', 'mpCost': 45, 'cd': 3, 'dmgMult': 2.7, 'bleedChance': .9, 'bleedStacks': 2}}
    },
    'sect_dandinh': {
        'man_dan_1': {'cost': 150, 'bonusHp': 200},
        'man_dan_2': {'cost': 800, 'bonusAtk': 120, 'bonusMp': 300},
        'man_dan_3': {'cost': 2500, 'bonusHp': 2500, 'bonusLifespan': 30},
        'man_dan_active': {'cost': 1500, 'skill': {'id': 'sect_skill_tam_muoi', 'name': 'Tam Muội Chân Hỏa', 'mpCost': 45, 'cd': 3, 'dmgMult': 2.4, 'burnChance': 1, 'burnTurns': 3}}
    },
    'sect_thienma': {
        'man_ma_1': {'cost': 150, 'bonusAtk': 60},
        'man_ma_2': {'cost': 800, 'bonusAtk': 180, 'bonusLifeSteal': .05},
        'man_ma_3': {'cost': 2500, 'bonusAtk': 600, 'bonusHp': 2000},
        'man_ma_active': {'cost': 1500, 'skill': {'id': 'sect_skill_thien_ma', 'name': 'Thiên Ma Thôn Phệ', 'mpCost': 40, 'cd': 3, 'dmgMult': 2.6, 'lifeStealPercent': .45}}
    }
}
PATH_SKILL_IDS = {
    'kiem_tu': ['skill_kiem_1', 'skill_kiem_2'],
    'phap_tu': ['skill_phap_1', 'skill_phap_2'],
    'the_tu': ['skill_the_1', 'skill_the_2'],
    'dan_y_tu': ['skill_dan_1', 'skill_dan_2'],
    'ma_tu': ['skill_ma_1', 'skill_ma_2']
}
DUNGEON_NODES = [
    {'id': 'f1_n1', 'floor': 1, 'type': 'combat', 'name': 'Canh Cổng Yêu Binh', 'status': 'available', 'nextNodes': ['f2_n1', 'f2_n2']},
    {'id': 'f1_n2', 'floor': 1, 'type': 'treasure', 'name': 'Túi Trữ Vật Rơi Rớt', 'status': 'available', 'nextNodes': ['f2_n2', 'f2_n3']},
    {'id': 'f2_n1', 'floor': 2, 'type': 'combat', 'name': 'Yêu Thú Trùng Vòng', 'status': 'locked', 'nextNodes': ['f3_n1', 'f3_n2']},
    {'id': 'f2_n2', 'floor': 2, 'type': 'event', 'name': 'Cấm Chế Cổ Trận', 'status': 'locked', 'nextNodes': ['f3_n1', 'f3_n2', 'f3_n3']},
    {'id': 'f2_n3', 'floor': 2, 'type': 'rest', 'name': 'Linh Tuyền Tĩnh Tọa', 'status': 'locked', 'nextNodes': ['f3_n2', 'f3_n3']},
    {'id': 'f3_n1', 'floor': 3, 'type': 'combat', 'name': 'Bầy Hung Thú', 'status': 'locked', 'nextNodes': ['f4_n1']},
    {'id': 'f3_n2', 'floor': 3, 'type': 'treasure', 'name': 'Bảo Khố Thượng Cổ', 'status': 'locked', 'nextNodes': ['f4_n1', 'f4_n2']},
    {'id': 'f3_n3', 'floor': 3, 'type': 'rest', 'name': 'Dược Điền Di Tích', 'status': 'locked', 'nextNodes': ['f4_n2']},
    {'id': 'f4_n1', 'floor': 4, 'type': 'elite', 'name': 'Thống Lĩnh Yêu Ma (Tinh Anh)', 'status': 'locked', 'nextNodes': ['f5_n1']},
    {'id': 'f4_n2', 'floor': 4, 'type': 'treasure', 'name': 'Mật Thất Bí Kíp', 'status': 'locked', 'nextNodes': ['f5_n1']},
    {'id': 'f5_n1', 'floor': 5, 'type': 'boss', 'name': 'Thủ Lĩnh Bí Cảnh', 'status': 'locked', 'nextNodes': []}
]
WORLD_FACTIONS = {
    'faction_van_kiem': {'realm': 10, 'influence': 18},
    'faction_thanh_lien': {'realm': 14, 'influence': 25},
    'faction_tinh_ha': {'realm': 22, 'influence': 40}
}
WORLD_TRAVELERS = {
    'traveler_linh_nhi': {'name': 'Linh Nhi', 'title': 'Tán Tu Hái Thuốc', 'regionId': 'region_1', 'realmIndex': 2},
    'traveler_co_cao': {'name': 'Cô Cáo Ngọt Ngào', 'title': 'Hồ Tiên Tử Cosplay · Khách Xuyên Không', 'regionId': 'region_1', 'realmIndex': 4, 'isCelebrity': True},
    'traveler_sep_tung': {'name': 'Sếp Tùng Chân Nhân', 'title': 'Chủ Tịch Âm Luật Đạo', 'regionId': 'region_1', 'realmIndex': 8, 'isCelebrity': True},
    'traveler_mac_van': {'name': 'Mặc Vân', 'title': 'Kiếm Tu Du Phương', 'regionId': 'region_2', 'realmIndex': 11},
    'traveler_truong_con': {'name': 'Trường Con Chân Nhân', 'title': 'Thánh Ăn Chực · Đạo Lý Tông', 'regionId': 'region_2', 'realmIndex': 12, 'isCelebrity': True},
    'traveler_ma_su_huynh': {'name': 'Mã Sư Huynh (X-Tông)', 'title': 'Tỷ Phú Hỏa Tiễn Đạo', 'regionId': 'region_2', 'realmIndex': 13, 'isCelebrity': True},
    'traveler_thanh_lien': {'name': 'Thanh Liên Tiên Tử', 'title': 'Luyện Đan Sư', 'regionId': 'region_3', 'realmIndex': 15},
    'traveler_cuu_ty_to': {'name': 'Cửu Tỷ Tố', 'title': 'Ẩm Thực Đạo Đế · Giới Lưu Lạc', 'regionId': 'region_3', 'realmIndex': 16, 'isCelebrity': True},
    'traveler_truong_giang': {'name': 'Mười Khó Trường Giang', 'title': 'Danh Hài Tiên Đế · Cơm Tấm Các', 'regionId': 'region_3', 'realmIndex': 17, 'isCelebrity': True},
    'traveler_huyet_sat': {'name': 'Huyết Sát Tử', 'title': 'Ma Tu Lãng Khách', 'regionId': 'region_4', 'realmIndex': 19},
    'traveler_ly_tieu_kiem': {'name': 'Lý Tiểu Kiếm', 'title': 'Tiệt Quyền Kiếm Tổ', 'regionId': 'region_4', 'realmIndex': 20, 'isCelebrity': True},
    'traveler_tinh_ha': {'name': 'Tinh Hà Đạo Nhân', 'title': 'Tinh Không Khách', 'regionId': 'region_5', 'realmIndex': 23},
    'traveler_thuy_tien': {'name': 'Bà Hoàng Đấu Giá Thùy Tiên', 'title': 'Mỹ Nhân Vạn Bảo Lâu', 'regionId': 'region_5', 'realmIndex': 24, 'isCelebrity': True}
}
RECIPES = {
    'rec_hoixuan': ('pill_hoixuan', 0, .90, {'herb_linhchi': 2}),
    'rec_tulinh': ('pill_tulinh', 1, .88, {'herb_thanh_u': 2}),
    'rec_tukhi': ('pill_tukhi', 2, .85, {'herb_linhchi': 2, 'herb_thanh_u': 1, 'ore_huyenthiet': 1}),
    'rec_pill_ngung_than': ('pill_ngung_than', 3, .85, {'herb_thanh_u': 2, 'herb_u_hon': 1, 'mat_xa_noc': 1}),
    'rec_talisman_don_dia': ('talisman_don_dia', 2, .85, {'ore_dong_tinh': 1, 'herb_thanh_u': 2, 'core_yeu_dan_1': 1}),
    'rec_talisman_kim_cuong': ('talisman_kim_cuong', 6, .80, {'ore_dong_tinh': 2, 'ore_huyenthiet': 2, 'core_yeu_dan_1': 1}),
    'rec_pill_bao_khi': ('pill_bao_khi', 8, .80, {'herb_hoaviem': 2, 'mat_ho_bi': 1, 'core_yeu_dan_2': 1}),
    'rec_talisman_dan_loi': ('talisman_dan_loi', 10, .75, {'ore_tutinh': 2, 'herb_hoaviem': 1, 'core_yeu_dan_2': 1}),
    'rec_trucco': ('pill_trucco', 9, .70, {'herb_thanh_u': 4, 'herb_hoaviem': 2, 'ore_tutinh': 1}),
    'rec_tea_ngo_dao': ('tea_ngo_dao', 10, .90, {'herb_ngo_dao': 1, 'herb_bachnien': 1}),
    'rec_kimdan': ('pill_kimdan', 13, .60, {'herb_hoaviem': 3, 'herb_bachnien': 2, 'ore_tutinh': 2}),
    'rec_pill_quy_nguyen': ('pill_quy_nguyen', 14, .65, {'herb_bachnien': 2, 'herb_longhuyet': 1, 'core_yeu_dan_3': 1}),
    'rec_daotam': ('pill_daotam', 14, .65, {'herb_bachnien': 3, 'herb_longhuyet': 1, 'ore_thienngoai': 1}),
    'rec_ngungan': ('pill_ngungan', 17, .55, {'herb_longhuyet': 3, 'herb_cuuchuyen': 1, 'ore_thienngoai': 2}),
    'rec_hoathan': ('pill_hoathan', 21, .50, {'herb_cuuchuyen': 3, 'herb_thienkiem': 1, 'ore_hondon': 1}),
    'rec_tho_nguyen': ('pill_tho_nguyen', 14, .60, {'herb_bachnien': 2, 'herb_cuuchuyen': 1, 'ore_tutinh': 2}),
    'rec_thanhphong': ('wpn_thanhphong', 0, .85, {'ore_huyenthiet': 4, 'herb_thanh_u': 2}),
    'rec_art_guong': ('art_guong', 0, .85, {'ore_dong_tinh': 3, 'ore_huyenthiet': 2}),
    'rec_xichtieu': ('wpn_xichtieu', 10, .75, {'ore_tutinh': 4, 'herb_hoaviem': 3}),
    'rec_tinhvan': ('arm_tinhvan', 10, .75, {'ore_tutinh': 3, 'herb_bachnien': 3}),
    'rec_longlan': ('arm_longlan', 14, .65, {'ore_thienngoai': 4, 'herb_longhuyet': 3}),
    'rec_tienlinh': ('pill_tienlinh', 38, .45, {'herb_thienkiem': 3, 'ore_thai_at': 2, 'ore_hondon': 2}),
    'rec_kimtien': ('pill_kimtien', 42, .42, {'herb_thienkiem': 4, 'herb_ngo_dao': 2, 'ore_hondon': 3}),
    'rec_thaiat': ('pill_thaiat', 45, .38, {'herb_cuuchuyen': 4, 'herb_thienkiem': 4, 'ore_thai_at': 4}),
    'rec_daila': ('pill_daila', 48, .35, {'herb_thienkiem': 5, 'herb_ngo_dao': 3, 'ore_hondon': 5}),
    'rec_daoto': ('pill_daoto', 51, .30, {'herb_ngo_dao': 5, 'herb_thienkiem': 6, 'ore_hondon': 6})
}
MONSTERS = {
    'wolf_novice': (200, 32, 14, 20, 40, 15, [('herb_linhchi', .6), ('ore_huyenthiet', .4), ('core_yeu_dan_1', .5), ('mat_lang_nanh', .45), ('chest_tu_tru_vat', .25)]),
    'boar_novice': (320, 25, 25, 12, 45, 18, [('ore_huyenthiet', .7), ('core_yeu_dan_1', .5), ('mat_tru_nha', .45), ('ore_dong_tinh', .3)]),
    'snake_novice': (180, 38, 10, 26, 42, 20, [('herb_thanh_u', .6), ('core_yeu_dan_1', .5), ('mat_xa_noc', .5), ('herb_u_hon', .3)]),
    'tiger_fire': (2800, 580, 280, 85, 450, 120, [('herb_hoaviem', .7), ('ore_tutinh', .5), ('core_yeu_dan_2', .6), ('mat_ho_bi', .5), ('talisman_liet_hoa', .25), ('chest_tu_tru_vat', .35)]),
    'bear_black': (4200, 500, 420, 60, 480, 130, [('herb_bachnien', .6), ('core_yeu_dan_2', .6), ('mat_hung_dam', .5), ('ore_tutinh', .4)]),
    'eagle_blood': (2400, 650, 220, 120, 500, 150, [('herb_hoaviem', .5), ('core_yeu_dan_2', .6), ('mat_dieu_vu', .55), ('talisman_dan_loi', .3)]),
    'golem_sword': (18000, 2400, 1800, 150, 3500, 400, [('ore_thienngoai', .7), ('herb_longhuyet', .4), ('core_yeu_dan_3', .65), ('chest_bi_canh', .3)]),
    'ghost_swordsman': (14000, 3200, 1100, 220, 4200, 500, [('ore_thienngoai', .6), ('herb_bachnien', .8), ('core_yeu_dan_3', .65), ('chest_bi_canh', .35)]),
    'cultist_dark': (16000, 2900, 1300, 180, 3800, 450, [('herb_longhuyet', .6), ('herb_u_hon', .7), ('core_yeu_dan_3', .6), ('talisman_don_dia', .4)]),
    'cultist_elder': (75000, 13500, 6800, 450, 28000, 1200, [('ore_huyettinh', .8), ('herb_cuuchuyen', .4), ('core_yeu_dan_4', .75), ('pill_quy_nguyen', .3), ('chest_bi_canh', .5)]),
    'blood_fiend': (95000, 15500, 9500, 380, 32000, 1400, [('ore_huyettinh', .7), ('core_yeu_dan_4', .7), ('pill_bao_khi', .4), ('chest_bi_canh', .45)]),
    'wolf_demon_king': (85000, 17000, 7200, 520, 35000, 1600, [('herb_longhuyet', .8), ('herb_cuuchuyen', .5), ('core_yeu_dan_4', .8), ('chest_bi_canh', .6)]),
    'dragon_ancient': (350000, 65000, 35000, 950, 250000, 4000, [('ore_hondon', .8), ('herb_thienkiem', .6), ('core_yeu_dan_5', .85), ('mat_giao_lan', .8), ('ore_thai_at', .7), ('chest_thien_co', .6), ('pill_tienlinh', .08)]),
    'tree_ancient': (550000, 52000, 45000, 600, 280000, 4500, [('herb_thienkiem', .8), ('herb_cuuchuyen', .9), ('core_yeu_dan_5', .85), ('mat_hu_moc', .8), ('herb_ngo_dao', .75), ('chest_thien_co', .6), ('pill_kimtien', .06)]),
    'golem_divine': (650000, 75000, 55000, 700, 350000, 5000, [('ore_hondon', .9), ('core_yeu_dan_5', .9), ('ore_thai_at', .8), ('chest_thien_co', .7), ('pill_thaiat', .05)])
}


COMPANION_BONUSES = {
    'pet_thunder': {'id': 'pet_thunder', 'name': 'Lôi Tích Thú', 'icon': '⚡', 'atk': 35, 'crit': 0.05, 'spd': 3},
    'pet_fire': {'id': 'pet_fire', 'name': 'Xích Diễm Hỏa Hồ', 'icon': '🔥', 'atk': 45, 'spd': 2},
    'pet_turtle': {'id': 'pet_turtle', 'name': 'Huyền Vũ Ấu Quy', 'icon': '🛡️', 'def': 60, 'hp': 500},
    'pet_rabbit': {'id': 'pet_rabbit', 'name': 'Bích Ngọc Tiên Thỏ', 'icon': '🌸', 'hp': 300, 'mp': 100, 'spd': 5}
}


def realm_law_thread_cap(realm_index):
    if realm_index >= 54:
        return 81
    if realm_index >= 51:
        return 54
    if realm_index >= 48:
        return 27
    if realm_index >= 45:
        return 9
    return 0


def realm_power_multiplier(character):
    """Combined multiplier from PNTT realm cultivation features: Bản Mệnh Pháp Bảo, Pháp Tắc Chi Ty, Tán Đạo Đạo Quả."""
    natal_lvl = max(0, min(10, int(character.get('natalTreasureLevel', 0))))
    law_threads = max(0, int(character.get('lawThreads', 0)))
    reincarnations = max(0, int(character.get('reincarnationCount', 0)))
    return (1 + natal_lvl * 0.04) * (1 + law_threads * 0.02) * (1 + reincarnations * 0.25)


def character_max_hp(character):
    realm = int(character['realmIndex'])
    physique = int(character.get('physique', 0))
    comp_bonus = COMPANION_BONUSES.get(character.get('companionId'), {})
    base = REALM_HP[realm] + PATH_BASE_HP.get(character.get('path'), 0) + int(comp_bonus.get('hp', 0)) + int(character.get('bonusHp', 0))
    levels = character.get('refineLevels', {})
    base += sum(int(EQUIPMENT_VITALS.get(character.get(slot), (0, 0))[0] * (1 + .15 * levels.get(character.get(slot), 0))) for slot in ('equippedWeapon', 'equippedArmor', 'equippedArtifact'))
    multiplier = (1 + PHYSIQUE_HP_BONUS[physique] + (0.50 if physique == 6 else 0)) * realm_power_multiplier(character)
    return int(base * multiplier)


def character_max_mp(character):
    realm = int(character['realmIndex'])
    root = int(character.get('root', 0))
    comp_bonus = COMPANION_BONUSES.get(character.get('companionId'), {})
    base = REALM_MP[realm] + PATH_BASE_MP.get(character.get('path'), 0) + int(comp_bonus.get('mp', 0)) + int(character.get('bonusMp', 0))
    levels = character.get('refineLevels', {})
    base += sum(int(EQUIPMENT_VITALS.get(character.get(slot), (0, 0))[1] * (1 + .15 * levels.get(character.get(slot), 0))) for slot in ('equippedWeapon', 'equippedArmor', 'equippedArtifact'))
    return int(base * (1 + ROOT_MP_BONUS[root]) * realm_power_multiplier(character))


def combat_player_stats(character):
    realm = int(character['realmIndex'])
    root = int(character.get('root', 0))
    physique = int(character.get('physique', 0))
    comp_bonus = COMPANION_BONUSES.get(character.get('companionId'), {})
    equipment_ids = [character.get(slot) for slot in ('equippedWeapon', 'equippedArmor', 'equippedArtifact')]
    levels = character.get('refineLevels', {})
    equipment_atk = sum(int(EQUIPMENT_BATTLE_STATS.get(item_id, (0, 0))[0] * (1 + .15 * levels.get(item_id, 0))) for item_id in equipment_ids)
    equipment_def = sum(int(EQUIPMENT_BATTLE_STATS.get(item_id, (0, 0))[1] * (1 + .15 * levels.get(item_id, 0))) for item_id in equipment_ids)
    power_mult = realm_power_multiplier(character)
    law_threads = max(0, int(character.get('lawThreads', 0)))
    atk = int((REALM_ATK[realm] + PATH_ATK.get(character.get('path'), 0) + int(comp_bonus.get('atk', 0)) + equipment_atk + int(character.get('bonusAtk', 0))) * (1 + PHYSIQUE_ATK[physique]) * ROOT_DAMAGE[root] * power_mult)
    defense = int((REALM_DEF[realm] + PATH_DEF.get(character.get('path'), 0) + int(comp_bonus.get('def', 0)) + equipment_def + int(character.get('bonusDef', 0))) * (1 + PHYSIQUE_DEF[physique]) * power_mult)
    speed = max(12, int((REALM_SPD[realm] + int(comp_bonus.get('spd', 0)) + int(character.get('bonusSpd', 0))) * (1 + law_threads * 0.02)))
    crit_law = min(0.25, law_threads * 0.005)
    return {
        'hp': min(int(character.get('curHp', character_max_hp(character))), character_max_hp(character)),
        'maxHp': character_max_hp(character),
        'mp': min(int(character.get('curMp', character_max_mp(character))), character_max_mp(character)),
        'maxMp': character_max_mp(character), 'atk': atk, 'def': defense, 'spd': speed,
        'crit': 0.05 + float(comp_bonus.get('crit', 0)) + float(character.get('bonusCrit', 0)) + crit_law,
        'shield': 0, 'skillCooldown': 0, 'skill2Cooldown': 0, 'artifactCooldown': 0
    }


def setting(name, default=''):
    value = os.environ.get(name)
    if value:
        return value
    env_path = ROOT / '.env'
    try:
        for line in env_path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, item = line.split('=', 1)
                if key.strip() == name:
                    return item.strip().strip('"').strip("'")
    except OSError:
        pass
    return default


_SCHEMA_READY = False


def db_connection():
    url = setting('DATABASE_URL')
    if not url:
        raise RuntimeError('DATABASE_URL is not configured.')
    import psycopg
    return psycopg.connect(url, connect_timeout=8)


def ensure_schema(conn):
    global _SCHEMA_READY
    if _SCHEMA_READY:
        return
    with conn.cursor() as cur:
        cur.execute('''
            CREATE TABLE IF NOT EXISTS game_authoritative_state (
                user_id TEXT PRIMARY KEY,
                state JSONB NOT NULL,
                revision BIGINT NOT NULL DEFAULT 0,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS game_command_receipts (
                user_id TEXT NOT NULL,
                command_id UUID NOT NULL,
                result JSONB NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                PRIMARY KEY (user_id, command_id)
            )
        ''')
    _SCHEMA_READY = True


def authenticated_user(headers):
    cookie = headers.get('Cookie', '')
    authorization = headers.get('Authorization', '')
    if not cookie and not authorization:
        return None
    req = urllib.request.Request(setting('NEON_AUTH_URL', DEFAULT_AUTH_URL).rstrip('/') + '/get-session')
    if cookie:
        req.add_header('Cookie', cookie)
    if authorization:
        req.add_header('Authorization', authorization)
    req.add_header('Accept', 'application/json')
    origin = headers.get('Origin')
    if not origin:
        scheme = headers.get('X-Forwarded-Proto', 'http')
        host = headers.get('X-Forwarded-Host') or headers.get('Host', 'localhost:8080')
        origin = f'{scheme}://{host}'
    req.add_header('Origin', origin)
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            payload = json.loads(response.read().decode('utf-8') or 'null')
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return None
        raise
    if isinstance(payload, dict) and isinstance(payload.get('data'), dict):
        payload = payload['data']
    user = payload.get('user') if isinstance(payload, dict) else None
    if not user and isinstance(payload, dict):
        user = (payload.get('session') or {}).get('user')
    if not isinstance(user, dict) or not user.get('id'):
        return None
    return str(user['id'])


def error(status, message):
    return status, {'error': message}


def _resolve_unlocked_region(character, payload, sync_location=True):
    """Resolve and validate the target region from payload or character location."""
    region_id = payload.get('regionId')
    region_index = payload.get('regionIndex')
    region = None
    if region_id:
        region = next((item for item in WORLD_GATHER_REGIONS if item['id'] == region_id), None)
    elif region_index is not None:
        if isinstance(region_index, bool) or not isinstance(region_index, int) or not (0 <= region_index < len(WORLD_GATHER_REGIONS)):
            raise ValueError('Unknown region.')
        region = WORLD_GATHER_REGIONS[region_index]
    else:
        current_id = character.get('worldLocation', 'region_1')
        region = next((item for item in WORLD_GATHER_REGIONS if item['id'] == current_id), WORLD_GATHER_REGIONS[0])
    if not region:
        raise ValueError('Unknown region.')
    if int(character.get('realmIndex', 0)) < region['reqRealm']:
        raise ValueError('This region requires a higher cultivation realm.')
    if sync_location:
        character['worldLocation'] = region['id']
        character['worldGridPosition'] = {'x': region['x'], 'y': region['y']}
    return region, WORLD_GATHER_REGIONS.index(region)


def apply_command(state, command):
    """Apply only server-defined command types; arbitrary state patches are rejected."""
    command_type = command.get('type')
    payload = command.get('payload') or {}
    if not isinstance(payload, dict):
        raise ValueError('Invalid command payload.')

    if command_type == 'create_character':
        if state is not None:
            raise ValueError('Character already exists for this account.')
        path = payload.get('path')
        core = payload.get('core')
        perk = payload.get('perk')
        if path not in {'kiem_tu', 'phap_tu', 'the_tu', 'dan_y_tu', 'ma_tu'}:
            raise ValueError('Invalid cultivation path.')
        if core not in {'signin', 'proficiency', 'gacha', 'devour'}:
            raise ValueError('Invalid cheat core.')
        if perk not in {'breakthrough_guard', 'double_loot', 'immortal_body', 'escape_master'}:
            raise ValueError('Invalid cheat perk.')
        name = str(payload.get('name', 'Vô Danh Tu Sĩ')).strip()[:40] or 'Vô Danh Tu Sĩ'
        secure_random = secrets.SystemRandom()
        root = secure_random.choices(
            population=list(range(15)),
            weights=[0.20, 0.25, 0.25, 0.075, 0.075] + [0.02] * 5 + [0.01] * 5,
            k=1
        )[0]
        physique = secure_random.choices(
            population=list(range(7)),
            weights=[0.50, 0.30, 0.14, 0.03, 0.02, 0.005, 0.005],
            k=1
        )[0]
        comprehension = secure_random.randint(50, 120)
        market_pool = [item_id for item_id, price in ITEM_PRICES.items() if price <= 400000]
        market_stock = {item_id: 1 for item_id in secure_random.sample(market_pool, 6)}
        character = {
            'schemaVersion': 1,
            'character': {
                'name': name,
                'cheatName': str(payload.get('cheatName', 'Hệ Thống Vô Địch')).strip()[:40] or 'Hệ Thống Vô Địch',
                'root': root,
                'physique': physique,
                'comprehension': comprehension,
                'path': path,
                'core': core,
                'perk': perk,
                'realmIndex': 0,
                'exp': 0,
                'age': 16,
                'dead': False,
                'month': 1,
                'timeCounter': 0,
                'cheatPoints': 50,
                'lastSignInYear': -1,
                'maxHp': 150 + PATH_BASE_HP.get(path, 0),
                'maxMp': 60 + PATH_BASE_MP.get(path, 0),
                'bonusHp': 0,
                'bonusMp': 0,
                'bonusAtk': 0,
                'bonusDef': 0,
                'bonusSpd': 0,
                'bonusCrit': 0,
                'bonusLifeSteal': 0,
                'bonusLifespan': 0,
                'daoTamBuff': 0,
                'natalTreasureLevel': 0,
                'natalTreasureName': 'Bản Mệnh Linh Bảo',
                'lawType': None,
                'lawThreads': 0,
                'reincarnationCount': 0,
                'tribulationSurvived': 0,
                'lastTribulationAge': 0,
                'sectId': None,
                'sectContrib': 0,
                'sectContribTotal': 0,
                'sectSalaryClaimedYear': -1,
                'sectPatrolKills': 0,
                'sectQuestKills': {},
                'sectManualsBought': [],
                'knownSkillIds': PATH_SKILL_IDS[path][:],
                'equippedSkillIds': PATH_SKILL_IDS[path][:],
                'skillLevels': {skill_id: 1 for skill_id in PATH_SKILL_IDS[path]},
                'skillMastery': 1,
                'spiritStones': 100,
                'inventory': {
                    'pill_hoixuan': 3,
                    'pill_tulinh': 2,
                    'pill_tukhi': 2,
                    'herb_linhchi': 5,
                    'ore_huyenthiet': 3
                },
                'statItemUses': {},
                'refineLevels': {},
                'alchemyMasteryExp': 0,
                'forgeMasteryExp': 0,
                'marketStock': market_stock,
                'marketRefreshedAt': int(time.time()),
                'worldLocation': 'region_1',
                'worldFaction': None,
                'worldResidence': None,
                'worldAlliances': [],
                'worldRelations': {},
                'worldMetTravelers': [],
                'worldEncounterRewardClaimed': False,
                'activeTravelerId': None,
                'signedRegions': {},
                'worldGridPosition': {'x': 0, 'y': 0},
                'curHp': 150 + PATH_BASE_HP.get(path, 0),
                'curMp': 60 + PATH_BASE_MP.get(path, 0),
                'lastCultivatedAt': None,
                'lastHeartbeatAt': int(time.time()),
                'lastGatherAt': None
            }
        }
        start_slot, start_item = PATH_START_EQUIPMENT[path]
        character['character'][start_slot] = start_item
        character['character']['maxHp'] = character_max_hp(character['character'])
        character['character']['maxMp'] = character_max_mp(character['character'])
        character['character']['curHp'] = character['character']['maxHp']
        character['character']['curMp'] = character['character']['maxMp']
        return character

    if command_type == 'reset_character':
        if state is None:
            raise ValueError('There is no character to reincarnate.')
        current = state['character']
        return apply_command(None, {
            'type': 'create_character',
            'payload': {
                'name': current['name'], 'cheatName': current['cheatName'],
                'path': current['path'], 'core': current['core'], 'perk': current['perk']
            }
        })

    if state is None:
        raise ValueError('Create a character before sending gameplay commands.')
    character = state['character']
    if character.get('dead') and command_type != 'reset_character':
        raise ValueError('This character has died. Reincarnate before continuing.')
    if state.get('combat') and command_type not in {'combat_action', 'heartbeat', 'sync_snapshot'}:
        raise ValueError('Finish or flee the active battle before sending other gameplay commands.')
    if command_type in {'cultivate', 'heartbeat'}:
        now = int(time.time())
        heartbeat = command_type == 'heartbeat'
        previous = character.get('lastHeartbeatAt') if heartbeat else character.get('lastCultivatedAt')
        elapsed = max(0, min(6, now - int(previous or now)))
        if heartbeat:
            character['lastHeartbeatAt'] = now
            if state.get('combat'):
                elapsed = 0
            ticks = int(character.get('timeCounter', 0)) + elapsed
            months, character['timeCounter'] = divmod(ticks, 60)
            for _ in range(months):
                character['month'] = int(character.get('month', 1)) + 1
                if character['month'] > 12:
                    character['month'] = 1
                    character['age'] = int(character.get('age', 16)) + 1
                    if character['core'] == 'gacha':
                        character['cheatPoints'] = int(character.get('cheatPoints', 0)) + 50
                    market_pool = [item_id for item_id, price in ITEM_PRICES.items() if price <= 400000]
                    character['marketStock'] = {
                        item_id: 1 for item_id in secrets.SystemRandom().sample(market_pool, 6)
                    }
                    character['marketRefreshedAt'] = now
                    realm_now = int(character['realmIndex'])
                    if realm_now >= IMMORTAL_REALM_START:
                        last_trib = int(character.get('lastTribulationAge', 0))
                        if character['age'] // 50 > max(0, last_trib // 50):
                            character['lastTribulationAge'] = character['age']
                            character['tribulationSurvived'] = int(character.get('tribulationSurvived', 0)) + 1
                            temp_exp = int(REALM_MAX_EXP[realm_now] * 0.05)
                            character['exp'] = min(REALM_MAX_EXP[realm_now], character['exp'] + temp_exp)
                            character['bonusHp'] = int(character.get('bonusHp', 0)) + max(50, int(REALM_HP[realm_now] * 0.01))
                            character['maxHp'] = character_max_hp(character)
                            character['lastTribulation'] = {'age': character['age'], 'survived': True, 'expGain': temp_exp}
                    elif character['age'] >= REALM_LIFESPAN[realm_now] + int(character.get('bonusLifespan', 0)):
                        character['dead'] = True
            character['lastCultivatedAt'] = now
        else:
            character['lastCultivatedAt'] = now
        if character.get('dead'):
            return state
        realm_index = character['realmIndex']
        max_exp = REALM_MAX_EXP[realm_index]
        base_rate = max(2, int((max_exp ** 0.5) * 0.28))
        rate = base_rate * character['comprehension'] / 100 * ROOT_SPEED[character['root']]
        rate *= 1 + PHYSIQUE_EXP_BONUS[character['physique']]
        if 22 <= realm_index <= 25:
            world_loc = character.get('worldLocation', 'region_1')
            rate *= 1.15 if world_loc in ('region_4', 'region_5') else 0.90
        rate *= 1 + max(0, int(character.get('lawThreads', 0))) * 0.015 + max(0, int(character.get('reincarnationCount', 0))) * 0.25
        residence = character.get('worldResidence')
        if isinstance(residence, dict) and residence.get('regionId') == character.get('worldLocation'):
            rate *= 1 + (int(residence.get('level', 0)) * 0.05)
        if character['core'] == 'proficiency':
            rate *= 1.25
        if int(character.get('teaBuffUntil') or 0) > int(time.time() * 1000):
            rate *= 2
        exp_gain = max(1, int(rate)) * elapsed
        character['exp'] = min(max_exp, character['exp'] + exp_gain)
        hp_regen = math.ceil(character.get('maxHp', REALM_HP[realm_index]) * 0.02)
        mp_regen = math.ceil(character.get('maxMp', REALM_MP[realm_index]) * 0.03)
        character['curHp'] = min(character.get('maxHp', REALM_HP[realm_index]), character.get('curHp', 150) + hp_regen * elapsed)
        character['curMp'] = min(character.get('maxMp', REALM_MP[realm_index]), character.get('curMp', 60) + mp_regen * elapsed)
        return state

    if command_type == 'gather_qi':
        now_ms = int(time.time() * 1000)
        previous_ms = character.get('lastGatherAt')
        if previous_ms is not None and now_ms - int(previous_ms) < 500:
            raise ValueError('Gather Qi is still on cooldown.')
        character['lastGatherAt'] = now_ms
        realm_index = character['realmIndex']
        max_exp = REALM_MAX_EXP[realm_index]
        if character['exp'] >= max_exp:
            raise ValueError('Cultivation is at the realm breakthrough limit.')
        gain = max(5, int((max_exp ** 0.5) * 0.60 * (character['comprehension'] / 100)))
        if int(character.get('teaBuffUntil') or 0) > now_ms:
            gain *= 2
        character['exp'] = min(max_exp, character['exp'] + gain)
        return state

    if command_type == 'sync_snapshot':
        incoming = payload.get('character')
        if not isinstance(incoming, dict):
            raise ValueError('Invalid snapshot payload.')
        realm_index = max(0, min(len(REALM_MAX_EXP) - 1, int(incoming.get('realmIndex', character.get('realmIndex', 0)) or 0)))
        character['realmIndex'] = realm_index
        max_exp = REALM_MAX_EXP[realm_index]
        character['exp'] = max(0, min(max_exp, int(incoming.get('exp', character.get('exp', 0)) or 0)))

        non_neg_int_fields = (
            'timeCounter', 'cheatPoints', 'spiritStones', 'alchemyMasteryExp', 'forgeMasteryExp',
            'natalTreasureLevel', 'lawThreads', 'reincarnationCount', 'tribulationSurvived',
            'lastTribulationAge', 'sectContrib', 'sectContribTotal', 'sectPatrolKills',
            'teaBuffUntil', 'bonusHp', 'bonusMp', 'bonusAtk', 'bonusDef', 'bonusSpd',
            'bonusLifespan', 'clientSavedAt'
        )
        for field in non_neg_int_fields:
            if field in incoming and incoming[field] is not None:
                character[field] = max(0, int(incoming[field]))

        for field, lo, hi in (
            ('age', 16, 10**9),
            ('month', 1, 12),
            ('comprehension', 10, 10000),
            ('skillMastery', 1, 9),
            ('lastSignInYear', -1, 10**9),
            ('sectSalaryClaimedYear', -1, 10**9),
        ):
            if field in incoming and incoming[field] is not None:
                character[field] = max(lo, min(hi, int(incoming[field])))

        for field, lo, hi in (
            ('bonusCrit', 0.0, 1.0),
            ('bonusLifeSteal', 0.0, 1.0),
            ('daoTamBuff', 0.0, 0.2),
        ):
            if field in incoming and incoming[field] is not None:
                character[field] = max(lo, min(hi, float(incoming[field])))

        for field in ('dead', 'worldEncounterRewardClaimed'):
            if field in incoming:
                character[field] = bool(incoming[field])

        if 'natalTreasureName' in incoming and isinstance(incoming['natalTreasureName'], str):
            trimmed = incoming['natalTreasureName'].strip()[:40]
            if trimmed:
                character['natalTreasureName'] = trimmed

        world_loc = incoming.get('worldLocation')
        if isinstance(world_loc, str) and any(r['id'] == world_loc for r in WORLD_GATHER_REGIONS):
            character['worldLocation'] = world_loc

        sect_id = incoming.get('sectId')
        if sect_id is None or (isinstance(sect_id, str) and sect_id in SECT_DATA):
            character['sectId'] = sect_id

        law_type = incoming.get('lawType')
        if law_type is None or (isinstance(law_type, str) and law_type in IMMORTAL_LAW_TYPES):
            character['lawType'] = law_type

        if 'companionId' in incoming:
            comp_id = incoming.get('companionId')
            character['companionId'] = comp_id if isinstance(comp_id, str) and comp_id in COMPANION_BONUSES else None

        if 'lastSectRank' in incoming:
            character['lastSectRank'] = incoming.get('lastSectRank')

        if 'activeTravelerId' in incoming:
            t_id = incoming.get('activeTravelerId')
            character['activeTravelerId'] = str(t_id)[:64] if isinstance(t_id, str) and t_id else None

        for eq_field in ('equippedWeapon', 'equippedArmor', 'equippedArtifact'):
            if eq_field in incoming:
                item_id = incoming.get(eq_field)
                character[eq_field] = item_id if isinstance(item_id, str) and item_id in ITEM_PRICES else None

        if isinstance(incoming.get('inventory'), dict):
            character['inventory'] = {
                str(k): max(0, int(v))
                for k, v in incoming['inventory'].items()
                if isinstance(k, str) and k in ITEM_PRICES and isinstance(v, (int, float)) and int(v) > 0
            }

        if isinstance(incoming.get('marketStock'), dict):
            character['marketStock'] = {
                str(k): max(0, int(v))
                for k, v in incoming['marketStock'].items()
                if isinstance(k, str) and k in ITEM_PRICES and isinstance(v, (int, float))
            }

        for dict_field in (
            'inventoryQuality', 'statItemUses', 'refineLevels', 'skillLevels',
            'sectQuestKills', 'worldRelations', 'signedRegions', 'worldGridPosition'
        ):
            if dict_field in incoming and isinstance(incoming[dict_field], dict):
                character[dict_field] = incoming[dict_field]

        for list_field in ('knownSkillIds', 'equippedSkillIds', 'sectManualsBought', 'worldAlliances', 'worldMetTravelers'):
            if list_field in incoming and isinstance(incoming[list_field], list):
                character[list_field] = incoming[list_field][:200]

        for opt_dict in ('worldFaction', 'worldResidence', 'sectSkill'):
            if opt_dict in incoming and (incoming[opt_dict] is None or isinstance(incoming[opt_dict], dict)):
                character[opt_dict] = incoming[opt_dict]

        if isinstance(incoming.get('sectSkill'), dict) and incoming['sectSkill'].get('id'):
            character['sectSkill'] = incoming['sectSkill']

        server_max_hp = character_max_hp(character)
        server_max_mp = character_max_mp(character)
        character['maxHp'] = max(server_max_hp, int(incoming.get('maxHp', server_max_hp) or server_max_hp))
        character['maxMp'] = max(server_max_mp, int(incoming.get('maxMp', server_max_mp) or server_max_mp))
        character['curHp'] = max(0, min(character['maxHp'], int(incoming.get('curHp', character['maxHp']) or 0)))
        character['curMp'] = max(0, min(character['maxMp'], int(incoming.get('curMp', character['maxMp']) or 0)))

        now = int(time.time())
        character['lastHeartbeatAt'] = now
        character['lastCultivatedAt'] = now
        if 'dungeon' in payload and (payload['dungeon'] is None or isinstance(payload['dungeon'], dict)):
            state['dungeon'] = payload['dungeon']
        state['combat'] = None
        return state

    if command_type == 'claim_sign_in':
        if character['core'] != 'signin':
            raise ValueError('This reward requires the sign-in cheat core.')
        age = int(character['age'])
        if int(character.get('lastSignInYear', -1)) == age:
            raise ValueError('The yearly sign-in reward was already claimed.')
        stones = 300 + int(character['realmIndex']) * 150
        character['lastSignInYear'] = age
        character['spiritStones'] += stones
        character['inventory']['pill_tukhi'] = character['inventory'].get('pill_tukhi', 0) + 2
        character['lastSignInReward'] = {'age': age, 'spiritStones': stones, 'itemId': 'pill_tukhi', 'quantity': 2}
        return state

    if command_type == 'gacha_spin':
        if character['core'] != 'gacha':
            raise ValueError('This reward requires the gacha cheat core.')
        if int(character.get('cheatPoints', 0)) < 50:
            raise ValueError('Not enough server-authoritative cheat points.')
        character['cheatPoints'] -= 50
        roll = secrets.SystemRandom().random()
        if roll < 0.05:
            item_id, stones, tier = 'wpn_tienkiem', 0, 'SSR'
        elif roll < 0.20:
            item_id, stones, tier = 'pill_tho_nguyen', 0, 'SR'
        elif roll < 0.50:
            item_id, stones, tier = 'pill_kimdan', 0, 'R'
        else:
            item_id, stones, tier = None, 500, 'reward'
        if item_id:
            character['inventory'][item_id] = character['inventory'].get(item_id, 0) + 1
        else:
            character['spiritStones'] += stones
        character['lastGachaReward'] = {'itemId': item_id, 'spiritStones': stones, 'tier': tier}
        return state

    if command_type == 'join_sect':
        sect_id = payload.get('sectId')
        if sect_id not in SECT_DATA:
            raise ValueError('Unknown sect.')
        if character.get('sectId'):
            if character['sectId'] == sect_id:
                raise ValueError('Already joined this sect.')
            raise ValueError('Leaving a sect is not available on the authoritative server yet.')
        character['sectId'] = sect_id
        character['sectContrib'] = 0
        character['sectContribTotal'] = 0
        character['sectSalaryClaimedYear'] = -1
        character['sectPatrolKills'] = 0
        character['sectQuestKills'] = {}
        character['lastSectRank'] = 0
        return state

    if command_type == 'claim_sect_salary':
        sect_id = character.get('sectId')
        if sect_id not in SECT_DATA:
            raise ValueError('Join a sect before claiming salary.')
        age = int(character['age'])
        if int(character.get('sectSalaryClaimedYear', -1)) == age:
            raise ValueError('The sect salary was already claimed this year.')
        ranks = SECT_DATA[sect_id]
        rank_index = 0
        for index, (minimum, _) in enumerate(ranks):
            if int(character.get('sectContribTotal', 0)) >= minimum:
                rank_index = index
        salary = ranks[rank_index][1]
        character['sectSalaryClaimedYear'] = age
        character['spiritStones'] += salary
        character['lastSectSalaryReward'] = {'age': age, 'rankIndex': rank_index, 'spiritStones': salary}
        return state

    if command_type == 'complete_sect_quest':
        sect_id = character.get('sectId')
        quest_id = payload.get('questId')
        quest = SECT_QUESTS.get(quest_id)
        if sect_id not in SECT_DATA or not quest:
            raise ValueError('Unknown sect quest or character is not in a sect.')
        rank_index = 0
        for index, (minimum, _) in enumerate(SECT_DATA[sect_id]):
            if int(character.get('sectContribTotal', 0)) >= minimum:
                rank_index = index
        if rank_index < quest['rank']:
            raise ValueError('The current sect rank is too low for this quest.')
        inventory = character['inventory']
        if 'item' in quest:
            if inventory.get(quest['item'], 0) < quest['count']:
                raise ValueError('Not enough server inventory for this sect quest.')
            inventory[quest['item']] -= quest['count']
        elif 'stoneCost' in quest:
            if character['spiritStones'] < quest['stoneCost']:
                raise ValueError('Not enough spirit stones for this sect quest.')
            character['spiritStones'] -= quest['stoneCost']
        elif 'mpCost' in quest:
            if character.get('curMp', 0) < quest['mpCost']:
                raise ValueError('Not enough spirit power for this sect quest.')
            character['curMp'] -= quest['mpCost']
        elif 'kills' in quest:
            kills = character.setdefault('sectQuestKills', {})
            if 'monster' in quest:
                have = int(kills.get(quest['monster'], 0))
                if have < quest['kills']:
                    raise ValueError('The required server-recorded monster kills are incomplete.')
                kills[quest['monster']] = have - quest['kills']
            else:
                have = int(character.get('sectPatrolKills', 0))
                if have < quest['kills']:
                    raise ValueError('The required server-recorded patrol kills are incomplete.')
                character['sectPatrolKills'] = have - quest['kills']
        character['sectContrib'] = int(character.get('sectContrib', 0)) + quest['contrib']
        character['sectContribTotal'] = int(character.get('sectContribTotal', 0)) + quest['contrib']
        character['spiritStones'] += quest['stone']
        new_rank = 0
        for index, (minimum, _) in enumerate(SECT_DATA[sect_id]):
            if character['sectContribTotal'] >= minimum:
                new_rank = index
        character['lastSectRank'] = new_rank
        character['lastSectQuestReward'] = {'questId': quest_id, 'contrib': quest['contrib'], 'spiritStones': quest['stone'], 'rankIndex': new_rank}
        return state

    if command_type == 'buy_sect_manual':
        sect_id = character.get('sectId')
        manual_id = payload.get('manualId')
        manual = SECT_MANUALS.get(sect_id, {}).get(manual_id)
        if not manual:
            raise ValueError('This manual does not belong to the joined sect.')
        bought = character.setdefault('sectManualsBought', [])
        if manual_id in bought:
            raise ValueError('This manual has already been learned.')
        if int(character.get('sectContrib', 0)) < manual['cost']:
            raise ValueError('Not enough server-owned sect contribution.')
        character['sectContrib'] -= manual['cost']
        bought.append(manual_id)
        for key, amount in manual.items():
            if key.startswith('bonus'):
                character[key] = character.get(key, 0) + amount
        if 'skill' in manual:
            skill = manual['skill']
            known = character.setdefault('knownSkillIds', PATH_SKILL_IDS[character['path']][:])
            if skill['id'] not in known:
                known.append(skill['id'])
            character.setdefault('skillLevels', {}).setdefault(skill['id'], 1)
            equipped = character.setdefault('equippedSkillIds', PATH_SKILL_IDS[character['path']][:])
            if len(equipped) < 2:
                equipped.append(skill['id'])
            else:
                equipped[1] = skill['id']
            character['sectSkill'] = skill
        character['maxHp'] = character_max_hp(character)
        character['maxMp'] = character_max_mp(character)
        character['lastSectManualId'] = manual_id
        return state

    if command_type == 'upgrade_skill':
        skill_id = payload.get('skillId')
        known = character.setdefault('knownSkillIds', PATH_SKILL_IDS[character['path']][:])
        if skill_id not in known:
            raise ValueError('This skill has not been learned by the character.')
        levels = character.setdefault('skillLevels', {})
        current = max(1, min(5, int(levels.get(skill_id, 1))))
        if current >= 5:
            raise ValueError('This skill has reached the maximum level.')
        cost = 250 * current
        if character['spiritStones'] < cost:
            raise ValueError('Not enough server-owned spirit stones.')
        character['spiritStones'] -= cost
        levels[skill_id] = current + 1
        character['lastSkillUpgrade'] = {'skillId': skill_id, 'level': current + 1, 'cost': cost}
        return state

    if command_type == 'upgrade_skill_mastery':
        mastery = max(1, min(5, int(character.get('skillMastery', 1))))
        if mastery >= 5:
            raise ValueError('Skill mastery has reached its maximum level.')
        character['skillMastery'] = mastery + 1
        return state

    if command_type == 'equip_skill':
        skill_id = payload.get('skillId')
        slot = payload.get('slot')
        known = character.setdefault('knownSkillIds', PATH_SKILL_IDS[character['path']][:])
        if skill_id not in known or slot not in (0, 1):
            raise ValueError('Invalid or unknown skill slot.')
        equipped = character.setdefault('equippedSkillIds', PATH_SKILL_IDS[character['path']][:])
        equipped = (equipped + [None, None])[:2]
        current_slot = equipped.index(skill_id) if skill_id in equipped else -1
        if current_slot >= 0 and current_slot != slot:
            equipped[current_slot], equipped[slot] = equipped[slot], equipped[current_slot]
        else:
            equipped[slot] = skill_id
        character['equippedSkillIds'] = equipped
        return state

    if command_type == 'create_world_faction':
        if character.get('worldFaction'):
            raise ValueError('This character already leads a faction.')
        name = str(payload.get('name', '')).strip()
        motto = str(payload.get('motto', '')).strip()
        if not 2 <= len(name) <= 24:
            raise ValueError('Faction name must contain 2 to 24 characters.')
        inventory = character['inventory']
        if character['spiritStones'] < 1200 or inventory.get('ore_huyenthiet', 0) < 2:
            raise ValueError('Creating a faction requires 1200 stones and 2 Huyen Thiet ore.')
        character['spiritStones'] -= 1200
        inventory['ore_huyenthiet'] -= 2
        faction_id = 'player_faction_' + secrets.token_hex(8)
        character['worldFaction'] = {
            'id': faction_id, 'name': name,
            'motto': motto[:120] or 'Đồng tâm đồng đạo, cùng vấn đỉnh trường sinh.',
            'type': 'Thế lực do người chơi sáng lập', 'level': 1, 'influence': 10,
            'foundedRegionId': character.get('worldLocation', 'region_1'),
            'members': [character['name']]
        }
        return state

    if command_type == 'upgrade_world_faction':
        faction = character.get('worldFaction')
        if not faction:
            raise ValueError('Create a faction before upgrading it.')
        level = int(faction.get('level', 1))
        if level >= 5:
            raise ValueError('Faction has reached the current maximum level.')
        cost = 900 * level
        if character['spiritStones'] < cost:
            raise ValueError('Not enough server-owned spirit stones.')
        character['spiritStones'] -= cost
        faction['level'] = level + 1
        faction['influence'] = int(faction.get('influence', 0)) + 15
        return state

    if command_type == 'build_world_residence':
        region_id = character.get('worldLocation', 'region_1')
        residence = character.get('worldResidence')
        if residence and residence.get('regionId') != region_id:
            raise ValueError('The existing residence is in another region.')
        level = int(residence.get('level', 0)) if residence else 0
        next_level = level + 1
        if next_level > 3:
            raise ValueError('Residence has reached the maximum level.')
        stone_cost = 500 if level == 0 else 700 * next_level
        ore_cost = 2 if level == 0 else next_level
        herb_cost = 3 if level == 0 else next_level + 1
        inventory = character['inventory']
        if character['spiritStones'] < stone_cost or inventory.get('ore_huyenthiet', 0) < ore_cost or inventory.get('herb_linhchi', 0) < herb_cost:
            raise ValueError('Not enough server-owned building materials.')
        character['spiritStones'] -= stone_cost
        inventory['ore_huyenthiet'] -= ore_cost
        inventory['herb_linhchi'] -= herb_cost
        character['worldResidence'] = {'regionId': region_id, 'level': next_level, 'name': residence.get('name') if residence else f"Động Phủ {character['name']}"}
        return state

    if command_type == 'form_world_alliance':
        faction_id = payload.get('factionId')
        faction = WORLD_FACTIONS.get(faction_id)
        own_faction = character.get('worldFaction')
        if not own_faction or not faction:
            raise ValueError('A player faction and valid alliance target are required.')
        alliances = character.setdefault('worldAlliances', [])
        if faction_id in alliances:
            raise ValueError('This alliance already exists.')
        if character['realmIndex'] < faction['realm']:
            raise ValueError('Cultivation is too low to form this alliance.')
        cost = 500 + faction['influence'] * 10
        if character['spiritStones'] < cost:
            raise ValueError('Not enough server-owned spirit stones for the alliance.')
        character['spiritStones'] -= cost
        alliances.append(faction_id)
        own_faction['influence'] = int(own_faction.get('influence', 0)) + faction['influence']
        return state

    if command_type == 'meet_world_traveler':
        region_id = character.get('worldLocation', 'region_1')
        travelers = [key for key, traveler in WORLD_TRAVELERS.items() if traveler['regionId'] == region_id]
        traveler_id = secrets.SystemRandom().choice(travelers) if travelers and secrets.SystemRandom().random() < .35 else None
        character['activeTravelerId'] = traveler_id
        character['worldEncounterRewardClaimed'] = False
        if traveler_id:
            met = character.setdefault('worldMetTravelers', [])
            if traveler_id not in met:
                met.append(traveler_id)
        character['lastTravelerEncounter'] = traveler_id
        return state

    if command_type == 'socialize_world_traveler':
        traveler_id = character.get('activeTravelerId')
        traveler = WORLD_TRAVELERS.get(traveler_id)
        if not traveler or character.get('worldEncounterRewardClaimed'):
            raise ValueError('No unclaimed server-authorized traveler encounter is active.')
        character['worldEncounterRewardClaimed'] = True
        relations = character.setdefault('worldRelations', {})
        relations[traveler_id] = int(relations.get(traveler_id, 0)) + 1
        stones = 40 + traveler['realmIndex'] * 10 + (50 if traveler.get('isCelebrity') else 0)
        character['spiritStones'] += stones
        character['activeTravelerId'] = None
        character['lastTravelerSocialReward'] = {'travelerId': traveler_id, 'spiritStones': stones, 'isCelebrity': bool(traveler.get('isCelebrity'))}
        return state

    if command_type == 'recruit_world_traveler':
        traveler_id = character.get('activeTravelerId')
        traveler = WORLD_TRAVELERS.get(traveler_id)
        faction = character.get('worldFaction')
        if not traveler or not faction or int(character.get('worldRelations', {}).get(traveler_id, 0)) < 1:
            raise ValueError('A player faction and trusted active traveler are required.')
        members = faction.setdefault('members', [character['name']])
        if traveler['name'] in members:
            raise ValueError('This traveler is already a faction member.')
        cost = 250 + traveler['realmIndex'] * 25
        if character['spiritStones'] < cost:
            raise ValueError('Not enough server-owned spirit stones to recruit this traveler.')
        character['spiritStones'] -= cost
        members.append(traveler['name'])
        faction['influence'] = int(faction.get('influence', 0)) + 5
        character['activeTravelerId'] = None
        return state

    if command_type == 'start_dungeon':
        if state.get('dungeon') and not state['dungeon'].get('cleared'):
            raise ValueError('A dungeon run is already active.')
        region_id = payload.get('regionId') or character.get('worldLocation', 'region_1')
        region = next((item for item in WORLD_GATHER_REGIONS if item['id'] == region_id), None)
        if not region or character['realmIndex'] < region['reqRealm']:
            raise ValueError('The current region or cultivation realm cannot open this dungeon.')
        state['dungeon'] = {
            'regionId': region_id,
            'regionName': region_id.replace('_', ' ').title(),
            'currentFloor': 1,
            'currentNodeId': None,
            'cleared': False,
            'nodes': [dict(node, nextNodes=list(node['nextNodes'])) for node in DUNGEON_NODES]
        }
        return state

    if command_type == 'retreat_dungeon':
        if not state.get('dungeon'):
            raise ValueError('There is no active dungeon run.')
        state['dungeon'] = None
        state['pendingDungeonCombat'] = None
        character['activeCombatMonsterId'] = None
        return state

    if command_type == 'enter_dungeon_node':
        dungeon = state.get('dungeon')
        if not dungeon or dungeon.get('cleared'):
            raise ValueError('There is no active dungeon run.')
        node_id = payload.get('nodeId')
        node = next((item for item in dungeon['nodes'] if item['id'] == node_id), None)
        if not node or node['status'] != 'available':
            raise ValueError('This dungeon path is not available.')
        node['status'] = 'current'
        dungeon['currentNodeId'] = node_id
        dungeon['currentFloor'] = node['floor']
        if node['type'] in {'combat', 'elite', 'boss'}:
            region = next(item for item in WORLD_GATHER_REGIONS if item['id'] == dungeon['regionId'])
            monster_id = secrets.SystemRandom().choice(region['monsters'])
            character['activeCombatMonsterId'] = monster_id
            state['pendingDungeonCombat'] = {
                'nodeId': node_id,
                'hpMultiplier': 2.2 if node['type'] == 'boss' else (1.4 if node['type'] == 'elite' else 1),
                'atkMultiplier': 1.6 if node['type'] == 'boss' else (1.3 if node['type'] == 'elite' else 1),
                'defMultiplier': 1.4 if node['type'] == 'boss' else 1,
                'expMultiplier': 3 if node['type'] == 'boss' else (1.5 if node['type'] == 'elite' else 1),
                'stoneMultiplier': 4 if node['type'] == 'boss' else (1.5 if node['type'] == 'elite' else 1)
            }
            state['lastDungeonEntry'] = {'nodeId': node_id, 'monsterId': monster_id, 'combat': True}
            return state

        rng = secrets.SystemRandom()
        result = {'nodeId': node_id, 'type': node['type']}
        if node['type'] == 'treasure':
            region = next(item for item in WORLD_GATHER_REGIONS if item['id'] == dungeon['regionId'])
            item_id = rng.choice(region['herbs'])
            stones = rng.randint(40, 119)
            character['spiritStones'] += stones
            character['inventory'][item_id] = character['inventory'].get(item_id, 0) + 2
            result.update({'spiritStones': stones, 'items': {item_id: 2}})
        elif node['type'] == 'rest':
            hp, mp = character_max_hp(character), character_max_mp(character)
            character['curHp'] = min(hp, character.get('curHp', hp) + hp // 2)
            character['curMp'] = min(mp, character.get('curMp', mp) + mp // 2)
            result.update({'healedHp': character['curHp'], 'healedMp': character['curMp']})
        elif node['type'] == 'event':
            if rng.random() > .4:
                gain = min(150 * node['floor'], REALM_MAX_EXP[character['realmIndex']] - character['exp'])
                character['exp'] += gain
                result['expGain'] = gain
            else:
                damage = max(1, int(character_max_hp(character) * .15))
                character['curHp'] = max(1, character.get('curHp', character_max_hp(character)) - damage)
                result['damage'] = damage
        else:
            raise ValueError('Unknown dungeon room type.')
        node['status'] = 'cleared'
        for next_id in node.get('nextNodes', []):
            next_node = next(item for item in dungeon['nodes'] if item['id'] == next_id)
            if next_node['status'] == 'locked':
                next_node['status'] = 'available'
        if node['floor'] == 5:
            dungeon['cleared'] = True
            character['spiritStones'] += 500
            character['inventory']['pill_trucco'] = character['inventory'].get('pill_trucco', 0) + 1
            result['finalReward'] = {'spiritStones': 500, 'items': {'pill_trucco': 1}}
        state['lastDungeonEntry'] = result
        return state

    if command_type == 'claim_region_discovery':
        if character['core'] != 'signin':
            raise ValueError('This reward requires the sign-in cheat core.')
        region_id = character.get('worldLocation', 'region_1')
        region = next((item for item in WORLD_GATHER_REGIONS if item['id'] == region_id), None)
        if not region:
            raise ValueError('Unknown current region.')
        signed = character.setdefault('signedRegions', {})
        if signed.get(region_id):
            raise ValueError('The discovery reward for this region was already claimed.')
        reward = 200 + int(region['reqRealm']) * 50
        signed[region_id] = True
        character['spiritStones'] += reward
        character['lastRegionDiscoveryReward'] = {'regionId': region_id, 'spiritStones': reward}
        return state

    if command_type == 'explore_region':
        region, _ = _resolve_unlocked_region(character, payload, sync_location=True)
        region_id = region['id']
        now_ms = int(time.time() * 1000)
        if now_ms - int(character.get('lastExploreAtMs') or 0) < 400:
            raise ValueError('Exploration is still on cooldown.')
        character['lastExploreAtMs'] = now_ms
        character['lastExploreAt'] = now_ms // 1000
        rng = secrets.SystemRandom()
        result = {'regionId': region_id, 'outcome': None}
        character['activeEventId'] = None
        character['activeCombatMonsterId'] = None
        if character['core'] == 'signin':
            signed = character.setdefault('signedRegions', {})
            if not signed.get(region_id):
                reward = 200 + region['reqRealm'] * 50
                signed[region_id] = True
                character['spiritStones'] += reward
                result['discoveryStones'] = reward
        roll = rng.random()
        if roll < 0.45:
            monster_id = rng.choice(region['monsters'])
            character['activeCombatMonsterId'] = monster_id
            result.update({'outcome': 'combat', 'monsterId': monster_id})
        elif roll < 0.75:
            event_id = rng.choice(WORLD_EVENT_IDS)
            character['activeEventId'] = event_id
            result.update({'outcome': 'event', 'eventId': event_id})
        else:
            item_id = rng.choice(region['loot'])
            item_count = 2 if character['perk'] == 'double_loot' else 1
            stone_min, stone_max = region['stones']
            stones = rng.randrange(stone_min, stone_max)
            if character['perk'] == 'double_loot':
                stones *= 2
            character['inventory'][item_id] = character['inventory'].get(item_id, 0) + item_count
            character['spiritStones'] += stones
            result.update({'outcome': 'loot', 'itemId': item_id, 'quantity': item_count, 'spiritStones': stones})
        character['lastExplore'] = result
        return state

    if command_type == 'resolve_world_event':
        event_id = character.get('activeEventId')
        action = payload.get('action')
        event_actions = {
            'event_di_hai': {'respect', 'rush', 'leave'},
            'event_nu_tu': {'save', 'sneak', 'ignore'},
            'event_linh_tuyen': {'drink', 'bathe', 'bottle'},
            'event_ta_tu': {'fight_cultist', 'accept_deal', 'flee'}
        }
        if event_id not in event_actions or action not in event_actions[event_id]:
            raise ValueError('No matching server-authoritative event choice is active.')
        character['activeEventId'] = None
        result = {'eventId': event_id, 'action': action, 'spiritStones': 0, 'items': {}, 'expGain': 0}
        if action == 'respect':
            result['spiritStones'] = 150
            result['items'] = {'pill_trucco': 1}
        elif action == 'rush':
            if secrets.SystemRandom().random() < 0.5:
                result['items'] = {'wpn_xichtieu': 1}
            else:
                character['curHp'] = max(1, int(character.get('curHp', 1) * 0.5))
                result['curHp'] = character['curHp']
        elif action == 'save':
            result['items'] = {'pill_kimdan': 1}
        elif action == 'sneak':
            result['spiritStones'] = 80
        elif action == 'drink':
            realm = int(character['realmIndex'])
            gain = int(1500 * (int(character['comprehension']) / 100))
            result['expGain'] = min(gain, REALM_MAX_EXP[realm] - int(character['exp']))
            character['exp'] += result['expGain']
        elif action == 'bathe':
            character['bonusDef'] = int(character.get('bonusDef', 0)) + 15
        elif action == 'bottle':
            result['items'] = {'pill_tulinh': 3}
        elif action == 'fight_cultist':
            result['monsterId'] = 'cultist_dark'
            character['activeCombatMonsterId'] = 'cultist_dark'
        elif action == 'accept_deal':
            if int(character['spiritStones']) < 100:
                raise ValueError('Not enough spirit stones to accept the deal.')
            realm = int(character['realmIndex'])
            character['spiritStones'] -= 100
            max_lifespan = REALM_LIFESPAN[realm] + int(character.get('bonusLifespan', 0))
            character['age'] = int(character['age']) + 5 if realm >= IMMORTAL_REALM_START else min(max_lifespan, int(character['age']) + 5)
            if realm < IMMORTAL_REALM_START and character['age'] >= max_lifespan:
                character['dead'] = True
            gain = min(3000, REALM_MAX_EXP[realm] - int(character['exp']))
            character['exp'] += gain
            result['expGain'] = gain
            result['spiritStones'] = -100
            result['age'] = character['age']
        if character['perk'] == 'double_loot':
            result['items'] = {item_id: quantity * 2 for item_id, quantity in result['items'].items()}
            if result['spiritStones'] > 0:
                result['spiritStones'] *= 2
        character['spiritStones'] += result['spiritStones']
        for item_id, quantity in result['items'].items():
            character['inventory'][item_id] = character['inventory'].get(item_id, 0) + quantity
        character['lastEventResolution'] = result
        return state

    if command_type == 'start_combat':
        if state.get('combat'):
            raise ValueError('A server-authoritative battle is already active.')
        monster_id = payload.get('monsterId')
        if monster_id not in MONSTERS or character.get('activeCombatMonsterId') != monster_id:
            raise ValueError('This monster was not authorized by a server encounter.')
        data = MONSTERS[monster_id]
        hp, atk, defense, speed, exp, stones, drops = data
        character['activeCombatMonsterId'] = None
        dungeon_mods = state.pop('pendingDungeonCombat', None) or {}
        hp = int(hp * dungeon_mods.get('hpMultiplier', 1))
        atk = int(atk * dungeon_mods.get('atkMultiplier', 1))
        defense = int(defense * dungeon_mods.get('defMultiplier', 1))
        state['combat'] = {
            'monsterId': monster_id,
            'monster': {'hp': hp, 'maxHp': hp, 'atk': atk, 'def': defense, 'spd': speed},
            'player': combat_player_stats(character),
            'round': 0,
            'lastActionAt': 0,
            'expMultiplier': dungeon_mods.get('expMultiplier', 1),
            'stoneMultiplier': dungeon_mods.get('stoneMultiplier', 1),
            'dungeonNodeId': dungeon_mods.get('nodeId')
        }
        if character.get('companionId') == 'pet_turtle':
            state['combat']['player']['shield'] += 500
        character['lastCombatResult'] = None
        return state

    if command_type == 'start_sect_patrol':
        if state.get('combat'):
            raise ValueError('A server-authoritative battle is already active.')
        if character.get('sectId') not in SECT_DATA:
            raise ValueError('Join a sect before starting patrol.')
        monster_id = 'wolf_novice'
        hp, atk, defense, speed, exp, stones, drops = MONSTERS[monster_id]
        state['combat'] = {
            'monsterId': monster_id,
            'monster': {'hp': hp, 'maxHp': hp, 'atk': atk, 'def': defense, 'spd': speed},
            'player': combat_player_stats(character),
            'round': 0,
            'lastActionAt': 0
        }
        if character.get('companionId') == 'pet_turtle':
            state['combat']['player']['shield'] += 500
        character['lastCombatResult'] = None
        return state

    if command_type == 'combat_action':
        combat = state.get('combat')
        if not combat:
            raise ValueError('There is no active server-authoritative battle.')
        now_ms = int(time.time() * 1000)
        if now_ms - int(combat.get('lastActionAt', 0)) < 250:
            raise ValueError('Wait for the current combat action to resolve.')
        combat['lastActionAt'] = now_ms
        action = payload.get('action')
        player = combat['player']
        monster = combat['monster']
        rng = secrets.SystemRandom()
        result = {
            'action': action,
            'monsterId': combat['monsterId'],
            'playerDamage': 0,
            'monsterDamage': 0,
            'crit': False,
            'healedHp': 0,
            'restoredMp': 0
        }

        def damage(attack, defense, multiplier=1.0, can_crit=False):
            mitigation = defense / (defense + 150)
            amount = max(1, int(attack * multiplier * rng.uniform(0.92, 1.08) * (1 - mitigation)))
            is_crit = bool(can_crit and rng.random() < float(player.get('crit', 0.05)))
            if is_crit:
                amount = max(1, int(amount * 1.5))
                result['crit'] = True
            return amount

        player_multiplier = 1.35 if player.get('attackBuffTurns', 0) > 0 else 1.0

        if action == 'flee':
            if character['perk'] == 'escape_master' or rng.random() < player['spd'] / (player['spd'] + monster['spd'] * 0.8):
                character['curHp'], character['curMp'] = player['hp'], player['mp']
                if combat.get('dungeonNodeId'):
                    state['dungeon'] = None
                state['combat'] = None
                result.update({'ended': True, 'fled': True, 'won': False})
                character['lastCombatResult'] = result
                character['lastCombatAction'] = result
                return state
            result['fleeFailed'] = True
        elif action == 'attack':
            result['playerDamage'] = damage(player['atk'], monster['def'], player_multiplier, can_crit=True)
        elif action == 'skill':
            skill_index = payload.get('skillIndex', 0)
            if skill_index not in (0, 1):
                raise ValueError('Invalid combat skill.')
            equipped_ids = character.get('equippedSkillIds', PATH_SKILL_IDS[character['path']][:])
            skill_id = equipped_ids[skill_index] if skill_index < len(equipped_ids) else None
            if not skill_id or skill_id not in character.get('knownSkillIds', PATH_SKILL_IDS[character['path']]):
                raise ValueError('No learned skill is equipped in that slot.')
            sect_skill = character.get('sectSkill') if character.get('sectSkill', {}).get('id') == skill_id else None
            skill_level = max(1, min(5, int(character.get('skillLevels', {}).get(skill_id, 1))))
            base_cost, base_multiplier = PATH_SKILL[character['path']]
            cost = int(sect_skill.get('mpCost', base_cost * (1.4 if skill_index else 1)) * (1 - (skill_level - 1) * .03)) if sect_skill else int(base_cost * (1.4 if skill_index else 1) * (1 - (skill_level - 1) * .03))
            multiplier = float(sect_skill.get('dmgMult', base_multiplier + (.4 if skill_index else 0)) if sect_skill else base_multiplier + (.4 if skill_index else 0)) * (1 + (skill_level - 1) * .12) * (1.25 ** (max(1, min(5, int(character.get('skillMastery', 1)))) - 1))
            cooldown_key = 'skill2Cooldown' if skill_index else 'skillCooldown'
            if player[cooldown_key] > 0 or player['mp'] < cost:
                raise ValueError('The skill is unavailable or there is not enough spirit power.')
            player['mp'] -= cost
            player[cooldown_key] = int(sect_skill.get('cd', 3 if skill_index else 2)) if sect_skill else (3 if skill_index else 2)
            result['playerDamage'] = damage(player['atk'], monster['def'], multiplier * player_multiplier, can_crit=True)
        elif action == 'artifact':
            if player['artifactCooldown'] > 0 or not character.get('equippedArtifact'):
                raise ValueError('The artifact is unavailable.')
            player['artifactCooldown'] = 3
            artifact_atk = EQUIPMENT_BATTLE_STATS.get(character['equippedArtifact'], (0, 0))[0]
            result['playerDamage'] = damage(player['atk'] + artifact_atk, monster['def'], 1.5 * player_multiplier, can_crit=True)
            player['shield'] += int(player['maxHp'] * 0.15)
        elif action == 'pill':
            item_id = payload.get('itemId')
            if item_id not in {'pill_hoixuan', 'pill_tulinh', 'pill_quy_nguyen', 'pill_ngung_than', 'pill_bao_khi'} or character['inventory'].get(item_id, 0) < 1:
                raise ValueError('That battle pill is unavailable.')
            character['inventory'][item_id] -= 1
            before_hp, before_mp = player['hp'], player['mp']
            if item_id == 'pill_hoixuan':
                player['hp'] = min(player['maxHp'], player['hp'] + 50)
            elif item_id == 'pill_tulinh':
                player['mp'] = min(player['maxMp'], player['mp'] + int(player['maxMp'] * 0.6))
            elif item_id == 'pill_bao_khi':
                player['attackBuffTurns'] = 5
            else:
                player['hp'] = player['maxHp']
                player['mp'] = player['maxMp'] if item_id == 'pill_quy_nguyen' else player['mp']
            result['healedHp'] = max(0, player['hp'] - before_hp)
            result['restoredMp'] = max(0, player['mp'] - before_mp)
        elif action == 'talisman':
            item_id = payload.get('itemId')
            if item_id not in {'talisman_dan_loi', 'talisman_liet_hoa', 'talisman_bang_phong', 'talisman_kim_cuong', 'talisman_an_than', 'talisman_thien_nhan', 'talisman_don_dia'} or character['inventory'].get(item_id, 0) < 1:
                raise ValueError('That battle talisman is unavailable.')
            character['inventory'][item_id] -= 1
            if item_id == 'talisman_don_dia':
                character['curHp'], character['curMp'] = player['hp'], player['mp']
                if combat.get('dungeonNodeId'):
                    state['dungeon'] = None
                state['combat'] = None
                result.update({'ended': True, 'fled': True, 'won': False})
                character['lastCombatResult'] = result
                character['lastCombatAction'] = result
                return state
            if item_id == 'talisman_kim_cuong':
                player['shield'] += 800
            else:
                multiplier = {'talisman_dan_loi': 2.5, 'talisman_liet_hoa': 1.8, 'talisman_bang_phong': 1.2}.get(item_id, 1.0)
                result['playerDamage'] = damage(player['atk'], monster['def'], multiplier * player_multiplier, can_crit=True)
        elif action == 'defend':
            result['defending'] = True
        else:
            raise ValueError('Unsupported combat action.')

        monster['hp'] = max(0, monster['hp'] - result['playerDamage'])
        combat['round'] = int(combat.get('round', 0)) + 1
        result['round'] = combat['round']
        if int(character['realmIndex']) >= 30 and action in ('attack', 'skill', 'artifact') and combat['round'] % 4 == 0 and monster['hp'] > 0:
            phap_tuong_dmg = max(1, int(result['playerDamage'] * 0.25))
            monster['hp'] = max(0, monster['hp'] - phap_tuong_dmg)
            phap_tuong_heal = max(1, int(player['maxHp'] * 0.05))
            player['hp'] = min(player['maxHp'], player['hp'] + phap_tuong_heal)
            result['phapTuongDamage'] = phap_tuong_dmg
            result['phapTuongHeal'] = phap_tuong_heal
        if player.get('attackBuffTurns', 0) > 0:
            player['attackBuffTurns'] -= 1
        if monster['hp'] <= 0:
            _, _, _, _, base_exp, base_stones, drops = MONSTERS[combat['monsterId']]
            exp_gain = int(base_exp * int(character['comprehension']) / 100 * combat.get('expMultiplier', 1))
            if character['core'] == 'devour':
                character['bonusAtk'] = int(character.get('bonusAtk', 0)) + max(1, int(monster['atk'] * 0.03))
                character['bonusHp'] = int(character.get('bonusHp', 0)) + max(5, int(monster['maxHp'] * 0.02))
                exp_gain += int(base_exp * 0.5)
                character['maxHp'] = character_max_hp(character)
            exp_gain = min(exp_gain, REALM_MAX_EXP[character['realmIndex']] - character['exp'])
            character['exp'] += exp_gain
            stone_gain = int(base_stones * combat.get('stoneMultiplier', 1)) * (2 if character['perk'] == 'double_loot' else 1)
            character['spiritStones'] += stone_gain
            item_drops = {}
            for item_id, chance in drops:
                actual_chance = min(1.0, chance * 1.5) if character['perk'] == 'double_loot' else chance
                if rng.random() < actual_chance:
                    quantity = 2 if character['perk'] == 'double_loot' else 1
                    character['inventory'][item_id] = character['inventory'].get(item_id, 0) + quantity
                    item_drops[item_id] = quantity
            character['curHp'], character['curMp'] = player['hp'], player['mp']
            if character.get('sectId'):
                kills = character.setdefault('sectQuestKills', {})
                monster_id = combat['monsterId']
                kills[monster_id] = int(kills.get(monster_id, 0)) + 1
                if monster_id == 'wolf_novice':
                    character['sectPatrolKills'] = int(character.get('sectPatrolKills', 0)) + 1
            dungeon_node_id = combat.get('dungeonNodeId')
            dungeon = state.get('dungeon')
            if dungeon and dungeon_node_id:
                node = next((item for item in dungeon['nodes'] if item['id'] == dungeon_node_id), None)
                if node and node['status'] == 'current':
                    node['status'] = 'cleared'
                    for next_id in node.get('nextNodes', []):
                        next_node = next(item for item in dungeon['nodes'] if item['id'] == next_id)
                        if next_node['status'] == 'locked':
                            next_node['status'] = 'available'
                    if node['floor'] == 5:
                        dungeon['cleared'] = True
                        character['spiritStones'] += 500
                        character['inventory']['pill_trucco'] = character['inventory'].get('pill_trucco', 0) + 1
                        result['dungeonFinalReward'] = {'spiritStones': 500, 'items': {'pill_trucco': 1}}
            result.update({'ended': True, 'won': True, 'expGain': exp_gain, 'spiritStones': stone_gain, 'items': item_drops})
            character['lastCombatResult'] = result
            state['combat'] = None
        else:
            if action != 'defend':
                result['monsterDamage'] = damage(monster['atk'], player['def'], 1.2)
            if action == 'defend':
                result['monsterDamage'] = damage(monster['atk'], player['def'], 0.6)
            absorbed = min(player['shield'], result['monsterDamage'])
            player['shield'] -= absorbed
            player['hp'] = max(0, player['hp'] - (result['monsterDamage'] - absorbed))
            for key in ('skillCooldown', 'skill2Cooldown', 'artifactCooldown'):
                if player[key] > 0:
                    player[key] -= 1
            if player['hp'] <= 0 and int(character['realmIndex']) >= 18 and not combat.get('nascentSoulUsed'):
                combat['nascentSoulUsed'] = True
                player['hp'] = max(1, int(player['maxHp'] * 0.25))
                player['shield'] += int(player['maxHp'] * 0.15)
                result['nascentSoulSaved'] = True
            if player['hp'] <= 0:
                nascent_protected = int(character['realmIndex']) >= 18
                loss = 0 if nascent_protected else int(character['spiritStones'] * 0.1)
                character['spiritStones'] -= loss
                recovery = max(1, int(player['maxHp'] * 0.2))
                character['curHp'], character['curMp'] = recovery, player['mp']
                result.update({'ended': True, 'won': False, 'spiritStoneLoss': loss, 'recoveryHp': recovery, 'nascentSoulFled': nascent_protected})
                character['lastCombatResult'] = result
                if combat.get('dungeonNodeId'):
                    state['dungeon'] = None
                state['combat'] = None
            else:
                character['curHp'], character['curMp'] = player['hp'], player['mp']
        character['lastCombatAction'] = result
        return state

    if command_type == 'gather_resources':
        region, region_index = _resolve_unlocked_region(character, payload, sync_location=True)
        if character.get('curMp', 0) < 15:
            raise ValueError('Not enough server-authoritative spirit power.')
        character['curMp'] -= 15
        rng = secrets.SystemRandom()
        pool = region['herbs'] if rng.random() < 0.6 else region['ores']
        item_id = rng.choice(pool)
        quantity = 2 if rng.random() < 0.3 else 1
        character['inventory'][item_id] = character['inventory'].get(item_id, 0) + quantity
        bonus_stones = 0
        if rng.random() < 0.35:
            bonus_stones = rng.randrange(20, 70)
            character['spiritStones'] += bonus_stones
        character['lastGatherReward'] = {
            'regionIndex': region_index,
            'itemId': item_id,
            'quantity': quantity,
            'bonusStones': bonus_stones
        }
        return state

    if command_type == 'travel_region':
        region_id = payload.get('regionId')
        region = next((item for item in WORLD_GATHER_REGIONS if item['id'] == region_id), None)
        if not region:
            raise ValueError('Unknown destination region.')
        if character['realmIndex'] < region['reqRealm']:
            raise ValueError('This region requires a higher cultivation realm.')
        old_region_id = character.get('worldLocation', 'region_1')
        cost = 0 if old_region_id == region_id else (20 + region['reqRealm'] * 5)
        if cost > 0 and character['realmIndex'] >= 10:
            cost = max(1, int(cost * 0.7))
        if old_region_id != region_id:
            if character['spiritStones'] < cost:
                raise ValueError('Not enough spirit stones to travel.')
            character['spiritStones'] -= cost
            character['worldLocation'] = region_id
            character['worldGridPosition'] = {'x': region['x'], 'y': region['y']}
            character['activeCombatMonsterId'] = None
        character['lastTravel'] = {'from': old_region_id, 'to': region_id, 'cost': cost}
        return state

    if command_type == 'move_world_cell':
        x, y = payload.get('x'), payload.get('y')
        if not isinstance(x, int) or isinstance(x, bool) or not isinstance(y, int) or isinstance(y, bool) or not (-1 <= x <= 6 and -5 <= y <= 1):
            raise ValueError('Invalid world map coordinates.')
        position = character.get('worldGridPosition') or {'x': 0, 'y': 0}
        cost = max(1, abs(x - int(position.get('x', 0))) + abs(y - int(position.get('y', 0)))) * 5
        if character['realmIndex'] >= 10:
            cost = max(1, int(cost * 0.7))
        if character['spiritStones'] < cost:
            raise ValueError('Not enough server-owned spirit stones to move there.')
        character['spiritStones'] -= cost
        character['worldGridPosition'] = {'x': x, 'y': y}
        character['lastWorldMoveCost'] = cost
        return state

    if command_type == 'breakthrough':
        realm_index = character['realmIndex']
        if realm_index >= len(REALM_MAX_EXP) - 1:
            raise ValueError('This character is already at the highest realm.')
        if character['exp'] < REALM_MAX_EXP[realm_index]:
            raise ValueError('Cultivation is below the breakthrough threshold.')
        chance = REALM_BREAK_RATE[realm_index] + (character['comprehension'] - 80) * 0.002
        chance += PHYSIQUE_BREAK_BONUS[character['physique']]
        chance += float(character.get('daoTamBuff', 0))
        character['daoTamBuff'] = 0
        if character['perk'] == 'breakthrough_guard':
            chance += 0.30
        pill_id, pill_bonus = BREAKTHROUGH_PILLS.get(realm_index, (None, 0))
        used_pill = None
        heavens_root_exempt = int(character.get('root', 0)) in HEAVENS_ROOT_INDICES and realm_index in (9, 13)
        if heavens_root_exempt:
            chance = 1.0
        else:
            if pill_id and character['inventory'].get(pill_id, 0) > 0:
                chance += pill_bonus
                character['inventory'][pill_id] -= 1
                used_pill = pill_id
            chance = min(0.98, max(0.05, chance))
        success = True if heavens_root_exempt else (secrets.SystemRandom().random() < chance)
        old_realm_index = realm_index
        old_exp = character['exp']
        if success:
            character['realmIndex'] += 1
            character['exp'] = 0
            character['maxHp'] = character_max_hp(character)
            character['maxMp'] = character_max_mp(character)
            character['curHp'] = character['maxHp']
            character['curMp'] = character['maxMp']
        else:
            character['exp'] = int(character['exp'] * 0.8)
            if character['perk'] != 'breakthrough_guard':
                character['curHp'] = max(1, int(character.get('curHp', 150) * 0.3))
        character['lastBreakthrough'] = {
            'success': success,
            'successChance': chance,
            'oldRealmIndex': old_realm_index,
            'oldExp': old_exp,
            'usedPill': used_pill,
            'heavensRootExempt': heavens_root_exempt
        }
        return state

    if command_type == 'buy_item':
        item_id = payload.get('itemId')
        price = ITEM_PRICES.get(item_id)
        stock = character.get('marketStock') or {}
        if price is None or stock.get(item_id, 0) < 1:
            raise ValueError('This item is not available in the server market.')
        if character['spiritStones'] < price:
            raise ValueError('Not enough spirit stones.')
        character['spiritStones'] -= price
        character['inventory'][item_id] = character['inventory'].get(item_id, 0) + 1
        stock[item_id] -= 1
        return state

    if command_type == 'sell_item':
        item_id = payload.get('itemId')
        price = ITEM_PRICES.get(item_id)
        inventory = character['inventory']
        if price is None or inventory.get(item_id, 0) < 1:
            raise ValueError('The server inventory does not contain this item.')
        inventory[item_id] -= 1
        character['spiritStones'] += max(1, int(price * 0.25))
        return state

    if command_type == 'use_item':
        item_id = payload.get('itemId')
        if item_id not in ITEM_PRICES:
            raise ValueError('Unknown inventory item.')
        if any(required_id == item_id for required_id, _ in BREAKTHROUGH_PILLS.values()):
            raise ValueError('This pill is reserved for breakthrough.')
        if item_id in {
            'talisman_dan_loi', 'talisman_liet_hoa', 'talisman_bang_phong',
            'talisman_an_than', 'talisman_thien_nhan'
        }:
            raise ValueError('This talisman can only be used during a server-authoritative battle.')
        inventory = character['inventory']
        if inventory.get(item_id, 0) < 1:
            raise ValueError('The server inventory does not contain this item.')
        realm_index = int(character['realmIndex'])
        max_hp = int(character.get('maxHp', REALM_HP[realm_index]))
        max_mp = int(character.get('maxMp', REALM_MP[realm_index]))
        exp_gain = 0
        effect = None
        if item_id == 'pill_hoixuan':
            character['curHp'] = min(max_hp, character.get('curHp', max_hp) + 50)
            effect = 'heal'
        elif item_id == 'pill_tulinh':
            character['curMp'] = min(max_mp, character.get('curMp', max_mp) + int(max_mp * 0.6))
            effect = 'restore_mp'
        elif item_id == 'pill_tukhi':
            exp_gain = min(150, REALM_MAX_EXP[realm_index] - character['exp'])
            character['exp'] += exp_gain
            effect = 'cultivation'
        elif item_id == 'pill_ngung_than':
            character['curHp'] = min(max_hp, character.get('curHp', max_hp) + int(max_hp * 0.25))
            effect = 'heal'
        elif item_id == 'pill_quy_nguyen':
            character['curHp'], character['curMp'] = max_hp, max_mp
            effect = 'restore_all'
        elif item_id == 'pill_tay_tuy':
            character['comprehension'] = min(120, int(character['comprehension']) + 3)
            character['curHp'], character['curMp'] = max_hp, max_mp
            effect = 'comprehension'
        elif item_id == 'pill_daotam':
            character['daoTamBuff'] = min(0.2, float(character.get('daoTamBuff', 0)) + 0.2)
            effect = 'breakthrough_buff'
        elif item_id == 'pill_tho_nguyen':
            character['bonusLifespan'] = int(character.get('bonusLifespan', 0)) + 50
            effect = 'lifespan'
        elif item_id == 'herb_linhchi':
            character['curHp'] = min(max_hp, character.get('curHp', max_hp) + int(max_hp * 0.2))
            exp_gain = min(35, REALM_MAX_EXP[realm_index] - character['exp'])
            character['exp'] += exp_gain
            effect = 'heal_cultivation'
        elif item_id == 'herb_thanh_u':
            character['curMp'] = min(max_mp, character.get('curMp', max_mp) + int(max_mp * 0.25))
            effect = 'restore_mp'
        elif item_id == 'herb_u_hon':
            character['bonusSpd'] = int(character.get('bonusSpd', 0)) + 2
            effect = 'stat'
        elif item_id == 'herb_hoaviem':
            character['bonusAtk'] = int(character.get('bonusAtk', 0)) + 3
            effect = 'stat'
        elif item_id == 'herb_bachnien':
            character['curHp'] = min(max_hp, character.get('curHp', max_hp) + int(max_hp * 0.6))
            character['curMp'] = min(max_mp, character.get('curMp', max_mp) + int(max_mp * 0.6))
            exp_gain = min(150, REALM_MAX_EXP[realm_index] - character['exp'])
            character['exp'] += exp_gain
            effect = 'heal_cultivation'
        elif item_id == 'herb_huyen_bang':
            character['bonusDef'] = int(character.get('bonusDef', 0)) + 3
            character['curMp'] = min(max_mp, character.get('curMp', max_mp) + int(max_mp * 0.4))
            effect = 'stat'
        elif item_id == 'herb_longhuyet':
            character['bonusHp'] = int(character.get('bonusHp', 0)) + 100
            character['bonusAtk'] = int(character.get('bonusAtk', 0)) + 5
            character['maxHp'] = character_max_hp(character)
            character['curHp'] = character['maxHp']
            effect = 'stat'
        elif item_id == 'herb_cuuchuyen':
            character['curHp'], character['curMp'] = max_hp, max_mp
            exp_gain = min(800, REALM_MAX_EXP[realm_index] - character['exp'])
            character['exp'] += exp_gain
            effect = 'heal_cultivation'
        elif item_id == 'herb_thienkiem':
            character['bonusAtk'] = int(character.get('bonusAtk', 0)) + 15
            character['bonusCrit'] = float(character.get('bonusCrit', 0)) + 0.01
            effect = 'stat'
        elif item_id == 'herb_ngo_dao':
            character['curHp'] = min(max_hp, character.get('curHp', max_hp) + int(max_hp * 0.15))
            exp_gain = min(350, REALM_MAX_EXP[realm_index] - character['exp'])
            character['exp'] += exp_gain
            now_ms = int(time.time() * 1000)
            character['teaBuffUntil'] = max(int(character.get('teaBuffUntil') or 0), now_ms + 30000)
            effect = 'tea_herb'
        elif item_id == 'tea_ngo_dao':
            now_ms = int(time.time() * 1000)
            character['teaBuffUntil'] = max(int(character.get('teaBuffUntil') or 0), now_ms + 60000)
            effect = 'tea'
        elif item_id == 'pet_linh_thu_noan':
            if int(character.get('curMp', 0)) < 100:
                raise ValueError('Need at least 100 spirit power to hatch the spirit egg.')
            character['curMp'] -= 100
            pet_key = secrets.SystemRandom().choice(['pet_thunder', 'pet_fire', 'pet_turtle', 'pet_rabbit'])
            character['companionId'] = pet_key
            character['maxHp'] = character_max_hp(character)
            character['maxMp'] = character_max_mp(character)
            character['lastItemUseReward'] = {'companionId': pet_key}
            effect = 'companion'
        elif item_id == 'talisman_don_dia':
            character['curHp'] = min(max_hp, character.get('curHp', max_hp) + int(max_hp * 0.3))
            character['curMp'] = min(max_mp, character.get('curMp', max_mp) + int(max_mp * 0.3))
            effect = 'restore_all'
        elif item_id == 'talisman_kim_cuong':
            character['curHp'] = min(max_hp, character.get('curHp', max_hp) + int(max_hp * 0.4))
            effect = 'heal'
        elif item_id == 'talisman_than_hanh':
            character['bonusSpd'] = int(character.get('bonusSpd', 0)) + 5
            effect = 'stat'
        elif item_id == 'tome_cong_phap_tan_thien':
            character['bonusAtk'] = int(character.get('bonusAtk', 0)) + 15
            character['bonusSpd'] = int(character.get('bonusSpd', 0)) + 5
            effect = 'stat'
        elif item_id in {'chest_tu_tru_vat', 'chest_bi_canh', 'chest_thien_co'}:
            rng = secrets.SystemRandom()
            reward_tables = {
                'chest_tu_tru_vat': (50, 200, ['herb_linhchi', 'herb_thanh_u', 'ore_huyenthiet', 'ore_dong_tinh', 'pill_tukhi', 'core_yeu_dan_1', 'mat_lang_nanh']),
                'chest_bi_canh': (300, 800, ['herb_hoaviem', 'herb_bachnien', 'ore_tutinh', 'core_yeu_dan_2', 'pill_trucco', 'talisman_don_dia', 'talisman_kim_cuong']),
                'chest_thien_co': (1500, 4000, ['herb_cuuchuyen', 'herb_thienkiem', 'ore_thai_at', 'ore_hondon', 'core_yeu_dan_4', 'tea_ngo_dao', 'pill_tay_tuy', 'talisman_dan_loi'] + (['pill_tienlinh', 'pill_kimtien'] if realm_index >= 38 else []))
            }
            low, high, drops = reward_tables[item_id]
            stones = rng.randint(low, high)
            drop_id = rng.choice(drops)
            quantity = rng.randint(1, 2)
            character['spiritStones'] += stones
            inventory[drop_id] = inventory.get(drop_id, 0) + quantity
            character['lastItemUseReward'] = {'spiritStones': stones, 'items': {drop_id: quantity}}
            effect = 'chest'
        elif item_id == 'map_tang_bao':
            rng = secrets.SystemRandom()
            drops = ['herb_bachnien', 'herb_longhuyet', 'ore_tutinh', 'ore_thai_at', 'core_yeu_dan_3', 'pill_tay_tuy']
            drop_ids = [rng.choice(drops), rng.choice(drops)]
            reward_items = {}
            for drop_id in drop_ids:
                inventory[drop_id] = inventory.get(drop_id, 0) + 1
                reward_items[drop_id] = reward_items.get(drop_id, 0) + 1
            stones = rng.randint(500, 1500)
            bonus_chest = rng.random() < 0.4
            if bonus_chest:
                inventory['chest_bi_canh'] = inventory.get('chest_bi_canh', 0) + 1
                reward_items['chest_bi_canh'] = 1
            character['spiritStones'] += stones
            character['lastItemUseReward'] = {'spiritStones': stones, 'items': reward_items}
            effect = 'treasure_map'
        elif item_id in EQUIPMENT_SLOTS:
            slot = EQUIPMENT_SLOTS[item_id]
            previous = character.get(slot)
            if previous and previous != item_id:
                inventory[previous] = inventory.get(previous, 0) + 1
            character[slot] = item_id
            character['maxHp'] = character_max_hp(character)
            character['maxMp'] = character_max_mp(character)
            character['curHp'] = min(character.get('curHp', max_hp), character['maxHp'])
            character['curMp'] = min(character.get('curMp', max_mp), character['maxMp'])
            effect = 'equip'
        else:
            raise ValueError('This item effect has not been migrated to the authoritative server yet.')
        if item_id in STAT_ITEM_LIMITS:
            used = character.setdefault('statItemUses', {}).get(item_id, 0)
            if used >= STAT_ITEM_LIMITS[item_id]:
                raise ValueError('This item reached its permanent stat-use limit.')
            character['statItemUses'][item_id] = used + 1
        inventory[item_id] -= 1
        reward = character.pop('lastItemUseReward', None)
        character['lastItemUse'] = {
            'itemId': item_id, 'effect': effect, 'expGain': exp_gain, 'reward': reward
        }
        return state

    if command_type == 'unequip_item':
        slot_name = payload.get('slot')
        slot = {'weapon': 'equippedWeapon', 'armor': 'equippedArmor', 'artifact': 'equippedArtifact'}.get(slot_name)
        item_id = character.get(slot) if slot else None
        if not item_id:
            raise ValueError('There is no equipment in this slot.')
        character['inventory'][item_id] = character['inventory'].get(item_id, 0) + 1
        character[slot] = None
        character['maxHp'] = character_max_hp(character)
        character['maxMp'] = character_max_mp(character)
        character['curHp'] = min(character.get('curHp', character['maxHp']), character['maxHp'])
        character['curMp'] = min(character.get('curMp', character['maxMp']), character['maxMp'])
        return state

    if command_type == 'craft_recipe':
        recipe_id = payload.get('recipeId')
        recipe = RECIPES.get(recipe_id)
        if not recipe:
            raise ValueError('Unknown crafting recipe.')
        result_id, minimum_realm, success_rate, ingredients = recipe
        if character['realmIndex'] < minimum_realm:
            raise ValueError('The cultivation realm is too low for this recipe.')
        inventory = character['inventory']
        if any(inventory.get(item_id, 0) < count for item_id, count in ingredients.items()):
            raise ValueError('Not enough server inventory for this recipe.')
        for item_id, count in ingredients.items():
            inventory[item_id] -= count
        # Craft outcomes are server rolled. Client temperature and purity are cosmetic only.
        success = secrets.SystemRandom().random() < success_rate
        quantity = 1
        if success and result_id.startswith('pill_') and secrets.SystemRandom().random() < .15:
            quantity = 2
        if success:
            inventory[result_id] = inventory.get(result_id, 0) + quantity
        mastery_type = 'forge' if result_id in EQUIPMENT_SLOTS else 'alchemy'
        mastery_key = f'{mastery_type}MasteryExp'
        character[mastery_key] = int(character.get(mastery_key, 0)) + 1 + minimum_realm // 10
        character['lastCraftResult'] = {'recipeId': recipe_id, 'resultId': result_id if success else None, 'quantity': quantity if success else 0, 'success': success}
        return state

    if command_type == 'refine_equipment':
        item_id = payload.get('itemId')
        if item_id not in EQUIPMENT_SLOTS:
            raise ValueError('Unknown equipment item.')
        inventory = character['inventory']
        slot = EQUIPMENT_SLOTS[item_id]
        equipped = character.get(slot) == item_id
        if not equipped and inventory.get(item_id, 0) < 1:
            raise ValueError('This equipment is not in the server inventory or equipped.')
        levels = character.setdefault('refineLevels', {})
        current = max(0, min(20, int(levels.get(item_id, 0))))
        next_level = current + 1
        if next_level > 20:
            raise ValueError('Equipment has reached the maximum refine level.')
        ore_id = 'ore_thai_at' if current >= 9 else ('ore_tutinh' if current >= 6 else ('ore_dong_tinh' if current >= 3 else 'ore_huyenthiet'))
        cost = next_level * 200
        if character['spiritStones'] < cost or inventory.get(ore_id, 0) < 2:
            raise ValueError('Not enough server-owned stones or refining ore.')
        character['spiritStones'] -= cost
        inventory[ore_id] -= 2
        rate = .4 if current >= 9 else (.6 if current >= 6 else (.8 if current >= 3 else 1.0))
        success = secrets.SystemRandom().random() <= rate
        if success:
            if not equipped:
                inventory[item_id] -= 1
                previous = character.get(slot)
                if previous:
                    inventory[previous] = inventory.get(previous, 0) + 1
                character[slot] = item_id
            levels[item_id] = next_level
            character['maxHp'] = character_max_hp(character)
            character['maxMp'] = character_max_mp(character)
            character['curHp'] = min(character.get('curHp', character['maxHp']), character['maxHp'])
            character['curMp'] = min(character.get('curMp', character['maxMp']), character['maxMp'])
        character['lastRefineResult'] = {'itemId': item_id, 'success': success, 'level': next_level if success else current, 'cost': cost}
        return state

    if command_type == 'refresh_market':
        now = int(time.time())
        paid = bool(payload.get('paid'))
        if paid:
            if character['spiritStones'] < 20:
                raise ValueError('Not enough server-owned spirit stones to refresh the market.')
            character['spiritStones'] -= 20
        else:
            last_refresh = int(character.get('marketRefreshedAt') or 0)
            if now - last_refresh < 720:
                raise ValueError('The market has not refreshed yet.')
        market_pool = [item_id for item_id, price in ITEM_PRICES.items() if price <= 400000]
        character['marketStock'] = {item_id: 1 for item_id in secrets.SystemRandom().sample(market_pool, 6)}
        character['marketRefreshedAt'] = now
        return state

    if command_type == 'nurture_natal_treasure':
        if int(character['realmIndex']) < 14:
            raise ValueError('Ket Dan realm or above is required to forge a Natal Treasure.')
        level = max(0, int(character.get('natalTreasureLevel', 0)))
        if level >= 10:
            raise ValueError('Natal Treasure has reached maximum perfection (Level 10).')
        max_mp = character_max_mp(character)
        mp_cost = max(50, int(max_mp * 0.30))
        stone_cost = (level + 1) * 300
        if int(character.get('curMp', 0)) < mp_cost:
            raise ValueError(f'Not enough spirit power ({mp_cost} MP required) to nurture Natal Treasure.')
        if int(character.get('spiritStones', 0)) < stone_cost:
            raise ValueError(f'Not enough spirit stones ({stone_cost} required).')
        character['curMp'] -= mp_cost
        character['spiritStones'] -= stone_cost
        character['natalTreasureLevel'] = level + 1
        custom_name = str(payload.get('name', '')).strip()
        if 2 <= len(custom_name) <= 32:
            character['natalTreasureName'] = custom_name
        character['maxHp'] = character_max_hp(character)
        character['maxMp'] = character_max_mp(character)
        character['lastNatalNurture'] = {'level': level + 1, 'stoneCost': stone_cost, 'mpCost': mp_cost}
        return state

    if command_type == 'comprehend_law':
        realm_index = int(character['realmIndex'])
        cap = realm_law_thread_cap(realm_index)
        if cap <= 0:
            raise ValueError('Kim Tien realm or above is required to condense Law Threads.')
        law_type = payload.get('lawType') or character.get('lawType')
        if law_type not in IMMORTAL_LAW_TYPES:
            raise ValueError('Choose a valid Great Dao Law type.')
        threads = max(0, int(character.get('lawThreads', 0)))
        if character.get('lawType') and character.get('lawType') != law_type:
            if realm_index < 54:
                raise ValueError('Only a Dao Ancestor may switch to a new Law via Dao Scattering.')
        if threads >= cap:
            raise ValueError(f'Current realm can condense up to {cap} Law Threads.')
        max_mp = character_max_mp(character)
        mp_cost = max(100, int(max_mp * 0.25))
        stone_cost = (threads + 1) * 1500
        if int(character.get('curMp', 0)) < mp_cost:
            raise ValueError('Not enough immortal spirit power to condense Law Threads.')
        if int(character.get('spiritStones', 0)) < stone_cost:
            raise ValueError(f'Need {stone_cost} spirit stones to condense Law Threads.')
        character['curMp'] -= mp_cost
        character['spiritStones'] -= stone_cost
        character['lawType'] = law_type
        character['lawThreads'] = threads + 1
        character['maxHp'] = character_max_hp(character)
        character['maxMp'] = character_max_mp(character)
        character['lastLawComprehend'] = {'lawType': law_type, 'threads': threads + 1, 'cap': cap}
        return state

    if command_type == 'scatter_dao_reincarnate':
        if int(character['realmIndex']) < len(REALM_MAX_EXP) - 1:
            raise ValueError('Only a peak Dao Ancestor can scatter the Dao and recultivate.')
        next_cycle = int(character.get('reincarnationCount', 0)) + 1
        character['reincarnationCount'] = next_cycle
        character['realmIndex'] = 0
        character['exp'] = 0
        character['age'] = 16
        character['month'] = 1
        character['lawType'] = None
        character['lawThreads'] = 0
        character['dead'] = False
        character['maxHp'] = character_max_hp(character)
        character['maxMp'] = character_max_mp(character)
        character['curHp'] = character['maxHp']
        character['curMp'] = character['maxMp']
        character['lastDaoReincarnation'] = {'cycle': next_cycle}
        return state

    raise ValueError('Unsupported game command.')


def handle_game_request(method, headers, body=None):
    try:
        user_id = authenticated_user(headers)
    except Exception as exc:
        return error(502, f'Could not verify Neon Auth session: {exc}')
    if not user_id:
        return error(401, 'Sign in with Neon Auth to use the authoritative game server.')

    command = body if isinstance(body, dict) else {}
    if method == 'GET':
        try:
            with db_connection() as conn:
                ensure_schema(conn)
                with conn.cursor() as cur:
                    cur.execute('SELECT state, revision FROM game_authoritative_state WHERE user_id = %s', (user_id,))
                    row = cur.fetchone()
            if not row:
                return error(404, 'No server character exists for this account.')
            return 200, {'state': row[0], 'revision': row[1]}
        except Exception as exc:
            return error(503, f'Could not load authoritative state: {exc}')

    if method != 'POST':
        return error(405, 'Method not allowed.')
    command_id = command.get('commandId')
    if not command_id:
        return error(400, 'commandId is required for idempotent commands.')
    try:
        with db_connection() as conn:
            ensure_schema(conn)
            with conn.cursor() as cur:
                cur.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))', (user_id,))
                cur.execute('SELECT result FROM game_command_receipts WHERE user_id = %s AND command_id = %s', (user_id, command_id))
                receipt = cur.fetchone()
                if receipt:
                    return 200, receipt[0]
                cur.execute('SELECT state, revision FROM game_authoritative_state WHERE user_id = %s FOR UPDATE', (user_id,))
                row = cur.fetchone()
                state = row[0] if row else None
                revision = row[1] if row else 0
                expected_revision = command.get('expectedRevision')
                if expected_revision is not None and expected_revision != revision:
                    return error(409, 'State revision is stale; reload before sending another command.')
                next_state = apply_command(state, command)
                next_revision = revision + 1
                cur.execute('''
                    INSERT INTO game_authoritative_state (user_id, state, revision, updated_at)
                    VALUES (%s, %s::jsonb, %s, NOW())
                    ON CONFLICT (user_id) DO UPDATE SET
                        state = EXCLUDED.state,
                        revision = EXCLUDED.revision,
                        updated_at = NOW()
                ''', (user_id, json.dumps(next_state), next_revision))
                result = {'state': next_state, 'revision': next_revision}
                command_type = command.get('type')
                receipt_payload = (
                    {'revision': next_revision, 'synced': True}
                    if command_type == 'sync_snapshot'
                    else result
                )
                cur.execute(
                    '''
                    DELETE FROM game_command_receipts
                    WHERE user_id = %s
                      AND (
                        created_at < NOW() - INTERVAL '5 minutes'
                        OR command_id IN (
                          SELECT command_id FROM game_command_receipts
                          WHERE user_id = %s
                          ORDER BY created_at DESC
                          OFFSET 19
                        )
                      )
                    ''',
                    (user_id, user_id),
                )
                cur.execute('INSERT INTO game_command_receipts (user_id, command_id, result) VALUES (%s, %s, %s::jsonb)',
                            (user_id, command_id, json.dumps(receipt_payload)))
        return 200, result
    except ValueError as exc:
        return error(400, str(exc))
    except Exception as exc:
        return error(503, f'Could not apply game command: {exc}')
