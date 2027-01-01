import math
import os
import random
import sys
import pygame

from core.constants import *
from core import prologue
from core.camera import Camera
from core.input_handler import InputHandler
from core.animator import (Animator, LungeAnim, SlashAnim, HitFlashAnim, BoltAnim,
                            AttackSwingAnim, DashTrailAnim, WhirlAnim, HealAnim,
                            DeathAnim, GoldPopAnim, BannerAnim,
                            SmearAnim, ThrustSmearAnim, AfterimageAnim, CalloutAnim,
                            ArrowAnim, MagicBoltAnim, ShockwaveAnim)
from core.audio import AudioManager
from core.skills import (SkillManager, SKILL_DEFS, COMBO_SKILL_DEFS, SKILL_UPGRADES,
                         SKILL_MAX_LEVEL, SKILL_XP_REQ, ULTIMATE_SKILL_DEFS,
                         SKILL_SP_COST, ALL_SKILL_DEFS, DEFAULT_EQUIPPED,
                         ENCHANT_DEFS, ENCHANT_TYPES, ENCHANT_MAX_LEVEL,
                         default_equipped_for, combo_def)
from core.save_load import (save_game, load_game, has_save, delete_save,
                             load_settings, save_settings,
                             load_records, update_records, save_records,
                             record_theme_clear, grant_master_completion,
                             ng_plus_gold_mult, FINAL_TITLE,
                             load_storage, save_storage,
                             list_cards, migrate_legacy_save, SLOT_COUNT)
from core.net_stub import NetworkManager, build_user_profile
from map.theme import theme_index
from core.lang import t, set_lang
from core.combat import roll_damage
from map.generator import generate_dungeon, introduce_chapter_encounter
from map.tile import Tile, TileType, CONVEYOR_DIR
from map.theme import get_theme, is_new_theme, MAX_FLOOR, theme_fx
from entities.player import Player
from entities.pet import Pet, PET_META, PET_TYPES
from ui.hud import HUD
from data_loader import load_enemies, load_items

# ─────────────────────────────────────────────────────────────────────────────
# 색상 상수
# ─────────────────────────────────────────────────────────────────────────────
_GOLD   = (235, 185,  60); _GOLD_D = (150, 108, 18); _GOLD_L = (255, 222, 105)
_SIL    = (178, 183, 202); _SIL_D  = (118, 123, 148)
_BLUE   = ( 62, 103, 162); _BLUE_D = ( 38,  66, 115)
_BELT   = ( 95,  60,  20); _BOOT   = ( 88,  55,  25)
_BLACK  = (  0,   0,   0); _RED    = (200,  48,  48)
_PLUME  = (230,  80,  80)
_CKEY   = (  1,   2,   3)


def _r(s, c, x, y, w, h): pygame.draw.rect(s, c, (x, y, w, h))
def _p(s, c, pts):         pygame.draw.polygon(s, c, pts)

# ─────────────────────────────────────────────────────────────────────────────
# 플레이어 스프라이트
# ─────────────────────────────────────────────────────────────────────────────
def _helm(s, x, y):
    _r(s,_GOLD,  x+10,y+2,12,10); _r(s,_GOLD_L,x+10,y+2,12,2)
    _r(s,_GOLD_D,x+10,y+4,12, 8)
    _r(s,_GOLD_D,x+ 8,y+5, 2, 6); _r(s,_GOLD_D,x+22,y+5,2,6)
    _r(s,_BLACK, x+11,y+6,10, 3); _r(s,_GOLD_D,x+11,y+6,10,1)
    _r(s,_RED,   x+15,y+0, 2, 3); _r(s,_PLUME, x+14,y+1,4,2)

def _helm_back(s, x, y):
    _r(s,_GOLD,  x+10,y+2,12,10); _r(s,_GOLD_L,x+10,y+2,12,2)
    _r(s,_GOLD_D,x+10,y+4,12, 8)
    _r(s,_GOLD_D,x+ 8,y+5, 2, 6); _r(s,_GOLD_D,x+22,y+5,2,6)
    _r(s,_RED,   x+15,y+0, 2, 3); _r(s,_PLUME, x+14,y+1,4,2)

def _body(s, x, y):
    _r(s,_GOLD,  x+ 5,y+11,8,5); _r(s,_GOLD_L,x+ 5,y+11,8,1)
    _r(s,_GOLD,  x+19,y+11,8,5); _r(s,_GOLD_L,x+19,y+11,8,1)
    _r(s,_BLUE,  x+ 9,y+11,14,14)
    _r(s,_BLUE_D,x+10,y+12,12,12)
    _r(s,_SIL,   x+14,y+13, 4, 9); _r(s,_SIL_D,x+15,y+13,2,9)
    _r(s,_BELT,  x+ 9,y+25,14, 3); _r(s,_GOLD, x+14,y+25,4,3)
    _r(s,_GOLD_L,x+15,y+25, 2, 1)

def _legs_front(s, x, y, frame):
    Loff = 0 if frame == 0 else 2; Roff = 2 if frame == 0 else 0
    _r(s,_BLUE, x+10,y+28-Loff,5,3); _r(s,_BOOT,x+ 9,y+29-Loff,6,2); _r(s,_BLACK,x+ 9,y+31-Loff,6,1)
    _r(s,_BLUE, x+17,y+28-Roff,5,3); _r(s,_BOOT,x+17,y+29-Roff,6,2); _r(s,_BLACK,x+17,y+31-Roff,6,1)

def _player_down(s, x, y, frame):
    _r(s,_SIL,  x+24,y+10,3,14); _r(s,_SIL_D,x+24,y+10,1,14)
    _r(s,_GOLD_D,x+21,y+18,8,2); _r(s,_GOLD, x+24,y+20,3,5)
    _p(s,_BLUE_D,[(x+5,y+13),(x+9,y+13),(x+9,y+23),(x+7,y+27),(x+5,y+23)])
    _r(s,_SIL,  x+5,y+13,1,10)
    _body(s,x,y); _legs_front(s,x,y,frame); _helm(s,x,y)

def _player_up(s, x, y, frame):
    _r(s,_SIL,  x+7, y+11,3,14); _r(s,_SIL_D,x+8,y+11,1,14)
    _r(s,_GOLD_D,x+5,y+18,8,2);  _r(s,_GOLD, x+7,y+20,3,5)
    _p(s,_BLUE_D,[(x+23,y+13),(x+27,y+13),(x+27,y+23),(x+25,y+27),(x+23,y+23)])
    _r(s,_SIL,  x+27,y+13,1,10)
    _body(s,x,y); _r(s,_SIL,x+14,y+13,4,9); _r(s,_SIL_D,x+15,y+13,2,9)
    _legs_front(s,x,y,frame); _helm_back(s,x,y)

def _player_left_raw(s, x, y, frame):
    fl_x,bl_x = (x+9,x+16) if frame==0 else (x+16,x+9)
    fl_y,bl_y = y+29, y+27
    _r(s,_BLUE_D,bl_x,bl_y-3,4,3); _r(s,_BOOT,bl_x-1,bl_y,5,2); _r(s,_BLACK,bl_x-1,bl_y+2,5,1)
    _p(s,_BLUE_D,[(x+19,y+14),(x+23,y+14),(x+23,y+23),(x+21,y+26),(x+19,y+23)])
    _r(s,_SIL,x+22,y+14,1,9)
    _r(s,_GOLD_D,x+17,y+11,5,4); _r(s,_GOLD,x+9,y+11,7,5); _r(s,_GOLD_L,x+9,y+11,7,1)
    _r(s,_BLUE,x+10,y+11,12,14); _r(s,_BLUE_D,x+11,y+12,10,12)
    _r(s,_SIL,x+14,y+13,3,9); _r(s,_BELT,x+10,y+25,12,3); _r(s,_GOLD,x+14,y+25,4,3)
    _r(s,_GOLD,x+5,y+14,6,5); _r(s,_GOLD,x+4,y+19,5,7)
    _r(s,_SIL,x+1,y+20,9,2); _r(s,_SIL_D,x+1,y+20,9,1)
    _r(s,_GOLD_D,x+7,y+18,3,6); _r(s,_GOLD,x+8,y+19,5,4); _r(s,_GOLD_L,x+9,y+19,2,1)
    _r(s,_BLUE,fl_x,fl_y-3,5,3); _r(s,_BOOT,fl_x-1,fl_y,7,2); _r(s,_BLACK,fl_x-1,fl_y+2,7,1)
    _r(s,_GOLD,x+8,y+2,16,10); _r(s,_GOLD_L,x+8,y+2,16,2); _r(s,_GOLD_D,x+8,y+4,16,8)
    _r(s,_GOLD_D,x+7,y+5,3,6); _r(s,_BLACK,x+7,y+7,2,3); _r(s,_GOLD,x+21,y+3,5,8)
    _r(s,_GOLD_D,x+8,y+10,5,2); _r(s,_RED,x+14,y+0,2,3); _r(s,_PLUME,x+13,y+1,4,2)

def draw_player(surf, x, y, facing='down', walk_frame=0):
    ts = TILE_SIZE
    if facing in ('left', 'right'):
        tmp = pygame.Surface((ts, ts)); tmp.fill(_CKEY); tmp.set_colorkey(_CKEY)
        _player_left_raw(tmp, 0, 0, walk_frame)
        if facing == 'right':
            tmp = pygame.transform.flip(tmp, True, False); tmp.set_colorkey(_CKEY)
        surf.blit(tmp, (x, y))
    elif facing == 'up':
        _player_up(surf, x, y, walk_frame)
    else:
        _player_down(surf, x, y, walk_frame)

def draw_hp_bar(s, x, y, hp, max_hp):
    bw = TILE_SIZE - 4
    # 클램프 [0,1]: hp>max_hp(동기 과도기)에도 색 성분이 범위를 벗어나지 않게
    ratio = 0.0 if max_hp <= 0 else max(0.0, min(1.0, hp / max_hp))
    _r(s,(70,20,20),x+2,y+2,bw,4)
    if ratio > 0:
        _r(s,(200+int(55*(1-ratio)),int(210*ratio),40),x+2,y+2,max(1,int(bw*ratio)),4)

from entities.enemy_sprites import ENEMY_SPRITE_FNS as _SPRITE_FN, draw_generic
from entities.mob_sprites import MC_ENEMY_SPRITE_FNS as _MC_SPRITE_FN, mc_generic
from entities.enemy import ELITE_AFFIXES
from entities.player_renderer import draw_player_layered
from core.skill_effect import SkillEffect
from map.burning_stage import (generate_arena, spawn_wave,
                                BURNING_DURATION_MS, SPAWN_INTERVAL_MS,
                                MAX_LIVE_ENEMIES, BURNING_THEME,
                                ARENA_WIDTH, ARENA_HEIGHT, BORDER)


# ─────────────────────────────────────────────────────────────────────────────
# 윈도우 아이콘 (32×32 절차적 픽셀아트)
# ─────────────────────────────────────────────────────────────────────────────
def _make_icon():
    surf = pygame.Surface((32, 32))
    surf.fill((10, 10, 20))
    # 별 장식
    for pos in [(4,4),(27,3),(2,25),(29,27),(15,2)]:
        pygame.draw.rect(surf, (180,180,180), (pos[0], pos[1], 1, 1))
    # 투구
    _r(surf,(150,108,18),7,5,18,13); _r(surf,(235,185,60),7,5,18,12)
    _r(surf,(255,222,105),7,5,18,3); _r(surf,(150,108,18),7,8,18,10)
    _r(surf,(0,0,0),9,10,14,4); _r(surf,(150,108,18),9,10,14,1)
    _r(surf,(200,48,48),15,1,2,4); _r(surf,(230,80,80),14,2,4,2)
    # 검
    _r(surf,(178,183,202),13,21,6,9); _r(surf,(118,123,148),13,21,2,9)
    _r(surf,(235,185,60),10,26,12,2); _r(surf,(255,222,105),11,26,2,1)
    return surf


class _CoopTarget:
    """co-op 던전: 호스트가 클라 파티원을 적 AI 타겟으로 세우기 위한 경량 프록시.
    적 AI가 참조하는 위치·방어·회피만 갖고, 적이 가한 피해를 누적한다(→ 그 클라에
    'hit' 이벤트로 통보). 디버프(저주/슬로우/공포)는 MVP에선 흡수(무시)."""
    __slots__ = ('x', 'y', 'total_defense', 'total_evasion',
                 'cursed_ms', 'slowed_ms', 'feared_ms', 'dmg_taken')

    def __init__(self, rp):
        self.x = rp.x
        self.y = rp.y
        self.total_defense = int(getattr(rp, 'defense', 0))
        self.total_evasion = int(getattr(rp, 'evasion', 0))
        self.cursed_ms = 0
        self.slowed_ms = 0
        self.feared_ms = 0
        self.dmg_taken = 0

    def take_damage(self, amount):
        if amount and amount > 0:
            self.dmg_taken += int(amount)


# ═════════════════════════════════════════════════════════════════════════════
#  Game class
# ═════════════════════════════════════════════════════════════════════════════
class Game:
    def __init__(self):
        # 아이콘은 set_mode 전에 설정
        try:
            pygame.display.set_icon(_make_icon())
        except Exception:
            pass

        self._settings = load_settings()
        set_lang(self._settings.get('language', 'en'))
        flags = (pygame.FULLSCREEN | pygame.SCALED) if self._settings.get('fullscreen') else 0
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), flags)
        pygame.display.set_caption(os.environ.get("DD_PREVIEW_TITLE", "Dungeon Door"))

        self.clock    = pygame.time.Clock()
        self.input    = InputHandler()
        self.input.set_control_layout(self._settings.get('control_layout','classic'))
        self.hud      = HUD()
        self.animator = Animator()
        self.audio    = AudioManager()
        self.skills   = SkillManager()

        # 도파민 VFX 계층 (core/vfx.py) — 상태와 분리된 연출 오버레이
        from core.vfx import JuiceManager, LootFXManager
        self.juice    = JuiceManager(self)
        self.vfx_loot = LootFXManager(self.audio)

        # 오디오 볼륨 적용
        if self.audio.bgm:
            self.audio.bgm.set_volume(self._settings['bgm_vol'])
        self.audio.set_sfx_volume(self._settings['sfx_vol'])

        self._game_surf  = pygame.Surface((GAME_W, GAME_H))
        self._enemy_data = load_enemies()
        self._item_data  = load_items()
        self._load_sprites()

        self.messages = []
        self.floor    = 1
        self._theme   = get_theme(1)

        # 도전과제 (로컬 저장 + 스팀 자동 동기화)
        from core.achievements import AchievementManager
        self.achievements = AchievementManager(on_unlock=self._on_achievement_unlocked)
        # 리더보드 (로컬 최고기록 + 스팀 리더보드 동기화)
        # 업적이 이미 만든 Steam 인스턴스를 공유 — 중복 initialize()로 인한 offline 방지
        from core.leaderboards import LeaderboardManager
        self.leaderboards = LeaderboardManager(
            player_name='Hero', steam=getattr(self.achievements, '_steam', None))
        self._facing     = 'down'
        self._walk_frame = 0

        # 화면 흔들림
        self._shake_timer     = 0
        self._shake_intensity = 0
        self._shake_max       = 1

        # 동적 맵 이펙터
        self._distort_amp     = 0.0    # 사인파 화면 왜곡 진폭(px, 0=없음)
        self._conveyor_t      = 0.0    # 컨베이어 밀림 누적 타이머(ms)
        # 동적 위험(이동벽 게이트 / 주기 가시) 상태
        self._shift_walls: list = []   # [{'x','y','phase'}] — 이동벽 게이트/기둥
        self._spikes: list      = []   # [{'x','y','phase','armed'}] — 주기 가시
        self._shift_t         = 0.0    # 개폐/발동 공통 사이클 타이머(ms)
        self._shift_open_ms   = 0.0    # 압력판으로 전부 강제 개방 잔여시간
        # 마법사 DoT 장판 / 소환수 (런타임 전용, 층 이동 시 소멸)
        self._dot_zones: list = []     # [{'x','y','r','dps','ms','col','tick'}]
        self._summons:   list = []     # entities.summon.Summon 목록
        self._bombs:     list = []     # 투척 폭탄 [{'x','y','fuse','r'}]
        # 붕괴 추격 세트피스
        self._collapse_active = False
        self._collapse_t      = 0.0    # 붕괴 진행 타이머(ms)
        self._crumble: dict   = {}     # {(x,y): 무너지는 시각(ms)}
        self._collapse_reward = None   # 제단으로 예약된 탈출 보상(탈출 성공 시 지급)
        self._keys = 0                 # 현재 층에서 주운 금고 열쇠 수
        self._thrown_axe = None        # 도끼맨: 바닥에 던져진 도끼 {x,y} (밟아 회수)
        self._axe_throw_cd_ms = 0      # 회수 안 하고 재투척 시 10초 쿨
        self._ragnarok_ms = 0          # 도끼맨: 라그나로크(무적 돌진) 잔여 ms
        self._ragnarok_aura_t = 0.0    # 라그나로크 접촉 오라 데미지 틱 누적

        # 엔딩 크레딧 / 엔들리스(심연) 모드
        self._credits_scroll  = 0.0

        # 층 전환 페이드
        self._fade_alpha    = 0
        self._fade_dir      = 0   # 1=fade to black, -1=fade from black
        self._fade_speed    = 12
        self._fade_callback = None

        # 이동 슬라이딩 애니메이션 (지수 감쇠)
        self._move_anim_offset = [0.0, 0.0]

        # 공격 스프라이트 애니메이션
        # phase: 0=idle, 1=ready(백스윙), 2=strike(전진)
        self._atk_phase = 0
        self._atk_timer = 0

        # 공격 쿨다운 타이머 (ms) — 0 이하일 때만 공격 가능
        self._atk_cd_timer: float = 0.0

        # 액션 콤보 전투 상태
        self._atk_variant:     str   = 'slash1'  # 현재 공격 포즈 변형
        self._chain_step:      int   = 0         # 3단 콤보 단계 (0/1/2)
        self._chain_window_ms: float = 0.0       # 체인 유지 잔여 시간
        self._skill_link_hits = 0
        self._skill_link_ms = 0.0
        self._cancel_bonus_ms: float = 0.0       # 드라이브 캔슬 데미지 보너스 창
        self._cbm_primed_ms:   float = 0.0       # 석궁 마스터 회피 장전(다음 1타 확정 크리+기절)
        self._cbm_primed_stun: int   = 1200
        self._archer_deadeye_ms: float = 0.0     # 궁수 궁극기 "일발필중": 자동조준 + SP 소모 급감
        self._windmill_ms:     float = 0.0       # 궁수 궁극기 "화살 바람개비" 지속시간(30초)
        self._windmill_tick_ms: float = 0.0      # 다음 회전 사격 틱까지 남은 시간
        self._vortex = None                      # 마법사 궁극기 "마법의 소용돌이" 상태(dict) — None이면 비활성
        self._white_flash_ms:  float = 0.0       # 피니셔 임팩트 프레임

        # 스태미나 SP: 마지막 소모 후 지연을 두고 회복 (남발 억제)
        self._stamina_delay_ms: float = 0.0      # 회복 시작까지 대기
        self._last_exhaust_msg: int   = -9999    # 탈진 메시지 쿨다운
        self._infinite_sp_ms:  float  = 0.0      # >0이면 SP 무제한(전사 초인모드)
        self._breaker_cheap_sp_ms: float = 0.0   # >0이면 SP 소모 대폭 감소(전사 귀멸의 존재, 완전무료 아님)
        self._ult_active = None   # 발동 중 궁극기 {key,name,color,total,left} — 쿨타임은 종료 후 시작

        # ── 마을 시스템 (GameManager 역할: 던전 세션 통째 보존) ──────
        from core.town import TownScene
        from core.save_load import load_storage
        self._in_town          = False
        self._town: TownScene | None = None      # lazy 생성
        self._dungeon_session  = None            # {'dungeon','floor','px','py',...}
        self._storage, self._storage_cap = load_storage()  # 영구 창고 + 용량
        self._storage_cursor   = 0               # 창고 UI 커서
        self._storage_pane     = 0               # 0=소지품  1=창고
        self._enhance_mode     = 'stone'         # 'stone'(P키) | 'gold'(대장장이)

        # ── 퀘스트 (시민 의뢰) — 런 단위, 세이브에 포함 ──────────────
        from core.quests import fresh_states
        self._quests: dict = fresh_states()
        from core.coop_quests import fresh_states as _coop_fresh
        self._coop_quests: dict = _coop_fresh()  # 협동 퀘스트 — 계정 단위(세이브)
        self._dialog: dict | None = None         # 하단 대화창 상태
        self._max_floor_reached: int = 1         # 시민 등장·개방 판정용
        self._quest_clear_ms:   float = 0.0      # 클리어 연출 오버레이 타이머
        self._quest_clear_name: str   = ''
        self._quest_clear_font        = None     # lazy

        # 히트스톱 (타격 순간 게임 월드 잠깐 정지) / 피격 비네트
        self._hitstop_ms: float = 0.0
        self._hurt_flash_ms: float = 0.0

        # 처치 연쇄 (4초 윈도우)
        self._combo_count: int = 0
        self._combo_ms: float = 0.0
        self._combo_font = None  # 첫 렌더 시 lazy 생성
        # 열광(FEVER) — 무한 생존 콤보 천장 돌파 상태
        self._fever_active = False   # 20연쇄 돌입 시 발동, 연쇄 끊기면 해제
        self._fever_peak   = 0       # 이번 런 최고 연쇄(결과·공유용)
        self._fever_pulse  = 0.0     # HUD 열광 펄스(0~1, 사인 진동용 누적시간)

        # 펀치 줌 (크리티컬·보스킬 순간 화면 확대 임팩트)
        self._punch_zoom_ms:  float = 0.0
        self._punch_zoom_max: float = 1.0
        self._punch_zoom_amt: float = 0.0

        # 레벨업 골든 플래시
        self._gold_flash_ms: float = 0.0

        # 슬로모션 (보스 막타·층 클리어·잭팟) — world_dt에 배율 적용
        self._slowmo_ms:     float = 0.0
        self._slowmo_factor: float = 1.0

        # 오버킬 콜아웃 쿨다운 (배너 스팸 방지)
        self._last_overkill_t: int = -99999

        # 인벤토리 / 장비 화면 선택 인덱스
        self._inv_sel   = 0
        self._inv_cat   = 0   # 카테고리 탭: 0 전체 · 1 장비 · 2 소모품 · 3 채집품
        self._equip_sel = 0

        # 인벤토리 드래그 상태
        self._inv_drag_idx   = None   # 드래그 중인 슬롯 인덱스
        self._inv_drag_pos   = (0, 0) # 현재 마우스 위치
        self._inv_drag_start = (0, 0) # 드래그 시작 위치

        # 버리기 확인 대화상자
        self._inv_confirm_idx = None  # 버리기 확인 대기 중인 슬롯 인덱스

        # 장비 강화 창
        self._enhance_open   = False
        self._enhance_cursor = 0     # 선택 슬롯 인덱스 (0~5)
        self._enhance_result = None  # ('success'/'fail', time_ms, cursor_idx)

        # 몬스터 리스폰
        self._respawn_max      = 0      # 이 층의 일반 몬스터 최대 수
        self._respawn_timer_ms = 0      # 다음 리스폰까지 남은 시간
        self._RESPAWN_INTERVAL = 10000  # 리스폰 주기 (ms)

        # 던전 문 관문 (20층+, 비-보스 층): 층수 구간별로 다른 조건이 있어야 통과
        self._door_locked = False
        self._gate = None      # 활성 관문 상태 dict, 없으면 None

        # 스킬 레벨 / XP (skill_id 키)
        self._skill_levels: dict[str, int] = {sid: 1 for sid in ALL_SKILL_DEFS}
        self._skill_xp:     dict[str, int] = {sid: 0 for sid in ALL_SKILL_DEFS}
        self._skill_points: int = 0
        self._equipped_skills: dict[str, str] = DEFAULT_EQUIPPED.copy()

        # 스킬 인챈트 (power/haste/efficiency/arcane 레벨)
        self._skill_enchants: dict[str, dict] = {
            sid: {'power': 0, 'haste': 0, 'efficiency': 0, 'arcane': 0}
            for sid in ALL_SKILL_DEFS
        }
        self._enchant_dmg_mul: float = 1.0   # _use_skill 중 임시 적용

        # 오의 시스템
        self._arcane_window_ms:  int      = 0     # R키 오의 발동 가능 창
        self._arcane_last_skill: str|None = None  # 직전 사용 스킬 id

        # 스킬 도감 (K키)
        self._skillbook_open:           bool     = False
        self._skillbook_cursor:         int      = 0
        self._skillbook_equip_mode:     bool     = False
        self._skillbook_target_slot:    str|None = None   # pick_skill 모드: 변경할 슬롯
        self._skillbook_equip_skill_id: str|None = None   # pick_slot 모드: 장착할 스킬
        self._skillbook_equip_cursor:   int      = 0


        # 조합 스킬 해금 상태
        self._unlocked_combos: set = set()
        self._skill_books: set     = set()   # 스킬북 소지 여부 (레벨 달성 전)

        # 강화술 버프 상태
        self._fortify_effect: SkillEffect | None = None
        self._fortify_def_bonus: int   = 0
        self._fortify_atk_bonus: float = 0.0

        # 버닝 스테이지 상태
        self._burning_active      = False
        self._burning_timer_ms    = 0        # 남은 생존 시간
        self._burning_spawn_timer = 0        # 다음 파도까지 대기
        self._burning_wave        = 0        # 현재 파도 번호
        self._burning_floor       = 1        # 복귀용 원래 층
        self._burning_warned_10s  = False

        # 무한 생존 모드 상태 (Endless Survival)
        self._survival_active   = False
        self._survival_wave     = 0
        self._survival_spawn_ms = 0
        self._survival_elapsed  = 0.0     # 경과 시간(ms)
        self._survival_kills0   = 0       # 진입 시점 누적 킬(델타 계산용)
        self._survival_score    = 0
        self._survival_upgrades = []      # 획득한 업그레이드 id
        self._survival_next_up  = 0       # 다음 드래프트까지 필요한 킬 수
        self._surv_choices      = []      # 현재 드래프트 3장
        self._surv_cursor       = 0
        self._survival_final    = None    # 결과 화면용 스냅샷
        self._survival_new_best = False
        self._pending_survival  = False   # 캐릭터 생성 후 생존 모드로 진입할지
        self._survival_persist  = False   # 종료 시 생존 캐릭터 레벨 저장 여부
        self._survival_slot     = None    # 공유 캐릭터 역저장 대상 슬롯(무한 생존)
        self._survival_start_level = SURVIVAL_START_LEVEL  # 이번 런 시작 레벨
        self._survival_level_up = False   # 이번 런에서 최고 레벨 갱신 여부
        self._survival_stage    = 0       # 시간/단계 보상 스테이지(30초당 +1)
        self._survival_bonus    = 0       # 누적 점수(킬 배율 + 스테이지 보너스)
        self._surv_score_pulse  = 0.0     # 점수판 펄스(증가 시 1.0→0)
        self._surv_next_milestone = 1000  # 다음 점수 마일스톤 연출 임계값
        # ── 일일 챌린지(Daily Challenge) ──
        self._daily_active      = False   # 이번 런이 일일 챌린지인가
        self._daily_seed        = None    # 오늘의 결정론적 시드
        self._daily_mutator     = None    # 오늘의 변수(mutator) dict
        self._daily_id          = None    # 'YYYYMMDD'
        # ── 증강(Augment): 시작 + 강화마다 반복 선택, 빌드를 규정 ──
        self._aug_id            = None    # 최근 선택 증강 id (HUD 강조용)
        self._survival_augs     = []      # 획득한 증강 id 목록(중복=스택)
        self._aug_choices       = []      # 현재 드래프트 3장
        self._aug_cursor        = 0
        self._aug_size_scale    = 1.0     # 캐릭터 크기 배율(렌더)
        self._aug_cd_mul        = 1.0     # 스킬 쿨타임 배율
        self._aug_lifesteal     = 0.0     # 상시 흡혈 비율(0=없음)
        self._aug_skill_burst   = False   # 스킬 시전 시 8방향 추가 탄막
        self._aug_on_kill_explode = False # 처치 시 연쇄 폭발
        self._aug_frost_aura    = False   # 주변 적 상시 둔화
        self._aug_regen         = 0.0     # 초당 HP 재생량
        self._aug_regen_acc     = 0.0     # 재생 누적 타이머(ms)
        self._aug_exploding     = False   # 연쇄폭발 재진입 가드

        # 버닝 HUD 폰트 캐시 (매 프레임 생성 방지, 언어별 폰트)
        from core.fonts import load_font as _lf
        self._font_burning_big   = _lf(28, bold=True)
        self._font_burning_small = _lf(13)
        # 화염 테두리용 재사용 Surface
        self._edge_surf = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)

        # 일시정지
        self._pause_sel = 0

        # 신규 유저 온보딩: 상황별 튜토리얼 팁 (평생 1회, records에 seen 저장)
        self._tut_active = None      # 현재 표시 중인 팁 dict {key,title,body,ms} 또는 None
        self._tut_queue  = []        # 대기 중 팁 (동시 발동 시 순차 표시)

        # 기록 / 정복 일지 / 마스터 정산
        self._run_kills = 0
        self._records   = load_records()
        self._gold_mult = ng_plus_gold_mult(self._records)   # NG+ 영구 골드 배율
        self._title_badge = bool(self._records.get('active_title'))  # 칭호 뱃지 이펙트
        self._journal_return_state = 'playing'
        # 멀티플레이 스텁 (미래용 · 현재 비동작)
        self._net = NetworkManager()

        # 테스트 모드
        self._is_test_mode = False
        self._test_floor: int | None = None  # main.py 에서 세팅, 메뉴 버튼으로 진입

        # 세이브 슬롯(캐릭터 카드) — 레거시 세이브 1회 이관
        migrate_legacy_save()
        self._save_slot         = 1
        self._cards             = list_cards()
        self._save_data         = load_game(self._save_slot)
        self._menu_sel          = 0
        self._menu_page         = 'main'
        self._menu_settings_sel = 0
        self._menu_buttons      = []
        # 캐릭터 생성 화면 상태
        self._create_class      = 'warrior'   # 'warrior' | 'archer'
        self._create_name       = ''
        self._create_slot       = 1
        self._create_skin       = 0
        self._create_hair       = 0
        self._create_haircol    = 0
        # sel: 0=class 1=skin 2=hair 3=haircol 4=name 5=create
        self._create_sel        = 0
        self._CREATE_ROWS       = 6
        # 궁수 발사 연출
        self._shoot_ms          = 0.0
        self.state  = 'menu'
        self.player  = None
        self._pet    = None          # 활성 Pet 객체 (런타임)
        self._pet_sel = 0            # 펫 상태창 커서
        self._pet_trail = []         # 플레이어 경로(타일) — 펫이 밟고 따라감
        self._farm_menu_plot = None  # 농사 팝업 대상 밭칸
        self._farm_menu_idx = 0      # 농사 팝업 커서
        self._altar_idx = 0          # 고대 제단 메뉴 커서
        self._angler_idx = 0         # 낚시 노인 교환 메뉴 커서
        self._codex_tab = 0           # 생활 도감 탭: 0=물고기 1=작물 2=목장
        self._guide_level = 0         # 마을 안내인 메뉴: 0=대분류 목록, 1=소분류(팁) 목록
        self._guide_cat_idx = 0       # 대분류 커서
        self._guide_topic_idx = 0     # 소분류 커서
        self._rank_lb_idx = 0        # 랭킹: 현재 리더보드 탭
        self._rank_mode = 'global'   # 랭킹: 전세계/친구
        self._advance_idx = 0        # 전직 선택 커서
        self._advance_notified = False  # 전직 조건 충족 안내 1회
        self._fish = None            # 낚시 미니게임 상태
        self._ranch_menu_pen = None  # 목장 팝업 대상 우리
        self._ranch_menu_idx = 0     # 목장 팝업 커서
        self.dungeon = None
        self.camera  = None

        # 멀티플레이 세션 (None=싱글). P1: 마을 co-op(대칭 상태 브로드캐스트).
        self.net = None
        # 메뉴 → co-op 시작 흐름 상태
        self._prologue = None
        self._echo_hint_ms = 0
        self._echo_hint_cache_key = None
        self._echo_hint_path = ()
        self._memory_reward = None
        self._memory_reward_axeman = False
        self._pending_net    = None   # (role, transport) — 캐릭터 선택 후 부착 대기
        self._mp_ip          = '127.0.0.1'
        self._mp_status      = None   # 멀티 페이지 상태 문구(연결 중/실패)
        self._mp_connecting  = False
        self._mp_connect_result = None  # ('ok', tp) | ('err', msg) — 스레드가 채움
        self._mp_mode_banner = None   # 메인 카드 화면 배너: 'host' | 'join'
        self._mp_code        = None   # 호스트가 생성한 초대 코드(친구에게 공유)
        self._mp_forward     = None   # UPnP 포트포워딩 핸들(정리용)
        self._mp_upnp        = None   # UPnP 상태: 'wait'|'ok'|'lan'
        self._mp_join_open   = False  # 게임 중 '친구 참가' 코드 입력 오버레이
        self._mp_join_ingame = False  # 접속 완료 시 메뉴 대신 즉시 세션 부착
        # 던전 co-op (P3)
        self._coop_dungeon = False    # co-op 던전 탐험 중
        self._coop_seed    = None     # 현재 co-op 층 생성 시드(결정론적 공유)
        self._coop_diff    = None     # 난이도 배수 {'hp','atk'} — 싱글보다 강함
        self._coop_item_next = 0      # 드랍 아이템 net_id 카운터(호스트)
        self._coop_enemy_next = 0     # 동적 스폰 적 net_id 카운터(호스트, 무한 생존)
        self._coop_granting  = False  # 호스트 승인 획득 처리 중(_pickup 게이트 우회)
        # co-op 무한 생존(멀티플레이 증강)
        self._survival_coop  = False  # 이번 생존 런이 co-op인가
        self._surv_draft_open = False # 증강 드래프트로 시뮬레이션 일시정지 중(호스트)
        self._surv_draft_wait = set() # 아직 증강 미확정 pid 집합(호스트)
        self._surv_wait_partner = False  # 내 선택 끝, 파트너 대기 중(양쪽 표시용)
        self._surv_draft_timer_ms = 0.0  # co-op 드래프트 자동선택 카운트다운
        # 트릭 지형 (무한 생존)
        self._survival_layout = 'pillars'  # 이번 런 아레나 레이아웃
        self._lava_vents = []              # 용암 분출구 [{x,y,phase,t}]
        # 다운/부활/관전 (co-op 전용)
        self._downed       = False    # 내가 쓰러짐(부활 대기)
        self._downed_ms    = 0.0      # 블리드아웃 남은 시간(0이면 관전行)
        self._spectating   = False    # 사망 후 관전(다음 층에서 부활)
        self._revive_of    = {}       # pid → 내가 진행 중인 부활 누적 ms
        self._coop_time_acc = 0.0     # co-op 플레이시간 누적 버퍼(초 배치 기록용)
        # 마을 co-op 채팅
        self._chat_open    = False
        self._chat_text    = ''
        self._chat_seen    = 0        # net.chat_log 소비 인덱스
        self._chat_bubbles = {}       # pid → {'text','ms'} 머리 위 말풍선
        self._chat_feed    = []       # [[name, text, ms]] 하단 최근 로그

    # ─────────────── 멀티플레이 (P1: 마을 co-op) ──────────────────────
    def _net_local_state(self):
        """내 플레이어의 네트워크 상태 dict — Session provider로 사용."""
        from net import protocol as P
        p = self.player
        if p is None:
            return None
        pid = self.net.tp.local_id() if self.net is not None else 0
        status = 2 if self._spectating else (1 if self._downed else 0)
        return P.player_state(
            pid, p.x, p.y, self._facing, self._walk_frame,
            p.char_class, getattr(p, 'char_name', 'Hero'),
            getattr(p, 'appearance', None), p.hp, p.max_hp,
            floor=int(self.floor),
            defense=int(p.total_defense), evasion=int(p.total_evasion),
            status=status)

    def start_net_session(self, transport, mode='town'):
        """전송 계층을 받아 멀티플레이 세션을 시작한다.

        transport는 LoopbackTransport(테스트) 또는 SteamTransport(프로덕션).
        인터페이스가 같으므로 게임 코드는 어느 쪽이든 동일하게 동작한다.
        """
        from net import Session
        p = self.player
        self.net = Session(
            transport,
            char_class=(p.char_class if p else 'warrior'),
            name=(getattr(p, 'char_name', 'Hero') if p else 'Hero'),
            appearance=(getattr(p, 'appearance', None) if p else None),
            mode=mode,
            local_player_state=self._net_local_state,
            world_provider=self._net_world_state,       # 호스트: 밭·목장 상태
            apply_world=self._net_apply_world,          # 클라: 받은 월드 반영
            on_remote_action=self._net_apply_world_action,  # 호스트: 클라 액션 적용
            on_event=self._net_on_event,                # co-op 던전 입장 등
            world_interval=6,                           # 적 상태 ~10/s 브로드캐스트
        )
        self.net.start()
        return self.net

    # ── 던전 co-op (P3): 입장·난이도·시야 공유 ────────────────────────
    _COOP_HP_PER  = 0.6    # 인원 +1마다 적 체력 배수 가산
    _COOP_ATK_PER = 0.3    # 인원 +1마다 적 공격력 배수 가산
    _COOP_BOSS_HP  = 1.5   # 보스는 추가로 더 단단하게(멀티에서 더 어렵게)
    _COOP_BOSS_ATK = 1.25  # 보스는 추가로 더 아프게

    def _net_on_event(self, from_id, kind, data):
        if kind == 'coop_enter':
            # 호스트가 co-op 던전 입장을 알림 — 같은 시드/층/난이도로 생성
            self._coop_start(int(data.get('floor', 1)),
                             int(data.get('seed', 0)),
                             data.get('diff') or None)
        elif kind == 'hit':
            # 호스트: "네가 적에게 맞았다" — 이미 내 방어/회피 반영된 피해를 적용
            self._coop_take_hit(int(data.get('dmg', 0)))
        elif kind == 'grant':
            # 호스트가 승인한 아이템 획득
            self._coop_receive_grant(data)
        elif kind == 'walls':
            # 호스트가 부순 균열 벽 반영(맵 일관성)
            self._coop_break_walls(data.get('t', []))
        elif kind == 'reward':
            # 처치 보상 공유 — 골드·경험치를 내 플레이어에 적용
            self._coop_receive_reward(int(data.get('g', 0)), int(data.get('xp', 0)))
        elif kind == 'fx':
            # 파티원의 공격/스킬 이펙트 재생
            self._play_remote_fx(from_id, data)
        elif kind == 'revive':
            # 파티원이 나를 부활시킴
            self._revive_self()
        elif kind == 'coop_surv_enter':
            # 호스트가 co-op 무한 생존 입장을 알림 — 같은 시드/난이도로 아레나 생성
            self._coop_survival_start(int(data.get('seed', 0)),
                                      int(data.get('level', SURVIVAL_START_LEVEL)),
                                      data.get('diff') or None)
        elif kind == 'surv_draft':
            # 호스트: 팀 드래프트 개시 → 클라도 각자 증강 3장 열기
            self._open_survival_augment()
        elif kind == 'surv_pick_done' and self.net is not None and self.net.is_host:
            # 호스트: 클라가 증강 선택 완료
            self._coop_survival_pick_done(from_id)
        elif kind == 'surv_resume':
            # 호스트: 전원 선택 완료 → 재개(클라 대기 해제)
            self._surv_wait_partner = False
            self._surv_draft_open = False
        elif kind == 'surv_hud':
            # 클라: 팀 점수/웨이브/스테이지 HUD 갱신(호스트 권위)
            self._survival_score = int(data.get('s', self._survival_score))
            self._survival_wave  = int(data.get('w', self._survival_wave))
            self._survival_stage = int(data.get('st', self._survival_stage))
        elif kind == 'surv_over':
            # 호스트: 팀 전멸 → 결과 화면
            self._survival_final = data.get('f') or self._survival_final
            self._survival_active = False
            self.state = 'survival_over'

    _FX_DIR = {'right': (1, 0), 'left': (-1, 0), 'down': (0, 1), 'up': (0, -1)}

    def _play_remote_fx(self, pid, data):
        """파티원의 공격/스킬 이펙트 재생 — 원격 아바타 공격 포즈 + 스윙/볼트 VFX."""
        if self.net is None:
            return
        rp = self.net.remote_players.get(pid)
        if rp is None:
            return
        x = int(data.get('x', rp.x)); y = int(data.get('y', rp.y))
        f = data.get('f', 'down')
        variant = data.get('v', 'slash1'); cls = data.get('c', 'warrior')
        rp.atk_ms = 260.0; rp.atk_facing = f          # 원격 공격 포즈
        if variant in ('shoot', 'cast'):              # 원거리 → 볼트
            dx, dy = self._FX_DIR.get(f, (0, 1))
            col = (120, 220, 140) if cls == 'archer' else (156, 132, 255)
            self.animator.add(BoltAnim(x, y, x + dx * 5, y + dy * 5, col))
        else:                                          # 근접 → 검/도끼 스윙
            self.animator.add(AttackSwingAnim(x, y, f, hit=True))

    def _coop_receive_reward(self, gold, xp):
        """클라: 공유된 처치 보상(골드·경험치)을 내 플레이어에 적용 + 레벨업 처리."""
        if self.player is None:
            return
        if gold > 0:
            self.player.gold += gold
            self.animator.add(GoldPopAnim(self.player.x, self.player.y, gold))
        if xp > 0 and self.player.gain_xp(xp):
            self._skill_points += 3
            self._ach_check_level()
            self.messages.append((t('levelup', self.player.level), 'good'))
            self.messages.append((t('sp_gained', self._skill_points), 'info'))
            self.animator.add(BannerAnim(f"LEVEL UP!  Lv.{self.player.level}",
                                         (255, 226, 110), y=104, size=30))
            self.animator.particles.emit_levelup(self.player.x, self.player.y)
            self.juice.levelup()
            self.audio.play('levelup_big')
            # 레벨업으로 콤보 해금(호스트와 동일 조건)
            for cid, cdef in COMBO_SKILL_DEFS.items():
                slv_req = cdef.get('skill_level_req', 1)
                if (cid in self._skill_books and cid not in self._unlocked_combos
                        and self.player.level >= cdef['level_req']
                        and all(self._skill_levels.get(self._equipped_skills.get(k, ''), 1) >= slv_req
                                for k in cid)):
                    self._unlocked_combos.add(cid)
                    _nm = combo_def(cid, self.player.char_class)['name']
                    self.messages.append((t('combo_unlock', _nm), 'good'))

    def _coop_take_hit(self, dmg):
        """클라: 호스트가 알린 피격을 내 플레이어에 적용 + 연출."""
        if dmg <= 0 or self.player is None or not self.player.is_alive():
            return
        self.player.take_damage(dmg)
        self.animator.add(HitFlashAnim(self.player.x, self.player.y, dmg, (255, 50, 50)))
        self.audio.play('player_hit')
        ratio = dmg / max(1, self.player.max_hp)
        self._start_shake(min(8, 2 + int(ratio * 20)), 200)
        self._hurt_flash_ms = 260

    def _coop_party_size(self):
        return 1 + (len(self.net.remote_players) if self.net else 0)

    # ── 다운 / 부활 / 관전 (co-op 전용) ───────────────────────────────
    _DOWN_MS      = 45000.0   # 다운 후 관전까지 블리드아웃 시간
    _REVIVE_MS    = 2400.0    # 파티원 인접 부활 채널 시간
    _REVIVE_FRAC  = 0.40      # 부활 시 회복 HP 비율

    def _enter_downed(self):
        """co-op: HP 0 → 다운. 이동/공격 불가, 파티원 부활 대기."""
        self._downed = True
        self._downed_ms = self._DOWN_MS
        self.player.hp = 0
        self.audio.play('player_hit')
        self._start_shake(7, 260)
        self.messages.append((t('coop_downed_self'), 'warn'))
        self.animator.add(BannerAnim(t('coop_downed_banner'), (255, 90, 90),
                                     y=120, size=28, duration_ms=1400))
        if self.net is not None:
            self.net.broadcast_local_state()   # 다운 상태 즉시 전파

    def _enter_spectating(self):
        """다운 시간 만료 → 사망(관전). 다음 층 진입 시 부활."""
        self._downed = False
        self._downed_ms = 0.0
        self._spectating = True
        self.messages.append((t('coop_spectate'), 'warn'))
        self.animator.add(BannerAnim(t('coop_spectate_banner'), (180, 180, 200),
                                     y=120, size=26, duration_ms=1600))
        if self.net is not None:
            self.net.broadcast_local_state()

    def _revive_self(self):
        """파티원이 나를 부활시킴 — HP 일부 회복 + 복귀."""
        was = self._downed or self._spectating
        self._downed = False
        self._downed_ms = 0.0
        self._spectating = False
        if self.player is not None:
            self.player.hp = max(1, int(self.player.max_hp * self._REVIVE_FRAC))
        if was:
            self.audio.play('levelup')
            self.animator.add(BannerAnim(t('coop_revived'), (140, 255, 170),
                                         y=120, size=28, duration_ms=1400))
            self.animator.particles.emit_levelup(self.player.x, self.player.y)
            self._hurt_flash_ms = 0
        if self.net is not None:
            self.net.broadcast_local_state()

    def _coop_downed_tick(self, dt):
        """매 프레임: 내 다운 전환/타이머 + 파티원 부활 진행 + 파티 전멸 판정."""
        if self.net is None or not self._coop_dungeon or self._in_town:
            return
        # 0) 내 HP 0 → 다운 전환(클라 포함 — 호스트 적 루프에 의존하지 않음).
        #    불사조(전설) 보유 시 생존 런에서 1회 사망 무효.
        if (self.player is not None and not self.player.is_alive()
                and not self._downed and not self._spectating):
            if self._survival_coop and getattr(self, '_aug_phoenix', 0) > 0:
                self._survival_phoenix_revive()
            else:
                self._enter_downed()
        # 1) 내가 다운이면 블리드아웃 카운트다운
        if self._downed:
            self._downed_ms -= dt
            if self._downed_ms <= 0:
                self._enter_spectating()
        # 2) 내가 살아있으면, 인접한 '다운' 파티원을 부활시킨다(근접 자동 채널)
        if not self._downed and not self._spectating and self.player is not None:
            for pid, rp in list(self.net.remote_players.items()):
                if rp.status == 1 and max(abs(rp.x - self.player.x),
                                          abs(rp.y - self.player.y)) <= 1:
                    acc = self._revive_of.get(pid, 0.0) + dt
                    if acc >= self._REVIVE_MS:
                        self._revive_of.pop(pid, None)
                        rp.revive_prog = 0.0
                        self.net.send_event_to(pid, 'revive', {})
                        self._on_revive_done()
                    else:
                        self._revive_of[pid] = acc
                        rp.revive_prog = min(1.0, acc / self._REVIVE_MS)
                else:
                    if pid in self._revive_of:
                        self._revive_of.pop(pid, None)
                        rp.revive_prog = 0.0
        else:
            self._revive_of.clear()
        # 3) 파티 전멸 판정 — 아무도 살아있지 않으면 게임오버
        self._coop_wipe_check()

    def _on_revive_done(self):
        """내가 파티원 하나를 부활시킴 — 업적/퀘스트 크레딧."""
        self.audio.play('tier_up')
        self.messages.append((t('coop_revive_done'), 'good'))
        self._ach_unlock('ACH_REVIVE')
        self._ach_stat('revives')
        self._coop_quest_on_revive()

    def _coop_wipe_check(self):
        """전멸(파티 전원 다운/관전) 시 게임오버. 각 피어가 독립 판정(상태 브로드캐스트 기반)."""
        if not (self._downed or self._spectating):
            return   # 나는 살아있음 → 전멸 아님
        for rp in self.net.remote_players.values():
            if rp.status == 0:
                return   # 살아있는 파티원 존재
        # 아무도 살아있지 않음 → 파티 전멸
        self._downed = False
        self._spectating = False
        if self._survival_coop:
            # co-op 무한 생존: 던전 사망 처리 대신 생존 결과 화면
            if self.net.is_host:
                self._coop_end_survival()
            else:
                self._survival_active = False
                self.state = 'survival_over'   # 호스트 surv_over가 최종본 갱신
            return
        self._records = update_records(self.floor, self._run_kills, self.player.gold)
        delete_save(self._save_slot)
        self.audio.play('death')
        self.messages.append((t('coop_wipe'), 'warn'))
        self.state = 'dead'

    def _coop_input_locked(self):
        """다운/관전 중이거나 co-op 증강 드래프트로 파트너 대기 중이면 입력 차단.
        (이미 선택을 마친 플레이어가 정지된 아레나에서 홀로 움직이지 않게)"""
        return (self._downed or self._spectating
                or (self._survival_coop and self._surv_wait_partner))

    def _reset_downed_state(self):
        """새 런/이어하기 시 다운·부활 상태 초기화 (스테일 이월 방지)."""
        self._downed = False
        self._downed_ms = 0.0
        self._spectating = False
        self._revive_of.clear()

    def _coop_time_track(self, dt):
        """co-op 세션 플레이시간 누적 — 15초 배치로 stat 기록(파일쓰기 절감)."""
        if self.net is None or self._is_test_mode:
            return
        self._coop_time_acc += dt
        if self._coop_time_acc >= 15000.0:
            secs = int(self._coop_time_acc // 1000)
            self._coop_time_acc -= secs * 1000.0
            self._ach_stat('coop_secs', secs)

    def _coop_begin_dungeon(self):
        """호스트: 파티 최저 층 + 공유 시드 + 난이도로 co-op 던전 시작."""
        import random as _r
        floors = [int(self.floor)]
        for rp in self.net.remote_players.values():
            if rp.floor:
                floors.append(int(rp.floor))
        target = max(1, min(floors))
        seed = _r.randrange(1, 2 ** 31)
        n = self._coop_party_size()
        diff = {'hp': round(1 + self._COOP_HP_PER * (n - 1), 2),
                'atk': round(1 + self._COOP_ATK_PER * (n - 1), 2)}
        self.net.send_event('coop_enter', {'floor': target, 'seed': seed, 'diff': diff})
        self._coop_start(target, seed, diff)

    def _coop_descend(self):
        """호스트: co-op 다음 층 하강 — 새 시드로 파티 전원 동시 생성."""
        import random as _r
        self.audio.play('stairs')
        nxt = int(self.floor) + 1
        seed = _r.randrange(1, 2 ** 31)
        n = self._coop_party_size()
        diff = {'hp': round(1 + self._COOP_HP_PER * (n - 1), 2),
                'atk': round(1 + self._COOP_ATK_PER * (n - 1), 2)}
        self.net.send_event('coop_enter', {'floor': nxt, 'seed': seed, 'diff': diff})
        self._coop_start(nxt, seed, diff)

    def _coop_start(self, floor, seed, diff):
        """양쪽 공통: co-op 던전 상태 설정 후 결정론적으로 층 생성."""
        self._coop_dungeon = True
        self._coop_seed    = seed
        self._coop_diff    = diff
        self.floor         = floor
        self._in_town      = False
        self._saved_camera = None
        # 다운/관전 파티원은 다음 층 진입 시 부활 (안전망)
        if self._downed or self._spectating:
            self._revive_self()
        self._revive_of.clear()
        self._coop_quest_on_floor(floor)   # 동반 하강 협동 퀘스트 추적
        self.messages.append((t('coop_enter_msg', floor), 'good'))
        self._load_floor()

    def _apply_coop_difficulty(self, dungeon):
        """co-op 난이도: 적 체력·공격력을 배수로 강화 (싱글보다 어렵게)."""
        d = self._coop_diff
        if not d:
            return
        hp_m = float(d.get('hp', 1.0))
        atk_m = float(d.get('atk', 1.0))
        for e in dungeon.enemies:
            mh, ma = hp_m, atk_m
            if getattr(e, 'is_boss', False):   # 보스는 추가 배수로 더 강하게
                mh *= self._COOP_BOSS_HP
                ma *= self._COOP_BOSS_ATK
            e.max_hp = max(1, int(round(e.max_hp * mh)))
            e.hp     = e.max_hp
            e.attack = max(1, int(round(e.attack * ma)))

    # ── co-op 무한 생존(멀티플레이 증강) ─────────────────────────────
    def _coop_scale_wave(self, enemies):
        """호스트: 동적 웨이브 적에 co-op 난이도 + net_id 부여."""
        d = self._coop_diff or {}
        hp_m = float(d.get('hp', 1.0)); atk_m = float(d.get('atk', 1.0))
        for e in enemies:
            mh, ma = hp_m, atk_m
            if getattr(e, 'is_boss', False):
                mh *= self._COOP_BOSS_HP; ma *= self._COOP_BOSS_ATK
            e.max_hp = max(1, int(round(e.max_hp * mh))); e.hp = e.max_hp
            e.attack = max(1, int(round(e.attack * ma)))
            e.net_id = self._coop_enemy_next
            self._coop_enemy_next += 1

    def _coop_begin_survival(self):
        """호스트: co-op 무한 생존 개시 — 공유 시드/난이도로 양쪽 아레나 진입.
        테스트용: DD_SURV_LEVEL 환경변수로 시작 레벨 상향(기본 SURVIVAL_START_LEVEL)."""
        import random as _r
        seed = _r.randrange(1, 2 ** 31)
        n = self._coop_party_size()
        diff = {'hp': round(1 + self._COOP_HP_PER * (n - 1), 2),
                'atk': round(1 + self._COOP_ATK_PER * (n - 1), 2)}
        try:
            env_lvl = int(os.environ.get('DD_SURV_LEVEL', SURVIVAL_START_LEVEL))
        except (TypeError, ValueError):
            env_lvl = SURVIVAL_START_LEVEL
        level = max(SURVIVAL_START_LEVEL, min(99, env_lvl))
        self.net.send_event('coop_surv_enter',
                            {'seed': seed, 'level': level, 'diff': diff})
        self._coop_survival_start(seed, level, diff)

    def _coop_survival_start(self, seed, level, diff):
        """양쪽 공통: co-op 무한 생존 런 셋업(결정론적 아레나)."""
        self._coop_dungeon = True
        self._coop_diff = diff
        self._coop_enemy_next = 0
        if self._downed or self._spectating:
            self._revive_self()
        self._revive_of.clear()
        # co-op 플래그로 _begin_survival_run이 co-op 경로를 타게 한다
        self._begin_survival_run(self._char_class, self._char_name,
                                 getattr(self, '_char_appearance', None),
                                 start_level=level, persist=False, coop=True, seed=seed)

    def _coop_open_draft(self):
        """호스트: 팀 공유 증강 드래프트 개시 — 시뮬레이션 정지 + 전원 각자 선택."""
        if self._surv_draft_open:
            return
        self._surv_draft_open = True
        wait = {self.net.tp.local_id()}
        wait |= set(self.net.remote_players.keys())
        self._surv_draft_wait = wait
        self.net.send_event('surv_draft')       # 클라: 각자 드래프트 열기
        self._open_survival_augment()            # 호스트: 자기 3장

    def _coop_survival_pick_done(self, pid):
        """호스트: pid가 증강 선택 완료 — 전원 완료 시 재개."""
        self._surv_draft_wait.discard(pid)
        if not self._surv_draft_wait:
            self._coop_close_draft()
        else:
            self._surv_wait_partner = True       # 호스트도 파트너 대기 표시

    def _coop_close_draft(self):
        """호스트: 전원 선택 완료 → 시뮬레이션 재개."""
        self._surv_draft_open = False
        self._surv_wait_partner = False
        self._surv_draft_wait = set()
        self.net.send_event('surv_resume')

    def _coop_surv_broadcast_hud(self):
        """호스트: 팀 점수/웨이브/스테이지를 클라 HUD로 주기 전송."""
        self.net.send_event('surv_hud', {
            's': int(self._survival_score), 'w': self._survival_wave,
            'st': self._survival_stage,
        })

    def _coop_end_survival(self):
        """호스트: 팀 전멸 → 생존 종료를 양쪽에 알림."""
        self._end_survival()
        self.net.send_event('surv_over', {'f': self._survival_final})

    def _handle_coop_mode_choice_action(self, action):
        """호스트: co-op 입장 모드 선택(협동 던전 / 무한 생존)."""
        ty = action['type']
        if ty == 'move' and action.get('dx'):
            self._coop_choice_sel = (self._coop_choice_sel + action['dx']) % 2
            self.audio.play('menu_select')
        elif ty in ('confirm', 'attack', 'interact'):
            self.state = 'playing'
            if self._coop_choice_sel == 0:
                self._coop_begin_dungeon()
            else:
                self._coop_begin_survival()

    def _render_coop_mode_choice(self):
        """co-op 입장 모드 선택 오버레이(호스트)."""
        s = self.screen
        overlay = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        overlay.fill((6, 8, 14, 232))
        s.blit(overlay, (GAME_X, GAME_Y))
        cx = GAME_X + GAME_W // 2
        title = self.hud.font_lg.render(t('coop_mode_title'), True, (235, 220, 150))
        s.blit(title, (cx - title.get_width() // 2, GAME_Y + 90))
        opts = [('coop_mode_dungeon', (150, 200, 250)),
                ('coop_mode_survival', (255, 170, 90))]
        cw, ch, gap = 250, 130, 24
        ox = cx - (cw * 2 + gap) // 2
        oy = GAME_Y + 170
        for i, (key, col) in enumerate(opts):
            bx = ox + i * (cw + gap)
            sel = i == self._coop_choice_sel
            bg = (30, 30, 42) if sel else (16, 18, 26)
            pygame.draw.rect(s, bg, (bx, oy, cw, ch), border_radius=12)
            pygame.draw.rect(s, col, (bx, oy, cw, ch), 3 if sel else 1, border_radius=12)
            nm = self.hud.font_md.render(t(key), True, col)
            s.blit(nm, (bx + (cw - nm.get_width()) // 2, oy + 30))
            for j, line in enumerate(self._wrap_text(t(key + '_d'), self.hud.font_sm, cw - 28)):
                ls = self.hud.font_sm.render(line, True, (205, 212, 224))
                s.blit(ls, (bx + 14, oy + 66 + j * 18))
        hint = self.hud.font_sm.render(t('coop_mode_hint'), True, (160, 175, 195))
        s.blit(hint, (cx - hint.get_width() // 2, oy + ch + 26))

    def _coop_pick_target(self, enemy):
        """적이 노릴 '살아있는' 파티원 선택(가장 가까운 대상).
        반환: ('local', None) | ('remote', rp) | None(살아있는 대상 없음=전멸 임박)."""
        cands = []   # (kind, x, y, rp)
        if (self.player.is_alive() and not self._downed and not self._spectating):
            cands.append(('local', self.player.x, self.player.y, None))
        for rp in self.net.remote_players.values():
            if getattr(rp, 'status', 0) == 0:   # 0=정상(살아있음)
                cands.append(('remote', rp.x, rp.y, rp))
        if not cands:
            return None
        kind, x, y, rp = min(
            cands, key=lambda c: abs(enemy.x - c[1]) + abs(enemy.y - c[2]))
        return ('local', None) if kind == 'local' else ('remote', rp)

    def _coop_reveal(self):
        """시야 공유: 원격 파티원 위치 주변도 밝힌다(미니맵 포함)."""
        if (self.net is None or self._is_test_mode or self._in_town
                or self.dungeon is None):
            return
        for rp in self.net.remote_players.values():
            if self.dungeon.in_bounds(rp.x, rp.y):
                self.dungeon.update_visibility(rp.x, rp.y)

    # ── 공유 월드(밭 등) 동기화 훅 ────────────────────────────────────
    def _coop_is_client(self):
        return (self.net is not None and not self.net.is_host
                and self._coop_dungeon and not self._in_town)

    def _net_world_state(self):
        """호스트: 현재 공유 월드 상태 dict. 마을=밭/목장, co-op던전=적 상태."""
        if self._in_town and self._town is not None:
            return {'farm': self._town.farm, 'ranch': self._town.ranch}
        if self._coop_dungeon and self.dungeon is not None:
            # 적 상태(권위): [net_id, x, y, hp, key, max_hp] — 살아있는 적만.
            # key/max_hp를 함께 보내 클라가 모르는 적(동적 웨이브)을 생성할 수 있게 한다.
            en = [[e.net_id, e.x, e.y, e.hp, e.key, e.max_hp]
                  for e in self.dungeon.enemies
                  if getattr(e, 'net_id', None) is not None and e.is_alive()]
            # 바닥 아이템(권위): 킬 시점 랜덤 생성 → 전송 필요. net_id 지연 부여
            for it in self.dungeon.items:
                if getattr(it, 'net_id', None) is None:
                    it.net_id = self._coop_item_next
                    self._coop_item_next += 1
            items = [[it.net_id, it.x, it.y, it.key, it.enhance_level]
                     for it in self.dungeon.items]
            return {'en': en, 'it': items}
        return None

    def _net_apply_world(self, state):
        """클라: 호스트가 보낸 공유 월드 상태를 반영(렌더용, 권위는 호스트)."""
        farm = state.get('farm')
        if isinstance(farm, list) and self._town is not None:
            self._town.farm = farm
        ranch = state.get('ranch')
        if isinstance(ranch, list) and self._town is not None:
            self._town.ranch = ranch
        en = state.get('en')
        if en is not None and self.dungeon is not None:
            self._net_apply_enemies(en)
        it = state.get('it')
        if it is not None and self.dungeon is not None:
            self._net_apply_items(it)

    def _wrap_client_enemy_damage(self, enemy):
        """클라 전용: 적 take_damage를 가로채 로컬 HP를 바꾸지 않고 호스트에
        피해 인텐트만 보낸다. 모든 공격 경로가 자동으로 인텐트를 태운다."""
        nid = getattr(enemy, 'net_id', None)
        net = self.net

        def _td(amount):
            if net is not None and nid is not None and amount and amount > 0:
                net.send_world_action({'kind': 'dmg', 'id': nid, 'dmg': int(amount)})
            # HP는 호스트 스냅샷이 권위 — 로컬에서 변경하지 않음
        enemy.take_damage = _td

    def _net_apply_dmg(self, action):
        """호스트: 클라가 보낸 피해를 권위 적용(사망 시 처치 처리·전리품)."""
        if self.dungeon is None:
            return
        nid = action.get('id')
        dmg = int(action.get('dmg', 0))
        if dmg <= 0:
            return
        e = next((x for x in self.dungeon.enemies
                  if getattr(x, 'net_id', None) == nid), None)
        if e is not None and e.is_alive():
            self._hurt_enemy(e, dmg)   # 호스트 권위: 피해+사망 라우팅

    def _net_apply_items(self, it_list):
        """클라: 호스트 권위 바닥 아이템을 로컬에 반영(렌더·획득 감지용)."""
        from entities.item import Item
        have = {getattr(it, 'net_id', None): it for it in self.dungeon.items}
        seen = set()
        for nid, x, y, key, enh in it_list:
            seen.add(nid)
            o = have.get(nid)
            if o is not None:
                o.x, o.y = x, y
                continue
            data = self._item_data.get(key)
            if not data:
                continue
            d = dict(data); d['key'] = key; d['enhance_level'] = enh
            o = Item(x, y, d); o.net_id = nid
            self.dungeon.items.append(o)
        for it in list(self.dungeon.items):
            nid = getattr(it, 'net_id', None)
            if nid is not None and nid not in seen:
                self.dungeon.remove_item(it)

    def _net_apply_bomb(self, action):
        """호스트: 클라가 던진 폭탄을 권위 시뮬(도화선 후 벽 파괴·피해)."""
        if self.dungeon is None:
            return
        x, y = action.get('x'), action.get('y')
        if x is None or y is None:
            return
        r = int(action.get('r', self._BOMB_RADIUS))
        self._bombs.append({'x': int(x), 'y': int(y),
                            'fuse': float(self._BOMB_FUSE), 'r': r})

    def _coop_break_walls(self, tiles):
        """클라: 호스트가 알린 균열 벽 파괴를 로컬 타일에 반영(맵 일관성)."""
        if self.dungeon is None:
            return
        for pos in tiles:
            wx, wy = pos[0], pos[1]
            if not self.dungeon.in_bounds(wx, wy):
                continue
            tl = self.dungeon.tiles[wy][wx]
            nt = Tile.floor()
            nt.explored = True
            nt.visible = tl.visible
            self.dungeon.tiles[wy][wx] = nt
            self.animator.particles.emit_death(wx, wy, (120, 110, 96))
        if not self._is_test_mode:
            self._reveal_player()

    def _net_apply_pick(self, peer_id, item_id):
        """호스트: 클라의 획득 요청 — 아이템 있으면 바닥에서 제거하고 그 클라에 지급."""
        if self.dungeon is None or item_id is None:
            return
        it = next((x for x in self.dungeon.items
                   if getattr(x, 'net_id', None) == item_id), None)
        if it is None:
            return   # 이미 누군가 주웠음(중복 방지)
        self.dungeon.remove_item(it)
        self.net.send_event_to(peer_id, 'grant',
                               {'id': getattr(it, 'net_id', None),
                                'k': it.key, 'e': it.enhance_level,
                                'd': it.durability})

    def _coop_receive_grant(self, data):
        """클라: 호스트가 승인한 아이템을 실제로 획득(획득 로직 로컬 실행)."""
        from entities.item import Item
        key = data.get('k')
        if key is None or key not in self._item_data:
            return
        d = dict(self._item_data[key]); d['key'] = key
        d['enhance_level'] = data.get('e', 0)
        if data.get('d') is not None:
            d['durability'] = data.get('d')
        # 로컬 바닥에 남아있는 동일 아이템 즉시 제거(브로드캐스트 전 시각 중복 방지)
        gid = data.get('id')
        if gid is not None:
            for gi in [x for x in self.dungeon.items
                       if getattr(x, 'net_id', None) == gid]:
                self.dungeon.remove_item(gi)
        it = Item(self.player.x, self.player.y, d)
        self._coop_granting = True
        try:
            self._pickup(it)   # 인벤 추가/열쇠·강화석·콤보 효과 — 소유자에 적용
        finally:
            self._coop_granting = False

    def _net_apply_enemies(self, en):
        """클라: 호스트 권위 적 상태를 로컬 적에 반영. 없는 적은 처치된 것으로 제거.
        모르는 net_id + key가 오면 새 적을 생성(무한 생존의 동적 웨이브 지원)."""
        by_id = {e.net_id: e for e in self.dungeon.enemies
                 if getattr(e, 'net_id', None) is not None}
        seen = set()
        for row in en:
            # 하위호환: [nid,x,y,hp] 또는 [nid,x,y,hp,key,max_hp]
            nid, x, y, hp = row[0], row[1], row[2], row[3]
            key = row[4] if len(row) > 4 else None
            mhp = row[5] if len(row) > 5 else hp
            seen.add(nid)
            e = by_id.get(nid)
            if e is None:
                # 호스트에만 있던 새 적(동적 스폰) → 클라에 생성
                e = self._net_spawn_enemy(nid, x, y, key, hp, mhp)
                if e is None:
                    continue
            e.x, e.y = x, y          # 위치 스냅(그리드) — 부드러움은 추후
            e.anim_ox = e.anim_oy = 0
            e.hp = hp
        # 스냅샷에 없는(=호스트에서 죽은) 적 제거 + 사망 연출
        for e in list(self.dungeon.enemies):
            nid = getattr(e, 'net_id', None)
            if nid is not None and nid not in seen and e.is_alive():
                self.animator.particles.emit_death(e.x, e.y, e.color)
                if e in self.dungeon.enemies:
                    self.dungeon.enemies.remove(e)

    def _net_spawn_enemy(self, nid, x, y, key, hp, mhp):
        """클라: 호스트가 알려온 새 적을 로컬 생성(무한 생존 동적 웨이브)."""
        if not key or self.dungeon is None:
            return None
        data = self._enemy_data.get(key)
        if not data:
            return None
        from entities.enemy import Enemy
        d = dict(data); d['key'] = key
        try:
            e = Enemy(x, y, d)
        except Exception:
            return None
        e.net_id = nid
        e.max_hp = max(1, int(mhp)); e.hp = max(1, int(hp))
        e.aware_range = 999; e.chase_range = 999
        self.dungeon.enemies.append(e)
        if self.net is not None and not self.net.is_host:
            self._wrap_client_enemy_damage(e)   # 클라: 피해는 호스트에 인텐트로
        return e

    def _net_apply_world_action(self, peer_id, action):
        """호스트: 클라의 월드 변경 액션 적용(밭/목장 상태, 또는 co-op 던전 피해)."""
        kind = action.get('kind')
        if kind == 'dmg':
            self._net_apply_dmg(action)   # co-op 던전(마을 아님)
            return
        if kind == 'pick':
            self._net_apply_pick(peer_id, action.get('id'))
            return
        if kind == 'bomb':
            self._net_apply_bomb(action)
            return
        if self._town is None:
            return
        if kind == 'farm':
            self._net_apply_farm(action)
        elif kind == 'ranch':
            self._net_apply_ranch(action)

    def _net_apply_farm(self, action):
        farm = self._town.farm
        idx = action.get('plot')
        if not isinstance(idx, int) or not (0 <= idx < len(farm)):
            return
        act = action.get('act')
        plot = farm[idx]
        if act == 'plant':
            from core.town import FARM_GROW_MAX
            plot['crop'] = action.get('crop')
            plot['watered'] = False
            plot['stage'] = FARM_GROW_MAX if self._is_test_mode else 0
        elif act == 'water':
            plot['watered'] = True
        elif act in ('harvest', 'uproot'):
            plot['crop'] = None
            plot['stage'] = 0
            plot['watered'] = False
        farm[idx] = plot
        self._records['farm'] = farm

    def _net_apply_ranch(self, action):
        ranch = self._town.ranch
        idx = action.get('pen')
        if not isinstance(idx, int) or not (0 <= idx < len(ranch)):
            return
        act = action.get('act')
        pen = ranch[idx]
        if act == 'buy':
            from core.town import RANCH_FEED_MAX
            pen['animal'] = action.get('animal')
            pen['fed'] = False
            pen['stage'] = RANCH_FEED_MAX if self._is_test_mode else 0
        elif act == 'feed':
            from core.town import RANCH_FEED_MAX
            pen['fed'] = True
            if self._is_test_mode:
                pen['stage'] = RANCH_FEED_MAX
        elif act == 'collect':
            pen['fed'] = False
            pen['stage'] = 0          # 가축은 남고 재생산 위해 먹이 필요
        elif act == 'sell':
            pen['animal'] = None
            pen['fed'] = False
            pen['stage'] = 0
        ranch[idx] = pen
        self._records['ranch'] = ranch

    # ── 마을 co-op 채팅 ───────────────────────────────────────────────
    _CHAT_BUBBLE_MS = 4500
    _CHAT_FEED_MS   = 6500

    def _handle_chat_key(self, key, uni):
        if key == pygame.K_RETURN:
            text = self._chat_text.strip()
            if text and self.net is not None:
                self.net.send_chat(text[:80])
            self._chat_open = False
            self._chat_text = ''
        elif key == pygame.K_ESCAPE:
            self._chat_open = False
            self._chat_text = ''
        elif key == pygame.K_BACKSPACE:
            self._chat_text = self._chat_text[:-1]
        elif uni and uni.isprintable() and len(self._chat_text) < 80:
            self._chat_text += uni

    def _pump_chat(self):
        """net.chat_log의 새 메시지를 말풍선 + 하단 피드로 반영."""
        if self.net is None:
            return
        log = self.net.chat_log
        while self._chat_seen < len(log):
            sender_id, text = log[self._chat_seen]
            self._chat_seen += 1
            name = self._chat_sender_name(sender_id)
            self._chat_bubbles[sender_id] = {'text': text, 'ms': self._CHAT_BUBBLE_MS}
            self._chat_feed.append([name, text, self._CHAT_FEED_MS])
        if len(self._chat_feed) > 5:
            self._chat_feed = self._chat_feed[-5:]

    def _chat_sender_name(self, sender_id):
        if self.net is not None and sender_id == self.net.tp.local_id():
            return getattr(self.player, 'char_name', '나')
        rp = self.net.remote_players.get(sender_id) if self.net else None
        return rp.char_name if rp is not None else '?'

    def _update_chat_timers(self, dt):
        for pid in list(self._chat_bubbles):
            self._chat_bubbles[pid]['ms'] -= dt
            if self._chat_bubbles[pid]['ms'] <= 0:
                del self._chat_bubbles[pid]
        for row in self._chat_feed:
            row[2] -= dt
        self._chat_feed = [r for r in self._chat_feed if r[2] > 0]

    def _draw_chat_bubbles(self, cx, cy, my_px, my_py):
        """머리 위 말풍선 — 내 플레이어(my_px,my_py) + 원격 플레이어."""
        if not self._chat_bubbles or self.net is None:
            return
        me = self.net.tp.local_id()
        for pid, b in self._chat_bubbles.items():
            if pid == me:
                ax, ay = my_px, my_py
            else:
                rp = self.net.remote_players.get(pid)
                if rp is None:
                    continue
                ax = int(round(rp.render_px - cx * TILE_SIZE))
                ay = int(round(rp.render_py - cy * TILE_SIZE))
            self._draw_bubble(ax + TILE_SIZE // 2, ay - 8, b['text'], b['ms'])

    def _draw_bubble(self, cx_px, top_y, text, ms):
        font = self.hud.font_sm
        surf = font.render(text, True, (30, 30, 40))
        pad = 6
        w = surf.get_width() + pad * 2
        h = surf.get_height() + pad
        alpha = 255 if ms > 700 else max(0, int(255 * ms / 700))
        bx = cx_px - w // 2
        by = top_y - h - 4
        bub = pygame.Surface((w, h + 5), pygame.SRCALPHA)
        pygame.draw.rect(bub, (245, 245, 250, alpha), (0, 0, w, h), border_radius=6)
        pygame.draw.polygon(bub, (245, 245, 250, alpha),
                            [(w // 2 - 5, h - 1), (w // 2 + 5, h - 1), (w // 2, h + 4)])
        surf.set_alpha(alpha)
        bub.blit(surf, (pad, pad // 2))
        self._game_surf.blit(bub, (bx, by))

    def _draw_ult_active(self):
        """발동 중 궁극기 — 상단 중앙에 이름 + 남은 시간 + 감소 바."""
        u = self._ult_active
        col = tuple(u.get('color', (255, 220, 90)))
        left_s = max(0.0, u['left'] / 1000.0)
        frac = max(0.0, min(1.0, u['left'] / u['total']))
        name = u.get('name', '')
        label = f"{name}   {left_s:0.1f}s"
        f = self.hud.font_md
        ts = f.render(label, True, col)
        bw = max(180, ts.get_width() + 28)
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + 40
        panel = pygame.Surface((bw, 34), pygame.SRCALPHA)
        panel.fill((12, 12, 22, 210))
        self.screen.blit(panel, (bx, by))
        pygame.draw.rect(self.screen, col, (bx, by, bw, 34), 2, border_radius=6)
        self.screen.blit(ts, (bx + (bw - ts.get_width()) // 2, by + 3))
        # 남은 시간 바
        pygame.draw.rect(self.screen, (30, 30, 44), (bx + 6, by + 27, bw - 12, 4), border_radius=2)
        pygame.draw.rect(self.screen, col, (bx + 6, by + 27, int((bw - 12) * frac), 4), border_radius=2)

    def _draw_downed_overlay(self):
        """co-op 다운/관전 오버레이 — 화면 틴트 + 상태 + 부활 안내."""
        tint = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        if self._spectating:
            tint.fill((14, 16, 30, 150))
        else:
            # 다운: 붉은 비네트 + 잔여 시간 비례로 진해짐
            frac = 1.0 - max(0.0, min(1.0, self._downed_ms / self._DOWN_MS))
            tint.fill((70, 8, 8, int(70 + 90 * frac)))
        self.screen.blit(tint, (GAME_X, GAME_Y))
        fbig = self.hud.font_lg if hasattr(self.hud, 'font_lg') else self.hud.font_md
        cx = GAME_X + GAME_W // 2
        cy = GAME_Y + GAME_H // 2
        if self._downed:
            title = fbig.render(t('coop_downed_title'), True, (255, 120, 120))
            secs = max(0, int(self._downed_ms / 1000) + 1)
            sub = self.hud.font_md.render(t('coop_downed_hint', secs), True, (255, 210, 210))
        else:
            title = fbig.render(t('coop_spectate_title'), True, (200, 205, 225))
            sub = self.hud.font_md.render(t('coop_spectate_hint'), True, (185, 190, 210))
        self.screen.blit(title, (cx - title.get_width() // 2, cy - 40))
        self.screen.blit(sub, (cx - sub.get_width() // 2, cy + 6))
        bw, bh = 470, 104
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
        panel.fill((10, 14, 28, 236))
        self.screen.blit(panel, (bx, by))
        pygame.draw.rect(self.screen, (88, 148, 230), (bx, by, bw, bh), 2, border_radius=6)
        font = self.hud.font_md
        title = font.render(t('mp_join_prompt'), True, (200, 224, 255))
        self.screen.blit(title, (bx + 16, by + 12))
        ib = pygame.Rect(bx + 16, by + 42, bw - 32, 30)
        pygame.draw.rect(self.screen, (6, 10, 20), ib, border_radius=4)
        pygame.draw.rect(self.screen, (70, 104, 160), ib, 1, border_radius=4)
        caret = '_' if (pygame.time.get_ticks() // 400) % 2 == 0 else ' '
        val = font.render(self._mp_ip + caret, True, (255, 226, 120))
        self.screen.blit(val, (ib.left + 8, ib.centery - val.get_height() // 2))
        hint = self.hud.font_sm.render(t('menu_mp_ip_hint') + "   (Enter · ESC)",
                                       True, (120, 140, 175))
        self.screen.blit(hint, (bx + 16, by + bh - 22))

    def _draw_chat_overlay(self):
        """하단 최근 채팅 피드 + (입력 중) 입력줄. self.screen에 직접 그린다."""
        if self.net is None or not (self._in_town or self._coop_dungeon):
            return
        font = self.hud.font_sm
        base_y = GAME_Y + GAME_H - 24
        # 최근 피드 (입력줄 위로 쌓기)
        y = base_y - (28 if self._chat_open else 0)
        for name, text, ms in reversed(self._chat_feed):
            a = 255 if ms > 900 else max(0, int(255 * ms / 900))
            line = font.render(f"{name}: {text}", True, (225, 230, 245))
            line.set_alpha(a)
            shadow = font.render(f"{name}: {text}", True, (0, 0, 0))
            shadow.set_alpha(a)
            self.screen.blit(shadow, (GAME_X + 13, y + 1))
            self.screen.blit(line, (GAME_X + 12, y))
            y -= 20
        # 입력줄
        if self._chat_open:
            bar = pygame.Surface((GAME_W, 26), pygame.SRCALPHA)
            bar.fill((10, 12, 24, 210))
            self.screen.blit(bar, (GAME_X, base_y - 2))
            caret = '_' if (pygame.time.get_ticks() // 400) % 2 == 0 else ' '
            prompt = font.render(f"{t('chat_prompt')}: {self._chat_text}{caret}",
                                 True, (200, 224, 255))
            self.screen.blit(prompt, (GAME_X + 12, base_y + 3))
        elif not self._chat_feed:
            hint = font.render(t('chat_hint'), True, (120, 130, 155))
            self.screen.blit(hint, (GAME_X + 12, base_y + 3))

    def stop_net_session(self):
        if self.net is not None:
            try:
                self.net.tp.close()
            except Exception:
                pass
            self.net = None
        self._close_upnp_forward()   # 포트포워딩 매핑 제거

    # ------------------------------------------------------------------ #
    @staticmethod
    def _scale_fit(surf: pygame.Surface, size: int) -> pygame.Surface:
        """종횡비를 유지하며 size×size 캔버스에 letterbox 배치."""
        sw, sh = surf.get_size()
        ratio  = min(size / sw, size / sh)
        nw, nh = max(1, int(sw * ratio)), max(1, int(sh * ratio))
        scaled  = pygame.transform.scale(surf, (nw, nh))
        canvas  = pygame.Surface((size, size), pygame.SRCALPHA)
        canvas.blit(scaled, ((size - nw) // 2, (size - nh) // 2))
        return canvas

    def _load_sprites(self):
        """assets/sprites/*.png 로드. 없으면 빈 딕셔너리."""
        self._sprites: dict[str, pygame.Surface] = {}
        _root   = sys._MEIPASS if (getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')) \
                  else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
        spr_dir = os.path.join(_root, 'assets', 'sprites')

        # 종횡비 유지 letterbox: 영웅 + 공격 스프라이트
        fit_names = [
            'hero', 'hero_right', 'hero_left', 'hero_down',
            'hero_up', 'hero_back', 'hero_hurt',
            'hero_attack_ready_left',  'hero_attack_end_left',
            'hero_attack_ready_right', 'hero_attack_end_right',
            'hero_attack_ready_up',    'hero_attack_end_up',
            'hero_attack_ready_down',  'hero_attack_end_down',
        ]
        for name in fit_names:
            path = os.path.join(spr_dir, f'{name}.png')
            if os.path.exists(path):
                try:
                    surf = pygame.image.load(path).convert_alpha()
                    self._sprites[name] = self._scale_fit(surf, TILE_SIZE)
                except Exception:
                    pass

        # 적 스프라이트: 단순 스케일
        enemy_names = [
            'enemy_rat', 'enemy_goblin', 'enemy_skeleton',
            'enemy_orc', 'enemy_troll',
            'boss_dark_knight', 'boss_lich',
        ]
        for name in enemy_names:
            path = os.path.join(spr_dir, f'{name}.png')
            if os.path.exists(path):
                try:
                    surf = pygame.image.load(path).convert_alpha()
                    self._sprites[name] = pygame.transform.scale(surf, (TILE_SIZE, TILE_SIZE))
                except Exception:
                    pass

    # ── 적 key → 스프라이트 key 매핑 ─────────────────────────────────
    _ENEMY_SPRITE_KEY = {
        'rat':         'enemy_rat',
        'goblin':      'enemy_goblin',
        'skeleton':    'enemy_skeleton',
        'orc':         'enemy_orc',
        'troll':       'enemy_troll',
        'dark_knight': 'boss_dark_knight',
        'lich':        'boss_lich',
    }

    # ------------------------------------------------------------------ #
    def run(self):
        while True:
            dt = self.clock.tick(FPS)
            # 히트스톱: 타격 순간 월드(애니메이션·적)만 잠깐 정지
            if self._hitstop_ms > 0:
                self._hitstop_ms = max(0.0, self._hitstop_ms - dt)
                world_dt = 0
            elif self._slowmo_ms > 0:
                # 슬로모션: 월드만 느려지고 입력·연출 타이머는 실시간
                self._slowmo_ms = max(0.0, self._slowmo_ms - dt)
                world_dt = dt * self._slowmo_factor
            else:
                world_dt = dt
            if self._hurt_flash_ms > 0:
                self._hurt_flash_ms = max(0.0, self._hurt_flash_ms - dt)
            if self._punch_zoom_ms > 0:
                self._punch_zoom_ms = max(0.0, self._punch_zoom_ms - dt)
            if self._gold_flash_ms > 0:
                self._gold_flash_ms = max(0.0, self._gold_flash_ms - dt)
            if self._white_flash_ms > 0:
                self._white_flash_ms = max(0.0, self._white_flash_ms - dt)
            if self._quest_clear_ms > 0:
                self._quest_clear_ms = max(0.0, self._quest_clear_ms - dt)
            if self._cancel_bonus_ms > 0:
                self._cancel_bonus_ms = max(0.0, self._cancel_bonus_ms - dt)
            if self._cbm_primed_ms > 0:
                self._cbm_primed_ms = max(0.0, self._cbm_primed_ms - dt)
            if self._archer_deadeye_ms > 0:
                self._archer_deadeye_ms = max(0.0, self._archer_deadeye_ms - dt)
            if self._chain_window_ms > 0:
                self._chain_window_ms = max(0.0, self._chain_window_ms - dt)
                if self._chain_window_ms == 0:
                    self._chain_step = 0
            if self._skill_link_ms > 0:
                self._skill_link_ms = max(0.0, self._skill_link_ms - dt)
                if self._skill_link_ms == 0:
                    self._skill_link_hits = 0
            # co-op 증강 드래프트 자동선택 — 방치 시 랜덤 확정(파트너 대기 방지)
            if (self._survival_coop and self.state == 'survival_augment'
                    and self._surv_draft_timer_ms > 0):
                self._surv_draft_timer_ms = max(0.0, self._surv_draft_timer_ms - dt)
                if self._surv_draft_timer_ms == 0:
                    self._auto_pick_augment()
            # 드라이브 게이지 회복 (1칸 / 2.5초)
            if self.state == 'playing' and self.player:
                self.player.drive = min(self.player.drive_max,
                                        self.player.drive + dt * 0.0004)
                # 지속형 궁극기: 남은 시간 감소 → 종료 시점에 비로소 쿨타임 시작
                if self._ult_active is not None:
                    self._ult_active['left'] -= dt
                    if self._ult_active['left'] <= 0:
                        self.skills.trigger(self._ult_active['key'])
                        self._ult_active = None
                if self._breaker_cheap_sp_ms > 0:
                    self._breaker_cheap_sp_ms = max(0.0, self._breaker_cheap_sp_ms - dt)
                # 무한 SP(전사 초인모드): 지속 동안 SP 항상 가득 → 스킬 난사
                if self._infinite_sp_ms > 0:
                    self._infinite_sp_ms = max(0.0, self._infinite_sp_ms - dt)
                    self.player.stamina = self.player.stamina_max
                # 메인 던전은 적중으로 SP를 얻고, 전투에서 벗어나면 천천히 회복.
                # 무한 생존과 프롤로그의 기존 자원 순환과 밸런스는 유지한다.
                elif self._stamina_delay_ms > 0:
                    self._stamina_delay_ms = max(0.0, self._stamina_delay_ms - dt)
                elif self._legacy_sp_policy() or self._atk_cd_timer <= 0:
                    self.player.stamina = min(
                        self.player.stamina_max,
                        self.player.stamina + dt * (0.022 if self._legacy_sp_policy() else 0.016))
                # 궁수 궁극기 "화살 바람개비": 30초간 주기적으로 회전 사격
                if self._windmill_ms > 0:
                    self._windmill_ms = max(0.0, self._windmill_ms - dt)
                    self._windmill_tick_ms -= dt
                    if self._windmill_tick_ms <= 0:
                        self._windmill_tick_ms = 650.0
                        self._windmill_tick()
                # 마법사 궁극기 "마법의 소용돌이": 30초간 흡입 + 종료 시 폭발 방출
                if self._vortex is not None:
                    self._vortex['x'], self._vortex['y'] = self.player.x, self.player.y
                    self._vortex['ms'] -= dt
                    self._vortex['tick_ms'] -= dt
                    if self._vortex['tick_ms'] <= 0:
                        self._vortex['tick_ms'] = 450.0
                        self._vortex_tick()
                    if self._vortex['ms'] <= 0:
                        self._vortex_release()
                        self._vortex = None
                # 던전 문 관문 "생존의 방": 타이머 감소
                if (self._gate is not None and self._gate['type'] == 'survival'
                        and self._door_locked):
                    self._gate['ms'] -= dt
                    if self._gate['ms'] <= 0:
                        self._gate['ms'] = 0
                        self._check_gate_cleared()
                # 다이나믹 BGM: 상황에 맞는 지표를 전투 긴장도(0~1)로 환산해 레이어 크로스페이드
                if self.audio.bgm:
                    boss = getattr(self.dungeon, 'boss', None)
                    if self._in_town:
                        self.audio.bgm.set_intensity(0.0)
                    elif (self.dungeon.is_boss_floor and boss is not None and boss.is_alive()):
                        # 보스전: 체력이 낮을수록 발악 레이어가 스며든다
                        hp_frac = boss.hp / max(1, boss.max_hp)
                        self.audio.bgm.set_intensity(max(0.0, min(1.0, 1.0 - hp_frac)))
                    elif self.dungeon and self.dungeon.enemies:
                        nearby = sum(1 for e in self.dungeon.enemies
                                    if e.is_alive() and not e.is_prop
                                    and max(abs(e.x - self.player.x),
                                           abs(e.y - self.player.y)) <= 8)
                        self.audio.bgm.set_intensity(min(1.0, nearby / 4))
                    else:
                        self.audio.bgm.set_intensity(0.0)
                    self.audio.bgm.update(dt)
            self._update_fade(dt)
            self._update_shake(dt)
            if self.camera:
                self.camera.update(dt)          # 동적 지진(카메라 노이즈)
            if self.state == 'credits':
                self._update_credits(dt)
            self._update_move_anim(dt)
            if not self._is_fading:
                self._handle_events(dt)
            self.animator.update(world_dt)
            if self.state == 'playing' and self.player:
                self.vfx_loot.update(world_dt, self)   # 히트스톱 시 함께 정지
            self._update_atk_anim(dt)
            # 공격 쿨다운 감소
            if self._atk_cd_timer > 0:
                self._atk_cd_timer = max(0.0, self._atk_cd_timer - dt)
            # 플레이어 이동속도 → InputHandler 동기화
            if self.player:
                self.input.set_move_speed(self.player.total_move_speed)
            if self.state == 'playing':
                self._echo_hint_ms = max(0, self._echo_hint_ms - dt)
                self.skills.update(dt)
                self._update_fortify(dt)
                if self._arcane_window_ms > 0:
                    self._arcane_window_ms = max(0, self._arcane_window_ms - dt)
                    if self._arcane_window_ms == 0:
                        self._arcane_last_skill = None
                if self._burning_active:
                    self._update_burning(dt)
                elif self._survival_active:
                    _surv_paused = self._survival_coop and self._surv_draft_open
                    if not _surv_paused:
                        if self._survival_coop:
                            # co-op: 호스트만 시뮬(웨이브·점수)
                            if self.net is not None and self.net.is_host:
                                self._update_survival(dt)
                                self._surv_hud_tick = getattr(self, '_surv_hud_tick', 0) + 1
                                if self._surv_hud_tick % 10 == 0:
                                    self._coop_surv_broadcast_hud()
                            else:
                                # 클라: 내 증강 상시효과만(시뮬은 호스트)
                                self._apply_survival_aug_effects(dt)
                        else:
                            self._update_survival(dt)
                        self._update_lava(dt)   # 용암 분출구(솔로·양쪽 공통)
            if self.state == 'playing':
                if self.player:
                    self.player.tick_debuffs(dt)
                    if self.player.char_class == 'archer':
                        self._update_auto_volley(world_dt)
                    if self._pet:                       # 펫: 경로 갱신 → 추종 + 능력
                        self._update_pet_trail()
                        self._pet.update(world_dt, self)
                    if not self._in_town:
                        self._update_conveyor(world_dt)
                        self._update_hazards(world_dt)
                        self._tut_check_context()       # 던전 상황별 튜토리얼 팁
                    else:
                        self._tut_check_town_context()  # 마을/생활 콘텐츠 튜토리얼 팁
                    self._update_tutorial(dt)       # 팁 표시 시간/큐 갱신
                    # 방어구 파손 경고 소비 (Player.take_damage가 기록)
                    for _broken in self.player.just_broken:
                        self.messages.append((t('armor_broken', _broken.name), 'bad'))
                        self.animator.add(CalloutAnim(self.player.x, self.player.y,
                                                      '!', (255, 90, 60)))
                        self.audio.play('break')
                        self._start_shake(4, 220)
                    self.player.just_broken.clear()
                if self._combo_ms > 0:
                    self._combo_ms = max(0.0, self._combo_ms - world_dt)
                    if self._combo_ms == 0:
                        self._combo_count = 0
                        self._end_fever()
                if self._fever_active:
                    self._fever_pulse += world_dt / 1000.0
                # co-op 생존: 클라는 적을 시뮬 안 함(호스트 스냅샷 권위), 드래프트 중엔 정지
                _skip_enemies = False
                if self._survival_coop and self.net is not None:
                    if not self.net.is_host or self._surv_draft_open:
                        _skip_enemies = True
                if not _skip_enemies:
                    self._update_enemies(world_dt)
                if self._axe_throw_cd_ms > 0:
                    self._axe_throw_cd_ms = max(0, self._axe_throw_cd_ms - world_dt)
                if self._ragnarok_ms > 0:
                    self._ragnarok_ms = max(0, self._ragnarok_ms - world_dt)
                    if not self._in_town:
                        self._update_ragnarok_aura(world_dt)
                if not self._in_town:
                    self._update_dots(world_dt)      # 점화 DoT + 화염 장판
                    self._update_summons(world_dt)   # 소환수
                    self._update_bombs(world_dt)     # 투척 폭탄
                    self._update_collapse(world_dt)  # 붕괴 추격
                if self._in_town and self._town:
                    self._town.update(dt, self.player.x, self.player.y)
                # 멀티플레이: 마을·co-op던전에서 상태 브로드캐스트 + 원격 동기화
                if self.net is not None and (self._in_town or self._coop_dungeon):
                    self.net.tick(dt)
                    self._pump_chat()
                    self._update_chat_timers(dt)
                    if self._coop_dungeon and not self._in_town:
                        self._coop_reveal()   # 시야 공유(원격 파티원 주변)
                        self._coop_downed_tick(dt)  # 다운/부활/전멸 판정
                    self._coop_time_track(dt)   # 파티 플레이시간 업적
                    if os.environ.get('DD_MP_DEBUG'):
                        self._mp_dbg = getattr(self, '_mp_dbg', 0) + 1
                        if self._mp_dbg % 60 == 0:
                            print(f"[MP] REMOTES={len(self.net.remote_players)} "
                                  f"peers={self.net.tp.peers()}", flush=True)
            elif self.state == 'fishing':
                self._update_fishing(dt)
            if self._prologue is not None:
                prologue.tick(self, dt)
            if self._mp_connecting:
                self._mp_poll_connect()
            self.leaderboards.pump()   # Steam 리더보드 콜백 디스패치
            self._update_bgm()
            self._render()

    # ─────────────── 화면 흔들림 ──────────────────────────────────────
    def _start_shake(self, intensity=4, duration_ms=250):
        self._shake_intensity = intensity
        self._shake_timer     = duration_ms
        self._shake_max       = duration_ms

    # ─────────────── 펀치 줌 (임팩트 순간 화면 확대) ──────────────────
    def _start_punch_zoom(self, amount=0.045, duration_ms=110):
        if duration_ms > self._punch_zoom_ms:
            self._punch_zoom_ms  = duration_ms
            self._punch_zoom_max = duration_ms
            self._punch_zoom_amt = amount

    # ─────────────── 처치 연쇄 티어 ──────────────────────────────────
    # (진입 콤보 수, 콜아웃, 색상) — 내림차순
    _COMBO_TIERS = (
        (20, 'GODLIKE!!',    (255, 105, 255)),
        (15, 'UNSTOPPABLE!', (195,  80, 255)),
        (10, 'DOMINATING!',  (255,  70,  60)),
        (5,  'RAMPAGE!',     (255, 150,  35)),
    )

    @classmethod
    def _combo_tier(cls, n):
        for th, name, color in cls._COMBO_TIERS:
            if n >= th:
                return (th, name, color)
        return None

    def _update_shake(self, dt):
        self._shake_timer = max(0, self._shake_timer - dt)

    _ATK_READY_MS  = 90    # 백스윙 유지 시간
    _ATK_STRIKE_MS = 140   # 전진 타격 유지 시간

    def _update_atk_anim(self, dt):
        if self._atk_timer <= 0:
            return
        self._atk_timer -= dt
        if self._atk_timer <= 0:
            if self._atk_phase == 1:
                self._atk_phase = 2
                self._atk_timer = self._ATK_STRIKE_MS
            else:
                self._atk_phase = 0

    def _trigger_atk_anim(self):
        self._atk_phase = 1
        self._atk_timer = self._ATK_READY_MS
        self._subclass_atk_fx()
        self._broadcast_attack_fx()

    def _subclass_atk_fx(self):
        """전직 기본공격 시그니처 — 전직색 슬래시/볼트 (근접=슬래시, 원거리=볼트).
        쌍검사/쌍궁수는 2연타 연출."""
        p = self.player
        sub = getattr(p, 'subclass', None) if p else None
        if not sub:
            return
        from entities.avatar import SUBCLASS_AURA
        col = SUBCLASS_AURA.get(sub)
        if not col:
            return
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        if sub in ('crossbow_master', 'twin_bow', 'speed_mage'):   # 원거리
            self.animator.add(BoltAnim(p.x, p.y, p.x + dx * 4, p.y + dy * 4, col))
            if sub == 'twin_bow':
                self.animator.add(BoltAnim(p.x, p.y, p.x + dx * 3, p.y + dy * 3, col))
        else:                                                       # 근접
            self.animator.add(SlashAnim(p.x, p.y, p.x + dx, p.y + dy, col))
            if sub == 'dual_blade':
                self.animator.add(SlashAnim(p.x, p.y, p.x + dx, p.y + dy, col))

    def _broadcast_attack_fx(self):
        """멀티: 내 공격/스킬 순간을 이펙트 큐로 브로드캐스트(파티원이 재생)."""
        if self.net is None or not (self._in_town or self._coop_dungeon):
            return
        p = self.player
        if p is None:
            return
        self.net.send_event('fx', {'x': p.x, 'y': p.y, 'f': self._facing,
                                   'v': self._atk_variant, 'c': p.char_class})

    def _update_move_anim(self, dt):
        if self._move_anim_offset[0] == 0.0 and self._move_anim_offset[1] == 0.0:
            return
        # 0.975: 연속 이동 간격(220ms) 안에 잔여 오프셋이 거의 소멸 —
        # 이동이 끌리는 느낌 없이 또렷하게 끊긴다
        factor = 0.975 ** dt
        self._move_anim_offset[0] *= factor
        self._move_anim_offset[1] *= factor
        if abs(self._move_anim_offset[0]) < 0.5:
            self._move_anim_offset[0] = 0.0
        if abs(self._move_anim_offset[1]) < 0.5:
            self._move_anim_offset[1] = 0.0

    @property
    def _shake_offset(self):
        if self._shake_timer <= 0:
            return (0, 0)
        mag = max(0, int(self._shake_intensity * self._shake_timer / self._shake_max))
        return (random.randint(-mag, mag), random.randint(-mag, mag)) if mag > 0 else (0, 0)

    # ─────────────── 동적 맵 이펙터 ──────────────────────────────────
    def _apply_map_fx(self):
        """현재 층 테마의 동적 이펙트를 카메라/렌더러에 설정."""
        fx = {} if self._in_town else theme_fx(self.floor)
        quake = fx.get('quake', 0.0)
        if self.camera:
            self.camera.set_ambient_shake(quake)
            if quake > 0:                       # 층 진입 순간 강한 여진
                self.camera.trigger_earthquake(quake * 4, 900)
        self._distort_amp = fx.get('distort', 0.0)
        self._conveyor_t = 0.0
        # 이 층의 이동벽·주기 가시 수집
        self._shift_walls = []
        self._spikes = []
        self._shift_t = 0.0
        self._shift_open_ms = 0.0
        self._dot_zones = []            # 층 이동 시 장판/소환수/폭탄 소멸
        self._summons = []
        self._bombs = []
        self._vortex = None             # 층 이동 시 소용돌이도 소멸
        self._secret_found = False      # 이 층 비밀방 발견 연출 1회 플래그
        self._collapse_active = False   # 층 이동 시 붕괴 상태 해제
        self._collapse_t = 0.0
        self._crumble = {}
        self._collapse_reward = None    # 탈출 못하면 제단 보상은 소멸
        self._keys = 0                  # 열쇠는 층 단위(다음 층에서 초기화)
        self._thrown_axe = None         # 던져진 도끼는 층 이동 시 회수(소멸)
        self._axe_throw_cd_ms = 0
        self._ragnarok_ms = 0
        if not self._in_town and self.dungeon:
            for yy, row in enumerate(self.dungeon.tiles):
                for xx, tl in enumerate(row):
                    if tl.tile_type == TileType.SHIFT_WALL:
                        self._shift_walls.append({'x': xx, 'y': yy, 'phase': tl.phase})
                    elif tl.tile_type == TileType.SPIKE_TRAP:
                        self._spikes.append({'x': xx, 'y': yy, 'phase': tl.phase,
                                             'armed': False})

    _CONVEYOR_PUSH_MS = 150     # 컨베이어 밀림 주기(ms) — 빠르고 강하게

    # 이동벽: 닫힘 시간이 길고(개방 40%) 경고가 짧아 타이밍이 빡빡하다
    _SHIFT_PERIOD_MS = 1900     # 개폐 한 주기(ms)
    _SHIFT_OPEN_FRAC = 0.40     # 주기 중 열려 있는 비율(나머지는 닫힘)
    _SHIFT_WARN_MS   = 300      # 닫히기 직전 경고(깜빡) 구간
    # 주기 가시: 골목에서 튀어나오는 타이밍 패턴
    _SPIKE_PERIOD_MS = 1500     # 발동 한 주기(ms)
    _SPIKE_HOT_FRAC  = 0.42     # 가시가 솟아 피해를 주는 비율
    _SPIKE_WARN_MS   = 300      # 솟기 직전 경고 구간

    def _update_conveyor(self, dt):
        """흐르는 바닥 위에 서 있으면 주기적으로 한 칸씩 밀린다."""
        p = self.player
        if not (p and self.dungeon.in_bounds(p.x, p.y)):
            self._conveyor_t = 0.0; return
        d = CONVEYOR_DIR.get(self.dungeon.tiles[p.y][p.x].tile_type)
        if d is None:
            self._conveyor_t = 0.0; return
        self._conveyor_t += dt
        if self._conveyor_t < self._CONVEYOR_PUSH_MS:
            return
        self._conveyor_t = 0.0
        nx, ny = p.x + d, p.y
        if self.dungeon.is_walkable(nx, ny) and not self.dungeon.get_enemy_at(nx, ny):
            self._move_anim_offset[0] = max(-TILE_SIZE, min(TILE_SIZE,
                self._move_anim_offset[0] - d * TILE_SIZE))
            p.x, p.y = nx, ny
            self.camera.center_on(p.x, p.y)
            if not self._is_test_mode and not self._collapse_active:
                self.dungeon.update_visibility(p.x, p.y)
            item = self.dungeon.get_item_at(nx, ny)
            if item:
                self._pickup(item)
            self._on_enter_tile(nx, ny)     # 컨베이어가 트랩·압력판으로 밀 수 있음

    # ─────────────── 동적 위험 (이동벽 + 주기 가시) ──────────────────
    def _update_hazards(self, dt):
        """이동벽 게이트 개폐 + 골목 주기 가시 발동. 실시간 맵 변화."""
        if not (self._shift_walls or self._spikes):
            return
        if self._shift_open_ms > 0:
            self._shift_open_ms = max(0.0, self._shift_open_ms - dt)
        self._shift_t += dt
        self._update_shift_walls()
        self._update_spikes()

    def _update_shift_walls(self):
        per = self._SHIFT_PERIOD_MS
        of  = self._SHIFT_OPEN_FRAC
        warn_frac = self._SHIFT_WARN_MS / per
        force_open = self._shift_open_ms > 0
        px, py = self.player.x, self.player.y
        for sw in self._shift_walls:
            x, y = sw['x'], sw['y']
            if not self.dungeon.in_bounds(x, y):
                continue
            tile = self.dungeon.tiles[y][x]
            local = (self._shift_t / per + sw['phase']) % 1.0
            want_open = force_open or (local < of)
            # 개방 구간이 곧 끝남 → 닫힘 경고(깜빡)
            tile.warn = (not force_open) and want_open and (of - local) < warn_frac
            if not want_open and not tile.blocked:
                if self.dungeon.get_enemy_at(x, y):   # 적 끼임 방지
                    continue
                if (px, py) == (x, y):
                    self._crush_player(x, y)
                tile.blocked = True
                tile.block_sight = True
            elif want_open and tile.blocked:
                tile.blocked = False
                tile.block_sight = False

    def _update_spikes(self):
        per = self._SPIKE_PERIOD_MS
        hf  = self._SPIKE_HOT_FRAC
        warn_frac = self._SPIKE_WARN_MS / per
        px, py = self.player.x, self.player.y
        for sp in self._spikes:
            x, y = sp['x'], sp['y']
            if not self.dungeon.in_bounds(x, y):
                continue
            tile = self.dungeon.tiles[y][x]
            local = (self._shift_t / per + sp['phase']) % 1.0
            hot = local < hf
            tile.hot = hot
            tile.warn = (not hot) and (1.0 - local) < warn_frac   # 솟기 직전
            if hot and (px, py) == (x, y) and not sp['armed']:
                self._spring_spike(x, y)
                sp['armed'] = True
            elif not hot:
                sp['armed'] = False

    def _spring_spike(self, x, y):
        p = self.player
        dmg = max(4, int(p.max_hp * 0.10))
        p.take_damage(dmg)
        self._hurt_flash_ms = 90
        self.animator.add(CalloutAnim(x, y, t('hazard_spike', dmg), (255, 90, 70)))
        self.animator.particles.emit_basic_hit(x, y)
        self._start_shake(5, 200)
        self.audio.play('hit')

    def _crush_player(self, x, y):
        """움직이는 벽이 플레이어를 덮침 — 피해 + 인접 빈칸으로 밀어냄."""
        p = self.player
        dmg = max(4, int(p.max_hp * 0.08))
        p.take_damage(dmg)
        self._hurt_flash_ms = 90
        self.animator.add(CalloutAnim(x, y, t('hazard_crush'), (230, 120, 90)))
        self.animator.particles.emit_death(x, y, (120, 130, 150))
        self._start_shake(6, 260)
        self.audio.play('hit')
        # 인접 빈칸으로 밀어내기
        for ox, oy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + ox, y + oy
            if self.dungeon.is_walkable(nx, ny) and not self.dungeon.get_enemy_at(nx, ny):
                p.x, p.y = nx, ny
                self.camera.center_on(p.x, p.y)
                break

    # ─────────────── 트랩 / 압력판 발동 ──────────────────────────────
    def _on_enter_tile(self, x, y):
        """플레이어가 한 칸에 진입할 때 트랩·압력판·비밀방 발견 처리."""
        if not self.dungeon.in_bounds(x, y):
            return
        # 숨겨진 보물방 최초 진입 연출 (1회)
        sr = getattr(self.dungeon, 'secret_room', None)
        if sr and (x, y) == sr and not getattr(self, '_secret_found', False):
            self._secret_found = True
            self.messages.append((t('secret_found'), 'good'))
            self.animator.add(BannerAnim(t('secret_found'), (235, 200, 90), size=24))
            self.animator.particles.emit_levelup(x, y)
            self.audio.play('levelup')
        tt = self.dungeon.tiles[y][x].tile_type
        # 가시는 주기형(_update_spikes에서 처리) — 여기선 방 트랩만
        if tt == TileType.WEB_TRAP:
            self.player.slowed_ms = max(self.player.slowed_ms, 2400)
            self.animator.add(CalloutAnim(x, y, t('hazard_web'), (220, 235, 245)))
            self.animator.particles.emit_basic_hit(x, y)
            self.audio.play('hit')
        elif tt == TileType.CURSE_TRAP:
            self.player.atk_down_ms = max(self.player.atk_down_ms, 4200)
            self.player.atk_down_pct = 0.30
            self.animator.add(CalloutAnim(x, y, t('hazard_curse'), (190, 120, 235)))
            self.animator.particles.emit_death(x, y, (150, 90, 210))
            self.audio.play('hit')
        elif tt == TileType.RUNE_TRAP:
            self._trigger_rune(x, y)
        elif tt == TileType.BUTTON:
            self._press_button(x, y)
        elif tt == TileType.ALTAR:
            self._trigger_altar(x, y)

    def _trigger_rune(self, x, y):
        """미스터리 룬 — 밟으면 랜덤 버프/디버프(도박). 소모형(1회)."""
        p = self.player
        roll = random.random()
        if roll < 0.28:        # 이동속도 상승 (좋음)
            p.move_buff_ms = max(p.move_buff_ms, 5000); p.move_buff_pct = 0.45
            msg, col = t('rune_haste'), (120, 235, 160)
            self.animator.particles.emit_levelup(x, y); self.audio.play('levelup')
        elif roll < 0.56:      # 공격력 상승 (좋음)
            p.atk_bonus_ms = max(p.atk_bonus_ms, 6000); p.atk_bonus_pct = max(p.atk_bonus_pct, 0.45)
            msg, col = t('rune_power'), (255, 205, 110)
            self.animator.particles.emit_combo_tier(x, y, (255, 205, 110)); self.audio.play('tier_up')
        elif roll < 0.78:      # 슬로우 (나쁨)
            p.slowed_ms = max(p.slowed_ms, 2600)
            msg, col = t('rune_slow'), (150, 190, 230)
            self.animator.particles.emit_basic_hit(x, y); self.audio.play('hit')
        else:                  # 공격력 저하 (나쁨)
            p.atk_down_ms = max(p.atk_down_ms, 4200); p.atk_down_pct = max(p.atk_down_pct, 0.28)
            msg, col = t('rune_weak'), (200, 130, 235)
            self.animator.particles.emit_death(x, y, (170, 110, 220)); self.audio.play('hit')
        self.animator.add(CalloutAnim(x, y, msg, col))
        self.animator.add(BannerAnim(msg, col, y=150, size=22, duration_ms=900))
        # 소모: 룬은 1회용 → 바닥 타일로
        from map.tile import Tile
        self.dungeon.tiles[y][x] = Tile.floor()
        self._start_punch_zoom(0.03, 90)

    def _press_button(self, x, y):
        """압력판 — 보상(골드+전투 함성 버프) + 이동벽 전부 개방. 1회성."""
        p = self.player
        reward = int(120 * getattr(self, '_gold_mult', 1.0)) + self.floor
        p.gold += reward
        p.atk_bonus_pct = max(p.atk_bonus_pct, 0.30)
        p.atk_bonus_ms = max(p.atk_bonus_ms, 6000)
        self._shift_open_ms = 3600.0                 # 움직이는 벽 잠시 전부 개방
        self._gold_flash_ms = 200
        self.animator.add(BannerAnim(t('hazard_button'), (255, 210, 90), size=26))
        self.animator.particles.emit_levelup(x, y)
        self._start_punch_zoom(0.05, 130)
        self.audio.play('levelup')
        # 압력판은 눌리면 바닥으로 (재발동 방지)
        self.dungeon.tiles[y][x] = Tile.floor()

    # ─────────────── 마법사 DoT (점화 + 화염 장판) ──────────────────────
    def _hurt_enemy(self, enemy, dmg: int, col=(255, 140, 60), flash=True):
        """DoT/장판/소환수 공용 피해 — 사망 시 중앙 처치 처리로 라우팅."""
        if enemy is None or not enemy.is_alive() or dmg <= 0:
            return
        # co-op 클라: HP는 호스트 권위 → 로컬 적용 대신 인텐트 전송 + 타격연출만
        if self._coop_is_client():
            nid = getattr(enemy, 'net_id', None)
            if nid is not None:
                self.net.send_world_action({'kind': 'dmg', 'id': nid, 'dmg': int(dmg)})
            if flash:
                self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, col))
            return
        enemy.hp = max(0, enemy.hp - dmg)
        enemy.hurt_ms = max(enemy.hurt_ms, 70)
        if flash:
            self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, col))
        if not enemy.is_alive():
            self._on_enemy_killed(enemy)

    def _spawn_dot_zone(self, x, y, r, dps, ms, col=(255, 120, 40)):
        self._dot_zones.append({'x': x, 'y': y, 'r': r, 'dps': dps,
                                'ms': float(ms), 'col': col, 'tick': 0.0})

    def _update_dots(self, dt):
        p = self.player
        # 1) 적별 점화(burn) 틱
        for enemy in list(self.dungeon.enemies):
            if not enemy.is_alive():
                continue
            if enemy.burn_ms > 0:
                enemy.burn_ms = max(0, enemy.burn_ms - dt)
                enemy._burn_acc += enemy.burn_dps * dt / 1000.0
                if enemy._burn_acc >= 1.0:
                    d = int(enemy._burn_acc); enemy._burn_acc -= d
                    if (dt > 0 and random.random() < dt / 120.0
                            and self.dungeon.tiles[enemy.y][enemy.x].visible):
                        self.animator.particles.emit_death(enemy.x, enemy.y, enemy.burn_col)
                    self._hurt_enemy(enemy, d, enemy.burn_col, flash=False)
                if enemy.burn_ms == 0:
                    enemy.burn_dps = 0
        # 2) 화염 장판 — 범위 내 적에게 점화 부여/갱신
        for z in self._dot_zones:
            z['ms'] -= dt
            for enemy in self.dungeon.enemies:
                if not enemy.is_alive():
                    continue
                if abs(enemy.x - z['x']) <= z['r'] and abs(enemy.y - z['y']) <= z['r']:
                    self._apply_burn(enemy, dps=z['dps'], ms=700, col=z['col'])
        self._dot_zones = [z for z in self._dot_zones if z['ms'] > 0]

    # ─────────────── 마법사 소환수 ──────────────────────────────────────
    def _spawn_summon(self, count, ms, power_mul):
        from entities.summon import Summon
        p = self.player
        placed = 0
        for ox, oy in ((0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, 1)):
            if placed >= count:
                break
            sx, sy = p.x + ox, p.y + oy
            if self.dungeon.is_walkable(sx, sy):
                self._summons.append(Summon(sx, sy, ms, power_mul))
                self.animator.particles.emit_heal(sx, sy)
                placed += 1
        return placed

    def _update_summons(self, dt):
        for s in self._summons:
            s.update(dt, self)
        self._summons = [s for s in self._summons if s.alive]

    # ─────────────── 폭탄: 균열 벽 파괴 + 광역 피해 ─────────────────────
    _BOMB_THROW = 3        # 던지는 최대 거리(칸)
    _BOMB_FUSE  = 620      # 도화선(ms)
    _BOMB_RADIUS = 2       # 폭발 반경(체비셰프)

    def _throw_bomb(self):
        """바라보는 방향으로 폭탄을 던진다 — 벽 앞 마지막 칸에 착지, 도화선 후 폭발."""
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        bx, by = self.player.x, self.player.y
        for i in range(1, self._BOMB_THROW + 1):
            nx, ny = self.player.x + dx * i, self.player.y + dy * i
            if not self.dungeon.in_bounds(nx, ny) or self.dungeon.tiles[ny][nx].blocked:
                break                          # 벽/균열벽 앞에서 멈춤(바로 옆에서 터뜨리기 좋게)
            bx, by = nx, ny
        self._bombs.append({'x': bx, 'y': by, 'fuse': float(self._BOMB_FUSE),
                            'r': self._BOMB_RADIUS})
        self.animator.add(MagicBoltAnim(self.player.x, self.player.y, bx, by,
                                        self._facing, (200, 90, 40)))
        self.audio.play('use_item')
        # co-op 클라: 실제 폭발(벽 파괴·피해)은 호스트가 처리하도록 인텐트 전송
        if self._coop_is_client():
            self.net.send_world_action({'kind': 'bomb', 'x': bx, 'y': by,
                                        'r': self._BOMB_RADIUS})

    def _update_bombs(self, dt):
        for b in self._bombs:
            b['fuse'] -= dt
        exploded = [b for b in self._bombs if b['fuse'] <= 0]
        self._bombs = [b for b in self._bombs if b['fuse'] > 0]
        for b in exploded:
            self._explode_bomb(b['x'], b['y'], b['r'])

    def _explode_bomb(self, x, y, r):
        """폭발 — 반경 내 균열 벽 파괴 + 적/플레이어 피해 + 강한 연출."""
        # co-op 클라: 벽 파괴·피해는 호스트 권위 → 여기선 시각 연출만
        if self._coop_is_client():
            self._bomb_explosion_fx(x, y, r)
            return
        broke = self._break_cracked_walls_near(x, y, r)
        # 광역 피해 (깊이 비례 고정 피해)
        dmg = 30 + self.floor * 3
        for e in list(self.dungeon.enemies):
            if e.is_alive() and max(abs(e.x - x), abs(e.y - y)) <= r:
                self._hurt_enemy(e, dmg, (255, 150, 50))
        # 자해: 폭심 근처면 플레이어도 피해(리스크)
        if max(abs(self.player.x - x), abs(self.player.y - y)) <= r:
            self.player.take_damage(max(6, int(self.player.max_hp * 0.12)))
            self._hurt_flash_ms = 160
        # 연출: 섬광 + 흔들림 + 히트스톱 + 파이어볼 파티클 링
        self.animator.particles.emit_fireball_hit(x, y)
        for ox, oy in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, -r)):
            if self.dungeon.in_bounds(x + ox, y + oy):
                self.animator.particles.emit_fireball_hit(x + ox, y + oy)
        self._white_flash_ms = 60
        self._hitstop_ms = max(self._hitstop_ms, 90)
        self._start_shake(9, 460)
        self._start_punch_zoom(0.06, 150)
        self.audio.play('levelup_big')
        if broke:
            self.messages.append((t('bomb_wall_break', broke), 'good'))
        else:
            self.messages.append((t('bomb_boom'), 'warn'))

    def _bomb_explosion_fx(self, x, y, r):
        """폭발 시각 연출(피해·파괴 없음) — co-op 클라 로컬 폭탄용."""
        self.animator.particles.emit_fireball_hit(x, y)
        for ox, oy in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, -r)):
            if self.dungeon.in_bounds(x + ox, y + oy):
                self.animator.particles.emit_fireball_hit(x + ox, y + oy)
        self._white_flash_ms = 60
        self._hitstop_ms = max(self._hitstop_ms, 90)
        self._start_shake(9, 460)
        self._start_punch_zoom(0.06, 150)
        self.audio.play('levelup_big')

    def _break_cracked_walls_near(self, x, y, r) -> int:
        """반경 내 균열 벽을 바닥으로 — 파괴 개수 반환 (폭탄·강타 공용)."""
        broken = []
        for oy in range(-r, r + 1):
            for ox in range(-r, r + 1):
                wx, wy = x + ox, y + oy
                if not self.dungeon.in_bounds(wx, wy):
                    continue
                tl = self.dungeon.tiles[wy][wx]
                if tl.tile_type == TileType.CRACKED_WALL:
                    nt = Tile.floor()
                    nt.explored = True
                    nt.visible = tl.visible          # 부서지기 전 밝기 유지
                    self.dungeon.tiles[wy][wx] = nt
                    self.animator.particles.emit_death(wx, wy, (120, 110, 96))
                    broken.append([wx, wy])
        n = len(broken)
        # 새로 열린 공간을 즉시 밝힌다 — 단, 테스트/마을은 전체 공개(reveal_all)라 건너뜀
        if n and not self._is_test_mode and not self._in_town:
            self._reveal_player()
        # co-op 호스트: 부서진 벽을 브로드캐스트(맵 일관성) — 런타임 타일 변경 동기화
        if (broken and self.net is not None and self.net.is_host
                and self._coop_dungeon):
            self.net.send_event('walls', {'t': broken})
        return n

    # ─────────────── 붕괴 추격 세트피스 ─────────────────────────────────
    _COLLAPSE_K    = 300      # 거리 1칸당 무너지는 간격(ms) — 작을수록 빠름
    _COLLAPSE_WARN = 700      # 무너지기 직전 경고(균열/흔들림) 구간(ms)
    _COLLAPSE_FALL_PCT = 0.18  # 추락 시 최대 HP 비례 피해

    def _start_collapse(self):
        """출구(계단)에서 먼 곳부터 무너지는 붕괴 파도 시작 — 계단으로 탈출하라."""
        exit_pos = getattr(self.dungeon, 'stairs_pos', None)
        if not exit_pos or self._collapse_active:
            return
        # 출구에서 BFS 거리
        from collections import deque
        dist = {exit_pos: 0}
        q = deque([exit_pos])
        while q:
            x, y = q.popleft()
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ox, y + oy
                if (nx, ny) not in dist and self.dungeon.is_walkable(nx, ny):
                    dist[(nx, ny)] = dist[(x, y)] + 1
                    q.append((nx, ny))
        dmax = max(dist.values()) if dist else 1
        # 깊은 층일수록 파도가 빨라진다(더 조여옴) — 하한 150ms/칸
        k = max(150, self._COLLAPSE_K - self.floor * 2)
        # 먼 타일(dmax)일수록 t≈0에 무너지고, 출구는 마지막에
        self._crumble = {pos: k * (dmax - d) for pos, d in dist.items()}
        self._collapse_active = True
        self._collapse_t = 0.0
        # 붕괴 중엔 전체 공개 — 시야 제한/어두움 없이 탈출에만 집중(플레이 편의)
        self.dungeon.reveal_all()
        self.animator.add(BannerAnim(t('collapse_start'), (255, 90, 60), size=30))
        self._start_shake(7, 700)
        self.audio.play('boss_appear')

    def _update_collapse(self, dt):
        if not self._collapse_active:
            return
        self._collapse_t += dt
        t_now = self._collapse_t
        px, py = self.player.x, self.player.y
        for (x, y), ct in self._crumble.items():
            if t_now < ct:
                continue
            tile = self.dungeon.tiles[y][x]
            if tile.tile_type == TileType.COLLAPSED:
                continue
            # 문/계단은 무너지지 않음 (탈출구 보존)
            if tile.tile_type in (TileType.DOOR, TileType.STAIRS_DOWN):
                continue
            tile.blocked = True
            self.dungeon.tiles[y][x] = Tile.collapsed()
            if self.dungeon.tiles[y][x].explored:
                pass
            self.dungeon.tiles[y][x].explored = tile.explored
            self.dungeon.tiles[y][x].visible = tile.visible
            # 위에 있던 적은 낙하(제거)
            e = self.dungeon.get_enemy_at(x, y)
            if e and not e.is_boss:
                self.animator.particles.emit_death(x, y, (90, 80, 70))
                if e in self.dungeon.enemies:
                    self.dungeon.enemies.remove(e)
            # 가끔 낙석 파티클
            if random.random() < 0.25 and self.dungeon.tiles[y][x].visible:
                self.animator.particles.emit_death(x, y, (110, 100, 88))
        # 플레이어가 무너진 칸 위면 추락
        if self.dungeon.in_bounds(px, py) and \
                self.dungeon.tiles[py][px].tile_type == TileType.COLLAPSED:
            self._collapse_player_fall()

    # 제단 도박: 탈출전용 무기 후보(직업별, 앞쪽일수록 상위)
    _ALTAR_WEAPON = {
        'warrior': ['great_sword', 'broad_sword'],
        'archer':  ['broad_sword', 'sword'],
        'mage':    ['arcane_staff', 'apprentice_staff'],
        'axeman':  ['great_axe', 'battle_axe'],
    }

    def _try_open_vault(self, x, y):
        """잠긴 금고문 개방 시도 — 열쇠 소지 시 열고 턴 소모, 없으면 막힘."""
        if self._keys > 0:
            self._keys -= 1
            self.dungeon.tiles[y][x] = Tile.floor()
            if not self._is_test_mode and not self._in_town:
                self._reveal_player()
            self.animator.add(BannerAnim(t('vault_open'), (245, 215, 90), size=26))
            self.messages.append((t('vault_open'), 'good'))
            self.animator.particles.emit_levelup(x, y)
            self._start_punch_zoom(0.05, 140)
            self.audio.play('levelup')
            return True                 # 문 여는 데 한 턴 사용 (다음 이동으로 진입)
        self.messages.append((t('vault_locked'), 'warn'))
        self.animator.add(CalloutAnim(x, y, t('vault_locked_short'), (230, 120, 90)))
        self.audio.play('hit')
        return False

    def _trigger_altar(self, x, y):
        """붕괴 제단 = 랜덤 상자(도박). 밟으면 운에 따라:
          · 대박(약 45%) → 즉시 엄청난 보상(골드 폭탄 또는 레어 무기)
          · 붕괴(약 55%) → 던전이 무너짐. 계단으로 탈출해야 보상 획득."""
        if self._collapse_active:
            return
        self.dungeon.tiles[y][x] = Tile.floor()          # 상자 소모(재발동 방지)
        if random.random() < 0.45:
            self._altar_jackpot(x, y)
        else:
            mult = getattr(self, '_gold_mult', 1.0)
            self._collapse_reward = {
                'gold':   int(500 * mult) + self.floor * 15,
                'stones': 2,
                'gear':   True,
            }
            self.animator.add(BannerAnim(t('altar_trigger'), (255, 150, 60), size=28))
            self.messages.append((t('altar_trigger'), 'warn'))
            self.animator.particles.emit_death(x, y, (150, 60, 40))
            self._white_flash_ms = 120
            self.audio.play('boss_appear')
            self._start_collapse()

    def _altar_jackpot(self, x, y):
        """제단 대박 — 즉시 골드 폭탄 또는 레어 무기 지급(붕괴 없음)."""
        mult = getattr(self, '_gold_mult', 1.0)
        if random.random() < 0.5:
            gold = int(800 * mult) + self.floor * 25
            self.player.gold += gold
            self._gold_flash_ms = 280
            self.animator.add(BannerAnim(t('altar_jackpot_gold', gold),
                                         (255, 225, 90), size=30))
            self.messages.append((t('altar_jackpot_gold', gold), 'good'))
        else:
            name = self._grant_rare_weapon()
            self.animator.add(BannerAnim(t('altar_jackpot_gear', name),
                                         (140, 230, 255), size=28))
            self.messages.append((t('altar_jackpot_gear', name), 'good'))
        self.animator.particles.emit_levelup(x, y)
        self._white_flash_ms = 140
        self._start_punch_zoom(0.07, 160)
        self.audio.play('levelup_big')

    def _grant_rare_weapon(self):
        """직업 맞춤 상위 무기를 깊이 비례 강화 상태로 지급. 무기명 반환."""
        from entities.item import Item
        p = self.player
        cls = getattr(p, 'char_class', 'warrior')
        pool = [k for k in self._ALTAR_WEAPON.get(cls, self._ALTAR_WEAPON['warrior'])
                if k in self._item_data]
        key = pool[0] if pool else 'sword'
        d = dict(self._item_data[key]); d['key'] = key
        d['enhance_level'] = min(20, 4 + self.floor // 40)   # 레어답게 강화 보정
        it = Item(0, 0, d)
        if len(p.inventory) < p.max_inventory:
            p.inventory.append(it)
        else:
            p.enhance_stones += 3
        return it.name

    def _resolve_collapse_escape(self):
        """붕괴 중 계단 도달 — 탈출 성공 보상 + 상태 해제.
        제단으로 예약된 보상이 있으면 크게, 없으면 기본 탈출 보상."""
        self._collapse_active = False
        self._crumble = {}
        banked = self._collapse_reward
        self._collapse_reward = None
        if banked:
            reward = banked['gold']
            self.player.gold += reward
            self.player.enhance_stones += banked.get('stones', 1)
            if banked.get('gear'):
                self._grant_class_gear(self.floor)
            self.animator.add(BannerAnim(t('altar_escape', reward), (255, 225, 110), size=30))
        else:
            reward = int(200 * getattr(self, '_gold_mult', 1.0)) + self.floor * 5
            self.player.gold += reward
            self.player.enhance_stones += 1
            self.animator.add(BannerAnim(t('collapse_escape', reward), (255, 220, 90), size=28))
        self._gold_flash_ms = 220
        self.animator.particles.emit_levelup(self.player.x, self.player.y)
        self._start_punch_zoom(0.06, 150)
        self.audio.play('levelup_big')

    def _collapse_player_fall(self):
        p = self.player
        p.take_damage(max(8, int(p.max_hp * self._COLLAPSE_FALL_PCT)))
        self._hurt_flash_ms = 200
        self._start_shake(8, 320)
        self.audio.play('player_hit')
        self.animator.add(CalloutAnim(p.x, p.y, t('collapse_fall'), (255, 120, 90)))
        # 아직 안 무너진 인접 칸으로 밀어내기 (출구 쪽 우선)
        best = None
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            nx, ny = p.x + ox, p.y + oy
            if (self.dungeon.is_walkable(nx, ny)
                    and self.dungeon.tiles[ny][nx].tile_type != TileType.COLLAPSED):
                d = self._crumble.get((nx, ny), 1e9)
                if best is None or d > best[0]:   # 가장 늦게 무너질(=출구에 가까운) 칸
                    best = (d, nx, ny)
        if best:
            p.x, p.y = best[1], best[2]
            self.camera.center_on(p.x, p.y)

    def _apply_distortion(self, surf):
        """사인파 수평 왜곡 — 화면 전체가 흐물흐물 일렁이는 착시.

        (셰이더 없이 수평 스트립을 좌우로 밀어 근사. GPU 셰이더 연동 시
         이 함수를 프래그먼트 셰이더 uniform(amp, time)으로 대체하면 된다.)
        """
        amp = self._distort_amp
        if amp <= 0:
            return surf
        w, h = surf.get_size()
        out = pygame.Surface((w, h))
        tphase = pygame.time.get_ticks() * 0.004
        strip = 4                                  # 스트립 높이(성능/품질 절충)
        for sy in range(0, h, strip):
            dx = int(math.sin(sy * 0.05 + tphase) * amp)
            out.blit(surf, (dx, sy), (0, sy, w, strip))
        return out

    # ─────────────── 층 전환 페이드 ──────────────────────────────────
    def _start_fade(self, callback):
        self._fade_alpha    = 0
        self._fade_dir      = 1
        self._fade_callback = callback

    def _update_fade(self, dt):
        if self._fade_dir == 0:
            return
        self._fade_alpha = max(0, min(255, self._fade_alpha + self._fade_dir * self._fade_speed))
        if self._fade_dir == 1 and self._fade_alpha >= 255:
            if self._fade_callback:
                self._fade_callback()
                self._fade_callback = None
            self._fade_dir = -1
        elif self._fade_dir == -1 and self._fade_alpha <= 0:
            self._fade_dir = 0

    @property
    def _is_fading(self):
        return self._fade_dir != 0

    def _do_autosave(self, in_town=False):
        """현재 상태 저장 (테스트 모드 제외). in_town=True면 재접속도 마을로."""
        if self._is_test_mode or self._prologue is not None:
            return
        save_game(self.player, self.floor, self.skills, self._unlocked_combos,
                  self._skill_books, self._skill_levels, self._skill_xp,
                  self._skill_points, self._equipped_skills, self._skill_enchants,
                  self._quests, self._max_floor_reached, slot=self._save_slot,
                  name=getattr(self, '_char_name', 'Hero'),
                  char_class=getattr(self, '_char_class', 'warrior'),
                  coop_quests=self._coop_quests, in_town=in_town)

    # ─────────────── BGM 제어 ─────────────────────────────────────────
    def _update_bgm(self):
        if not self.audio.bgm:
            return
        if self.state == 'menu':
            self.audio.bgm.play('menu')
        elif self.state in ('playing', 'shop', 'storage', 'paused', 'dead'):
            if self.dungeon is None:
                return
            if self._in_town:
                self.audio.bgm.play('town')      # 마을 = 평화로운 마을 테마
            elif self.dungeon.is_boss_floor:
                self.audio.bgm.play('boss')
            elif self.dungeon.has_shop:
                self.audio.bgm.play('shop')
            else:
                self.audio.bgm.play(f'theme_{self.dungeon.theme_index}')

    # ─────────────── 새 게임 / 불러오기 ──────────────────────────────
    def _reset_character_runtime(self):
        """Do not carry another slot's visual, skill or encounter transients."""
        self._prologue = None
        self._echo_hint_ms = 0
        self._echo_hint_cache_key = None
        self._echo_hint_path = ()
        self._memory_reward = None
        self._memory_reward_axeman = False
        self.animator = Animator()
        self.vfx_loot.clear()
        self.hud._gold_shown = None
        self._move_anim_offset = [0.0,0.0]
        self._fade_alpha = self._fade_dir = 0
        self._fade_callback = None
        self._shake_timer = self._shake_intensity = 0
        for attr in ('_hitstop_ms','_hurt_flash_ms','_punch_zoom_ms','_gold_flash_ms',
                     '_white_flash_ms','_slowmo_ms','_quest_clear_ms','_atk_cd_timer',
                     '_atk_phase','_atk_timer','_chain_step','_chain_window_ms',
                     '_skill_link_hits','_skill_link_ms',
                     '_cancel_bonus_ms','_cbm_primed_ms','_archer_deadeye_ms',
                     '_windmill_ms','_windmill_tick_ms','_stamina_delay_ms',
                     '_infinite_sp_ms','_breaker_cheap_sp_ms','_combo_count','_combo_ms',
                     '_fortify_def_bonus','_fortify_atk_bonus'):
            setattr(self,attr,0)
        self._slowmo_factor = 1.0
        self._fortify_effect = self._ult_active = None
        self._fever_active = False
        self._fever_peak = self._fever_pulse = 0
        self._pet = None
        self._pet_trail = []
        self._tut_active = None
        self._tut_queue.clear()
        self._skillbook_open = False
        self._enhance_open = False
        self._inv_confirm_idx = self._inv_drag_idx = None
        self._dialog = None
        self._burning_active = False
        self._survival_active = False
        self._survival_coop = False
        self._reset_augments()

    def _new_game(self, char_class='warrior', char_name='Hero', slot=None,
                  appearance=None, play_prologue=False, preserve_existing=False,
                  prologue_warmup=True):
        if slot is not None:
            self._save_slot = slot
        self._char_class = char_class if char_class in CLASSES else 'warrior'
        self._char_name  = char_name or 'Hero'
        self._char_appearance = dict(appearance) if appearance else \
            {'skin': 0, 'hair': 0, 'haircol': 0}
        if not preserve_existing and not play_prologue:
            delete_save(self._save_slot)
        self._reset_character_runtime()
        self.player = None
        self._skill_points = 0
        self._save_data       = None
        self.floor            = 1
        self._facing          = 'down'
        self._walk_frame      = 0
        self.messages         = []
        self.skills           = SkillManager()
        self._run_kills       = 0
        self._chapter_blessing_pending = True
        self._opening_wait_action = False
        self._opening_grace_ms = 0.0
        self._unlocked_combos = set()
        self._skill_books     = set()
        self._skill_levels    = {sid: 1 for sid in ALL_SKILL_DEFS}
        self._skill_xp        = {sid: 0 for sid in ALL_SKILL_DEFS}
        self._equipped_skills = default_equipped_for(self._char_class)
        self._skill_enchants  = {
            sid: {'power': 0, 'haste': 0, 'efficiency': 0, 'arcane': 0}
            for sid in ALL_SKILL_DEFS
        }
        self._arcane_window_ms  = 0
        self._arcane_last_skill = None
        self._combo_count = 0
        self._combo_ms    = 0.0
        # 마을 세션 초기화 (사망 시 던전 소지품만 소실 — 창고는 파일로 유지)
        self._in_town         = False
        self._coop_dungeon    = False
        self._coop_seed       = None
        self._coop_diff       = None
        self._reset_downed_state()
        self._dungeon_session = None
        from core.quests import fresh_states
        self._quests = fresh_states()
        from core.coop_quests import fresh_states as _coop_fresh
        self._coop_quests = _coop_fresh()
        self._dialog = None
        self._max_floor_reached = 1
        self._load_floor(is_new_game=True)
        # 시작 지원: 마을 귀환 포탈 5개 (누적 아이템 — 마을·던전을 오갈 수 있게)
        self.player.chapter_blessing_pending = True
        self._give_inventory_item('health_potion', count=3)
        self._give_inventory_item('return_scroll', count=5)
        self.messages.append((t('chapter_intro'), 'good'))
        self.messages.append((t('chapter_goal_wasd' if self.input.wasd_move else 'chapter_goal'), 'info'))
        self.state = 'playing'
        if play_prologue and self.net is None and not self._pending_net and not self._is_test_mode:
            prologue.start(self, warmup=prologue_warmup)
            return
        self._maybe_begin_coop()   # co-op 대기 중이면 마을 진입 + 세션 부착
        if self._chapter_route_enabled():
            if self._settings.get('tips', True):
                self._tut_active = None
                self._tut_queue.clear()
                self.state = 'chapter_intro'
            else:
                self._opening_wait_action = True
                self.animator.add(BannerAnim(t('chapter_one'), (255,220,150), y=110,size=16,duration_ms=3000))

    # ─────────────── 테스트 모드 ──────────────────────────────────────
    def start_test_mode(self, floor: int = 1, char_class='warrior', *, balance_level=None, boss_start=False):
        """python3 main.py -test [층수] 로 호출 — 최대 스탯으로 지정 층 시작."""
        self._is_test_mode    = True
        # 기록/창고를 격리된 *_test.json 으로 (실제 세이브 오염 없이 일지/정산 시험)
        from core.save_load import use_test_data
        use_test_data(True)
        self._records = load_records()
        self._storage, self._storage_cap = load_storage()
        self._gold_mult = ng_plus_gold_mult(self._records)
        self._title_badge = bool(self._records.get('active_title'))
        self._save_data       = None
        self._char_class      = char_class if char_class in CLASSES else 'warrior'
        self._char_name       = 'TestHero'
        self._char_appearance = {'skin': 0, 'hair': 0, 'haircol': 0}
        self.floor            = max(1, min(floor, MAX_FLOOR))
        # 테스트 편의: 시작 층 아래 보스층을 클리어한 것으로 간주(전리품 표시 확인용)
        self._records['max_boss_floor'] = max(int(self._records.get('max_boss_floor', 0)),
                                              ((self.floor - 1) // 5) * 5)
        self._facing          = 'down'
        self._walk_frame      = 0
        self.messages         = []
        self.skills           = SkillManager()
        self._run_kills       = 0
        # 모든 스킬 최대 레벨, 조합 스킬 전체 해금
        self._skill_levels    = {sid: (1 if balance_level is not None else SKILL_MAX_LEVEL) for sid in ALL_SKILL_DEFS}
        self._skill_xp        = {sid: 0 for sid in ALL_SKILL_DEFS}
        self._equipped_skills = default_equipped_for(self._char_class)
        self._apply_subclass_equips()
        self._skill_enchants  = {
            sid: {k: (0 if balance_level is not None else ENCHANT_MAX_LEVEL)
                  for k in ('power', 'haste', 'efficiency', 'arcane')}
            for sid in ALL_SKILL_DEFS
        }
        self._unlocked_combos = set(COMBO_SKILL_DEFS.keys())
        self._skill_books     = set(COMBO_SKILL_DEFS.keys())
        self._load_floor(is_new_game=True, guardian_entry_level=(balance_level if balance_level is not None else 8))
        self._apply_skill_level_cds()
        # Normal level-up curve for targeted, isolated balance QA.
        p = self.player
        if balance_level is not None:
            while p.level < max(1, min(99, int(balance_level))):
                p._level_up()
            self._unlocked_combos = set()
            self._skill_books = set()
            self._skill_points = 0
            self.state = 'playing'
            if boss_start and self.dungeon.boss:
                b = self.dungeon.boss
                candidates = [(b.x+dx,b.y+dy) for dx,dy in ((-3,0),(3,0),(0,-3),(0,3),(-2,0),(2,0),(0,-2),(0,2),(-1,0),(1,0),(0,-1),(0,1))]
                for x,y in candidates:
                    if self.dungeon.is_walkable(x,y) and not self.dungeon.get_enemy_at(x,y) and self.dungeon._has_los(x,y,b.x,b.y):
                        p.x,p.y=x,y
                        self.camera.center_on(x,y)
                        break
            self.messages.append((f'[TEST BALANCE] B{self.floor} Lv{p.level} · normal stats', 'info'))
            return
        # 플레이어 최대 스탯 적용
        p.level        = 99
        p.max_hp       = 9999
        p.hp           = 9999
        p.attack       = 999
        p.defense      = 99
        p.attack_speed = 10.0   # 공격 쿨다운 100ms (최소)
        p.move_speed   = 5.0    # 이동 간격 60ms (최소)
        p.evasion      = 40     # 회피율 최대
        p.gold         = 99999
        self._skill_points = 99
        # [TEST] 펫 즉시 해금 + 강화석 지급 (B 키로 상태창)
        p.pet_stones = 50
        self.unlock_pet('attack')
        # 강화 시스템 테스트용 아이템
        from entities.item import Item as _Item
        p.enhance_stones = 100
        _sword_data = dict(self._item_data['sword']); _sword_data['key'] = 'sword'
        p.inventory.append(_Item(0, 0, _sword_data))
        _armor_data = dict(self._item_data['leather_armor']); _armor_data['key'] = 'leather_armor'
        p.inventory.append(_Item(0, 0, _armor_data))
        # 테스트 편의: 폭탄 5개 (균열 벽 파괴 실험용)
        if 'bomb' in self._item_data:
            for _ in range(5):
                _bd = dict(self._item_data['bomb']); _bd['key'] = 'bomb'
                p.add_item(_Item(0, 0, _bd))
        self.dungeon.reveal_all()
        self.state = 'playing'
        self.messages.append(('[TEST] 테스트 모드 — 격리 기록(*_test.json)', 'info'))
        self.messages.append((f'[TEST] B{self.floor}F  최대 스탯 적용', 'good'))
        self.messages.append(('[TEST] J 정복일지 · [ 테마+1 · ] 999정산 · \\ 리셋 · C 붕괴', 'info'))

    def start_town_test(self, floor: int = 1, char_class='warrior'):
        """python3 test_main.py town [층] — 던전 세션 생성 후 곧장 마을 진입."""
        self.start_test_mode(floor, char_class=char_class)
        self._enter_town()

    def start_journal_test(self, char_class='warrior'):
        """python3 test_main.py journal — 정복 일지/정산 시험용.

        격리 기록에 샘플 데이터를 심고 마을에서 시작 (일지·칭호 뱃지 즉시 확인).
        """
        self.start_test_mode(floor=520, char_class=char_class)
        from core.save_load import save_records
        self._records.update({
            'theme_clears': {'0': 7, '1': 4, '2': 3, '3': 2, '4': 1, '6': 1},
            'best_floor': max(520, self._records.get('best_floor', 0)),
        })
        save_records(self._records)
        self._enter_town()
        self.messages.append(('[TEST] 샘플 일지 로드 — J로 열기, ] 로 999정산', 'good'))

    def start_burning_mode(self, char_class='warrior'):
        """python3 test_main.py bunning — 버닝 스테이지 직행."""
        self.start_test_mode(floor=1, char_class=char_class)
        self._enter_burning_stage()
        self.clock.tick()   # 초기화 누적 시간 소비 — 첫 dt가 타이머를 왜곡하지 않도록

    def _continue_game(self, slot=None):
        self._opening_wait_action = False
        self._opening_grace_ms = 0.0
        if slot is not None:
            self._save_slot = slot
            self._save_data = load_game(slot)
        data = self._save_data
        if not data:
            self._new_game(); return
        self._reset_character_runtime()
        # 씬 상태 초기화 — 이전 세션이 마을/co-op던전이었어도 스테일 상태를 남기지 않는다
        # (안 하면 _maybe_begin_coop이 _enter_town을 건너뛰어 던전+마을 겹침·좌표 어긋남)
        self._in_town         = False
        self._coop_dungeon    = False
        self._coop_seed       = None
        self._coop_diff       = None
        self._reset_downed_state()
        self._dungeon_session = None
        self._char_class = data.get('char_class', 'warrior')
        self._char_name  = data.get('name', 'Hero')
        self._char_appearance = dict(
            data.get('appearance')
            or data.get('player', {}).get('appearance')
            or {'skin': 0, 'hair': 0, 'haircol': 0})
        self.floor       = data['floor']
        self._facing     = 'down'
        self._walk_frame = 0
        self.messages    = []
        self.skills           = SkillManager()
        self.skills.from_dict(data.get('skills', {}))
        self._unlocked_combos = set(data.get('unlocked_combos', []))
        from core.quests import fresh_states as _fresh_q
        _saved_q = data.get('quests') or {}
        self._quests = _fresh_q()
        for _qid, _qs in _saved_q.items():
            if _qid in self._quests and isinstance(_qs, dict):
                self._quests[_qid].update(_qs)
        from core.coop_quests import fresh_states as _fresh_cq
        _saved_cq = data.get('coop_quests') or {}
        self._coop_quests = _fresh_cq()
        for _qid, _qs in _saved_cq.items():
            if _qid in self._coop_quests and isinstance(_qs, dict):
                self._coop_quests[_qid].update(_qs)
        self._max_floor_reached = max(1, data.get('max_floor_reached', self.floor))
        self._skill_books     = set(data.get('skill_books', []))
        # migrate old slot-keyed saves to skill_id-keyed
        _raw_levels = data.get('skill_levels', {})
        _OLD_MAP = {'W': 'flash_dash', 'A': 'steel_whirl', 'S': 'regen_breath', 'D': 'judgment'}
        if _raw_levels and all(k in _OLD_MAP for k in _raw_levels):
            self._skill_levels = {sid: 1 for sid in ALL_SKILL_DEFS}
            for _slot, _lvl in _raw_levels.items():
                self._skill_levels[_OLD_MAP[_slot]] = _lvl
        else:
            self._skill_levels = {sid: _raw_levels.get(sid, 1) for sid in ALL_SKILL_DEFS}
        _raw_xp = data.get('skill_xp', {})
        if _raw_xp and all(k in _OLD_MAP for k in _raw_xp):
            self._skill_xp = {sid: 0 for sid in ALL_SKILL_DEFS}
        else:
            self._skill_xp = {sid: _raw_xp.get(sid, 0) for sid in ALL_SKILL_DEFS}
        self._skill_points    = data.get('skill_points', 0)
        self._equipped_skills = data.get('equipped_skills') or default_equipped_for(self._char_class)
        _raw_enc = data.get('skill_enchants', {})
        self._skill_enchants = {}
        for sid in ALL_SKILL_DEFS:
            enc = dict(_raw_enc.get(sid, {}))
            for etype in ENCHANT_TYPES:
                enc.setdefault(etype, 0)
            self._skill_enchants[sid] = enc
        self._apply_skill_level_cds()
        self._run_kills       = 0
        self.vfx_loot.clear()
        dungeon, start = generate_dungeon(MAP_WIDTH, MAP_HEIGHT, self.floor,
                                          self._enemy_data, self._item_data)
        self.dungeon = dungeon
        self._configure_solo_first_guardian(dungeon, data['player'].get('level', 1))
        self._configure_chapter_encounter(dungeon, start)
        self._theme  = get_theme(self.floor)
        self.player  = Player.from_save(start[0], start[1], data['player'], self._item_data,
                                        char_class=self._char_class, char_name=self._char_name,
                                        appearance=self._char_appearance)
        self.player.memory_journey = bool(data['player'].get('memory_journey', False))
        self.player.memory_reclaimed = bool(data['player'].get('memory_reclaimed', False))
        self.player.chapter_blessing_pending = bool(data['player'].get('chapter_blessing_pending', False))
        self._chapter_blessing_pending = self.player.chapter_blessing_pending
        self.player.chapter_route = data['player'].get('chapter_route', '')
        self.player.chapter_route_floor = int(data['player'].get('chapter_route_floor', 0))
        self._respawn_max = 0 if self.floor <= 5 else sum(1 for e in dungeon.enemies if not e.is_prop and not e.flee and not e.is_boss)
        self._respawn_timer_ms = self._RESPAWN_INTERVAL
        self._spawn_door_gate()
        self._apply_chapter_route()
        # 2차 전직 복원 (스탯 델타는 이미 저장된 max_hp/attack 등에 반영돼 있음)
        self.player.subclass = data.get('subclass')
        self.player.subclass_sp_reduce = data.get('subclass_sp_reduce', 0.0)
        self._apply_subclass_equips()
        self._apply_skill_level_cds()
        self._attach_pet()
        self._apply_relic_bonus()
        self.camera  = Camera(MAP_WIDTH, MAP_HEIGHT)
        self.camera.center_on(self.player.x, self.player.y)
        self._apply_map_fx()
        if not self._is_test_mode:
            self._reveal_player()
        self.messages.append((t('floor_cont', self.floor), 'good'))
        self.state = 'playing'
        self._maybe_begin_coop()   # co-op 대기 중이면 마을 진입 + 세션 부착
        if self.floor == 1 and self._chapter_route_enabled() and self.player.chapter_blessing_pending:
            self._opening_wait_action = True
        # 마을에서 저장했다면 마을로 복귀(방금 만든 던전이 포탈 복귀 지점이 됨)
        if data.get('in_town') and not self._in_town and self.net is None:
            self._enter_town()

    def _configure_solo_first_guardian(self, dungeon, entry_level):
        if (self.floor == 5 and dungeon.boss is not None
                and not self._coop_dungeon and not self._survival_active
                and not self._daily_active and not self._burning_active
                and self._prologue is None):
            dungeon.boss.configure_first_guardian(entry_level)

    def _configure_chapter_encounter(self, dungeon, start):
        if (self.floor in (2, 4) and self._chapter_route_enabled()
                and not self._daily_active and not self._pending_net and self.net is None):
            if introduce_chapter_encounter(dungeon, start, self.floor, self._enemy_data):
                self.messages.append((t('chapter_ranged_hint' if self.floor == 2
                                        else 'chapter_shield_hint'), 'info'))

    def _load_floor(self, is_new_game=False, guardian_entry_level=None):
        self._skill_link_hits = 0
        self._skill_link_ms = 0.0
        self._echo_hint_ms = 0
        self._echo_hint_cache_key = None
        self._echo_hint_path = ()
        # 엔들리스(심연): 999 클리어 후엔 999 너머로 하강 허용
        if not self._records.get('game_cleared', False):
            self.floor = min(self.floor, MAX_FLOOR)
        self._quest_on_floor(min(self.floor, MAX_FLOOR))   # reach_floor 퀘스트 추적
        self.vfx_loot.clear()          # 이전 층 전리품 연출 정리
        # co-op: 공유 시드로 결정론적 생성. 프롭·적까지 양쪽 동일하도록 이 층 동안
        # 시드를 유지(엔트로피 복귀는 co-op 종료 시). net_id 인덱스 매칭에 필수.
        if self._coop_seed is not None:
            import random as _r
            _r.seed(self._coop_seed)
        dungeon, start = generate_dungeon(MAP_WIDTH, MAP_HEIGHT, self.floor,
                                          self._enemy_data, self._item_data)
        self.dungeon  = dungeon
        entry_level = guardian_entry_level if guardian_entry_level is not None else (1 if is_new_game else self.player.level)
        self._configure_solo_first_guardian(dungeon, entry_level)
        self._configure_chapter_encounter(dungeon, start)
        self._apply_coop_difficulty(dungeon)   # co-op이면 적 강화(싱글보다 어렵게)
        self._theme   = get_theme(self.floor)
        if is_new_game:
            self.player = Player(*start,
                                 char_class=getattr(self, '_char_class', 'warrior'),
                                 char_name=getattr(self, '_char_name', 'Hero'))
            self.player.appearance = dict(getattr(self, '_char_appearance', None)
                                          or {'skin': 0, 'hair': 0, 'haircol': 0})
            self._apply_relic_bonus()
            self.messages.append((t('welcome'), 'good'))
            # 팁이 켜져 있으면 상황별 튜토리얼 카드가 안내를 대신하므로 로그 덤프는 생략.
            # 팁이 꺼져 있으면(숙련 유저) 기존 한 줄 요약 힌트만 남긴다.
            if not self._settings.get('tips', True):
                self.messages.append((t('wasd_hint'), 'info'))
                _hint = {'archer': 'archer_hint', 'mage': 'mage_hint',
                         'axeman': 'axeman_hint'}.get(
                    self.player.char_class, 'combat_hint')
                self.messages.append((t(_hint), 'info'))
        else:
            self.player.x, self.player.y = start
            self.messages.append((t('floor_arrive', self.floor), 'good'))
            if is_new_theme(self.floor):
                self.messages.append((t('new_theme', self._theme['name']), 'info'))
            if self.floor == 6 and not self._coop_dungeon and not self._is_test_mode:
                self.messages.append((t('chapter_two'), 'good'))
                self.messages.append((t('chapter_two_goal'), 'info'))
                self.animator.add(BannerAnim(t('chapter_two'), (255,220,150), y=105,size=16,duration_ms=2800))
            if dungeon.is_boss_floor:
                self.messages.append((t('boss_incoming'), 'bad'))
                self.audio.play('boss_appear')
            elif dungeon.has_shop:
                self.messages.append((t('shop_floor'), 'info'))
            if not self._is_test_mode and not self._coop_dungeon:
                self._do_autosave(in_town=False)
                self.messages.append((t('auto_saved'), 'info'))
                self.audio.play('save')
        self.camera = Camera(MAP_WIDTH, MAP_HEIGHT)
        self.camera.center_on(self.player.x, self.player.y)
        self._apply_map_fx()        # 테마별 지진/왜곡 설정 (컨베이어는 생성기)
        # 펫: 층 이동 시 위치 재동기화 (신규게임이면 아직 미해금)
        if self._pet:
            self._pet.snap_to(self.player.x, self.player.y)
            self._pet_trail = [(self.player.x, self.player.y)]
        elif self.player and self.player.is_pet_unlocked:
            self._attach_pet()
        if self._is_test_mode:
            self.dungeon.reveal_all()
        else:
            self._reveal_player()

        # 파괴 가능 프롭 + 보물 고블린 (리스폰 카운트 산정 전에 스폰)
        self._spawn_floor_props()

        # co-op: 결정론적 생성이라 양쪽 적 목록이 동일 → 인덱스로 안정적 net_id 부여
        if self._coop_dungeon:
            for i, e in enumerate(self.dungeon.enemies):
                e.net_id = i
            # 클라: 적 피해를 로컬 적용하지 않고 호스트에 인텐트로 전달(권위=호스트)
            if self.net is not None and not self.net.is_host:
                for e in self.dungeon.enemies:
                    self._wrap_client_enemy_damage(e)

        # 리스폰 설정: 보스·프롭·고블린 제외 초기 몬스터 수를 최대치로 고정
        self._respawn_max      = sum(1 for e in self.dungeon.enemies
                                     if not e.is_boss and not e.is_prop and not e.flee)
        self._respawn_timer_ms = self._RESPAWN_INTERVAL
        # 던전 문 관문 설정 (리스폰 기준치 확정 후 — '생존의 방'이 기준치를 증폭시킨다)
        self._spawn_door_gate()
        if self._chapter_route_enabled():
            self._respawn_max = 0  # finite early-floor encounters, no repeat challenge farming
            self._apply_chapter_route()
        # The chapter payoff is a readable, one-time celebration after B5.
        # The new floor and gained ranks have already been saved above.
        if self.floor == 6 and self._memory_reward is not None:
            self.state = 'memory_reward'


    def _emit_goblin_sparkle(self, enemy):
        """보물 고블린 주변 금색 반짝임 파티클 (순수 연출)."""
        from core.particles import Particle
        ts = TILE_SIZE
        wx = enemy.x * ts + ts * 0.5 + random.uniform(-8, 8)
        wy = enemy.y * ts + ts * 0.4 + random.uniform(-6, 6)
        self.animator.particles._add(Particle(
            wx, wy, random.uniform(-15, 15), random.uniform(-45, -15),
            drag=2.0, grav=-0.15, life_ms=random.randint(280, 480),
            r0=2, r1=1, c0=(255, 230, 120), c1=(230, 160, 30),
            a0=220, a1=0, glow=True,
        ))

    # ─────────────── 프롭 / 보물 고블린 스폰 ─────────────────────────
    def _spawn_floor_props(self):
        """항아리·나무상자 3~6개 + 8% 확률 보물 고블린 배치."""
        from entities.enemy import Enemy
        dungeon = self.dungeon

        def _free_tile(min_player_dist=0):
            for _ in range(60):
                room = random.choice(dungeon.rooms)
                x = random.randint(room.x + 1, room.x + room.w - 2)
                y = random.randint(room.y + 1, room.y + room.h - 2)
                if (dungeon.is_walkable(x, y)
                        and not dungeon.get_enemy_at(x, y)
                        and not dungeon.get_item_at(x, y)
                        and (x, y) != (self.player.x, self.player.y)
                        and (x, y) != dungeon.stairs_pos
                        and abs(x - self.player.x) + abs(y - self.player.y) >= min_player_dist):
                    return x, y
            return None

        if not dungeon.rooms:
            return
        # ── 항아리/상자 (밟아 부수는 소소한 보상) ──
        for _ in range(random.randint(3, 6)):
            pos = _free_tile()
            if pos is None:
                continue
            key = random.choice(('pot', 'pot', 'crate'))
            d = dict(self._enemy_data[key])
            d['key'] = key
            d['gold_drop'] = random.randint(2, 6) + self.floor // 3
            dungeon.enemies.append(Enemy(pos[0], pos[1], d))
        # ── 보물 고블린 (8%, 보스층 제외) ──
        if not dungeon.is_boss_floor and random.random() < 0.08:
            pos = _free_tile(min_player_dist=12)
            if pos:
                d = dict(self._enemy_data['treasure_goblin'])
                d['key'] = 'treasure_goblin'
                d['hp'] = 12 + self.floor * 3          # 층 비례 — 몇 대는 맞아야 잡힘
                d['gold_drop'] = 60 + self.floor * 25 + random.randint(0, 40)
                dungeon.enemies.append(Enemy(pos[0], pos[1], d))
                self.messages.append((t('goblin_spawn'), 'warn'))
                self.audio.play('shop_open')

    # ── 던전 문 관문: 층수 구간별로 다른 통과 조건 ──────────────────────
    _BOUNTY_HP_MUL = 1.6
    _BOUNTY_GOLD_MUL = 3.0
    _GATE_SURVIVAL_MS = 45000.0
    _GATE_DRIVE_NEED = 5
    # (최소 층수, 관문 종류) — floor 이상인 첫 항목을 사용(높은 층 우선)
    _GATE_TIERS = ((900, 'abyss_trial'), (700, 'drive'), (500, 'survival'),
                  (200, 'dual_bounty'), (100, 'blind_choice'), (50, 'kill_quota'),
                  (20, 'bounty'))

    def _gate_type_for_floor(self, floor):
        for min_floor, gtype in self._GATE_TIERS:
            if floor >= min_floor:
                return gtype
        return None

    def _spawn_door_gate(self):
        """비-보스 층 진입 시 층수에 맞는 던전 문 관문을 설정한다."""
        self._door_locked = False
        self._gate = None
        if self._in_town or self.dungeon.is_boss_floor:
            return
        gtype = self._gate_type_for_floor(self.floor)
        if gtype is None:
            return
        ok = {
            'bounty':       lambda: self._gate_setup_bounty(1),
            'dual_bounty':  lambda: self._gate_setup_bounty(2),
            'kill_quota':   self._gate_setup_kill_quota,
            'blind_choice': self._gate_setup_blind_choice,
            'survival':     self._gate_setup_survival,
            'drive':        self._gate_setup_drive,
            'abyss_trial':  self._gate_setup_abyss_trial,
        }[gtype]()
        if not ok:
            return
        self._door_locked = True
        intro_key = f'gate_intro_seen_{gtype}'
        if not self._records.get(intro_key, False):
            self._records[intro_key] = True
            self.messages.append((t(f'gate_intro_1_{gtype}'), 'warn'))
            self.messages.append((t(f'gate_intro_2_{gtype}'), 'info'))
            self.animator.add(BannerAnim(t(f'gate_intro_banner_{gtype}'), (235, 90, 70),
                                         y=100, size=28, duration_ms=2400))
            self.audio.play('boss_appear')

    def _gate_pick_bounty_targets(self, count):
        """살아있는 적 중 count마리를 골라 현상금 마커로 지정(HP/골드 증폭)."""
        candidates = [e for e in self.dungeon.enemies
                     if e.is_alive() and not e.is_prop and not e.flee]
        if len(candidates) < count:
            return None
        targets = random.sample(candidates, count)
        for tgt in targets:
            tgt.is_bounty = True
            tgt.max_hp = int(tgt.max_hp * self._BOUNTY_HP_MUL)
            tgt.hp = tgt.max_hp
            tgt.gold_drop = int(tgt.gold_drop * self._BOUNTY_GOLD_MUL)
        return targets

    def _gate_setup_bounty(self, count):
        targets = self._gate_pick_bounty_targets(count)
        if not targets:
            return False
        self._gate = {'type': 'bounty' if count == 1 else 'dual_bounty', 'remaining': count}
        names = ' / '.join(tg.name for tg in targets)
        key = 'bounty_marked' if count == 1 else 'bounty_marked_multi'
        self.messages.append((t(key, names), 'warn'))
        return True

    def _gate_setup_kill_quota(self):
        total = sum(1 for e in self.dungeon.enemies
                   if e.is_alive() and not e.is_prop and not e.flee)
        if total < 1:
            return False
        need = max(1, math.ceil(total * 0.7))
        self._gate = {'type': 'kill_quota', 'need': need, 'done': 0}
        self.messages.append((t('gate_quota_marked', need), 'warn'))
        return True

    def _gate_setup_blind_choice(self):
        self._gate = {'type': 'blind_choice', 'resolved': False}
        return True

    def _gate_setup_survival(self):
        self._gate = {'type': 'survival', 'ms': self._GATE_SURVIVAL_MS,
                      'orig_max': self._respawn_max, 'orig_interval': self._RESPAWN_INTERVAL}
        self._respawn_max = int(self._respawn_max * 1.6) + 2
        self._RESPAWN_INTERVAL = max(2500, int(self._RESPAWN_INTERVAL * 0.5))
        return True

    def _gate_setup_drive(self):
        self._gate = {'type': 'drive', 'need': self._GATE_DRIVE_NEED, 'done': 0}
        return True

    def _gate_setup_abyss_trial(self):
        total = sum(1 for e in self.dungeon.enemies
                   if e.is_alive() and not e.is_prop and not e.flee)
        targets = self._gate_pick_bounty_targets(2)
        if not targets or total < 3:
            return False
        need = max(1, math.ceil(total * 0.8))
        self._gate = {'type': 'abyss_trial', 'remaining': 2, 'need': need, 'done': 0}
        names = ' / '.join(tg.name for tg in targets)
        self.messages.append((t('gate_abyss_marked', names, need), 'warn'))
        return True

    def _gate_on_kill(self, enemy):
        """적 처치 시 관문 진행도 갱신."""
        g = self._gate
        if g is None or enemy.is_prop or not self._door_locked:
            return
        gtype = g['type']
        if enemy.is_bounty and gtype in ('bounty', 'dual_bounty', 'abyss_trial'):
            g['remaining'] = max(0, g.get('remaining', 1) - 1)
            self.messages.append((t('bounty_cleared', enemy.name), 'good'))
        if gtype in ('kill_quota', 'abyss_trial'):
            g['done'] = g.get('done', 0) + 1
        self._check_gate_cleared()

    def _check_gate_cleared(self):
        g = self._gate
        if g is None or not self._door_locked:
            return
        gtype = g['type']
        if gtype in ('bounty', 'dual_bounty'):
            cleared = g['remaining'] <= 0
        elif gtype in ('kill_quota', 'drive'):
            cleared = g['done'] >= g['need']
        elif gtype == 'survival':
            cleared = g['ms'] <= 0
        elif gtype == 'abyss_trial':
            cleared = g['remaining'] <= 0 and g['done'] >= g['need']
        elif gtype == 'blind_choice':
            cleared = g.get('resolved', False)
        else:
            cleared = False
        if cleared:
            self._unlock_gate()

    def _unlock_gate(self):
        g = self._gate
        if g and g['type'] == 'survival':
            self._respawn_max = g.get('orig_max', self._respawn_max)
            self._RESPAWN_INTERVAL = g.get('orig_interval', self._RESPAWN_INTERVAL)
        self._door_locked = False
        self.messages.append((t('gate_cleared_msg'), 'good'))
        self.animator.add(BannerAnim(t('bounty_cleared_banner'), (255, 200, 90),
                                     y=110, size=26, duration_ms=1800))
        self.audio.play('levelup')

    def _open_gate_locked_dialog(self):
        """잠긴 던전 문에 부딪혔을 때 — 마을 대화창과 같은 스타일로 관문별 상세 설명."""
        g = self._gate
        gtype = g['type'] if g else 'bounty'
        args = ()
        if gtype in ('kill_quota', 'drive'):
            args = (g['done'], g['need'])
        elif gtype == 'dual_bounty':
            args = (g['remaining'],)
        elif gtype == 'survival':
            args = (max(0, int(g['ms'] / 1000)) + 1,)
        elif gtype == 'abyss_trial':
            args = (g['remaining'], g['done'], g['need'])
        self._dialog = {'qid': None, 'mode': 'info',
                        'npc_name': t('bounty_door_name'),
                        'text': t(f'gate_detail_{gtype}', *args),
                        'start': pygame.time.get_ticks()}
        self.state = 'dialog'
        self.audio.play('menu_select')

    # ── 봉인된 선택 (100층+): 3택1 블라인드 픽 ──────────────────────────
    _GATE_CHOICE_EFFECTS = ('atk_buff', 'full_heal', 'gold_bonus', 'sp_refill', 'risky_power')

    def _open_gate_choice(self):
        g = self._gate
        g['options'] = random.sample(self._GATE_CHOICE_EFFECTS, 3)
        g['cursor'] = 0
        self.state = 'gate_choice'
        self.audio.play('shop_open')

    def _handle_gate_choice_action(self, action):
        g = self._gate
        if g is None:
            return
        ty = action['type']
        if ty == 'use_item' and 0 <= action.get('slot', -1) < len(g['options']):
            g['cursor'] = action['slot']
            self._handle_gate_choice_action({'type':'confirm'})
        elif ty == 'move' and action.get('dx'):
            g['cursor'] = (g['cursor'] + action['dx']) % len(g['options'])
            self.audio.play('menu_select')
        elif ty == 'confirm':
            effect = g['options'][g['cursor']]
            msg = self._gate_choice_apply(effect)
            g['resolved'] = True
            self.messages.append((msg, 'good'))
            self._unlock_gate()
            self.state = 'playing'

    def _gate_choice_apply(self, effect):
        p = self.player
        if effect == 'atk_buff':
            p.atk_bonus_pct = max(p.atk_bonus_pct, 0.25)
            p.atk_bonus_ms = max(p.atk_bonus_ms, 30000)
            return t('gate_choice_result_atk_buff')
        if effect == 'full_heal':
            p.hp = p.max_hp
            return t('gate_choice_result_full_heal')
        if effect == 'gold_bonus':
            bonus = 50 + self.floor * 3
            p.gold += bonus
            self._gold_flash_ms = 220
            return t('gate_choice_result_gold_bonus', bonus)
        if effect == 'sp_refill':
            p.stamina = p.stamina_max
            return t('gate_choice_result_sp_refill')
        # risky_power: 즉시 체력 30% 소모 대신 강력한 공격 버프
        dmg = max(1, int(p.max_hp * 0.3))
        p.hp = max(1, p.hp - dmg)
        p.atk_bonus_pct = max(p.atk_bonus_pct, 0.5)
        p.atk_bonus_ms = max(p.atk_bonus_ms, 45000)
        return t('gate_choice_result_risky', dmg)

    def _render_gate_choice(self):
        """봉인된 선택 — 3개의 봉인 문양 중 하나를 블라인드로 고른다."""
        g = self._gate
        s = self.screen
        bw, bh = 360, 180
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA); panel.fill((18, 14, 26, 245))
        s.blit(panel, (bx, by))
        pygame.draw.rect(s, (200, 140, 230), (bx, by, bw, bh), 2, border_radius=8)
        title = self.hud.font_md.render(t('gate_choice_title'), True, (224, 198, 246))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 10))
        sub = self.hud.font_sm.render(t('gate_choice_sub'), True, (170, 160, 190))
        s.blit(sub, (bx + (bw - sub.get_width()) // 2, by + 36))
        box_w, box_h, gap = 90, 90, 16
        total_w = box_w * 3 + gap * 2
        ox = bx + (bw - total_w) // 2
        oy = by + 62
        ticks = pygame.time.get_ticks()
        for i in range(3):
            cx = ox + i * (box_w + gap)
            sel = i == g.get('cursor', 0)
            col = (235, 200, 110) if sel else (140, 120, 160)
            if sel:
                pygame.draw.rect(s, (46, 34, 56), (cx, oy, box_w, box_h), border_radius=8)
            pygame.draw.rect(s, col, (cx, oy, box_w, box_h), 2, border_radius=8)
            pulse = int(3 * math.sin(ticks * 0.006 + i))
            pygame.draw.circle(s, col, (cx + box_w // 2, oy + box_h // 2), 22 + pulse, 2)
            num = self.hud.font_lg.render(str(i + 1), True, col)
            s.blit(num, (cx + box_w // 2 - num.get_width() // 2,
                        oy + box_h // 2 - num.get_height() // 2))
        hint = self.hud.font_sm.render(t('gate_choice_hint'), True, (150, 140, 170))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 20))

    def _draw_gate_status(self):
        """상단에 현재 던전 문 관문의 진행 상태를 표시."""
        g = self._gate
        if g is None:
            return
        gtype = g['type']
        if gtype in ('bounty', 'dual_bounty'):
            label = t('gate_status_bounty', g['remaining'])
            frac = None
        elif gtype in ('kill_quota', 'drive'):
            label = t('gate_status_progress', g['done'], g['need'])
            frac = min(1.0, g['done'] / max(1, g['need']))
        elif gtype == 'survival':
            label = t('gate_status_survival', max(0, int(g['ms'] / 1000)) + 1)
            frac = 1.0 - max(0.0, min(1.0, g['ms'] / self._GATE_SURVIVAL_MS))
        elif gtype == 'abyss_trial':
            label = t('gate_status_abyss', g['remaining'], g['done'], g['need'])
            frac = min(1.0, g['done'] / max(1, g['need']))
        else:
            return
        col = (255, 110, 90)
        f = self.hud.font_sm
        ts_ = f.render('🔒 ' + label, True, col)
        bw = max(180, ts_.get_width() + 28)
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (78 if self._ult_active is not None else 40)
        panel = pygame.Surface((bw, 30), pygame.SRCALPHA)
        panel.fill((20, 10, 10, 200))
        self.screen.blit(panel, (bx, by))
        pygame.draw.rect(self.screen, col, (bx, by, bw, 30), 2, border_radius=6)
        self.screen.blit(ts_, (bx + (bw - ts_.get_width()) // 2, by + 3))
        if frac is not None:
            pygame.draw.rect(self.screen, (40, 20, 20), (bx + 6, by + 23, bw - 12, 4), border_radius=2)
            pygame.draw.rect(self.screen, col, (bx + 6, by + 23, int((bw - 12) * frac), 4), border_radius=2)

    def _draw_tutorial(self):
        """신규 유저 온보딩 팁 카드 — 화면 하단 중앙에 제목+본문(등장/퇴장 페이드)."""
        tp = self._tut_active
        if tp is None:
            return
        title = tp['title']
        body_lines = self._wrap_text(tp['body'], self.hud.font_sm, 400)
        # 등장 0.3s 페이드 인 / 마지막 0.6s 페이드 아웃
        elapsed = self._TUT_MS - tp['ms']
        if elapsed < 300:
            alpha = elapsed / 300
        elif tp['ms'] < 600:
            alpha = tp['ms'] / 600
        else:
            alpha = 1.0
        a = int(255 * max(0.0, min(1.0, alpha)))
        if a < 6:
            return
        bw = 440
        bh = 44 + len(body_lines) * 18 + 14
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + GAME_H - bh - 18
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
        panel.fill((16, 18, 30, int(a * 0.86)))
        self.screen.blit(panel, (bx, by))
        pygame.draw.rect(self.screen, (150, 190, 240, a), (bx, by, bw, bh), 2, border_radius=8)
        # 좌측 전구 아이콘(💡 대체 — 노란 원)
        pygame.draw.circle(self.screen, (255, 220, 110), (bx + 20, by + 22), 8)
        pygame.draw.circle(self.screen, (255, 245, 190), (bx + 20, by + 22), 4)
        tsurf = self.hud.font_md.render(t('tut_prefix') + title, True, (255, 226, 130))
        tsurf.set_alpha(a)
        self.screen.blit(tsurf, (bx + 38, by + 8))
        yy = by + 34
        for ln in body_lines:
            ls = self.hud.font_sm.render(ln, True, (222, 228, 238))
            ls.set_alpha(a)
            self.screen.blit(ls, (bx + 20, yy))
            yy += 18

    # ─────────────── 이벤트 / 입력 ───────────────────────────────────
    _REWARD_CHOICE_STATES = frozenset(('chapter_blessing','chapter_route','survival_augment',
                                       'survival_upgrade','gate_choice'))

    def _handle_events(self, dt):
        if self.state == 'memory_reward':
            prologue.reward_events(self, dt)
            return
        if self._prologue is not None:
            prologue.events(self, dt)
            return
        initial_state = self.state
        was_intro = self.state == 'chapter_intro'
        for event in pygame.event.get():
            self.input.observe_event(event, text_input=(self.state == 'char_create'
                or self._chat_open or self._mp_join_open
                or (self.state == 'menu' and self._menu_page == 'multiplayer')))
            if event.type == pygame.QUIT:
                self._quit_game()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # 버리기 확인 대화상자 처리 (최우선)
                if self._inv_confirm_idx is not None:
                    _, yes_r, _ = self._inv_confirm_rects()
                    if yes_r.collidepoint(event.pos):
                        self._discard_inventory_item(self._inv_confirm_idx)
                    self._inv_confirm_idx = None
                elif self.state == 'chapter_intro':
                    if self._chapter_intro_button().collidepoint(event.pos):
                        self._begin_chapter_intro()
                elif self.state == 'menu':
                    self._handle_menu_click(event.pos)
                elif self.state == 'char_create':
                    self._handle_char_create_click(event.pos)
                elif self.state == 'paused':
                    self._handle_pause_click(event.pos)
                elif self.state in ('survival_upgrade','gate_choice'):
                    rects = self._survival_upgrade_card_rects() if self.state=='survival_upgrade' else self._gate_choice_card_rects()
                    for i,rect in enumerate(rects):
                        if rect.collidepoint(event.pos):
                            if self.state=='survival_upgrade':
                                self._handle_survival_upgrade_action({'type':'use_item','slot':i})
                            else:
                                self._handle_gate_choice_action({'type':'use_item','slot':i})
                            break
                elif self.state in ('survival_augment', 'chapter_blessing', 'chapter_route'):
                    for i, rect in enumerate(self._draft_card_rects()):
                        if rect.collidepoint(event.pos):
                            if self.state == 'chapter_blessing':
                                self._chapter_pick(i)
                            elif self.state == 'chapter_route':
                                self._chapter_route_pick(i)
                            elif i < len(self._aug_choices):
                                self._aug_cursor = i
                                self._handle_survival_augment_action({'type': 'confirm'})
                            break
                elif self.state == 'inventory':
                    # 카테고리 탭 클릭이면 전환하고 드래그 안 함
                    _tab_hit = next((ci for ci, r in enumerate(self._inv_tab_rects())
                                     if r.collidepoint(event.pos)), None)
                    if _tab_hit is not None:
                        self._inv_set_cat(_tab_hit)
                        self._inv_drag_idx = None
                    else:
                        # 드래그 시작 — 뷰 위치를 실제 인벤 인덱스로 변환해 보관
                        _vp = self._inv_slot_at(event.pos)
                        self._inv_drag_idx = (self._inv_real_idx(_vp)
                                              if _vp is not None else None)
                    self._inv_drag_start = event.pos
                    self._inv_drag_pos   = event.pos
                elif self.state == 'equipment':
                    self._handle_equipment_click(event.pos)

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if self._inv_confirm_idx is None and \
                        self.state == 'inventory' and self._inv_drag_idx is not None:
                    moved = max(abs(event.pos[0] - self._inv_drag_start[0]),
                                abs(event.pos[1] - self._inv_drag_start[1]))
                    pw, ph, bx, by = self._inv_layout()
                    in_panel = pygame.Rect(bx, by, pw, ph).collidepoint(event.pos)
                    if self._inv_trash_rect().collidepoint(event.pos):
                        # 버리기 존에 드롭 → 확인 대화상자
                        self._start_discard_confirm(self._inv_drag_idx)
                    elif moved >= 20 and not in_panel:
                        # 패널 밖으로 드래그 → 확인 대화상자
                        self._start_discard_confirm(self._inv_drag_idx)
                    elif moved < 8:
                        # 이동 없음 → 일반 클릭
                        self._handle_inventory_click(event.pos)
                    self._inv_drag_idx = None

            elif event.type == pygame.MOUSEMOTION:
                if self.state == 'inventory' and self._inv_drag_idx is not None:
                    self._inv_drag_pos = event.pos

            elif event.type == pygame.KEYDOWN:
                if self.state == 'chapter_intro':
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._begin_chapter_intro()
                elif (event.key == pygame.K_h and self.state == 'playing'
                        and self._chapter_route_enabled()
                        and getattr(self.player, 'memory_journey', False)
                        and not getattr(self.player, 'chapter_blessing_pending', False)):
                    self._echo_hint_ms = 10000
                    self._echo_hint_cache_key = None
                    self.audio.play('menu_select')
                elif self._mp_join_open:
                    self._handle_join_key(event.key, event.unicode)
                elif self._chat_open:
                    self._handle_chat_key(event.key, event.unicode)
                elif (event.key == pygame.K_t and self.net is not None
                        and (self._in_town or self._coop_dungeon)
                        and self.state == 'playing'
                        and not self._skillbook_open and not self._enhance_open):
                    self._chat_open = True
                    self._chat_text = ''
                elif self._skillbook_open:
                    self._handle_skillbook_key(event.key)
                elif self._enhance_open:
                    self._handle_enhance_key(event.key)
                elif self.state == 'storage' and event.key == pygame.K_u:
                    self._upgrade_storage()       # 창고 용량 확장
                elif self._inv_confirm_idx is not None:
                    if event.key in (pygame.K_y, pygame.K_RETURN):
                        self._discard_inventory_item(self._inv_confirm_idx)
                        self._inv_confirm_idx = None
                    elif event.key in (pygame.K_n, pygame.K_ESCAPE):
                        self._inv_confirm_idx = None
                elif self.state == 'inventory' and event.key == pygame.K_TAB:
                    self._inv_set_cat((self._inv_cat + 1) % len(self._INV_CATS))
                elif self.state == 'inventory' and event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                    _ri = self._inv_real_idx(self._inv_sel)
                    if _ri is not None:
                        self._start_discard_confirm(_ri)
                elif self.state == 'char_create':
                    self._handle_char_create_key(event.key, event.unicode)
                elif (self.state == 'menu' and self._menu_page == 'main'
                        and event.key == pygame.K_v):
                    self._launch_survival()
                elif self.state == 'survival_over' and event.key == pygame.K_r:
                    self._survival_restart()
                elif self.state == 'survival_over' and event.key == pygame.K_l:
                    # 결과 화면에서 리더보드 열람 (ESC로 복귀) — 일일이면 일일 보드
                    self._open_ranking(
                        return_state='survival_over',
                        start_name=('survival_coop' if self._survival_coop
                                    else 'survival_daily' if self._daily_active
                                    else 'survival_score'))
                elif (event.key == pygame.K_c
                        and self.state in ('survival_over', 'survival_augment')):
                    self._open_evo_codex(self.state)   # 진화 도감 (ESC로 복귀)
                elif (self.state == 'menu' and self._menu_page == 'multiplayer'
                        and ((event.unicode and (event.unicode.isalnum()
                                                 or event.unicode == '.'))
                             or event.key == pygame.K_BACKSPACE)):
                    self._handle_mp_key(event.key, event.unicode)
                elif (self.state == 'menu' and self._menu_page == 'main'
                        and event.key == pygame.K_DELETE):
                    if self._menu_sel < len(self._cards):
                        c = self._cards[self._menu_sel]
                        if c.get('exists'):
                            self._delete_card(c['slot'])
                elif event.key == pygame.K_j:
                    # 정복 일지 토글 (플레이/마을·창고·주막에서 열람)
                    if self.state == 'journal':
                        self._close_journal()
                    elif self.state in ('playing', 'storage', 'inn'):
                        self._open_journal()
                elif self._is_test_mode and event.key == pygame.K_LEFTBRACKET:
                    # [TEST] 현재 층 테마 클리어 +1
                    self._record_theme_clear_for(self.floor)
                    self.messages.append(('[TEST] 테마 클리어 +1 (일지 J)', 'good'))
                elif self._is_test_mode and event.key == pygame.K_RIGHTBRACKET:
                    # [TEST] 999 마스터 정산 강제 발동
                    self._check_game_complete()
                elif self._is_test_mode and event.key == pygame.K_BACKSLASH:
                    # [TEST] 테스트 기록 초기화
                    from core.save_load import save_records
                    self._records = {**self._records, 'theme_clears': {},
                                     'game_cleared': False, 'unlocked_titles': [],
                                     'active_title': '', 'ng_plus': 0, 'tutorial_seen': []}
                    save_records(self._records)
                    self._gold_mult = 1.0; self._title_badge = False
                    self.messages.append(('[TEST] 기록 초기화됨', 'info'))
                elif self._is_test_mode and event.key == pygame.K_c \
                        and self.state == 'playing' and not self._in_town:
                    self._start_collapse()             # [TEST] 붕괴 추격 발동
                    self.messages.append(('[TEST] 붕괴 시작 (C)', 'bad'))
                elif event.key == pygame.K_c and self.state in ('angler', 'farm_menu', 'ranch_menu'):
                    # 생활 도감 열람 — 어느 메뉴에서 눌렀는지에 따라 해당 탭으로 진입
                    self._codex_tab = {'angler': 0, 'farm_menu': 1, 'ranch_menu': 2}[self.state]
                    self.state = 'life_codex'
                    self.audio.play('menu_select')
                elif event.key == pygame.K_b and self.state in ('playing', 'storage', 'inn'):
                    self._open_pet_status()          # 펫 상태창 (B)
                elif event.key == pygame.K_v and self.state == 'playing' and not self._in_town:
                    self._toggle_pet()               # 펫 소환/해제 (V)
                elif self.state == 'pet':
                    self._handle_pet_key(event.key)
                elif self.state == 'credits':        # 크레딧: 아무 키 → 스킵
                    self._finish_credits()

        # No carryover from transition frame: mouse confirm cannot also activate a
        # held game control, and new rewards never accept inputs from their opening frame.
        if self.state != initial_state and (initial_state in self._REWARD_CHOICE_STATES or
                                            self.state in self._REWARD_CHOICE_STATES):
            self.input.update(dt)
            return
        # Intro consumes its confirmation; do not also swing on the same event.
        if was_intro or self.state == 'chapter_intro':
            self.input.update(dt)
            return

        # 캐릭터 생성 화면은 raw 키 입력 전용 — 액션 처리 건너뜀
        if self.state == 'char_create':
            return

        # 채팅/코드입력 중에는 이동/행동 억제 (WASD가 글자로 들어가게)
        if self._chat_open or self._mp_join_open:
            self.input.update(dt)   # 내부 타이머 유지용으로 소비만
            return

        dispatch_state = self.state
        for action in self.input.update(dt):
            if self.state != dispatch_state and (self.state in self._REWARD_CHOICE_STATES or
                                                  dispatch_state in self._REWARD_CHOICE_STATES):
                break
            t = action['type']

            if t == 'escape':
                if self._skillbook_open:
                    if self._skillbook_equip_mode:
                        self._skillbook_equip_mode = False
                        self._skillbook_target_slot = None
                    else:
                        self._skillbook_open = False
                    continue
                if self._enhance_open:
                    self._enhance_open = False
                    continue
                if self._inv_confirm_idx is not None:
                    self._inv_confirm_idx = None
                elif self.state in ('inventory', 'equipment'):
                    self._inv_drag_idx = None
                    self.state = 'playing'
                elif self.state == 'shop':
                    self.state = 'playing'
                elif self.state == 'life_codex':
                    self.state = 'playing'              # 생활 도감은 바로 플레이로 복귀
                elif self.state == 'evo_codex':
                    self.state = getattr(self, '_codex_return', 'survival_over')
                elif self.state == 'coop_mode_choice':
                    self.state = 'playing'              # 모드 선택 취소 → 마을로
                elif self.state == 'guide':
                    if self._guide_level == 1:
                        self._guide_level = 0           # 소분류 → 대분류로 복귀
                    else:
                        self.state = 'playing'
                elif self.state == 'ranking':
                    self.state = getattr(self, '_rank_return', 'playing')
                elif self.state in ('storage', 'inn', 'questlog', 'farm_menu',
                                    'altar', 'angler', 'fishing', 'ranch_menu',
                                    'advance'):
                    self.state = 'playing'
                elif self.state == 'journal':
                    self._close_journal()
                elif self.state == 'pet':
                    self._close_pet_status()
                elif self.state == 'dialog':
                    self._dialog_close(declined=True)
                elif self.state == 'paused':
                    self.state = 'playing'
                elif self.state == 'playing':
                    self._pause_sel = 0
                    self.state = 'paused'
                elif self.state == 'menu':
                    if self._menu_page == 'mp_help':
                        self._menu_page = 'multiplayer'
                    elif self._menu_page in ('settings', 'multiplayer'):
                        self._menu_page = 'main'
                    elif self._menu_page == 'coop_select':
                        self._cancel_pending_net()   # co-op 캐릭터 선택 취소
                        self._menu_page = 'main'
                    elif self._menu_page == 'survival_select':
                        self._menu_page = 'main'     # 무한 생존 캐릭터 선택 취소
                    elif self._pending_net is not None:
                        self._cancel_pending_net()
                    else:
                        self._quit_game()
                elif self.state == 'survival_over':
                    self._survival_return_menu()
                elif self.state == 'chapter_route':
                    self.state = 'playing'  # back away without paying or choosing
                elif self.state in ('survival_upgrade', 'survival_augment', 'chapter_blessing'):
                    pass   # 드래프트 중 ESC 무시 — 반드시 선택
                elif self.state == 'dead':
                    self._quit_game()
                continue

            if self.state == 'menu':
                self._handle_menu_action(action)
            elif self.state == 'paused':
                self._handle_pause_action(action)
            elif self.state == 'shop':
                self._handle_shop_action(action)
            elif self.state == 'storage':
                self._handle_storage_action(action)
            elif self.state == 'farm_menu':
                self._handle_farm_menu_action(action)
            elif self.state == 'altar':
                self._handle_altar_action(action)
            elif self.state == 'angler':
                self._handle_angler_action(action)
            elif self.state == 'guide':
                self._handle_guide_action(action)
            elif self.state == 'life_codex':
                self._handle_life_codex_action(action)
            elif self.state == 'gate_choice':
                self._handle_gate_choice_action(action)
            elif self.state == 'coop_mode_choice':
                self._handle_coop_mode_choice_action(action)
            elif self.state == 'survival_upgrade':
                self._handle_survival_upgrade_action(action)
            elif self.state == 'survival_augment':
                self._handle_survival_augment_action(action)
            elif self.state == 'chapter_blessing':
                self._handle_chapter_blessing_action(action)
            elif self.state == 'chapter_route':
                self._handle_chapter_route_action(action)
            elif self.state == 'survival_over':
                if t in ('confirm', 'attack', 'interact', 'ultimate'):
                    self._survival_return_menu()
            elif self.state == 'fishing':
                self._handle_fishing_action(action)
            elif self.state == 'ranch_menu':
                self._handle_ranch_menu_action(action)
            elif self.state == 'inn':
                self._handle_inn_action(action)
            elif self.state == 'ranking':
                self._handle_ranking_action(action)
            elif self.state == 'advance':
                self._handle_advance_action(action)
            elif self.state == 'dialog':
                if t in ('confirm', 'attack', 'interact'):
                    self._dialog_confirm()
            elif self.state == 'questlog':
                if t == 'questlog':
                    self.state = 'playing'
            elif self.state == 'inventory':
                self._handle_inventory_action(action)
            elif self.state == 'equipment':
                self._handle_equipment_action(action)
            elif self.state == 'playing':
                if t == 'inventory':
                    self._inv_sel = 0
                    self.state = 'inventory'
                elif t == 'equipment':
                    self._equip_sel = 0
                    self.state = 'equipment'
                elif t == 'enhance':
                    self._enhance_mode = 'stone'   # P키 = 강화석 모드
                    self._enhance_open = True
                    self._enhance_cursor = 0
                elif t == 'interact':
                    if self._in_town:
                        self._town_interact()
                elif t == 'questlog':
                    self.state = 'questlog'
                    self.audio.play('menu_select')
                elif t == 'skillbook':
                    self._skillbook_open   = not self._skillbook_open
                    self._skillbook_cursor = 0
                elif t in ('move', 'wait', 'attack', 'use_item', 'skill', 'combo_skill', 'ultimate'):
                    if not self._skillbook_open:
                        self._process(action)
            elif self.state == 'dead':
                if t == 'ultimate' and action.get('key') == 'R':
                    self._revive_to_town()

    def _handle_menu_action(self, action):
        if self._menu_page == 'settings':
            self._handle_menu_settings_action(action)
            return
        if self._menu_page == 'multiplayer':
            self._handle_menu_mp_action(action)
            return
        if self._menu_page == 'coop_select':
            self._handle_coop_select_action(action)
            return
        if self._menu_page == 'survival_select':
            self._handle_survival_select_action(action)
            return
        if self._menu_page == 'mp_help':
            if action['type'] in ('wait', 'confirm', 'load'):
                self._menu_page = 'multiplayer'
            return
        typ = action['type']
        n = len(self._cards)
        total = n + 5  # + multiplayer + survival + daily + settings + quit
        if typ == 'move':
            dy = action.get('dy', 0)
            if dy != 0:
                self._menu_sel = (self._menu_sel + dy) % total
                self.audio.play('menu_select')
        elif typ in ('wait', 'confirm', 'load'):
            if self._menu_sel < n:
                self._select_card(self._cards[self._menu_sel])
            elif self._menu_sel == n:
                self._open_multiplayer()
            elif self._menu_sel == n + 1:
                self.audio.play('menu_select')
                self._launch_survival()
            elif self._menu_sel == n + 2:
                self._launch_daily()
            elif self._menu_sel == n + 3:
                self.audio.play('menu_select')
                self._menu_page = 'settings'
                self._menu_settings_sel = 0
            elif self._menu_sel == n + 4:
                self._quit_game()

    def _open_multiplayer(self):
        """멀티플레이(beta) 페이지 진입 — 최근 접속 코드를 미리 채운다."""
        self.audio.play('menu_select')
        self._menu_page = 'multiplayer'
        if os.environ.get('DD_PREVIEW_OFFLINE') == '1':
            self._mp_status = prologue.loc('오프라인 프리뷰: 실제 멀티플레이 비활성', 'Offline preview: live multiplayer disabled')
        self._menu_settings_sel = 0
        recent = self._settings.get('mp_recent') or []
        if recent and not self._mp_ip:
            self._mp_ip = recent[0]

    def _remember_code(self, raw):
        """성공적으로 접속한 코드/IP를 최근 목록에 저장(중복 제거, 최대 5개)."""
        raw = (raw or '').strip()
        if not raw:
            return
        from net.invite import looks_like_code
        if looks_like_code(raw):
            raw = raw.upper()
        recent = [c for c in (self._settings.get('mp_recent') or []) if c != raw]
        recent.insert(0, raw)
        self._settings['mp_recent'] = recent[:5]
        save_settings(self._settings)

    def _handle_menu_mp_action(self, action):
        typ = action['type']
        if typ == 'move':
            dy = action.get('dy', 0)
            if dy != 0:
                self._menu_settings_sel = (self._menu_settings_sel + dy) % 3
                self.audio.play('menu_select')
        elif typ in ('wait', 'confirm', 'load'):
            self._activate_mp_item(self._menu_settings_sel)

    def _activate_mp_item(self, idx):
        if idx == 0:                       # 방 만들기 (호스트)
            self._begin_host()
        elif idx == 1:                     # 친구 참가 (IP 접속)
            self._begin_join()
        else:                              # 뒤로
            self.audio.play('menu_select')
            self._menu_page = 'main'

    def _coop_select_items(self):
        """co-op 캐릭터 선택 팝업 항목: 기존 캐릭터들 + (빈 슬롯 있으면)새 캐릭터 + 뒤로."""
        items = [('slot', c['slot']) for c in self._cards if c.get('exists')]
        empty = next((c['slot'] for c in self._cards if not c.get('exists')), None)
        if empty is not None:
            items.append(('newchar', empty))
        items.append(('back', None))
        return items

    def _handle_coop_select_action(self, action):
        items = self._coop_select_items()
        typ = action['type']
        if typ == 'move':
            dy = action.get('dy', 0)
            if dy != 0:
                self._menu_settings_sel = (self._menu_settings_sel + dy) % len(items)
                self.audio.play('menu_select')
        elif typ in ('wait', 'confirm', 'load'):
            self._activate_coop_select(self._menu_settings_sel)

    def _activate_coop_select(self, idx):
        items = self._coop_select_items()
        if not (0 <= idx < len(items)):
            return
        kind, val = items[idx]
        if kind == 'slot':
            card = next((c for c in self._cards if c['slot'] == val), None)
            if card:
                self._select_card(card)       # 기존 → 이어하기 → _maybe_begin_coop
        elif kind == 'newchar':
            self._open_char_create(val)       # 새 캐릭터 → 생성 후 co-op
        elif kind == 'back':
            self._cancel_pending_net()
            self._menu_page = 'main'

    def _handle_mp_key(self, key, uni):
        """멀티 페이지 입력 필드 편집 (초대 코드=영숫자, 또는 IP=숫자·점).
        코드는 대문자라 입력을 자동 대문자화(IP의 숫자·점은 그대로)."""
        if key == pygame.K_BACKSPACE:
            self._mp_ip = self._mp_ip[:-1]
        elif uni and (uni.isalnum() or uni == '.') and len(self._mp_ip) < 21:
            self._mp_ip += uni.upper()

    def _begin_host(self):
        """소켓 호스트를 열고 초대 코드 생성 후 캐릭터 선택 화면으로."""
        if os.environ.get('DD_PREVIEW_OFFLINE') == '1':
            self._mp_status = prologue.loc('오프라인 프리뷰: 멀티플레이 연결 차단', 'Offline preview: live connection blocked')
            return
        from net.socket_transport import SocketTransport, DEFAULT_PORT
        from net.invite import make_code, local_ip
        if self._mp_connecting:
            return
        try:
            tp = SocketTransport.host(port=DEFAULT_PORT)
        except OSError:
            # 바인드 실패 = 포트 점유(다른 게임 창이 이미 호스트 중 등)
            self._mp_status = t('menu_mp_port_busy')
            return
        # 접속 정보를 담은 초대 코드 생성(우선 LAN IP — 같은 공유기 즉시 가능)
        lan = local_ip()
        self._mp_code = make_code(lan, DEFAULT_PORT)
        self.audio.play('menu_confirm')
        self._pending_net    = ('host', tp)
        self._mp_mode_banner = 'host'
        self._mp_status      = None
        self._menu_page      = 'coop_select'   # 캐릭터 선택 팝업
        self._menu_settings_sel = 0
        # 백그라운드로 UPnP 포트포워딩 시도 → 성공하면 공인 IP로 코드 업그레이드
        self._mp_upnp = 'wait'
        self._start_upnp_forward(lan, DEFAULT_PORT)

    def _start_upnp_forward(self, lan_ip, port):
        import threading
        from net.upnp import PortForward
        from net.invite import make_code

        def worker():
            pf = PortForward(port)
            try:
                ext = pf.setup(lan_ip)     # 공인 IP면 반환, 아니면 None
            except Exception:
                ext = None
            self._mp_forward = pf
            if ext:                        # 인터넷 어디서든 가능 → 코드에 공인 IP
                self._mp_code = make_code(ext, port)
                self._mp_upnp = 'ok'
            else:                          # CGNAT/미지원 → LAN 코드 유지
                self._mp_upnp = 'lan'

        threading.Thread(target=worker, daemon=True).start()

    def _close_upnp_forward(self):
        pf = self._mp_forward
        self._mp_forward = None
        self._mp_upnp = None
        if pf is not None:
            import threading
            threading.Thread(target=pf.close, daemon=True).start()

    def _begin_join(self):
        """초대 코드 또는 IP로 접속을 백그라운드 스레드에서 시도(UI 프리즈 방지)."""
        if os.environ.get('DD_PREVIEW_OFFLINE') == '1':
            self._mp_status = prologue.loc('오프라인 프리뷰: 멀티플레이 연결 차단', 'Offline preview: live connection blocked')
            return
        import threading
        from net.socket_transport import DEFAULT_PORT
        from net.invite import parse_code, looks_like_code
        if self._mp_connecting:
            return
        raw = (self._mp_ip.strip() or '127.0.0.1')
        if looks_like_code(raw):
            parsed = parse_code(raw)
            if parsed is None:
                self._mp_status = t('menu_mp_badcode')
                self.audio.play('no_gold')
                return
            ip, port = parsed
        else:
            ip, port = raw, DEFAULT_PORT
        self._mp_last_target    = raw
        self._mp_connecting     = True
        self._mp_connect_result = None
        self._mp_status         = t('menu_mp_connecting')
        self.audio.play('menu_select')

        def worker():
            from net.socket_transport import SocketTransport
            try:
                tp = SocketTransport.connect(ip, port, timeout=12.0)
                self._mp_connect_result = ('ok', tp)
            except Exception as e:  # noqa: BLE001
                self._mp_connect_result = ('err', str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _mp_poll_connect(self):
        """매 프레임 호출 — 접속 스레드 결과를 확인해 상태를 전이한다."""
        res = self._mp_connect_result
        if res is None:
            return
        self._mp_connect_result = None
        self._mp_connecting     = False
        kind, val = res
        # 게임 중(마을) 참가: 캐릭터 선택 없이 즉시 세션 부착
        if self._mp_join_ingame:
            self._mp_join_ingame = False
            if kind == 'ok':
                self._remember_code(getattr(self, '_mp_last_target', ''))
                self.start_net_session(val, mode='town')
                self.messages.append((t('mp_joined'), 'good'))
                self.audio.play('menu_confirm')
            else:
                self.messages.append((t('menu_mp_failed'), 'warn'))
            return
        if kind == 'ok':
            self._remember_code(getattr(self, '_mp_last_target', ''))
            self._pending_net    = ('join', val)
            self._mp_mode_banner = 'join'
            self._mp_status      = None
            self._menu_page      = 'coop_select'   # 캐릭터 선택 팝업
            self._menu_settings_sel = 0
            self.audio.play('menu_confirm')
        else:
            self._mp_status = t('menu_mp_failed')

    def _cancel_pending_net(self):
        """캐릭터 선택 중 취소 — 열어둔 전송을 닫고 상태 초기화."""
        role_tp = self._pending_net
        self._pending_net    = None
        self._mp_mode_banner = None
        self._mp_status      = None
        self._mp_code        = None
        self._close_upnp_forward()   # 포트포워딩 정리(취소 시)
        if role_tp is not None:
            try:
                role_tp[1].close()
            except Exception:
                pass
        self.audio.play('menu_select')

    def _maybe_begin_coop(self):
        """게임 월드 생성 직후 호출 — co-op 대기 중이면 마을 진입 + 세션 부착."""
        if not self._pending_net:
            return
        role, tp = self._pending_net
        self._pending_net    = None
        self._mp_mode_banner = None
        self._mp_status      = None
        # co-op은 항상 마을에서 시작 — 스테일 co-op던전 상태 제거
        self._coop_dungeon   = False
        self._coop_seed      = None
        self._coop_diff      = None
        if not self._in_town:
            self._enter_town()
        self.start_net_session(tp, mode='town')

    def _select_card(self, card):
        """카드 선택 — 있으면 이어하기, 비었으면 캐릭터 생성."""
        self.audio.play('menu_confirm')
        if card.get('exists'):
            self._continue_game(card['slot'])
        else:
            self._open_char_create(card['slot'])

    def _delete_card(self, slot):
        delete_save(slot)
        self._cards = list_cards()
        if self._save_slot == slot:
            self._save_data = load_game(slot)
        self.audio.play('menu_select')

    # ── 캐릭터 생성 ────────────────────────────────────────────────────
    def _open_char_create(self, slot):
        self._create_slot   = slot
        self._create_class  = 'warrior'
        self._create_name   = ''
        self._create_skin   = 0
        self._create_hair   = 0
        self._create_haircol = 0
        self._create_sel    = 0
        self.state = 'char_create'
        self.audio.play('menu_select')

    def _create_appearance(self):
        return {'skin': self._create_skin, 'hair': self._create_hair,
                'haircol': self._create_haircol}

    def _class_locked(self, char_class) -> bool:
        from core.save_load import (ADVANCED_CLASSES, advanced_classes_unlocked,
                                    axeman_unlocked)
        if char_class == 'axeman':
            return not axeman_unlocked(self._records)
        return (char_class in ADVANCED_CLASSES
                and not advanced_classes_unlocked(self._records))

    def _do_create_character(self):
        if self._class_locked(self._create_class):
            self.messages.append((t('class_locked_blocked'), 'warn'))
            self.audio.play('player_hit')
            return
        name = (self._create_name or 'Hero').strip() or 'Hero'
        self.audio.play('menu_confirm')
        self._new_game(char_class=self._create_class, char_name=name,
                       slot=self._create_slot,
                       appearance=self._create_appearance(),
                       play_prologue=not self._pending_net and self.net is None)

    def _create_cycle(self, delta):
        """현재 선택된 행의 값을 delta 방향으로 순환."""
        from entities.avatar import cycle
        sel = self._create_sel
        if sel == 0:
            i = (CLASSES.index(self._create_class) + delta) % len(CLASSES)
            self._create_class = CLASSES[i]
        elif sel == 1:
            self._create_skin = cycle('skin', self._create_skin, delta)
        elif sel == 2:
            self._create_hair = cycle('hair', self._create_hair, delta)
        elif sel == 3:
            self._create_haircol = cycle('haircol', self._create_haircol, delta)
        else:
            return
        self.audio.play('menu_select')

    def _handle_char_create_key(self, key, unicode_ch):
        import pygame as _pg
        if key == _pg.K_ESCAPE:
            self.state = 'menu'
            self._cards = list_cards()
            return
        if key == _pg.K_LEFT:
            self._create_cycle(-1); return
        if key == _pg.K_RIGHT:
            self._create_cycle(+1); return
        if key == _pg.K_UP:
            self._create_sel = (self._create_sel - 1) % self._CREATE_ROWS; return
        if key in (_pg.K_DOWN, _pg.K_TAB):
            self._create_sel = (self._create_sel + 1) % self._CREATE_ROWS; return
        if key == _pg.K_RETURN:
            self._do_create_character(); return
        if key == _pg.K_BACKSPACE:
            self._create_name = self._create_name[:-1]; return
        # 이름 문자 입력 (영숫자/공백, 최대 12)
        if unicode_ch and unicode_ch.isprintable() and unicode_ch not in ('\t', '\r'):
            if len(self._create_name) < 12 and (unicode_ch.isalnum() or unicode_ch == ' '):
                self._create_name += unicode_ch

    def _handle_char_create_click(self, pos):
        for rect, tag in getattr(self.hud, '_char_create_buttons', []):
            if rect.collidepoint(pos):
                # row_prev:N / row_next:N — 해당 행 선택 후 순환
                if tag.startswith('row_prev:') or tag.startswith('row_next:'):
                    self._create_sel = int(tag.split(':')[1])
                    self._create_cycle(-1 if tag.startswith('row_prev') else +1)
                elif tag == 'name_field':
                    self._create_sel = 4
                elif tag == 'create':
                    self._do_create_character()
                break

    def _handle_menu_settings_action(self, action):
        typ = action['type']
        if typ == 'move':
            dy = action.get('dy', 0)
            dx = action.get('dx', 0)
            if dy != 0:
                self._menu_settings_sel = (self._menu_settings_sel + dy) % 6
                self.audio.play('menu_select')
            elif dx != 0:
                self._adjust_menu_setting(dx)
        elif typ in ('wait', 'confirm'):
            self.audio.play('menu_select')
            self._confirm_menu_setting()

    def _adjust_menu_setting(self, dx):
        step = 0.1
        if self._menu_settings_sel == 0:
            self._settings['bgm_vol'] = max(0.0, min(1.0, self._settings['bgm_vol'] + dx * step))
            if self.audio.bgm:
                self.audio.bgm.set_volume(self._settings['bgm_vol'])
            save_settings(self._settings)
        elif self._menu_settings_sel == 1:
            self._settings['sfx_vol'] = max(0.0, min(1.0, self._settings['sfx_vol'] + dx * step))
            self.audio.set_sfx_volume(self._settings['sfx_vol'])
            save_settings(self._settings)
        elif self._menu_settings_sel == 2:
            self._toggle_language()
        elif self._menu_settings_sel == 3:
            self._toggle_fullscreen()
        elif self._menu_settings_sel == 4:
            self._toggle_controls()

    def _confirm_menu_setting(self):
        if self._menu_settings_sel == 2:
            self._toggle_language()
        elif self._menu_settings_sel == 3:
            self._toggle_fullscreen()
        elif self._menu_settings_sel == 4:
            self._toggle_controls()
        elif self._menu_settings_sel == 5:
            self._menu_page = 'main'

    def _handle_menu_click(self, pos):
        if self._menu_page == 'settings':
            for rect, tag in self._menu_buttons:
                if rect.collidepoint(pos):
                    self._handle_menu_settings_click(tag)
                    break
            return
        if self._menu_page == 'multiplayer':
            _tag_idx = {'mp_host': 0, 'mp_join': 1, 'mp_back': 2}
            for rect, tag in self._menu_buttons:
                if rect.collidepoint(pos):
                    if tag in _tag_idx:
                        self._activate_mp_item(_tag_idx[tag])
                    elif tag == 'mp_help':
                        self.audio.play('menu_select')
                        self._menu_page = 'mp_help'
                    elif tag.startswith('recent:'):
                        self._mp_ip = tag.split(':', 1)[1]   # 입력창에 채움
                        self.audio.play('menu_select')
                    break
            return
        if self._menu_page == 'mp_help':
            for rect, tag in self._menu_buttons:
                if rect.collidepoint(pos) and tag == 'mp_back':
                    self._menu_page = 'multiplayer'
                    break
            return
        if self._menu_page == 'coop_select':
            for rect, tag in self._menu_buttons:
                if rect.collidepoint(pos):
                    if tag.startswith('slot:'):
                        slot = int(tag.split(':')[1])
                        card = next((c for c in self._cards if c['slot'] == slot), None)
                        if card:
                            self._select_card(card)
                    elif tag == 'newchar':
                        empty = next((c['slot'] for c in self._cards
                                      if not c.get('exists')), None)
                        if empty is not None:
                            self._open_char_create(empty)
                    elif tag == 'mp_back':
                        self._cancel_pending_net()
                        self._menu_page = 'main'
                    break
            return
        if self._menu_page == 'survival_select':
            for rect, tag in self._menu_buttons:
                if rect.collidepoint(pos):
                    if tag.startswith('slot:'):
                        self._begin_survival_from_slot(int(tag.split(':')[1]))
                    elif tag == 'mp_back':
                        self._menu_page = 'main'
                        self.audio.play('menu_select')
                    break
            return
        for rect, action in self._menu_buttons:
            if rect.collidepoint(pos):
                if action.startswith('slot:'):
                    slot = int(action.split(':')[1])
                    card = next((c for c in self._cards if c['slot'] == slot), None)
                    if card:
                        self._select_card(card)
                elif action.startswith('del:'):
                    self._delete_card(int(action.split(':')[1]))
                elif action == 'test_mode' and self._test_floor is not None:
                    self.start_test_mode(self._test_floor)
                elif action == 'multiplayer':
                    self._open_multiplayer()
                elif action == 'survival':
                    self.audio.play('menu_select')
                    self._launch_survival()
                elif action == 'daily':
                    self._launch_daily()
                elif action == 'settings':
                    self._menu_page = 'settings'
                    self._menu_settings_sel = 0
                elif action == 'quit':
                    self._quit_game()
                break

    def _handle_menu_settings_click(self, tag):
        tag_to_idx = {'bgm': 0, 'sfx': 1, 'lang': 2, 'fs': 3, 'controls': 4, 'back': 5}
        if tag == 'back':
            self._menu_page = 'main'
        elif tag == 'lang':
            self._toggle_language()
        elif tag == 'fs':
            self._toggle_fullscreen()
        elif tag == 'controls':
            self._toggle_controls()
        elif tag in tag_to_idx:
            self._menu_settings_sel = tag_to_idx[tag]

    def _handle_pause_click(self, pos):
        bw = 410; bh = 90 + len(self._pause_tags()) * 46 + 30
        bx = WINDOW_WIDTH  // 2 - bw // 2
        by = WINDOW_HEIGHT // 2 - bh // 2
        for i in range(len(self._pause_tags())):
            iy = by + 56 + i * 46
            if pygame.Rect(bx+8, iy-3, bw-16, 32).collidepoint(pos):
                self._pause_sel = i
                self._confirm_pause()
                break

    # ── 인벤토리 레이아웃 헬퍼 ────────────────────────────────────────
    _INV_COLS = 5; _INV_CELL = 132; _INV_PAD = 6
    _INV_GRID_DY = 76             # 그리드 상단 오프셋 (제목 + 카테고리 탭 아래)
    _INV_CATS = ('all', 'equip', 'consume', 'gather')
    _EQUIP_TYPES = ('weapon', 'armor', 'head', 'off_hand', 'accessory',
                    'boots', 'feet')

    def _inv_layout(self):
        pw = self._INV_COLS * self._INV_CELL + self._INV_PAD * 2
        ph = self._INV_GRID_DY + 4 * self._INV_CELL + self._INV_PAD * 2 + 92
        bx = WINDOW_WIDTH  // 2 - pw // 2
        by = WINDOW_HEIGHT // 2 - ph // 2
        return pw, ph, bx, by

    def _item_category(self, item):
        """아이템 → 카테고리('equip'/'consume'/'gather')."""
        cat = self._item_data.get(getattr(item, 'key', ''), {}).get('category')
        if cat in ('equip', 'consume', 'gather'):
            return cat
        if item.item_type in self._EQUIP_TYPES:
            return 'equip'
        return 'consume'

    def _inv_view(self, cat=None):
        """현재(또는 지정) 카테고리 탭에 해당하는 실제 인벤 인덱스 리스트.
        '전체'는 카테고리 순(장비→소모품→채집품)으로 정렬해 보여준다."""
        if not self.player:
            return []
        cat = self._INV_CATS[self._inv_cat] if cat is None else cat
        inv = self.player.inventory
        if cat == 'all':
            order = {'equip': 0, 'consume': 1, 'gather': 2}
            return sorted(range(len(inv)),
                          key=lambda i: (order.get(self._item_category(inv[i]), 3), i))
        return [i for i in range(len(inv)) if self._item_category(inv[i]) == cat]

    def _inv_cat_counts(self):
        """카테고리별 보유 개수 {equip,consume,gather} (탭 배지용)."""
        counts = {'equip': 0, 'consume': 0, 'gather': 0}
        if self.player:
            for it in self.player.inventory:
                counts[self._item_category(it)] += 1
        return counts

    def _inv_real_idx(self, view_pos):
        """뷰(격자) 위치 → 실제 인벤 인덱스 (범위 밖이면 None)."""
        view = self._inv_view()
        return view[view_pos] if 0 <= view_pos < len(view) else None

    def _inv_tab_rects(self):
        """카테고리 탭 사각형 4개 (전체/장비/소모품/채집품) — 클릭 판정 공용."""
        pw, ph, bx, by = self._inv_layout()
        tw = (pw - self._INV_PAD * 2) // 4
        ty, th = by + 42, 26
        return [pygame.Rect(bx + self._INV_PAD + i * tw, ty, tw - 4, th)
                for i in range(4)]

    def _inv_set_cat(self, cat_idx):
        if cat_idx != self._inv_cat:
            self._inv_cat = cat_idx % len(self._INV_CATS)
            self._inv_sel = 0
            self.audio.play('menu_select')

    def _inv_slot_at(self, pos):
        _, _, bx, by = self._inv_layout()
        gx = bx + self._INV_PAD; gy = by + self._INV_GRID_DY
        for i in range(self.player.max_inventory if self.player else 20):
            sx = gx + (i % self._INV_COLS) * self._INV_CELL
            sy = gy + (i // self._INV_COLS) * self._INV_CELL
            if pygame.Rect(sx, sy, self._INV_CELL-2, self._INV_CELL-2).collidepoint(pos):
                return i
        return None

    def _inv_trash_rect(self):
        pw, ph, bx, by = self._inv_layout()
        return pygame.Rect(bx + pw - 130, by + ph - 42, 122, 34)

    def _discard_inventory_item(self, idx):
        inv = self.player.inventory
        if not (0 <= idx < len(inv)):
            return
        item = inv[idx]
        for eq in self.player.equipment.values():
            if eq is item:
                item.unequip(self.player)
                break
        inv.pop(idx)
        self._inv_sel = min(self._inv_sel, max(0, len(inv) - 1))
        self.messages.append((t('item_discard', item.name), 'info'))
        self.audio.play('use_item')

    def _start_discard_confirm(self, idx):
        if self.player and 0 <= idx < len(self.player.inventory):
            self._inv_confirm_idx = idx

    def _inv_confirm_rects(self):
        cw, ch = 300, 112
        cx = WINDOW_WIDTH  // 2 - cw // 2
        cy = WINDOW_HEIGHT // 2 - ch // 2
        yes_rect = pygame.Rect(cx + 20,        cy + ch - 46, 118, 34)
        no_rect  = pygame.Rect(cx + cw - 138,  cy + ch - 46, 118, 34)
        panel    = pygame.Rect(cx, cy, cw, ch)
        return panel, yes_rect, no_rect

    def _handle_inventory_click(self, pos):
        # 카테고리 탭 클릭 우선
        for ci, r in enumerate(self._inv_tab_rects()):
            if r.collidepoint(pos):
                self._inv_set_cat(ci)
                return
        i = self._inv_slot_at(pos)
        if i is None:
            return
        view = self._inv_view()
        if i >= len(view):
            return
        real = view[i]
        if i == self._inv_sel:
            self._do_use_inventory_item(self.player.inventory[real])
            self._inv_sel = min(self._inv_sel, max(0, len(self._inv_view()) - 1))
        else:
            self._inv_sel = i

    def _handle_equipment_click(self, pos):
        SW, SH = 110, 54; pw = 520; ph = 516
        bx = WINDOW_WIDTH  // 2 - pw // 2
        by = WINDOW_HEIGHT // 2 - ph // 2
        char_cx = bx + pw // 2
        char_cy = by + 218
        offsets = [(-SW//2, -128), (-SW//2, +48), (+76, -SH//2),
                   (-186, -SH//2), (-SW//2, +122), (-SW//2, +190)]
        for i, (dx, dy) in enumerate(offsets):
            if pygame.Rect(char_cx+dx, char_cy+dy, SW, SH).collidepoint(pos):
                if i == self._equip_sel:
                    slot = self._EQUIP_SLOTS[i]
                    item = self.player.equipment.get(slot)
                    if item:
                        msg = item.unequip(self.player)
                        if msg:
                            self.messages.append((msg, 'info'))
                            self.audio.play('use_item')
                else:
                    self._equip_sel = i
                break

    def _pause_tags(self):
        """일시정지 메뉴 항목(태그) — 멀티 상황에 따라 동적으로 삽입."""
        tags = ['resume', 'save']
        if self.net is not None and self.net.is_host and self._mp_code:
            tags.append('mp_copy')          # 호스트: 초대 코드 복사
        if self._in_town and self.net is None:
            tags.append('mp_join')          # 마을 싱글: 친구 참가(코드)
        tags += ['bgm', 'sfx', 'tips', 'fs', 'lang', 'controls', 'title', 'quit']
        return tags

    def _handle_pause_action(self, action):
        act = action['type']
        tags = self._pause_tags()
        if act == 'move':
            dy = action.get('dy', 0)
            dx = action.get('dx', 0)
            if dy != 0:
                self._pause_sel = (self._pause_sel + dy) % len(tags)
            elif dx != 0:
                self._adjust_pause_setting(dx)
        elif act in ('wait', 'confirm'):
            self._confirm_pause()

    def _adjust_pause_setting(self, dx):
        step = 0.1
        tag = self._pause_tags()[self._pause_sel]
        if tag == 'bgm':
            self._settings['bgm_vol'] = max(0.0, min(1.0, self._settings['bgm_vol'] + dx*step))
            if self.audio.bgm:
                self.audio.bgm.set_volume(self._settings['bgm_vol'])
            save_settings(self._settings)
        elif tag == 'sfx':
            self._settings['sfx_vol'] = max(0.0, min(1.0, self._settings['sfx_vol'] + dx*step))
            self.audio.set_sfx_volume(self._settings['sfx_vol'])
            save_settings(self._settings)
        elif tag == 'tips':
            self._toggle_tips()
        elif tag == 'fs':
            self._toggle_fullscreen()
        elif tag == 'lang':
            self._toggle_language()
        elif tag == 'controls':
            self._toggle_controls()

    def _confirm_pause(self):
        tag = self._pause_tags()[self._pause_sel]
        if tag == 'resume':
            self.state = 'playing'
        elif tag == 'save':
            if self.player and not self._is_test_mode:
                self._do_autosave(in_town=self._in_town)
                self.messages.append((t('saved'), 'good'))
                self.audio.play('save')
            self.state = 'playing'
        elif tag == 'mp_copy':
            self._copy_invite_code()
        elif tag == 'mp_join':
            self._open_ingame_join()
        elif tag == 'tips':
            self._toggle_tips()
        elif tag == 'fs':
            self._toggle_fullscreen()
        elif tag == 'lang':
            self._toggle_language()
        elif tag == 'controls':
            self._toggle_controls()
        elif tag == 'title':
            self.state           = 'menu'
            self._menu_sel       = 0
            self._menu_page      = 'main'
            self._cards          = list_cards()
            self._save_data      = load_game(self._save_slot)
        elif tag == 'quit':
            self._quit_game()

    # ── 클립보드 / 초대 코드 복사 ─────────────────────────────────────
    def _copy_to_clipboard(self, text):
        try:
            import pygame.scrap as _scrap
            if not _scrap.get_init():
                _scrap.init()
            _scrap.put_text(text)
            return True
        except Exception:
            pass
        import shutil, subprocess
        for cmd in ('pbcopy', 'clip', 'xclip'):
            if shutil.which(cmd):
                try:
                    p = subprocess.Popen([cmd] if cmd != 'xclip'
                                         else ['xclip', '-selection', 'clipboard'],
                                         stdin=subprocess.PIPE)
                    p.communicate(text.encode('utf-8'))
                    return True
                except Exception:
                    continue
        return False

    def _copy_invite_code(self):
        if self._mp_code and self._copy_to_clipboard(self._mp_code):
            self.messages.append((t('mp_copied'), 'good'))
        else:
            self.messages.append((self._mp_code or '', 'info'))
        self.audio.play('menu_select')
        self.state = 'playing'

    def _open_ingame_join(self):
        """마을에서 코드로 친구 참가 — 입력 오버레이 열기."""
        self._mp_join_open = True
        self._mp_ip = ''
        self.state = 'playing'

    def _handle_join_key(self, key, uni):
        if key == pygame.K_RETURN:
            self._mp_join_start()
        elif key == pygame.K_ESCAPE:
            self._mp_join_open = False
        elif key == pygame.K_BACKSPACE:
            self._mp_ip = self._mp_ip[:-1]
        elif uni and (uni.isalnum() or uni == '.') and len(self._mp_ip) < 21:
            self._mp_ip += uni.upper()

    def _mp_join_start(self):
        """입력한 코드/IP로 접속(백그라운드) — 성공 시 즉시 마을 co-op 세션 부착."""
        if os.environ.get('DD_PREVIEW_OFFLINE') == '1':
            self._mp_status = prologue.loc('오프라인 프리뷰: 멀티플레이 연결 차단', 'Offline preview: live connection blocked')
            return
        import threading
        from net.socket_transport import DEFAULT_PORT
        from net.invite import parse_code, looks_like_code
        raw = self._mp_ip.strip()
        self._mp_join_open = False
        if not raw:
            return
        if looks_like_code(raw):
            parsed = parse_code(raw)
            if parsed is None:
                self.messages.append((t('menu_mp_badcode'), 'warn'))
                self.audio.play('no_gold')
                return
            ip, port = parsed
        else:
            ip, port = raw, DEFAULT_PORT
        self._mp_last_target    = raw
        self._mp_connecting     = True
        self._mp_connect_result = None
        self._mp_join_ingame    = True
        self.messages.append((t('menu_mp_connecting'), 'info'))
        self.audio.play('menu_select')

        def worker():
            from net.socket_transport import SocketTransport
            try:
                tp = SocketTransport.connect(ip, port, timeout=12.0)
                self._mp_connect_result = ('ok', tp)
            except Exception as e:  # noqa: BLE001
                self._mp_connect_result = ('err', str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _toggle_language(self):
        from core.lang import next_lang
        from core import fonts
        cur = self._settings.get('language', 'en')
        self._settings['language'] = next_lang(cur)
        set_lang(self._settings['language'])
        save_settings(self._settings)
        # 언어별 폰트 재생성 (ja/zh는 시스템 CJK 폰트로 전환)
        fonts.clear_cache()
        self.hud.reload_fonts()
        self.animator.reload_fonts()
        self.vfx_loot.reload_fonts()
        self._combo_font = None
        self._quest_clear_font = None
        self._font_burning_big   = fonts.load_font(28, bold=True)
        self._font_burning_small = fonts.load_font(13)

    def _toggle_controls(self):
        layout = 'classic' if self.input.wasd_move else 'wasd'
        self._settings['control_layout'] = layout
        self.input.set_control_layout(layout)
        save_settings(self._settings)

    def _toggle_tips(self):
        self._settings['tips'] = not self._settings.get('tips', True)
        save_settings(self._settings)
        if not self._settings['tips']:
            self._tut_active = None
            self._tut_queue.clear()

    def _toggle_fullscreen(self):
        self._settings['fullscreen'] = not self._settings['fullscreen']
        if self._settings['fullscreen']:
            flags = pygame.FULLSCREEN | pygame.SCALED
        else:
            flags = 0
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), flags)
        save_settings(self._settings)

    def _handle_shop_action(self, action):
        t = action['type']
        if t == 'use_item':
            self._buy_item(action['slot'])
        elif t in ('move', 'wait', 'confirm'):
            self.state = 'playing'
            if t == 'move':
                self._process(action)

    def _handle_inventory_action(self, action):
        t = action['type']
        inv = self.player.inventory
        cols = 5
        view = self._inv_view()
        if t == 'move':
            dx, dy = action.get('dx', 0), action.get('dy', 0)
            # 좌우 끝에서 좌우 이동 → 카테고리 탭 전환
            if dx and not dy:
                col = self._inv_sel % cols
                if (dx < 0 and col == 0) or (dx > 0 and (col == cols - 1
                                             or self._inv_sel + 1 >= max(1, len(view)))):
                    self._inv_set_cat((self._inv_cat + (1 if dx > 0 else -1))
                                      % len(self._INV_CATS))
                    return
            limit = max(0, len(view) - 1)
            self._inv_sel = max(0, min(limit, self._inv_sel + dx + dy * cols))
        elif t in ('confirm', 'wait', 'attack'):
            if self._inv_sel < len(view):
                self._do_use_inventory_item(inv[view[self._inv_sel]])
                self._inv_sel = min(self._inv_sel, max(0, len(self._inv_view()) - 1))

    # ------------------------------------------------------------------ #
    def _try_enemy_drop(self, enemy, force=False):
        import random
        from map.generator import drop_pool
        from entities.item import Item

        is_boss = getattr(enemy, 'is_boss', False)
        # 엘리트는 70% 드랍 (일반 28%) — 위험을 감수할 이유
        drop_chance = 0.70 if getattr(enemy, 'elite', None) else 0.28
        if not is_boss and not force and random.random() >= drop_chance:
            return

        pool = drop_pool(self.floor)
        if not pool:
            return
        key = random.choice(pool)
        if key not in self._item_data:
            return

        d = dict(self._item_data[key])
        d['key'] = key
        # 같은 타일에 아이템이 겹치면 이름 팝업/글리프가 뭉개짐 → 인접 타일로 산개
        dx, dy = enemy.x, enemy.y
        if self.dungeon.get_item_at(dx, dy):
            neighbors = [(dx+ox, dy+oy) for ox, oy in
                         ((0,-1),(0,1),(-1,0),(1,0),(-1,-1),(1,-1),(-1,1),(1,1))]
            random.shuffle(neighbors)
            for nx, ny in neighbors:
                if (self.dungeon.is_walkable(nx, ny)
                        and not self.dungeon.get_item_at(nx, ny)):
                    dx, dy = nx, ny
                    break
        it = Item(dx, dy, d)
        self.dungeon.items.append(it)          # 상태: 즉시 배치 (밟으면 바로 픽업)
        self.vfx_loot.spawn_drop(it)            # 연출: 등급별 reveal + 자석

    # 슬롯 순서: head=0, body=1, weapon=2, off_hand=3, accessory=4
    _EQUIP_SLOTS = ['head', 'body', 'weapon', 'off_hand', 'accessory', 'feet']
    # (up, down, left, right) → 이동할 슬롯 인덱스 (None = 이동 불가)
    _EQUIP_NAV = {
        0: (None, 1,    3,    2),
        1: (0,    4,    3,    2),
        2: (0,    4,    1,    None),
        3: (0,    4,    None, 1),
        4: (1,    5,    3,    2),
        5: (4,    None, None, None),
    }

    def _handle_equipment_action(self, action):
        t = action['type']
        if t == 'move':
            dx = action.get('dx', 0)
            dy = action.get('dy', 0)
            nav = self._EQUIP_NAV.get(self._equip_sel, (None, None, None, None))
            if dy < 0:    nxt = nav[0]
            elif dy > 0:  nxt = nav[1]
            elif dx < 0:  nxt = nav[2]
            elif dx > 0:  nxt = nav[3]
            else:         nxt = None
            if nxt is not None:
                self._equip_sel = nxt
        elif t in ('confirm', 'wait', 'attack'):
            slot = self._EQUIP_SLOTS[self._equip_sel]
            item = self.player.equipment.get(slot)
            if item:
                msg = item.unequip(self.player)
                if msg:
                    self.messages.append((msg, 'info'))
                    self.audio.play('use_item')

    # ------------------------------------------------------------------ #
    def _process(self, action):
        if self._is_fading or self.state == 'chapter_intro':
            return
        if (getattr(self,'_opening_wait_action',False) and self._chapter_route_enabled()
                and self.floor == 1 and action.get('type') in
                ('move','attack','skill','combo_skill','ultimate','use_item','wait')):
            self._opening_wait_action = False
            self._opening_grace_ms = 1800.0
        acted = False
        # co-op 다운/관전: 게임플레이 입력 차단 (부활 대기)
        if self._coop_input_locked() and action.get('type') in (
                'move', 'attack', 'skill', 'combo_skill', 'ultimate', 'use_item'):
            return
        if   action['type'] == 'move':     acted = self._player_move(action['dx'], action['dy'])
        elif action['type'] == 'wait':     acted = True
        elif action['type'] == 'attack':   acted = self._player_basic_attack()
        elif action['type'] == 'use_item': acted = self._use_item(action['slot'])
        elif action['type'] == 'skill':       acted = self._use_skill(action['skill'])
        elif action['type'] == 'combo_skill': acted = self._use_combo_skill(action['combo'])
        elif action['type'] == 'ultimate':    acted = self._use_ultimate(action['key'])
        if acted:
            if not self._in_town and not self._is_test_mode and not self._collapse_active:
                self._reveal_player()
            self.camera.center_on(self.player.x, self.player.y)

    def _player_move(self, dx, dy):
        if self._is_fading:
            return False
        if not self._in_town:
            self._tut('move')   # 첫 이동 → 기본 조작 안내
        nx, ny = self.player.x + dx, self.player.y + dy
        if self._prologue is not None and self._prologue.door and (nx, ny) == prologue.DOOR:
            prologue.loss(self)
            return True
        if   dx > 0: self._facing = 'right'
        elif dx < 0: self._facing = 'left'
        elif dy > 0: self._facing = 'down'
        elif dy < 0: self._facing = 'up'
        self._walk_frame ^= 1

        enemy = self.dungeon.get_enemy_at(nx, ny)
        if enemy:
            if self._atk_cd_timer > 0:
                return False  # 쿨다운 중: 이동 범프 공격 불가
            if self.player.char_class == 'archer':
                return self._archer_shoot()          # 궁수는 근접 범프도 사격
            if self.player.char_class == 'mage':
                return self._mage_cast()             # 마법사는 근접 범프도 마법 볼트
            return self._chain_attack(dx, dy, enemy)  # 범프도 콤보 체인에 합류
        target_tile = self.dungeon.tiles[ny][nx]

        # 버닝 스테이지 문
        if target_tile.tile_type == TileType.BURNING_DOOR:
            self._enter_burning_stage()
            return True

        # 벽 문: 이동 전에 처리 (blocked=False지만 사실상 벽 안쪽)
        if target_tile.tile_type == TileType.DOOR:
            if (self.floor == 1 and getattr(self, '_chapter_blessing_pending', False)
                    and not self._coop_dungeon and not self._survival_active and not self._is_test_mode):
                self.messages.append((t('chapter_first_fight'), 'warn'))
                return False
            # 관문 조건 충족 전에는 문이 잠김 (붕괴 탈출 중에는 예외)
            if self._door_locked and not self._collapse_active:
                if self._gate and self._gate['type'] == 'blind_choice' \
                        and not self._gate.get('resolved'):
                    self._open_gate_choice()
                else:
                    self._open_gate_locked_dialog()
                return True
            # co-op: 다음 층 하강도 호스트 주도(같은 시드로 동시 생성). 클라는 대기.
            if self._coop_dungeon and self.net is not None:
                if self.net.is_host:
                    self._coop_descend()
                else:
                    self.messages.append((t('coop_host_only'), 'info'))
                return True
            if self._chapter_route_enabled() and self.floor < 5 and not self._is_fading:
                self._chapter_route_cursor = 0
                self.state = 'chapter_route'
                return True
            self._finish_door_descent()
            return True

        # 잠긴 금고문 — 열쇠가 있으면 개방(턴 소모), 없으면 막힘
        if target_tile.tile_type == TileType.LOCKED_DOOR:
            return self._try_open_vault(nx, ny)

        if not self.dungeon.is_walkable(nx, ny):
            return False

        # 이동 슬라이딩: 현재 오프셋에 새 방향을 누적 (클램프)
        self._move_anim_offset[0] = max(-TILE_SIZE, min(TILE_SIZE, self._move_anim_offset[0] - dx * TILE_SIZE))
        self._move_anim_offset[1] = max(-TILE_SIZE, min(TILE_SIZE, self._move_anim_offset[1] - dy * TILE_SIZE))

        self.player.x, self.player.y = nx, ny
        # 도끼맨: 던져진 도끼 위에 올라서면 회수 (마을 포함 어디서나)
        if self._thrown_axe is not None and (nx, ny) == (self._thrown_axe['x'], self._thrown_axe['y']):
            self._retrieve_axe()
        item = self.dungeon.get_item_at(nx, ny)
        if item:
            self._pickup(item)
        if not self._in_town:
            self._on_enter_tile(nx, ny)     # 트랩·압력판 발동

        # ── 포탈 밟기: 마을 ↔ 던전 ──────────────────────────────────
        if self._in_town:
            if self._town and (nx, ny) == self._town.portal_pos:
                if self.net is not None:
                    # co-op: 호스트만 입장 개시 — 던전/무한생존 모드 선택. 클라는 대기.
                    if self.net.is_host:
                        self._coop_choice_sel = 0
                        self.state = 'coop_mode_choice'
                        self.audio.play('menu_select')
                    else:
                        self.messages.append((t('coop_host_only'), 'info'))
                    return True
                self._start_fade(self._return_from_town)
                return True
        elif (nx, ny) == getattr(self.dungeon, 'town_portal_pos', None):
            self._start_fade(self._enter_town)
            return True

        tile = self.dungeon.tiles[ny][nx]
        if tile.tile_type == TileType.SHOP and self.dungeon.has_shop:
            self.state = 'shop'
            self.audio.play('shop_open')
            return True

        return True

    _DIRS = {'right': (1, 0), 'left': (-1, 0), 'down': (0, 1), 'up': (0, -1)}
    _DIR_NAME = {(1, 0): 'right', (-1, 0): 'left', (0, 1): 'down', (0, -1): 'up'}

    def _held_move_dir(self):
        """현재 눌려 있는 방향키 (커맨드 액션 판정용). 없으면 None."""
        keys = self.input.pressed()
        for k, vec in self.input.move_keys(keys).items():
            if keys[k] and 0 in vec:
                return vec
        return None

    def _snapshot_player(self):
        """잔상용 현재 플레이어 실루엣 스냅샷."""
        if self._USE_AVATAR:
            from entities.avatar import draw_avatar_tile
            tmp = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            draw_avatar_tile(tmp, 0, 0, self._facing, self._walk_frame, 0,
                             getattr(self.player, 'appearance', None),
                             self.player.char_class)
            return tmp
        tmp = pygame.Surface((TILE_SIZE, TILE_SIZE))
        tmp.fill(_CKEY); tmp.set_colorkey(_CKEY)
        draw_player(tmp, 0, 0, self._facing, self._walk_frame)
        return tmp

    def _spawn_afterimage(self, x, y):
        self.animator.add(AfterimageAnim(self._snapshot_player(), x, y))

    # ── 스태미나 SP: 공격 자원 (남발하면 지친다) ──────────────────────
    _STAMINA_COST = {'slash': 10, 'finisher': 14, 'lunge': 18,
                     'backstep': 14, 'combo_skill': 25}
    _STAMINA_REGEN_DELAY = 900   # 마지막 소모 후 회복 시작까지 ms

    def _effective_stamina_cost(self, cost: float) -> float:
        if self._infinite_sp_ms > 0:
            return 0.0
        if self._breaker_cheap_sp_ms > 0:
            cost *= 0.08
        if self._survival_active:
            cost *= self._SURVIVAL_SP_MUL
        return cost * (1.0 - self.player.total_sp_reduce)

    def _spend_stamina(self, cost: float) -> bool:
        """스태미나 소모 시도. 부족하면 탈진 피드백 후 False.

        레벨·장비 SP 경감(total_sp_reduce)이 모든 소모에 일괄 적용된다.
        """
        p = self.player
        if self._infinite_sp_ms > 0:      # 무한 SP 발동 중(초인모드) — 소모 없음
            return True
        cost = self._effective_stamina_cost(cost)
        if p.stamina < cost:
            now = pygame.time.get_ticks()
            if now - self._last_exhaust_msg > 1500:
                self._last_exhaust_msg = now
                self.messages.append((t('exhausted'), 'warn'))
                self.animator.add(CalloutAnim(p.x, p.y, '...',
                                              (200, 200, 140)))
            self.audio.play('exhaust')
            return False
        p.stamina -= cost
        self._stamina_delay_ms = self._STAMINA_REGEN_DELAY
        return True

    # ── 기본 공격으로 SP 충전 (메인 던전; 아수라장은 기존 규칙 유지) ──
    _BASIC_HIT_SP = 10
    _BASIC_FINISHER_SP = 16

    def _legacy_sp_policy(self) -> bool:
        return self._survival_active or self._prologue is not None

    def _pay_basic_attack(self, legacy_cost: float) -> bool:
        # 메인 공격은 탈진 상태에서도 가능. 런지/백스텝과 스킬은 별도 유료.
        return not self._legacy_sp_policy() or self._spend_stamina(legacy_cost)

    def _skill_link_enabled(self):
        return (not self._legacy_sp_policy() and not self._coop_dungeon
                and not self._daily_active and not self._burning_active
                and not self._in_town)

    def _skill_link_ready(self, skill_id=None):
        return (self._skill_link_enabled() and self._skill_link_hits >= 3
                and self._skill_link_ms > 0
                and (skill_id is None or ALL_SKILL_DEFS[skill_id].get('category') == 'attack'
                     or skill_id == 'leap_smash'))

    def _advance_skill_link(self, hit):
        # Once per basic action, not per target; no prop or skill farming.
        if not self._skill_link_enabled() or self._skill_link_ready():
            return
        if not hit:
            self._skill_link_hits = 0
            self._skill_link_ms = 0
            return
        self._skill_link_hits = min(3, self._skill_link_hits + 1)
        self._skill_link_ms = 4000
        if self._skill_link_ready():
            self.animator.add(CalloutAnim(self.player.x, self.player.y,
                                         'LINK READY', (120, 240, 210)))
            self.messages.append((t('skill_link_ready'), 'good'))

    def _recover_basic_sp(self, hit: bool, finisher: bool = False):
        self._advance_skill_link(hit)
        # 한 번의 입력/공격당 최대 한 번. 관통, 쌍검, 광역, DoT로 증식하지 않는다.
        if not hit or self._legacy_sp_policy():
            return 0.0
        p = self.player
        before = p.stamina
        # 고레벨 공속(100ms 하한)에서 SP 충전량이 초당 100 이상으로
        # 폭증하지 않게 공격 간격 500ms 미만은 선형 보정한다.
        scale = min(1.0, p.atk_cooldown_ms / 500.0)
        gain = (self._BASIC_FINISHER_SP if finisher else self._BASIC_HIT_SP) * scale
        p.stamina = min(p.stamina_max, p.stamina + gain)
        gained = p.stamina - before
        if gained >= 1:
            self.animator.add(CalloutAnim(p.x, p.y, f'+{int(gained)} SP',
                                          (110, 230, 255), offset_y=TILE_SIZE + 16))
        return gained

    def _basic_damage_hit(self, enemy, hp_before):
        # 클라이언트는 피해 인텐트 전송 후 호스트 스냅샷을 기다린다.
        # 따라서 기존 로컬 명중 예측을 사용하고, 프롭/죽은 적은 연료가 아니다.
        return bool(hp_before > 0 and not getattr(enemy, 'is_prop', False) and
                    (enemy.hp < hp_before or
                     (self._coop_is_client() and getattr(enemy, 'net_id', None) is not None)))

    # ── 기본 공격: 3단 콤보 체인 + 방향키 커맨드 ──────────────────────
    _CHAIN_MUL   = (1.0, 1.1, 1.6)     # 단계별 데미지 배율
    _CHAIN_CD    = (1.0, 0.82, 1.25)   # 단계별 쿨다운 배율
    _CHAIN_VAR   = ('slash1', 'slash2', 'finisher')
    _CHAIN_WINDOW_MS = 900

    def _chapter_route_enabled(self):
        return (self._prologue is None and 1 <= self.floor <= 5 and not self._is_test_mode and not self._in_town
                and not self._coop_dungeon and not self._survival_active
                and not self._burning_active)

    _CHAPTER_ROUTES = ('combat', 'treasure', 'recovery')

    def _chapter_route_cost(self):
        return max(1, math.ceil(self.player.max_hp * 0.25))

    def _chapter_route_gold(self):
        return 12 + self.floor * 4

    def _chapter_route_pick(self, idx):
        if self.state != 'chapter_route' or not 0 <= idx < 3:
            return
        p = self.player
        cost = self._chapter_route_cost()
        if idx == 1 and p.hp <= cost:
            self.messages.append((t('route_need_hp'), 'warn'))
            return
        if idx == 1:
            p.hp -= cost
            p.gold += self._chapter_route_gold()
        elif idx == 2:
            p.hp = min(p.max_hp, p.hp + math.ceil(p.max_hp * 0.5))
            p.stamina = p.stamina_max
        # Complete previous route before assigning newly chosen route to next floor.
        # Descent awards only once, and autosaves the destination before accepting input.
        self._chapter_next_route = self._CHAPTER_ROUTES[idx]
        self.state = 'playing'
        self.messages.append((t('route_' + self._chapter_next_route), 'good'))
        self._finish_door_descent()

    def _handle_chapter_route_action(self, action):
        typ = action['type']
        if typ == 'use_item':
            self._chapter_route_pick(action.get('slot', -1))
        elif typ == 'move' and action.get('dx'):
            self._chapter_route_cursor = (self._chapter_route_cursor + action['dx']) % 3
        elif typ == 'confirm':
            self._chapter_route_pick(self._chapter_route_cursor)

    def _finish_door_descent(self):
        self.audio.play('stairs')
        if self._collapse_active:
            self._resolve_collapse_escape()
        if self.floor >= MAX_FLOOR:
            self._records = update_records(self.floor, self._run_kills, self.player.gold)
            if not self._records.get('game_cleared', False):
                # ── 최초 999 클리어 → 마스터 정산 + 엔딩 크레딧 (세이브 유지) ──
                self._record_theme_clear_for(self.floor)
                self._check_game_complete()   # game_cleared=True, 보상 지급
                self.messages.append((t('victory'), 'good'))
                self._credits_scroll = 0.0
                self.state = 'credits'
                self.audio.play('levelup_big')
            else:
                # ── 엔들리스 심연: 999층 너머로 계속 하강 ──
                self._grant_floor_clear_reward(self.floor)
                self.floor += 1
                self._abyss_reward()
                self._start_fade(self._load_floor)
        else:
            # 테마 구간 경계를 넘으면(예: 50→51) 방금 완수한 테마 +1
            if theme_index(self.floor + 1) > theme_index(self.floor):
                self._record_theme_clear_for(self.floor)
            self._grant_floor_clear_reward(self.floor)
            self.floor += 1
            if not self._is_test_mode:
                self.achievements.check_floor(self.floor)
            self._start_fade(self._load_floor)
        if hasattr(self, '_chapter_next_route'):
            self.player.chapter_route = self._chapter_next_route
            self.player.chapter_route_floor = self.floor
            del self._chapter_next_route
            self._do_autosave(in_town=False)

    def _apply_chapter_route(self):
        """Apply encounter-only challenge to fresh/generated floor, never re-award immediate benefits."""
        p = self.player
        if (not self._chapter_route_enabled()
                or getattr(p, 'chapter_route_floor', 0) != self.floor
                or getattr(p, 'chapter_route', '') != 'combat'):
            return
        candidates = [e for e in self.dungeon.enemies if not e.is_prop and not e.flee]
        for e in candidates:
            e.max_hp = math.ceil(e.max_hp * 1.2)
            e.hp = e.max_hp
            e.attack = math.ceil(e.attack * 1.1)
        if not self.dungeon.is_boss_floor and candidates:
            from collections import deque
            start = (p.x,p.y); dist = {start:0}; queue=deque([start])
            while queue:
                x,y=queue.popleft()
                for nx,ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                    if (nx,ny) not in dist and self.dungeon.is_walkable(nx,ny):
                        dist[nx,ny]=dist[x,y]+1; queue.append((nx,ny))
            reachable = [e for e in candidates if (e.x,e.y) in dist]
            if not reachable:
                return
            target = min(reachable, key=lambda e:dist[(e.x,e.y)])
            target.is_bounty = True
            self._door_locked = True
            self._gate = {'type': 'bounty', 'remaining': 1}
            self.messages.append((t('route_guardian'), 'warn'))

    def _player_basic_attack(self):
        """Space: 커맨드 판정 → 3단 콤보 체인.

        - 방향키(전방) + Space  : 런지 스러스트 (전진 관통)
        - 방향키(후방) + Space  : 백스텝 슬래시 (베고 이탈)
        - 방향키(측면) + Space  : 그쪽으로 방향 전환 후 체인
        - Space 연타            : 베기 → 역베기 → 피니셔
        """
        if self._atk_cd_timer > 0:
            return False  # 쿨다운 중
        held = self._held_move_dir()
        if self.player.char_class == 'archer':
            if held:
                self._facing = self._DIR_NAME[held]
            return self._archer_shoot()
        if self.player.char_class == 'mage':
            if held:
                self._facing = self._DIR_NAME[held]
            return self._mage_cast()
        # 라그나로크 발동 중: 도끼맨 휘두르기가 중거리 광역으로 확장
        if self.player.char_class == 'axeman' and self._ragnarok_ms > 0:
            if held:
                self._facing = self._DIR_NAME[held]
            return self._ragnarok_swing()
        fdx, fdy = self._DIRS.get(self._facing, (0, 1))
        if held:
            if held == (fdx, fdy):
                return self._cmd_lunge()
            if held == (-fdx, -fdy):
                return self._cmd_backstep()
            # 측면: 방향 전환 후 일반 체인
            self._facing = self._DIR_NAME[held]
            fdx, fdy = held
        return self._chain_attack(fdx, fdy)

    # ── 궁수 기본 사격 (원거리 히트스캔 + 화살 연출) ────────────────────
    _ARCHER_RANGE = 8
    _ICE_ARROW_SUBCLASSES = ('crossbow_master', 'twin_bow')

    def _find_homing_target(self, mode='nearest', require_los=True):
        """사거리 내 적을 찾는다. mode='nearest': 가장 가까운 적(석궁마스터 확정타).
        mode='random': 임의의 적(일발필중). require_los=False면 벽 뒤 대상도 허용
        (석궁마스터의 확정 명중 셔레이드 — '어디 있는지 안다'는 컨셉)."""
        cands = []
        for e in self.dungeon.enemies:
            if not e.is_alive():
                continue
            d = max(abs(e.x - self.player.x), abs(e.y - self.player.y))
            if d <= self._ARCHER_RANGE and \
                    (not require_los or
                     self.dungeon._has_los(self.player.x, self.player.y, e.x, e.y)):
                cands.append((d, e))
        if not cands:
            return None
        if mode == 'random':
            return random.choice(cands)[1]
        cands.sort(key=lambda t: t[0])
        return cands[0][1]

    def _aim_dir_to(self, tx, ty):
        """플레이어 기준 (tx,ty) 방향을 4방향 문자열로 환산."""
        ddx, ddy = tx - self.player.x, ty - self.player.y
        return ('right' if ddx >= 0 else 'left') if abs(ddx) >= abs(ddy) \
               else ('down' if ddy >= 0 else 'up')

    def _fire_homing_arrow(self, tgt, ice):
        """유도 화살 한 발을 tgt에게 발사(방향 회전 + 명중 + 얼음 슬로우 옵션).
        확정 치명타+기절 여부는 _player_attack이 _cbm_primed_ms 상태를 보고 자체 판단한다."""
        aim = self._aim_dir_to(tgt.x, tgt.y)
        self._facing = aim                # 유도탄이 실제로 겨냥한 방향으로 캐릭터도 회전
        col = (150, 220, 255) if ice else (240, 225, 150)
        self.animator.add(ArrowAnim(self.player.x, self.player.y,
                                    tgt.x, tgt.y, aim, color=col))
        self.animator.particles.emit_basic_hit(tgt.x, tgt.y)
        self.audio.play('bow_shoot')
        hit = self._player_attack(tgt)
        if ice and tgt.is_alive():
            tgt.slowed_ms = max(getattr(tgt, 'slowed_ms', 0), 1400)
        self._atk_cd_timer = self.player.atk_cooldown_ms
        return hit

    def _archer_shoot(self):
        deadeye = getattr(self, '_archer_deadeye_ms', 0) > 0
        cost = self._STAMINA_COST['slash']
        if deadeye:
            cost *= 0.05           # 궁극기 "일발필중": 기본공격 SP 소모 거의 무료
        if not self._pay_basic_attack(cost):
            return False
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        self._atk_variant = 'shoot'
        self._trigger_atk_anim()                 # 활 당김 → 발사 프레임
        sub = getattr(self.player, 'subclass', None)
        ice = sub in self._ICE_ARROW_SUBCLASSES
        # 석궁 마스터: 회피 장전(W) 직후 사격은 주변 적을 자동 조준하는 유도탄
        primed = sub == 'crossbow_master' and getattr(self, '_cbm_primed_ms', 0) > 0
        # 석궁 마스터: 기본 사격 자체가 항상 유도탄(장전 중이면 확정 크리+기절 추가)
        auto_home = primed or deadeye or sub == 'crossbow_master'
        if auto_home:
            mode = 'nearest' if (primed or sub == 'crossbow_master') else 'random'
            tgt = self._find_homing_target(mode, require_los=not primed)
            if tgt is not None:
                self._recover_basic_sp(self._fire_homing_arrow(tgt, ice))
                return True
            # 사거리 내 대상 없음 → 아래 일반 사격으로 폴백(장전 상태는 유지)
        pierce = (sub == 'crossbow_master')       # 석궁: 라인 관통
        end = (self.player.x, self.player.y)
        targets = []
        for i in range(1, self._ARCHER_RANGE + 1):
            cx, cy = self.player.x + dx * i, self.player.y + dy * i
            if not self.dungeon.in_bounds(cx, cy) or self.dungeon.tiles[cy][cx].block_sight:
                break
            end = (cx, cy)
            e = self.dungeon.get_enemy_at(cx, cy)
            if e and e.is_alive():
                targets.append(e)
                if not pierce:                    # 일반/쌍궁은 첫 적에서 멈춤
                    end = (cx, cy)
                    break
        self.animator.add(ArrowAnim(self.player.x, self.player.y,
                                    end[0], end[1], self._facing))
        if sub == 'twin_bow':                        # 쌍궁: 두 번째 화살(수직 오프셋)
            px, py = -dy, dx
            self.animator.add(ArrowAnim(self.player.x + px * 0.35, self.player.y + py * 0.35,
                                        end[0] + px * 0.5, end[1] + py * 0.5, self._facing))
        self.audio.play('bow_shoot')
        hit = False
        for e in targets:
            hit = self._player_attack(e) or hit
            if sub == 'twin_bow' and e.is_alive():   # 쌍궁: 두 번째 화살(추가 피해)
                hit = self._player_attack(e) or hit
        self._recover_basic_sp(hit)
        self._atk_cd_timer = self.player.atk_cooldown_ms
        return True

    # ── 마법사 기본 마법 볼트 (원거리 히트스캔 + 점화 DoT) ─────────────
    _MAGE_RANGE = 7
    _MAGE_BOLT_COL = (150, 110, 245)

    def _mage_cast(self):
        if not self._pay_basic_attack(self._STAMINA_COST['slash']):
            return False
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        self._atk_variant = 'cast'
        self._trigger_atk_anim()
        if getattr(self.player, 'subclass', None) == 'battle_mage':
            return self._battle_mage_burst()      # 전투마법사: 근접 광역 폭발
        end = (self.player.x, self.player.y)
        hit = None
        for i in range(1, self._MAGE_RANGE + 1):
            cx, cy = self.player.x + dx * i, self.player.y + dy * i
            if not self.dungeon.in_bounds(cx, cy) or self.dungeon.tiles[cy][cx].block_sight:
                break
            end = (cx, cy)
            e = self.dungeon.get_enemy_at(cx, cy)
            if e:
                hit = e
                break
        self.animator.add(MagicBoltAnim(self.player.x, self.player.y,
                                        end[0], end[1], self._facing,
                                        self._MAGE_BOLT_COL))
        self.audio.play('bow_shoot')
        if hit:
            landed = self._player_attack(hit)
            self._recover_basic_sp(landed)
            # Only a landed bolt ignites; fear miss is not an invisible hit.
            if landed:
                self._apply_burn(hit, dps=max(2, self.player.total_attack // 3),
                                 ms=2500, col=self._MAGE_BOLT_COL)
        else:
            self._recover_basic_sp(False)
        self._atk_cd_timer = self.player.atk_cooldown_ms
        return True

    def _battle_mage_burst(self):
        """전투마법사 기본공격 — 반경 2 근접 마법 폭발(전 적 타격 + 점화)."""
        p = self.player
        col = (255, 96, 84)
        self.animator.add(WhirlAnim(p.x, p.y))
        self.animator.particles.emit_power_hit(p.x, p.y)
        self._start_shake(3, 150)
        hit = False
        for e in list(self.dungeon.enemies):
            if e.is_alive() and max(abs(e.x - p.x), abs(e.y - p.y)) <= 2:
                hit = self._player_attack(e, dmg_mul=0.9) or hit
                self._apply_burn(e, dps=max(2, p.total_attack // 4), ms=2200, col=col)
        self._recover_basic_sp(hit)
        self.audio.play('skill_whirl')
        self._atk_cd_timer = p.atk_cooldown_ms
        return True

    def _apply_burn(self, enemy, dps: int, ms: int, col=(150, 110, 245)):
        """적에게 점화/중독(DoT) 부여 — 더 강한 dps로 갱신(중첩 아님, 최댓값)."""
        if enemy is None or not enemy.is_alive():
            return
        if getattr(enemy, 'burn_ms', 0) <= 0 or dps >= getattr(enemy, 'burn_dps', 0):
            enemy.burn_dps = dps
            enemy.burn_col = col
        enemy.burn_ms = max(getattr(enemy, 'burn_ms', 0), ms)

    def _chain_attack(self, dx, dy, enemy=None):
        """3단 콤보 본체 (Space 공격·이동 범프 공격 공용)."""
        step = self._chain_step if self._chain_window_ms > 0 else 0
        cost = self._STAMINA_COST['finisher' if step == 2 else 'slash']
        if not self._pay_basic_attack(cost):
            return False
        is_axe = self.player.char_class == 'axeman'
        variant = ('axe1', 'axe2', 'axefin')[step] if is_axe else self._CHAIN_VAR[step]
        self._atk_variant = variant
        self._trigger_atk_anim()

        if enemy is None:
            enemy = self.dungeon.get_enemy_at(self.player.x + dx,
                                              self.player.y + dy)
        finisher = (step == 2)
        if is_axe:
            smear_col = (255, 130, 55) if finisher else (255, 175, 90)
        else:
            smear_col = (255, 190, 90) if finisher else (255, 240, 180)
        self.animator.add(SmearAnim(
            self.player.x, self.player.y, self._facing, variant, smear_col))
        if is_axe:
            # 도끼 스윙 주위 — 흙먼지 + 충격파(묵직한 무게감)
            px, py = self.player.x, self.player.y
            ix, iy = px + dx, py + dy
            self.animator.particles.emit_death(ix, iy, (150, 135, 108))   # 흙먼지 퍼짐
            self.animator.add(ShockwaveAnim(ix, iy, color=(210, 190, 150),
                                            rmax=2.0 if finisher else 1.4,
                                            dur=380 if finisher else 300))
            if finisher:
                self.animator.particles.emit_death(px, py, (150, 135, 108))
                self._start_shake(4, 170)
        sub = getattr(self.player, 'subclass', None)
        hit = False
        if enemy:
            hit = self._player_attack(enemy, dmg_mul=self._CHAIN_MUL[step])
            if sub == 'dual_blade' and enemy.is_alive():   # 쌍검: 두 번째 검(70%)
                hit = self._player_attack(enemy, dmg_mul=self._CHAIN_MUL[step] * 0.7) or hit
            if finisher:
                self._finisher_impact(enemy, dx, dy)
        else:
            self.audio.play('finisher' if finisher else 'swing')
        # 마검사: 매 공격마다 랜덤 원소 검기(전방 중거리)
        if sub == 'magic_swordsman':
            hit = self._magic_sword_bolt(dx, dy) or hit
        self._recover_basic_sp(hit, finisher=finisher)

        self._atk_cd_timer = self.player.atk_cooldown_ms * self._CHAIN_CD[step]
        self._chain_step = (step + 1) % 3
        self._chain_window_ms = self._CHAIN_WINDOW_MS
        return True

    # 마검사 원소: (id, 색). 매 공격 랜덤 — 번개/화염/냉기/물
    _MAGIC_ELEMS = (('bolt', (255, 240, 130)), ('fire', (255, 130, 55)),
                    ('ice', (150, 220, 255)), ('water', (90, 170, 255)))

    def _magic_sword_bolt(self, dx, dy):
        """마검사 — 매 공격마다 랜덤 원소 검기(중거리). 원소별 부가효과."""
        elem, col = random.choice(self._MAGIC_ELEMS)
        rng, end, hit = 5, (self.player.x, self.player.y), None
        for i in range(1, rng + 1):
            cx, cy = self.player.x + dx * i, self.player.y + dy * i
            if not self.dungeon.in_bounds(cx, cy) or self.dungeon.tiles[cy][cx].block_sight:
                break
            end = (cx, cy)
            e = self.dungeon.get_enemy_at(cx, cy)
            if e and e.is_alive():
                hit = e
                break
        self.animator.add(BoltAnim(self.player.x, self.player.y, end[0], end[1], col))
        self.animator.particles.emit_basic_hit(end[0], end[1])
        if hit:
            landed = self._player_attack(hit, dmg_mul=0.7)
            if elem == 'fire':                       # 화염 → 점화(DoT)
                self._apply_burn(hit, dps=max(2, self.player.total_attack // 4), ms=2200, col=col)
            elif elem in ('ice', 'water'):           # 냉기/물 → 둔화
                hit.slowed_ms = max(getattr(hit, 'slowed_ms', 0), 1600)
            elif elem == 'bolt':                     # 번개 → 짧은 경직
                hit.staggered_ms = max(getattr(hit, 'staggered_ms', 0), 300)
            return landed
        return False

    def _finisher_impact(self, enemy, dx, dy):
        """피니셔 적중 — 넉백 + 경직 + 임팩트 프레임 + 충격파."""
        if enemy.is_alive() and not enemy.anchored:
            nx, ny = enemy.x + dx, enemy.y + dy
            if (self.dungeon.is_walkable(nx, ny)
                    and not self.dungeon.get_enemy_at(nx, ny)
                    and (nx, ny) != (self.player.x, self.player.y)):
                ox, oy = enemy.x, enemy.y
                enemy.x, enemy.y = nx, ny
                enemy._slide_from(ox, oy)
            enemy.staggered_ms = max(enemy.staggered_ms, 500)
        self.animator.particles.emit_power_hit(enemy.x, enemy.y)
        self._white_flash_ms = 55            # 임팩트 프레임
        self._hitstop_ms = max(self._hitstop_ms, 90)
        self._start_shake(4, 180)
        self.audio.play('finisher')
        # 강타 시너지: 인접 균열 벽 파괴 (전사 근접 채굴감)
        if self._break_cracked_walls_near(enemy.x, enemy.y, 1):
            self.messages.append((t('bomb_wall_break', 1), 'good'))

    # ── 커맨드: 런지 스러스트 (전방키 + Space) ────────────────────────
    def _cmd_lunge(self):
        if not self._spend_stamina(self._STAMINA_COST['lunge']):
            return False
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        self._atk_variant = 'lunge'
        self._trigger_atk_anim()
        self._spawn_afterimage(sx, sy)
        # 1타일 전진 (막히면 제자리)
        nx, ny = sx + dx, sy + dy
        if (self.dungeon.is_walkable(nx, ny)
                and not self.dungeon.get_enemy_at(nx, ny)):
            self.player.x, self.player.y = nx, ny
            self._move_anim_offset[0] -= dx * TILE_SIZE
            self._move_anim_offset[1] -= dy * TILE_SIZE
            item = self.dungeon.get_item_at(nx, ny)
            if item:
                self._pickup(item)
        # 전방 2타일 관통 (1.3배)
        hit = 0
        for i in (1, 2):
            e = self.dungeon.get_enemy_at(self.player.x + dx * i,
                                          self.player.y + dy * i)
            if e:
                self._player_attack(e, dmg_mul=1.3)
                hit += 1
        self.animator.add(ThrustSmearAnim(self.player.x, self.player.y,
                                          self._facing))
        self.audio.play('lunge' if hit == 0 else 'crit')
        self._atk_cd_timer = self.player.atk_cooldown_ms * 1.5
        # 런지는 체인 스타터: 바로 2타로 이어진다
        self._chain_step = 1
        self._chain_window_ms = self._CHAIN_WINDOW_MS
        return True

    # ── 커맨드: 백스텝 슬래시 (후방키 + Space) ────────────────────────
    def _cmd_backstep(self):
        if not self._spend_stamina(self._STAMINA_COST['backstep']):
            return False
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        self._atk_variant = 'backstep'
        self._trigger_atk_anim()
        self.animator.add(SmearAnim(sx, sy, self._facing, 'backstep',
                                    (180, 235, 255)))
        enemy = self.dungeon.get_enemy_at(sx + dx, sy + dy)
        if enemy:
            self._player_attack(enemy, dmg_mul=1.15)
        else:
            self.audio.play('swing')
        # 1타일 후퇴 (히트앤런) + 잔상
        bx, by = sx - dx, sy - dy
        if (self.dungeon.is_walkable(bx, by)
                and not self.dungeon.get_enemy_at(bx, by)):
            self._spawn_afterimage(sx, sy)
            self.player.x, self.player.y = bx, by
            self._move_anim_offset[0] += dx * TILE_SIZE
            self._move_anim_offset[1] += dy * TILE_SIZE
            item = self.dungeon.get_item_at(bx, by)
            if item:
                self._pickup(item)
        self.audio.play('skill_dash')
        self._atk_cd_timer = self.player.atk_cooldown_ms * 1.2
        return True

    def _do_use_inventory_item(self, item):
        """인벤토리 화면에서 선택한 아이템 사용/장착."""
        if item not in self.player.inventory and item.equip_slot is None:
            return
        if item.effect == 'teleport':
            if item in self.player.inventory:
                self.player.inventory.remove(item)
            self._use_teleport()
        elif item.effect == 'town_portal':
            if self._in_town:
                return
            if item in self.player.inventory:
                self.player.inventory.remove(item)
            self._spawn_town_portal()
            self.state = 'playing'             # 인벤 닫고 포탈 확인
        elif item.effect == 'repair':
            if item in self.player.inventory:
                self.player.inventory.remove(item)
            self._use_repair_kit()
        elif item.effect == 'whirlwind':
            if item in self.player.inventory:
                self.player.inventory.remove(item)
            self._skill_whirl(no_cooldown=True)
        elif item.effect == 'seed':
            self._plant_seed(item)
        elif item.equip_slot:
            msg = item.use(self.player)
            self.messages.append((msg, 'good'))
            self._equip_burst(item)
            self.audio.play('use_item')
        else:
            if item in self.player.inventory:
                self.player.inventory.remove(item)
            self.messages.append((item.use(self.player), 'good'))
            self.audio.play('use_item')

    def _plant_seed(self, item):
        """씨앗 아이템 사용 — 서 있는 빈 밭칸에 해당 작물을 심는다."""
        from core.save_load import save_records
        crop = self._SEED_CROP.get(item.key)
        idx = (self._town.farm_plot_at(self.player.x, self.player.y)
               if (self._in_town and self._town) else None)
        if crop is None or idx is None:
            self.messages.append((t('seed_need_plot'), 'warn'))
            self.audio.play('no_gold')
            return
        farm = self._town.farm
        plot = farm[idx]
        if plot.get('crop'):
            self.messages.append((t('seed_plot_taken'), 'warn'))
            self.audio.play('no_gold')
            return
        from core.town import FARM_GROW_MAX
        plot['crop'] = crop; plot['watered'] = False
        plot['stage'] = FARM_GROW_MAX if self._is_test_mode else 0  # 테스트: 즉시 수확
        farm[idx] = plot
        self._records['farm'] = farm
        if item in self.player.inventory:
            self.player.inventory.remove(item)
        if not self._is_test_mode:
            save_records(self._records)
        self.messages.append((t('farm_planted', t('crop_' + crop)), 'good'))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self.audio.play('use_item')
        self.state = 'playing'                 # 인벤 닫고 밭 확인

    def _player_attack(self, enemy, dmg_mul=1.0, *, guardable=True):
        if not enemy.is_alive():
            return False
        # 두려움: 명중률 40%
        if getattr(self.player, 'feared_ms', 0) > 0 and random.random() > 0.4:
            self.messages.append((t('fear_miss'), 'bad'))
            return False
        crit = random.random() < 0.1
        # 석궁 마스터 회피 장전: 다음 1타 확정 치명타 + 기절
        primed = getattr(self, '_cbm_primed_ms', 0) > 0
        if primed:
            crit = True
            self._cbm_primed_ms = 0
        # 체인 단계/커맨드 배율 + 드라이브 캔슬 보너스(+15%)
        if self._cancel_bonus_ms > 0:
            dmg_mul *= 1.15
        dmg = max(1, int(roll_damage(self.player.total_attack, enemy.defense)
                         * dmg_mul))
        # Solo campaign shields guard basic attacks (skills deliberately bypass).
        guarded_dmg = enemy.guard_damage(dmg, self.player.x, self.player.y) if guardable else dmg
        if guarded_dmg < dmg:
            self.animator.add(CalloutAnim(enemy.x, enemy.y, t('tactical_guard'),
                                          (100, 205, 255), offset_y=-TILE_SIZE))
        dmg = guarded_dmg
        # 타격 시 드라이브 소폭 회복
        self.player.drive = min(self.player.drive_max, self.player.drive + 0.15)
        # 무기 내구도: 적중할 때마다 -1 (헛스윙은 안 닳음)
        wpn = self.player.equipment.get('weapon')
        if wpn and wpn.max_durability > 0 and wpn.durability > 0:
            wpn.durability -= 1
            if wpn.durability <= 0:
                self.player.just_broken.append(wpn)
        if crit:
            dmg *= 2
            self.messages.append((t('crit_hit', enemy.name, dmg), 'warn'))
        else:
            self.messages.append((t('normal_hit', enemy.name, dmg), 'warn'))
        hp_before = enemy.hp
        enemy.take_damage(dmg)
        landed = self._basic_damage_hit(enemy, hp_before)
        enemy.on_hurt(self.player.x, self.player.y)
        if primed and enemy.is_alive():
            enemy.staggered_ms = max(enemy.staggered_ms,
                                     getattr(self, '_cbm_primed_stun', 1200))
        self._apply_lifesteal(dmg)
        if crit:
            self.juice.crit()
        else:
            self.juice.hit()
        self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, (255, 80, 80), crit=crit))
        self.animator.particles.emit_basic_hit(enemy.x, enemy.y)
        self.audio.play('crit' if crit else 'attack')
        if not enemy.is_alive():
            self._on_enemy_killed(enemy)
        return landed

    # ── 도전과제 헬퍼 (테스트 모드에서는 잠금) ─────────────────────────
    def _on_achievement_unlocked(self, api_name):
        self.messages.append((t('ach_unlock', t('ach_' + api_name)), 'good'))
        self.audio.play('levelup')

    def _ach_unlock(self, api_name):
        if not self._is_test_mode and self._prologue is None:
            self.achievements.unlock(api_name)

    def _ach_stat(self, stat, amount=1):
        if not self._is_test_mode and self._prologue is None:
            self.achievements.add_stat(stat, amount)

    _LEVEL_ACH = ((99, 'ACH_LEVEL_99'), (80, 'ACH_LEVEL_80'), (60, 'ACH_LEVEL_60'),
                  (40, 'ACH_LEVEL_40'), (20, 'ACH_LEVEL_20'))

    def _ach_check_level(self):
        """현재 레벨로 달성한 레벨 도전과제를 모두 잠금 해제."""
        lv = self.player.level if self.player else 0
        for need, api in self._LEVEL_ACH:
            if lv >= need:
                self._ach_unlock(api)

    def _check_life_master(self):
        """농사·낚시·목장을 모두 1회 이상 경험하면 생활 마스터."""
        r = self._records
        if (int(r.get('harvest_total', 0)) >= 1 and int(r.get('fish_total', 0)) >= 1
                and int(r.get('ranch_total', 0)) >= 1):
            self._ach_unlock('ACH_LIFE_MASTER')

    def _on_enemy_killed(self, enemy):
        if self._prologue is not None:
            prologue.kill(self, enemy)
            return
        # 폭발 배럴: 파괴 시 범위 폭발 + 연쇄(보상 없음)
        if getattr(enemy, 'is_barrel', False):
            if enemy in self.dungeon.enemies:
                self.dungeon.enemies.remove(enemy)   # 자기 폭발에 안 잡히게 먼저 제거
            self.animator.particles.emit_death(enemy.x, enemy.y, enemy.color)
            self.juice.kill()
            self._bump_kill_combo(reward_sp=self._survival_active)
            self._barrel_explode(enemy.x, enemy.y)
            return
        # 프롭(항아리/나무상자): 파괴 연출 + 콤보 유지 + 소소한 보상 후 종료
        if enemy.is_prop:
            self.animator.add(DeathAnim(enemy.x, enemy.y,
                                        self._enemy_sprite_fn(enemy.key),
                                        enemy.color, False))
            self.animator.particles.emit_death(enemy.x, enemy.y, enemy.color)
            self.juice.kill()
            self._bump_kill_combo(reward_sp=self._survival_active)
            self._on_prop_broken(enemy)
            return
        gold = int(enemy.gold_drop * self._gold_mult)   # NG+ 영구 골드 배율
        self._run_kills += 1
        # 연쇄폭발 증강: 처치 지점 광역 폭발 (재진입 가드는 헬퍼 내부)
        if self._aug_on_kill_explode and self._survival_active:
            self._aug_kill_explode(enemy.x, enemy.y)
        # 아수라장: 무한 기력 물약 랜덤 드랍(소지 상한 5)
        if self._survival_active and not enemy.is_prop:
            self._survival_try_drop_sp_potion()
        self._gate_on_kill(enemy)   # 던전 문 관문 진행도 갱신(현상금/처치율)
        # 펫 강화석 드롭 (해금 후): 일반 3% · 보스/엘리트 30%
        if self.player.is_pet_unlocked:
            drop_p = 0.30 if (enemy.is_boss or enemy.elite) else 0.03
            if random.random() < drop_p:
                self.player.pet_stones += 1
                self.animator.add(CalloutAnim(enemy.x, enemy.y, '+STONE', (185, 150, 255)))
                self.messages.append((t('pet_stone_drop', self.player.pet_stones), 'good'))
        # 메인 던전: 스킬로 한 마리를 처치해도 대부분의 SP는 기본 공격으로 번다.
        # 일반 5% / 엘리트 15% / 보스 전량. 아수라장의 기존 보너스는 유지.
        if self._survival_active:
            pct = 1.0 if enemy.is_boss else (0.30 if enemy.elite else 0.15)
        else:
            pct = 1.0 if enemy.is_boss else (0.15 if enemy.elite else 0.05)
        self.player.stamina = min(self.player.stamina_max,
                                  self.player.stamina + self.player.stamina_max * pct)
        # 사망 연출: 시체 잔상 + 적 색 파편 버스트 + 히트스톱 + 흔들림
        self.animator.add(DeathAnim(enemy.x, enemy.y,
                                    self._enemy_sprite_fn(enemy.key),
                                    enemy.color, enemy.is_boss))
        self.animator.particles.emit_death(enemy.x, enemy.y, enemy.color)
        self.juice.kill(boss=enemy.is_boss)
        # 폭발 엘리트: 사망 시 1칸 폭발 — 인접 처치의 리스크
        if enemy.elite == 'volatile':
            self.animator.particles.emit_fireball_hit(enemy.x, enemy.y)
            self._start_shake(5, 220)
            if abs(self.player.x - enemy.x) + abs(self.player.y - enemy.y) <= 1:
                dmg = roll_damage(enemy.attack, self.player.total_defense, 1.2)
                self.player.take_damage(dmg)
                self._hurt_flash_ms = 260
                self.animator.add(HitFlashAnim(self.player.x, self.player.y, dmg, (255,120,40)))
                self.messages.append((t('volatile_boom', enemy.name, dmg), 'bad'))
            else:
                self.messages.append((t('volatile_boom_safe', enemy.name), 'warn'))
        # 처치 연쇄 + 티어 승급 (프롭 파괴와 공유)
        self._bump_kill_combo()
        # 무한 생존: 콤보 배율 킬 점수 적립 (콤보 갱신 직후 호출)
        if self._survival_active:
            self._survival_add_kill_score(enemy.x, enemy.y)
        # 오버킬: 초과 피해가 최대 HP의 1.5배 이상 (4초 쿨다운, 보스 제외)
        now = pygame.time.get_ticks()
        if (not enemy.is_boss
                and getattr(enemy, 'last_overkill', 0) >= enemy.max_hp * 1.5
                and now - self._last_overkill_t > 4000):
            self._last_overkill_t = now
            self.animator.add(BannerAnim('OVERKILL!', (255, 95, 40),
                                         y=140, size=26, duration_ms=900))
            self.animator.particles.emit_power_hit(enemy.x, enemy.y)
            self.audio.play('crit')
            self.juice.overkill()
        # 퀘스트 진행 (kill_any / kill_key)
        self._quest_on_kill(enemy)
        self._advance_on_kill(enemy)   # 전직 퀘스트 진행
        # 협동: 파티 킬/퀘스트 + 협동 킬 업적
        if self._coop_dungeon and self.net is not None:
            self._ach_stat('coop_kills')
            self._coop_quest_on_kill(enemy)
        # 도전과제
        self._ach_stat('kills')
        if enemy.elite:
            self._ach_stat('elite_kills')
        if enemy.is_boss:
            self._ach_stat('boss_kills')
            self._ach_unlock('ACH_FIRST_BOSS')
            if self._coop_dungeon and self.net is not None:
                self._ach_unlock('ACH_COOP_BOSS')
        if self._combo_count >= 15:
            self._ach_unlock('ACH_COMBO_15')
        if self.player.gold + (gold or 0) >= 2000:
            self._ach_unlock('ACH_RICH')
        if gold:
            self.player.gold += gold                      # 상태: 즉시 지급
            self.vfx_loot.spawn_gold(enemy.x, enemy.y, gold)  # 연출: 코인 산탄→흡입
            self.animator.add(GoldPopAnim(enemy.x, enemy.y, gold))
            self.messages.append((t('kill_gold', enemy.name, enemy.xp_value, gold), 'good'))
        else:
            self.messages.append((t('kill', enemy.name, enemy.xp_value), 'good'))
        # 무한 생존: 처치가 폭증하므로 XP를 던전 플레이 체감과 비슷하게 완화(5:5 밸런스)
        _xp_gain = (max(1, int(enemy.xp_value * self._SURV_XP_MULT))
                    if self._survival_active else enemy.xp_value)
        if self.player.gain_xp(_xp_gain):
            self._skill_points += 3
            self._ach_check_level()
            self.messages.append((t('levelup', self.player.level), 'good'))
            self.messages.append((t('sp_gained', self._skill_points), 'info'))
            # 레벨업 셀레브레이션 — 배너 + 황금 분수 + 골든 플래시 + 히트스톱
            self.animator.add(BannerAnim(f"LEVEL UP!  Lv.{self.player.level}",
                                         (255, 226, 110), y=104, size=30))
            self.animator.particles.emit_levelup(self.player.x, self.player.y)
            self.juice.levelup()
            self.audio.play('levelup_big')
            for cid, cdef in COMBO_SKILL_DEFS.items():
                slv_req = cdef.get('skill_level_req', 1)
                if (cid in self._skill_books and
                        cid not in self._unlocked_combos and
                        self.player.level >= cdef['level_req'] and
                        all(self._skill_levels.get(self._equipped_skills.get(k, ''), 1) >= slv_req for k in cid)):
                    self._unlocked_combos.add(cid)
                    _nm = combo_def(cid, self.player.char_class)['name']
                    self.messages.append((t('combo_unlock', _nm), 'good'))
        # co-op: 처치 보상(골드·경험치)을 파티원 전원에게 공유(각자 전액)
        if (self._coop_dungeon and self.net is not None and self.net.is_host):
            self.net.send_event('reward', {'g': int(gold or 0),
                                           'xp': int(_xp_gain)})
        self.dungeon.enemies.remove(enemy)
        # 드라마틱 마무리 슬로모션: 보스 막타 / 층의 마지막 몬스터
        if enemy.is_boss:
            self.juice.slowmo(500, 0.2)
        elif (not self._burning_active
              and not any(e.is_alive() and not e.is_prop and not e.flee
                          for e in self.dungeon.enemies)):
            self.juice.slowmo(350, 0.3)
        self._check_boss_cleared()
        # ── 아이템 드랍 ───────────────────────────────────────────
        if enemy.key == 'treasure_goblin':
            # 잭팟! — 골드 2연타 + 확정 드랍 3개 + 슬로모
            self.animator.add(BannerAnim('JACKPOT!', (255, 215, 70), size=36))
            self.vfx_loot.spawn_gold(enemy.x, enemy.y, 60)   # 추가 코인 비주얼
            self.audio.play('loot_r3')
            self.juice.slowmo(400, 0.25)
            for _ in range(3):
                self._try_enemy_drop(enemy, force=True)
        else:
            self._try_enemy_drop(enemy)
        if (getattr(self, '_chapter_blessing_pending', False)
                and self.floor == 1 and not self._coop_dungeon and not self._in_town
                and not self._survival_active and not self._is_test_mode
                and not enemy.flee and self.player.hp > 0 and self.state == 'playing'):
            self._chapter_blessing_pending = False
            self._chapter_cursor = 0
            self.state = 'chapter_blessing'

    # ── 처치 연쇄 (몬스터·프롭 공용): 카운트 + 피치 래더 + 티어 배너 ──
    def _bump_kill_combo(self, reward_sp=True):
        prev_tier = self._combo_tier(self._combo_count)
        self._combo_count += 1
        self._combo_ms = 4000
        self.audio.play_combo(self._combo_count)   # 킬마다 한 음씩 상승
        if self._combo_count >= 2 and reward_sp:
            # 메인 던전은 최대 4, 아수라장은 기존 최대 8.
            bonus = min(self._combo_count, 8 if self._legacy_sp_policy() else 4)
            self.player.stamina = min(self.player.stamina_max,
                                      self.player.stamina + bonus)
            if self._combo_count % 5 == 0:
                self.messages.append((t('combo_kill', self._combo_count, bonus), 'good'))
        new_tier = self._combo_tier(self._combo_count)
        if new_tier and new_tier != prev_tier:
            _, tier_name, tier_color = new_tier
            self.animator.add(BannerAnim(tier_name, tier_color))
            self.animator.particles.emit_combo_tier(
                self.player.x, self.player.y, tier_color)
            self.audio.play('tier_up')
            self.juice.tier_up()
            if self._survival_active:   # 아수라장: 티어 승급 임팩트 극대화
                self._gold_flash_ms = 220
                self._start_shake(6, 300)
        # ── 무한 생존: 콤보 천장 돌파 '열광(FEVER)' ──────────────────
        if self._survival_active:
            self._fever_peak = max(self._fever_peak, self._combo_count)
            if self._combo_count >= self._FEVER_COMBO:
                # 열광 중엔 연쇄 창을 넓혀 폭주를 유지하기 쉽게(지속 보상)
                self._combo_ms = self._FEVER_WINDOW_MS
                if not self._fever_active:
                    self._enter_fever()

    def _enter_fever(self):
        """열광 돌입 연출 — 20연쇄 순간을 '판이 뒤집히는' 스파이크로."""
        self._fever_active = True
        self._fever_pulse  = 0.0
        self.animator.add(BannerAnim('FEVER!', (255, 120, 50),
                                     y=112, size=38, duration_ms=1500))
        self.animator.particles.emit_levelup(self.player.x, self.player.y)
        self.animator.particles.emit_combo_tier(
            self.player.x, self.player.y, (255, 140, 60))
        self._gold_flash_ms = 320
        self._start_shake(9, 460)
        self.audio.play('levelup_big')
        self.audio.play('tier_up')
        self.juice.tier_up()

    def _end_fever(self):
        """연쇄가 끊겨 열광 종료."""
        if not self._fever_active:
            return
        self._fever_active = False
        self._fever_pulse  = 0.0

    # ── 프롭 파괴 (항아리/나무상자): 소소하지만 즉각적인 보상 ─────────
    def _on_prop_broken(self, prop):
        if self._survival_active:
            self.player.stamina = min(self.player.stamina_max,
                                      self.player.stamina + 5)
        gold = int(prop.gold_drop * self._gold_mult)     # NG+ 영구 골드 배율
        if gold:
            self.player.gold += gold                          # 상태: 즉시 지급
            self.vfx_loot.spawn_gold(prop.x, prop.y, gold)    # 연출: 코인 산탄
            self.messages.append((t('prop_break_gold', prop.name, gold), 'good'))
        else:
            self.messages.append((t('prop_break', prop.name), 'info'))
        # 18% 확률 물약 서프라이즈 (등급 reveal 연출 포함)
        if random.random() < 0.18:
            from entities.item import Item
            key = 'large_health_potion' if random.random() < 0.25 else 'health_potion'
            d = dict(self._item_data[key]); d['key'] = key
            it = Item(prop.x, prop.y, d)
            self.dungeon.items.append(it)
            self.vfx_loot.spawn_drop(it)
        self.dungeon.enemies.remove(prop)

    def _pickup(self, item):
        # co-op 클라: 획득은 호스트 권위 → 요청만 보내고(중복 방지) 승인 대기
        if self._coop_is_client() and not self._coop_granting:
            nid = getattr(item, 'net_id', None)
            if nid is not None:
                self.net.send_world_action({'kind': 'pick', 'id': nid})
            return
        if item.effect == 'vault_key':
            self._keys += 1
            self.dungeon.remove_item(item)
            self.messages.append((t('key_pickup'), 'good'))
            self.animator.add(CalloutAnim(self.player.x, self.player.y,
                                          t('key_get'), (245, 210, 80)))
            self.animator.particles.emit_levelup(self.player.x, self.player.y)
            self.audio.play('pickup')
            return
        if item.effect == 'enhance_stone':
            self.player.enhance_stones += 1
            self.dungeon.remove_item(item)
            self.messages.append((t('enhance_stone_pickup', self.player.enhance_stones), 'good'))
            self.audio.play('pickup')
            return
        if item.effect == 'unlock_combo':
            combo_id = str(item.value)
            cdef = combo_def(combo_id, self.player.char_class)
            self.dungeon.remove_item(item)
            self.audio.play('pickup')
            if cdef:
                self._skill_books.add(combo_id)
                slv_req = cdef.get('skill_level_req', 1)
                level_ok = self.player.level >= cdef['level_req']
                skill_ok = all(self._skill_levels.get(self._equipped_skills.get(k, ''), 1) >= slv_req for k in combo_id)
                if level_ok and skill_ok:
                    self._unlocked_combos.add(combo_id)
                    self.messages.append((t('combo_unlock', cdef['name']), 'good'))
                elif not level_ok:
                    self.messages.append((t('combo_need_level', item.name, cdef['level_req']), 'warn'))
                else:
                    self.messages.append((t('combo_need_skill_level', item.name, slv_req), 'warn'))
            return
        if self.player.add_item(item):
            self.dungeon.remove_item(item)
            self.messages.append((t('pickup', item.name), 'good'))
            self.audio.play('pickup')
            self._tut('item')   # 첫 아이템 획득 → 인벤토리/장착 안내
        else:
            self.messages.append((t('inv_full'), 'warn'))

    def _consumables(self):
        """퀵슬롯 대상 = 소모품(물약·주문서 등)만. 장비는 인벤토리(I)에서 관리."""
        return self.player.quick_slots()

    def _use_item(self, slot):
        """Stable hotbar slot (0–4); depletion does not reindex other items."""
        cons = self._consumables()
        if not 0 <= slot < len(cons) or cons[slot] is None:
            return False
        item = cons[slot]
        if item.effect == 'teleport':
            self._use_teleport()
        elif item.effect == 'town_portal':
            if self._in_town:
                return False                   # 마을에서는 사용 불가
            self._spawn_town_portal()
        elif item.effect == 'repair':
            self._use_repair_kit()
        elif item.effect == 'whirlwind':
            self._skill_whirl(no_cooldown=True)
        elif item.effect == 'bomb':
            if self._in_town:
                return False               # 마을에선 사용 불가
            self._throw_bomb()
        elif item.effect == 'infinite_sp':
            self._use_infinite_sp_potion(item.value or 10000)
        elif item.effect in ('meteor', 'singularity', 'cryobomb'):
            if self._in_town:
                return False               # 전투 전용 — 마을에선 사용 불가
            if item.effect == 'meteor':
                self._use_meteor()
            elif item.effect == 'singularity':
                self._use_singularity()
            else:
                self._use_cryobomb()
        else:
            self.messages.append((item.use(self.player), 'good'))
            self.audio.play('use_item')
        # 스택 개수 차감 → 0이면 제거
        item.count -= 1
        if item.count <= 0 and item in self.player.inventory:
            self.player.inventory.remove(item)
        return True

    # ── 몬스터 제거 아이템 (무한 생존 보급) ──────────────────────────
    def _clear_item_dmg(self, base):
        """제거 아이템 피해 — 웨이브/레벨 비례(후반에도 유효)."""
        return int(base + self._survival_wave * 5 + self.player.level * 4)

    def _hit_enemy_intent(self, e, dmg, col):
        """적에 피해(co-op: 클라는 take_damage가 인텐트로 전송됨) + 처치 라우팅.
        솔로/호스트에서만 로컬 사망 처리(클라는 호스트 권위)."""
        e.take_damage(dmg); e.on_hurt(self.player.x, self.player.y)
        self.animator.add(HitFlashAnim(e.x, e.y, dmg, col))
        if not e.is_alive():
            self._on_enemy_killed(e)

    def _use_meteor(self):
        """메테오 두루마리 — 광역 공습: 큰 반경 내 모든 적에 강타 + 다중 낙하 연출."""
        px, py = self.player.x, self.player.y
        R = 11
        dmg = self._clear_item_dmg(90)
        targets = [e for e in list(self.dungeon.enemies)
                   if e.is_alive() and not e.is_prop
                   and max(abs(e.x - px), abs(e.y - py)) <= R]
        # 낙하 연출(적 위 + 주변 랜덤)
        import random as _r
        spots = [(e.x, e.y) for e in targets[:14]]
        for _ in range(8):
            spots.append((px + _r.randint(-R, R), py + _r.randint(-R, R)))
        for sx, sy in spots:
            if self.dungeon.in_bounds(sx, sy):
                self.animator.particles.emit_fireball_hit(sx, sy)
        for e in targets:
            self._hit_enemy_intent(e, dmg, (255, 150, 60))
        self.animator.add(BannerAnim(t('item_meteor_proc'), (255, 150, 60),
                                     y=110, size=28, duration_ms=1300))
        self._gold_flash_ms = max(self._gold_flash_ms, 160)
        self._white_flash_ms = max(getattr(self, '_white_flash_ms', 0), 50)
        self._start_shake(9, 520)
        self.audio.play('levelup_big')

    def _use_singularity(self):
        """특이점 구슬 — 중력 붕괴: 넓은 반경 적을 끌어당겨 중앙에서 대폭발."""
        px, py = self.player.x, self.player.y
        R = 9
        dmg = self._clear_item_dmg(130)
        targets = [e for e in list(self.dungeon.enemies)
                   if e.is_alive() and not e.is_prop
                   and max(abs(e.x - px), abs(e.y - py)) <= R]
        # 솔로/호스트: 실제로 중앙으로 끌어당김(클라는 위치가 호스트 권위라 생략)
        host_auth = not (self._coop_dungeon and self.net is not None
                         and not self.net.is_host)
        if host_auth:
            for e in targets:
                if e.anchored:
                    continue
                dx = (px > e.x) - (px < e.x)
                dy = (py > e.y) - (py < e.y)
                for _ in range(3):           # 최대 3칸 흡입
                    nx, ny = e.x + dx, e.y + dy
                    if (self.dungeon.is_walkable(nx, ny)
                            and not self.dungeon.get_enemy_at(nx, ny)
                            and (nx, ny) != (px, py)):
                        e.x, e.y = nx, ny
                    else:
                        break
        for e in targets:
            self.animator.add(BoltAnim(e.x, e.y, px, py, (170, 120, 240)))
        for e in targets:
            self._hit_enemy_intent(e, dmg, (180, 130, 245))
        self.animator.particles.emit_fireball_hit(px, py)
        self.animator.add(BannerAnim(t('item_singularity_proc'), (170, 120, 240),
                                     y=110, size=28, duration_ms=1300))
        self._gold_flash_ms = max(self._gold_flash_ms, 140)
        self._start_shake(8, 480)
        self.audio.play('levelup_big')

    def _use_cryobomb(self):
        """빙결 폭탄 — 넓은 반경 적을 빙결(강력 둔화 4초) + 소량 피해."""
        px, py = self.player.x, self.player.y
        R = 12
        dmg = self._clear_item_dmg(30)
        n = 0
        for e in list(self.dungeon.enemies):
            if not (e.is_alive() and not e.is_prop):
                continue
            if max(abs(e.x - px), abs(e.y - py)) > R:
                continue
            e.slowed_ms = max(e.slowed_ms, 4000)     # 빙결(강력 둔화)
            e.slow_pct = max(e.slow_pct, 0.85)
            self.animator.add(HitFlashAnim(e.x, e.y, 0, (150, 220, 255)))
            self._hit_enemy_intent(e, dmg, (150, 220, 255))
            n += 1
        self.animator.add(BannerAnim(t('item_cryobomb_proc', n), (150, 220, 255),
                                     y=110, size=28, duration_ms=1300))
        self._white_flash_ms = max(getattr(self, '_white_flash_ms', 0), 40)
        self._start_shake(5, 300)
        self.audio.play('tier_up')

    def _use_infinite_sp_potion(self, duration_ms):
        """무한 기력 물약 — 지속 동안 SP 무제한(스킬 난사). 중첩 시 시간 연장."""
        self._infinite_sp_ms = max(self._infinite_sp_ms, float(duration_ms))
        self.player.stamina = self.player.stamina_max
        self.messages.append((t('item_infinite_sp', int(duration_ms / 1000)), 'good'))
        self.animator.particles.emit_levelup(self.player.x, self.player.y)
        self.animator.add(CalloutAnim(self.player.x, self.player.y, '∞ SP', (90, 220, 255)))
        self.audio.play('use_item')

    def _survival_try_drop_sp_potion(self):
        """아수라장 킬 드랍 — 무한 기력 물약을 확률적으로 인벤에 추가(상한 5)."""
        if random.random() >= self._SP_POTION_DROP:
            return
        have = sum(it.count for it in self.player.inventory
                   if it.item_type == 'consumable' and it.key == self._SP_POTION_KEY)
        if have >= self._SP_POTION_MAX:
            return
        data = self._item_data.get(self._SP_POTION_KEY)
        if not data:
            return
        from entities.item import Item
        d = dict(data); d['key'] = self._SP_POTION_KEY; d['count'] = 1
        if not self.player.add_item(Item(self.player.x, self.player.y, d)):
            return   # 인벤 가득 + 기존 스택 없음
        self.messages.append((t('sp_potion_drop', have + 1, self._SP_POTION_MAX), 'good'))
        self.animator.add(CalloutAnim(self.player.x, self.player.y, '+∞SP', (90, 220, 255)))
        self.audio.play('pickup')

    # ═════════════════ 마을 시스템 ═══════════════════════════════════
    def _spawn_town_portal(self, x=None, y=None):
        """귀환 포탈 생성 — 주문서 사용 또는 보스 클리어 시."""
        if self._in_town:
            return
        px = x if x is not None else self.player.x
        py = y if y is not None else self.player.y
        self.dungeon.town_portal_pos = (px, py)
        # 연출: 포탈 개방 버스트 (자리: 여기에 히트스톱/사운드 추가 가능)
        self.animator.particles.emit_combo_tier(px, py, (170, 110, 255))
        self.audio.play('teleport')
        self.messages.append((t('portal_open'), 'good'))

    def _enter_town(self):
        """포탈 진입: 던전 세션(맵·적·좌표) 임시 저장 → 마을 전환.

        인벤토리 세션 분리 규칙: 소지품(dungeon_inventory)은 마을에
        무사히 도착하는 순간 영구 창고(permanent)로 이전 — 이후 사망해도
        창고(storage.json)는 유지된다.
        """
        self._skill_link_hits = 0
        self._skill_link_ms = 0.0
        from core.town import TownScene, TOWN_THEME, TOWN_W, TOWN_H
        from core.camera import Camera
        if self._town is None:
            self._town = TownScene()
        self._town.home_style = int(self._records.get('home_style', 0))   # 내 집 인테리어
        self._town.trophies = int(self._records.get('max_boss_floor', 0)) // 5  # 보스 전리품(보스층 수)
        # 농장: 재방문할 때마다 심은 작물이 한 단계 성장
        from core.town import FARM_GROW_MAX as _FGM
        farm = self._farm_state()
        for plot in farm:                       # 물 준 작물만 한 단계 성장(물 소모)
            if plot.get('crop') and plot.get('stage', 0) < _FGM and plot.get('watered'):
                plot['stage'] = plot.get('stage', 0) + 1
                plot['watered'] = False
        self._records['farm'] = farm
        self._town.farm = farm
        # 목장: 재방문할 때마다 먹이 준 가축이 한 단계 성장(먹이 소모)
        from core.town import RANCH_FEED_MAX as _RFM
        ranch = self._ranch_state()
        for pen in ranch:
            if pen.get('animal') and pen.get('stage', 0) < _RFM and pen.get('fed'):
                pen['stage'] = pen.get('stage', 0) + 1
                pen['fed'] = False
        self._records['ranch'] = ranch
        self._town.ranch = ranch
        # ① 던전 세션 저장 (객체 참조 보존 — 적 위치/맵/층 무손실)
        self._dungeon_session = {
            'dungeon': self.dungeon,
            'floor': self.floor,
            'px': self.player.x, 'py': self.player.y,
            'theme': self._theme,
            'respawn_max': self._respawn_max,
        }
        # ② 소지품은 그대로 유지 — 강제 창고 이전 폐지(창고는 수동으로만 사용)
        # ③ 씬 전환
        self._in_town = True
        self.vfx_loot.clear()
        self.dungeon = self._town.dungeon
        self._theme = TOWN_THEME
        self.player.x, self.player.y = self._town.spawn_pos
        # 넓어진 마을 크기에 맞춘 카메라 (기존 것은 복귀 시 복원)
        self._saved_camera = self.camera
        self.camera = Camera(TOWN_W, TOWN_H)
        self.camera.center_on(self.player.x, self.player.y)
        self._apply_map_fx()        # 마을은 정적 (지진/왜곡 없음)
        self.messages.append((t('town_enter'), 'good'))
        self.audio.play('stairs')
        # 마을 도착 시 자동 저장(재접속도 마을로) — co-op 클라이언트 제외
        if not (self.net is not None and not self.net.is_host):
            self._do_autosave(in_town=True)
        # 방 입장 시 자기 프로필 브로드캐스트 (스텁 · 미래 멀티플레이 결합점)
        self._broadcast_user_profile()

    # ── 층 클리어 보상: 던전 증표 + 직업 장비 보급 ──────────────────────
    _TOKEN_CYCLE = ('guard', 'atk', 'haste')   # floor % 3 → 증표 종류
    _CLASS_GEAR = {
        'warrior': ['broad_sword', 'great_sword', 'chain_mail', 'plate_armor',
                    'mythril_armor', 'iron_shield', 'tower_shield', 'knight_helm',
                    'war_pendant', 'scout_helm', 'true_sight_helm'],
        'archer':  ['sword', 'broad_sword', 'swift_boots', 'shadow_boots',
                    'leather_armor', 'mythril_armor', 'iron_helm', 'magic_stone',
                    'silver_ring', 'scout_helm', 'true_sight_helm'],
        'mage':    ['apprentice_staff', 'arcane_staff', 'leather_armor',
                    'mythril_armor', 'leather_boots', 'magic_stone', 'silver_ring',
                    'war_pendant', 'leather_helm', 'scout_helm', 'true_sight_helm'],
        'axeman':  ['battle_axe', 'great_axe', 'chain_mail', 'plate_armor',
                    'mythril_armor', 'iron_helm', 'knight_helm', 'war_pendant',
                    'iron_boots', 'scout_helm', 'true_sight_helm'],
    }

    def _grant_floor_clear_reward(self, cleared_floor):
        """한 층을 클리어(다음 층 문 통과)할 때마다 보상.

        · 던전 증표 +1 (종류는 층에 따라 순환) — 소지 시 패시브 스탯 상승
        · 10층마다 직업별 장비 보급
        """
        p = self.player
        if p is None:
            return
        if not hasattr(p, 'tokens') or p.tokens is None:
            p.tokens = {'atk': 0, 'haste': 0, 'guard': 0}
        kind = self._TOKEN_CYCLE[cleared_floor % 3]
        p.tokens[kind] = p.tokens.get(kind, 0) + 1
        # 알림 스팸 방지: 5층마다 현재 증표 보너스 요약만 표시
        if cleared_floor % 5 == 0:
            self.messages.append((t('token_gain_sum', p.token_atk, p.token_def,
                                     int(p.token_aspd * 100)), 'info'))
            # 보스층 클리어 → 내 집 전리품 진열 (최고 보스층 갱신)
            if cleared_floor > int(self._records.get('max_boss_floor', 0)):
                self._records['max_boss_floor'] = cleared_floor
                if not self._is_test_mode:
                    from core.save_load import save_records
                    save_records(self._records)
        # 직업별 장비 보급 (10층마다)
        if cleared_floor % 10 == 0:
            self._grant_class_gear(cleared_floor)
        # 상급 직업(궁수·마법사) 해금: 전사 Lv20 · 20층 클리어
        had_axeman = bool(self._records.get('axeman_unlocked', False))
        self._check_class_unlock(cleared_floor)
        if (self._chapter_route_enabled() and getattr(p, 'chapter_route_floor', 0) == cleared_floor
                and getattr(p, 'chapter_route', '') == 'combat'):
            p.gold += 10
            self._skill_points += 2
            self.messages.append((t('route_combat_paid'), 'good'))
        if getattr(p, 'chapter_route_floor', 0) == cleared_floor:
            p.chapter_route = ''
            p.chapter_route_floor = 0
        if (cleared_floor == 5 and not self._coop_dungeon and not self._survival_active
                and not self._is_test_mode and getattr(p, 'memory_journey', False)
                and not getattr(p, 'memory_reclaimed', False)):
            p.memory_reclaimed = True
            # Each distinct equipped skill recovers one rank, not level 99 stats.
            recovered = []
            for sid in dict.fromkeys(self._equipped_skills.values()):
                if sid in self._skill_levels:
                    old = self._skill_levels[sid]
                    new = min(SKILL_MAX_LEVEL, old + 1)
                    self._skill_levels[sid] = new
                    recovered.append((sid, old, new))
            self._memory_reward = tuple(recovered)
            self._memory_reward_axeman = not had_axeman and bool(self._records.get('axeman_unlocked', False))
            p.stamina = p.stamina_max
            self._apply_skill_level_cds()
            self.messages.append((prologue.loc('첫 번째 큰 기억 회복! 장착 스킬 레벨 +1',
                                               'Greater memory reclaimed! Equipped skills +1 rank'), 'good'))
            self.animator.add(BannerAnim(prologue.loc('잃었던 힘 회복!', 'POWER RECLAIMED!'),
                                         (255, 220, 150), y=132, size=20, duration_ms=3000))
            self.audio.play('levelup_big')
        if cleared_floor == 5 and not self._coop_dungeon and not self._is_test_mode:
            self.messages.append((t('chapter_clear'), 'good'))
            self.messages.append((t('chapter_next'), 'info'))
            self.animator.add(BannerAnim(t('chapter_clear'), (255, 220, 150),
                                         y=104, size=14, duration_ms=2800))

    def _check_class_unlock(self, cleared_floor):
        """궁수·마법사는 기본 개방, 도끼맨은 5층 클리어 후 해금."""
        from core.save_load import save_records
        if self._is_test_mode:
            return
        rec = self._records
        # 도끼맨(4번째 클래스): 첫 수호자 격파 후 해금
        from core.save_load import AXEMAN_UNLOCK_LEVEL, AXEMAN_UNLOCK_FLOOR
        if (not rec.get('axeman_unlocked')
                and self.player.level >= AXEMAN_UNLOCK_LEVEL
                and cleared_floor >= AXEMAN_UNLOCK_FLOOR):
            rec['axeman_unlocked'] = True
            save_records(rec)
            self.messages.append((t('axeman_unlocked_msg'), 'good'))
            self.animator.add(BannerAnim(t('axeman_unlocked_banner'),
                                         (220, 120, 60), size=28))
            self.audio.play('levelup_big')

    def _grant_class_gear(self, floor):
        """직업에 맞는 무기/방어구 1개를 깊이에 맞춰 강화된 상태로 지급."""
        from entities.item import Item
        p = self.player
        cls = getattr(p, 'char_class', 'warrior')
        pool = [k for k in self._CLASS_GEAR.get(cls, self._CLASS_GEAR['warrior'])
                if k in self._item_data]
        if not pool:
            return
        key = random.choice(pool)
        d = dict(self._item_data[key])
        d['key'] = key
        d['enhance_level'] = min(18, floor // 50)
        it = Item(0, 0, d)
        if len(p.inventory) < p.max_inventory:
            p.inventory.append(it)
            self.messages.append((t('class_gear_grant', it.name), 'good'))
        else:
            # 인벤 가득 → 강화석 +2로 보상 전환 (바닥 드롭은 층 전환으로 소실되므로)
            p.enhance_stones += 2
            self.messages.append((t('class_gear_full', it.name), 'good'))

    # ── 정복 일지 / 마스터 정산 ─────────────────────────────────────────
    def _record_theme_clear_for(self, floor):
        """해당 층이 속한 테마 구간을 1회 완수 처리 (기록 누적).

        테스트 모드에서는 격리된 *_test.json 에 기록된다(use_test_data).
        """
        idx = theme_index(floor)
        self._records = record_theme_clear(idx, self._records)

    def _check_game_complete(self):
        """999층 최종 클리어 감지 → 영구 보상 지급 (최초 1회 강제)."""
        first_time = not self._records.get('game_cleared', False)
        # 칭호 해금 + NG+ 회차 증가 (반복 클리어도 NG+는 누적)
        self._records = grant_master_completion(self._records)
        self._grant_endgame_weapon()
        self._gold_mult = ng_plus_gold_mult(self._records)   # 즉시 반영
        self._title_badge = True
        self._broadcast_user_profile()
        self.messages.append((t('master_complete'), 'good'))
        self.messages.append((t('title_unlock', t('title_abyss_sovereign')), 'good'))
        self.messages.append((t('ngplus_on', int(self._gold_mult * 100)), 'good'))
        if first_time:
            self.animator.particles.emit_levelup(self.player.x, self.player.y)
        self.audio.play('levelup_big')

    def _grant_endgame_weapon(self):
        """종결 무기 [심연의 파쇄곤]을 영구 창고에 지급 (중복 방지)."""
        if any(e.get('key') == 'abyss_maul' for e in self._storage):
            return
        if len(self._storage) >= self._storage_cap:
            self._storage_cap += 1        # 보상은 용량 초과해도 반드시 지급
        self._storage.append({'key': 'abyss_maul',
                              'enhance_level': 0, 'durability': 999999})
        save_storage(self._storage, self._storage_cap)
        self.messages.append((t('endgame_weapon_grant'), 'good'))

    def _broadcast_user_profile(self):
        """USER_PROFILE 패킷 구성 후 네트워크 스텁으로 브로드캐스트."""
        name = getattr(self, '_char_name', None) or getattr(self.player, 'char_name', 'Hero')
        prof = build_user_profile(name, self._records)
        self._net.broadcast_profile(prof)

    # ── 엔딩 크레딧 / 엔들리스 심연 ──────────────────────────────────
    def _update_credits(self, dt):
        self._credits_scroll += dt * 0.05          # px/ms
        if self._credits_scroll > self.hud.credits_height():
            self._finish_credits()

    def _finish_credits(self):
        """크레딧 종료 → 마을로 (엔들리스 심연 재도전 거점)."""
        self.messages.append((t('credits_done'), 'good'))
        self.state = 'playing'
        self._enter_town()

    def _abyss_reward(self):
        """엔들리스 심연 각 층 진입 보상 — 강화석·펫석·골드."""
        self.player.enhance_stones += 2
        if getattr(self.player, 'is_pet_unlocked', False):
            self.player.pet_stones += 1
        self.player.gold += int(400 * self._gold_mult)
        self.messages.append((t('abyss_descend', self.floor), 'good'))
        self.animator.add(BannerAnim(t('abyss_banner', self.floor),
                                     (180, 90, 240), size=30))

    def _open_journal(self):
        self._journal_return_state = self.state
        self.state = 'journal'
        self.audio.play('menu_select')

    def _close_journal(self):
        self.state = getattr(self, '_journal_return_state', 'playing')

    # ── 펫 시스템 ────────────────────────────────────────────────────────
    def _attach_pet(self):
        """플레이어 데이터로 활성 Pet 객체 (재)생성. 미해금이면 None."""
        p = self.player
        if p and getattr(p, 'is_pet_unlocked', False):
            self._pet = Pet(p.pet_type, p.pet_level)
            self._pet.snap_to(p.x, p.y)
            self._pet_trail = [(p.x, p.y)]      # 경로 초기화
            p.active_pet = self._pet
        else:
            self._pet = None
            self._pet_trail = []
            if p:
                p.active_pet = None

    def _toggle_pet(self):
        """펫 소환/해제 토글 (V키). 미해금이면 안내만."""
        p = self.player
        if not (p and p.is_pet_unlocked):
            self.messages.append((t('pet_locked'), 'info'))
            self.audio.play('player_hit')
            return
        if self._pet is None:
            self._attach_pet()
            self.messages.append((t('pet_summoned', t(PET_META[p.pet_type]['name_key'])), 'good'))
            self.animator.particles.emit_levelup(p.x, p.y)
            self.audio.play('levelup')
        else:
            self._pet = None
            self._pet_trail = []
            p.active_pet = None
            self.messages.append((t('pet_dismissed'), 'info'))
            self.audio.play('menu_select')

    def _update_pet_trail(self):
        """플레이어가 새 타일로 이동할 때마다 경로에 기록.

        인접 1칸 이동은 경로에 추가(펫이 그 길을 밟음), 대시/텔레포트 등
        비인접 점프는 경로를 리셋하고 펫을 순간이동시켜 벽 통과를 막는다.
        """
        p = self.player
        trail = self._pet_trail
        cur = (p.x, p.y)
        if not trail:
            trail.append(cur); return
        if trail[-1] == cur:
            return
        if abs(cur[0] - trail[-1][0]) + abs(cur[1] - trail[-1][1]) == 1:
            trail.append(cur)
            if len(trail) > 48:
                trail.pop(0)
                if self._pet:
                    self._pet._ti = max(0, self._pet._ti - 1)
        else:                                    # 대시/전이 — 경로 리셋
            trail.clear(); trail.append(cur)
            if self._pet:
                self._pet.snap_to(p.x, p.y)

    def unlock_pet(self, pet_type='attack'):
        """펫 해금 트리거 — 기본 펫 지급 (20층 퀘스트 완료 시 호출)."""
        p = self.player
        if not p or p.is_pet_unlocked:
            return False
        p.is_pet_unlocked = True
        p.pet_type = pet_type if pet_type in PET_TYPES else 'attack'
        p.pet_level = 1
        self._attach_pet()
        self.messages.append((t('pet_unlocked', t(PET_META[p.pet_type]['name_key'])), 'good'))
        self.animator.particles.emit_levelup(p.x, p.y)
        self.audio.play('levelup')
        return True

    # 능력 콜백 (Pet._activate 에서 호출) ─────────────────────────────────
    def _pet_buff(self, pct, dur_ms):
        p = self.player
        p.atk_bonus_pct = max(getattr(p, 'atk_bonus_pct', 0.0), pct)
        p.atk_bonus_ms  = max(getattr(p, 'atk_bonus_ms', 0), dur_ms)
        self.animator.particles.emit_combo_tier(p.x, p.y, (255, 225, 120))

    def _pet_debuff(self, enemy, slow_pct, dur_ms):
        enemy.slowed_ms = max(getattr(enemy, 'slowed_ms', 0), dur_ms)
        enemy.slow_pct  = max(getattr(enemy, 'slow_pct', 0.0), slow_pct)
        self.animator.add(HitFlashAnim(enemy.x, enemy.y, 0, (170, 140, 255)))
        self.animator.particles.emit_combo_tier(enemy.x, enemy.y, (170, 140, 255))

    def _pet_attack(self, pet, enemy):
        dmg = max(1, int(self._skill_atk * pet.atk_coeff))
        self.animator.add(BoltAnim(pet.x, pet.y, enemy.x, enemy.y, (255, 150, 120)))
        self.audio.play('skill_dash')
        enemy.take_damage(dmg)
        self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, (255, 150, 120)))
        self.animator.particles.emit_basic_hit(enemy.x, enemy.y)
        if not enemy.is_alive():
            self._on_enemy_killed(enemy)

    # 펫 상태창 / 강화 ────────────────────────────────────────────────────
    def _open_pet_status(self):
        if not (self.player and self.player.is_pet_unlocked):
            self.messages.append((t('pet_locked'), 'info'))
            return
        self._pet_return_state = self.state
        self.state = 'pet'
        self.audio.play('menu_select')

    def _close_pet_status(self):
        self.state = getattr(self, '_pet_return_state', 'playing')

    def _cycle_pet_type(self, delta):
        """펫 타입 전환 (상태창에서 ←→). 레벨/강화석은 유지."""
        p = self.player
        if not (p and p.is_pet_unlocked):
            return
        i = (PET_TYPES.index(p.pet_type) + delta) % len(PET_TYPES)
        p.pet_type = PET_TYPES[i]
        self._attach_pet()
        self.audio.play('menu_select')

    def upgrade_pet(self):
        """골드+강화석 소모 → 성공 확률에 따라 펫 레벨/계수 상승."""
        p = self.player
        if not (p and p.is_pet_unlocked and self._pet):
            return False
        gold_cost, stone_cost = self._pet.next_cost()
        if p.pet_stones < stone_cost:
            self.messages.append((t('pet_need_stones', stone_cost), 'warn')); return False
        if p.gold < gold_cost:
            self.messages.append((t('pet_need_gold', gold_cost), 'warn')); return False
        p.pet_stones -= stone_cost
        p.gold       -= gold_cost
        if random.random() < self._pet.success_chance():
            p.pet_level += 1
            self._attach_pet()
            self.messages.append((t('pet_upgrade_ok', p.pet_level), 'good'))
            self.animator.particles.emit_levelup(p.x, p.y)
            self.audio.play('enhance_success' if False else 'levelup')
        else:
            self.messages.append((t('pet_upgrade_fail'), 'warn'))
            self.audio.play('menu_select')
        return True

    def _handle_pet_key(self, key):
        """펫 상태창 입력 (ESC는 액션 파이프라인이 처리)."""
        import pygame as _pg
        if key == _pg.K_b:
            self._close_pet_status()
        elif key in (_pg.K_LEFT, _pg.K_a):
            self._cycle_pet_type(-1)
        elif key in (_pg.K_RIGHT, _pg.K_d):
            self._cycle_pet_type(1)
        elif key in (_pg.K_u, _pg.K_RETURN):
            self.upgrade_pet()

    def _return_from_town(self):
        """마을 포탈 재진입: 저장해 둔 던전 세션 복원 (사냥터 그 자리)."""
        s = self._dungeon_session
        self._in_town = False
        # 마을 진입 시 저장한 던전 카메라 복원
        if getattr(self, '_saved_camera', None) is not None:
            self.camera = self._saved_camera
            self._saved_camera = None
        if s:
            self.dungeon = s['dungeon']
            self.floor   = s['floor']
            self._theme  = s['theme']
            self._respawn_max = s['respawn_max']
            self.player.x, self.player.y = s['px'], s['py']
            self._dungeon_session = None
            if not self._is_test_mode:
                self._reveal_player()
            self.camera.center_on(self.player.x, self.player.y)
            self._apply_map_fx()        # 복귀한 층의 지진/왜곡 재적용
            self.messages.append((t('town_return', self.floor), 'good'))
            self.audio.play('teleport')
        else:
            # 세션 없음 (마을에서 시작한 경우) → 현재 층 새로 생성
            self._load_floor()

    # ══════════════ 신규 유저 온보딩 (상황별 튜토리얼 팁) ══════════════
    # 신규 콘텐츠에 튜토리얼을 붙이는 방법(설계 규약):
    #   1) 그 콘텐츠를 "처음 접하는" 자연스러운 지점에서 self._tut('내키') 한 줄만 호출.
    #      (예: 새 미니게임을 여는 함수 초입, 새 모드에 처음 진입하는 지점 등 —
    #       진입형은 그 자리에서 직접 호출, 근접형은 _tut_check_context류 함수에 추가)
    #   2) core/lang.py에 'tut_내키_title' / 'tut_내키_body'를 5개 언어로 추가.
    #   그 외 엔진 코드는 건드릴 필요 없음 — 위치(던전/마을/신규 모드) 관계없이 동작한다.
    _TUT_MS = 7000.0          # 팁 1개 표시 시간

    def _tut_enabled(self) -> bool:
        # 테스트 모드에서도 표시(사용자가 test_main.py로 검수) — 단, seen 저장은 하지 않아
        # 매 실행마다 새로 볼 수 있다(_tut의 save_records가 test 모드에선 스킵됨).
        # 던전/마을/향후 신규 모드 어디서든 동작 — 장소로 막지 않는다.
        return (self._prologue is None and self._settings.get('tips', True)
                and not self._coop_dungeon
                and self.player is not None)

    def _tut(self, key):
        """상황별 튜토리얼 팁을 평생 1회 발동. 이미 봤거나 비활성이면 무시.
        신규 콘텐츠(생활/신규 모드 등)도 이 함수 하나만 호출하면 된다 — 클래스 상단 주석 참고."""
        if not self._tut_enabled():
            return
        seen = self._records.setdefault('tutorial_seen', [])
        if key in seen or any(q['key'] == key for q in self._tut_queue) \
                or (self._tut_active and self._tut_active['key'] == key):
            return
        seen.append(key)
        if not self._is_test_mode:
            from core.save_load import save_records
            save_records(self._records)
        body = (t('tut_stairs_body_chapter') if key=='stairs' and self._chapter_route_enabled() and self.floor<5
                else t('tut_' + key + '_body_wasd') if self.input.wasd_move and key in ('move','skill','attack')
                else t('tut_' + key + '_body'))
        if key == 'attack' and not self._legacy_sp_policy():
            body += ' ' + t('tut_basic_sp')
        if key == 'skill' and self._skill_link_enabled():
            body += ' ' + t('tut_skill_link_body')
        self._tut_queue.append({'key': key, 'title': t('tut_' + key + '_title'),
                                'body': body, 'ms': self._TUT_MS})
        self.audio.play('menu_select')

    def _update_tutorial(self, dt):
        """활성 팁 시간 감소 + 큐에서 다음 팁 승격."""
        if self._tut_active is not None:
            self._tut_active['ms'] -= dt
            if self._tut_active['ms'] <= 0:
                self._tut_active = None
        if self._tut_active is None and self._tut_queue:
            self._tut_active = self._tut_queue.pop(0)

    def _tut_check_context(self):
        """던전 탐험 중 매 프레임 상황을 살펴 조건이 맞으면 팁 발동(각 1회).
        마을/생활 콘텐츠 쪽 근접형 팁은 _tut_check_town_context에 있다."""
        if not self._tut_enabled():
            return
        p = self.player
        # 근처에 적이 있으면 공격 안내
        near_enemy = any(e.is_alive() and not e.is_prop
                         and max(abs(e.x - p.x), abs(e.y - p.y)) <= 5
                         for e in self.dungeon.enemies)
        if near_enemy:
            self._tut('attack')
            # 스킬 사용 가능(레벨 충족 + SP 여유)하면 스킬 안내
            if p.stamina >= p.stamina_max * 0.6 and self._has_usable_skill():
                self._tut('skill')
        # 체력이 40% 아래로 떨어지면 포션 안내
        if p.hp <= p.max_hp * 0.4:
            self._tut('potion')
        # 출구(계단 문)가 시야에 들어오면 하강 안내
        sp = getattr(self.dungeon, 'stairs_pos', None)
        if sp and self.dungeon.in_bounds(*sp) and self.dungeon.tiles[sp[1]][sp[0]].visible:
            self._tut('stairs')

    def _tut_check_town_context(self):
        """마을/생활 콘텐츠 근접 시 팁 발동(각 1회) — 밭·목장·강가에 처음 다가섰을 때.
        신규 생활 콘텐츠를 추가할 때 이 함수에 근접 조건 한 줄만 더하면 된다."""
        if not self._tut_enabled() or not self._town:
            return
        p = self.player
        if self._town.farm_plot_at(p.x, p.y) is not None:
            self._tut('town_farm')
        elif self._town.pen_at(p.x, p.y) is not None:
            self._tut('town_ranch')
        elif self._town.water_adjacent(p.x, p.y):
            self._tut('town_fish')

    def _has_usable_skill(self) -> bool:
        """장착 스킬 중 현재 레벨로 사용 가능한 게 하나라도 있는지."""
        for sid in self._equipped_skills.values():
            sdef = ALL_SKILL_DEFS.get(sid)
            if sdef and self.player.level >= sdef.get('level_req', 1):
                return True
        return False

    def _reveal_player(self):
        """플레이어 위치 기준 시야 갱신 — 시야 반경(장비) 반영 + 진실의 시야면 전체 공개."""
        if self.player is None or self.dungeon is None:
            return
        if self._prologue is not None or self.player.full_vision:
            self.dungeon.reveal_all()
        else:
            self.dungeon.update_visibility(self.player.x, self.player.y,
                                           radius=self.player.total_vision)

    def _revive_to_town(self):
        """소프트 사망 → 마을 복귀. 재시작 시 도달 층을 재도전할 수 있다
        (포탈 재진입 시 해당 층을 새로 생성). 캐릭터·레벨·창고는 유지."""
        if self.player is None:
            self._new_game()
            return
        self.player.hp = self.player.max_hp
        self._downed = False
        self._spectating = False
        death_floor = int(self.floor)
        self._enter_town()             # 소지품→창고 + 마을 전환 + 자동저장(in_town=True)
        self._dungeon_session = None   # 포탈 재진입 시 도달 층을 새로 생성
        self.floor = death_floor       # 재하강은 도달 층부터
        self.state = 'playing'
        self.messages.append((t('revive_town', death_floor), 'good'))

    # 스택 가능(개수 누적) 아이템 타입 — 소모품·스킬북·강화석 등 동일 아이템
    _STACK_TYPES = {'consumable', 'skillbook', 'enhance_stone'}

    def _storage_add(self, key, enhance_level=0, durability=None) -> bool:
        """창고에 아이템 1개 추가 — 스택 가능 아이템은 같은 칸에 개수로 누적.
        반환: True(추가/누적) / False(칸 가득)."""
        stackable = (self._item_data.get(key, {}).get('type') in self._STACK_TYPES
                     and not enhance_level)
        if stackable:
            for e in self._storage:
                if (e.get('key') == key and not e.get('enhance_level')
                        and 'durability' not in e):
                    e['count'] = e.get('count', 1) + 1
                    return True
            if len(self._storage) >= self._storage_cap:
                return False
            self._storage.append({'key': key, 'enhance_level': 0, 'count': 1})
            return True
        if len(self._storage) >= self._storage_cap:
            return False
        e = {'key': key, 'enhance_level': enhance_level}
        if durability is not None:
            e['durability'] = durability
        self._storage.append(e)
        return True

    def _inv_group_view(self):
        """소지품을 스택 가능 아이템끼리 묶은 뷰 (창고 UI 표시/이동 공용).
        각 원소: {'item': 대표 Item, 'count': 개수, 'indices': [인벤 인덱스…]}."""
        groups = []
        sig_to_idx = {}
        for idx, it in enumerate(self.player.inventory):
            stackable = (self._item_data.get(it.key, {}).get('type') in self._STACK_TYPES
                         and not it.enhance_level)
            if stackable and it.key in sig_to_idx:
                g = groups[sig_to_idx[it.key]]
                g['count'] += 1
                g['indices'].append(idx)
            else:
                if stackable:
                    sig_to_idx[it.key] = len(groups)
                groups.append({'item': it, 'count': 1, 'indices': [idx]})
        return groups

    def _deposit_all_to_storage(self) -> int:
        """소지품 전량을 영구 창고로 이전하고 저장. 이전 개수 반환."""
        from core.save_load import save_storage
        moved = 0
        full = False
        for it in list(self.player.inventory):
            for _ in range(getattr(it, 'count', 1)):   # 스택은 개수만큼 이전
                if not self._storage_add(it.key, it.enhance_level, it.durability):
                    full = True
                    break
                moved += 1
            if full:
                self.messages.append((t('storage_cap_full'), 'warn'))
                break
            self.player.inventory.remove(it)
        if moved:
            save_storage(self._storage, self._storage_cap)
        return moved

    def _storage_transfer(self):
        """창고 UI: 선택 항목을 반대편으로 이동 (즉시 디스크 저장)."""
        from core.save_load import save_storage
        from entities.item import Item
        if self._storage_pane == 0:                       # 소지품 → 창고 (묶음에서 1개)
            groups = self._inv_group_view()
            if not groups:
                return
            gi = min(self._storage_cursor, len(groups) - 1)
            g = groups[gi]
            it = g['item']
            if not self._storage_add(it.key, it.enhance_level, it.durability):
                self.messages.append((t('storage_cap_full'), 'warn'))
                return
            self.player.inventory.pop(g['indices'][0])     # 묶음에서 한 개 이동
            self.audio.play('pickup')
        else:                                             # 창고 → 소지품 (스택에서 1개)
            if not self._storage:
                return
            if len(self.player.inventory) >= self.player.max_inventory:
                self.messages.append((t('inv_full'), 'warn'))
                return
            i = min(self._storage_cursor, len(self._storage) - 1)
            entry = self._storage[i]
            key = entry.get('key', '')
            if key in self._item_data:
                d = dict(self._item_data[key])
                d['key'] = key
                d['enhance_level'] = entry.get('enhance_level', 0)
                if 'durability' in entry:
                    d['durability'] = entry['durability']
                self.player.add_item(Item(0, 0, d))
            cnt = entry.get('count', 1)                    # 스택은 1개씩 인출
            if cnt > 1:
                entry['count'] = cnt - 1
            else:
                self._storage.pop(i)
            self.audio.play('pickup')
        save_storage(self._storage, self._storage_cap)    # 영구 반영
        self._storage_cursor = max(0, self._storage_cursor - 0)

    def _handle_storage_action(self, action):
        ty = action['type']
        # 소지품 패널은 묶음(그룹) 기준으로 커서 이동
        cur_len = (len(self._inv_group_view()) if self._storage_pane == 0
                   else len(self._storage))
        if ty == 'move':
            if action.get('dx'):
                self._storage_pane ^= 1
                self._storage_cursor = 0
            elif action.get('dy'):
                if cur_len:
                    self._storage_cursor = ((self._storage_cursor + action['dy'])
                                            % cur_len)
        elif ty in ('confirm', 'attack'):                 # Enter/Space 이동
            self._storage_transfer()

    def _town_interact(self):
        """마을에서 E: 인접 NPC 상호작용."""
        npc = self._town.npc_near(self.player.x, self.player.y) if self._town else None
        _INTERACT_IDS = ('chest', 'inn', 'merchant', 'smith', 'home_board',
                         'home_chest', 'altar', 'angler', 'party_board',
                         'ranking_board', 'advance_master', 'guide')
        interactive = npc and (npc['id'] in _INTERACT_IDS or 'quest' in npc)
        if not interactive:
            # 상호작용 NPC가 없으면 밭칸 위에서 E → 농사 팝업 / 강둑에서 E → 낚시
            if self._town:
                idx = self._town.farm_plot_at(self.player.x, self.player.y)
                pen = self._town.pen_at(self.player.x, self.player.y)
                if idx is not None:
                    self._farm_menu_plot = idx
                    self._farm_menu_idx = 0
                    self.state = 'farm_menu'
                    self.audio.play('menu_select')
                elif pen is not None:
                    self._open_ranch_menu(pen)
                elif self._town.water_adjacent(self.player.x, self.player.y):
                    self._open_fishing()
            return
        if npc['id'] == 'chest':
            self._storage_cursor = 0
            self._storage_pane = 0
            self.state = 'storage'
            self.audio.play('shop_open')
            self._tut('town_storage')
        elif npc['id'] == 'inn':
            self.state = 'inn'
            self.audio.play('shop_open')
        elif npc['id'] == 'merchant':
            self.dungeon.shop_items = self._make_town_stock()
            self.state = 'shop'
            self.audio.play('shop_open')
            self._tut('town_shop')
        elif npc['id'] == 'smith':
            # 대장장이: 골드 소모 강화 (기존 강화 패널 재사용)
            self._enhance_mode = 'gold'
            self._enhance_open = True
            self._enhance_cursor = 0
            self.audio.play('shop_open')
            self._tut('town_smith')
        elif npc['id'] == 'home_board':
            self._cycle_home_style()
        elif npc['id'] == 'home_chest':
            # 내 집 보관함 — 창고 시스템 공유 (같은 스태시, 최대 100)
            self._storage_cursor = 0
            self._storage_pane = 0
            self.state = 'storage'
            self.audio.play('shop_open')
        elif npc['id'] == 'altar':
            self._open_altar()
        elif npc['id'] == 'angler':
            self._open_angler()
        elif npc['id'] == 'party_board':
            self._open_coop_board()
        elif npc['id'] == 'ranking_board':
            self._open_ranking()
        elif npc['id'] == 'advance_master':
            self._open_advance()
        elif npc['id'] == 'guide':
            self._open_guide_menu()
        elif 'quest' in npc:
            self._open_quest_dialog(npc['id'])
        # Speech-like greetings for living residents only. Objects and boards stay silent.
        if npc['id'] in ('guide','inn','merchant','smith','angler','advance_master'):
            self.audio.play_npc_voice(npc['id'], {
                'guide': '어서 와요. 어떤 이야기를 들려드릴까요?',
                'inn': '편하게 쉬어 가세요.',
                'merchant': '좋은 물건이 많이 있어요.',
                'smith': '장비를 살펴볼까요?',
                'angler': '오늘은 물고기가 잘 잡힐까요?',
                'advance_master': '새로운 길을 찾아왔군요.',
            }[npc['id']])

    def _farm_state(self):
        """records의 밭 상태 리스트를 정규화해 반환 (길이/형식 보정)."""
        from core.town import FARM_PLOTS
        farm = self._records.get('farm')
        if not isinstance(farm, list) or len(farm) != len(FARM_PLOTS):
            farm = [{'crop': None, 'stage': 0} for _ in FARM_PLOTS]
        for i in range(len(farm)):
            if not isinstance(farm[i], dict):
                farm[i] = {'crop': None, 'stage': 0}
        return farm

    # ── 목장 팝업 메뉴 (가축 구입 / 먹이주기 / 수확 / 처분) ────────────────
    def _ranch_state(self):
        """records의 목장 상태 리스트를 정규화해 반환."""
        from core.town import RANCH_PENS
        ranch = self._records.get('ranch')
        if not isinstance(ranch, list) or len(ranch) != len(RANCH_PENS):
            ranch = [{'animal': None, 'fed': False, 'stage': 0} for _ in RANCH_PENS]
        for i in range(len(ranch)):
            if not isinstance(ranch[i], dict):
                ranch[i] = {'animal': None, 'fed': False, 'stage': 0}
        return ranch

    def _pen_ready(self, pen):
        """생산물 수확 가능 여부 — 테스트 모드면 가축만 있으면 즉시."""
        from core.town import RANCH_FEED_MAX
        if not pen.get('animal'):
            return False
        return self._is_test_mode or pen.get('stage', 0) >= RANCH_FEED_MAX

    def _open_ranch_menu(self, pen_idx):
        self._ranch_menu_pen = pen_idx
        self._ranch_menu_idx = 0
        self.state = 'ranch_menu'
        self.audio.play('menu_select')

    def _ranch_options(self, pen):
        """빈 우리 → 가축 구입 목록 / 가축 있음 → 먹이·수확·처분."""
        if not pen.get('animal'):
            return [{'act': 'buy', 'animal': k, 'cost': c, 'prod': p, 'gold': g}
                    for (k, c, p, g) in self.LIVESTOCK]
        return [{'act': a} for a in self.RANCH_ACTIONS]

    def _ranch_action_enabled(self, pen, opt):
        act = opt['act']
        if act == 'buy':
            return self.player.gold >= opt['cost']
        if act == 'feed':
            return (bool(pen.get('animal')) and not self._pen_ready(pen)
                    and not pen.get('fed'))
        if act == 'collect':
            return self._pen_ready(pen)
        if act == 'sell':
            return bool(pen.get('animal'))
        return False

    def _handle_ranch_menu_action(self, action):
        ty = action['type']
        pen = self._town.ranch[self._ranch_menu_pen]
        opts = self._ranch_options(pen)
        if ty == 'move':
            d = action.get('dy') or action.get('dx')
            if d:
                self._ranch_menu_idx = (self._ranch_menu_idx + d) % len(opts)
                self.audio.play('menu_select')
        elif ty in ('confirm', 'attack', 'interact'):
            self._ranch_do(opts[self._ranch_menu_idx % len(opts)])

    def _ranch_do(self, opt):
        from core.town import RANCH_FEED_MAX
        from core.save_load import save_records
        ranch = self._town.ranch
        pen = ranch[self._ranch_menu_pen]
        if not self._ranch_action_enabled(pen, opt):
            self.messages.append((t('ranch_cant'), 'warn'))
            self.audio.play('no_gold')
            return
        act = opt['act']
        if act == 'buy':
            self.player.gold -= opt['cost']
            self._gold_flash_ms = 220
            pen['animal'] = opt['animal']
            pen['fed'] = False
            pen['stage'] = RANCH_FEED_MAX if self._is_test_mode else 0
            self.messages.append((t('ranch_bought', t('animal_' + opt['animal']),
                                    opt['cost']), 'good'))
            self.animator.particles.emit_heal(self.player.x, self.player.y)
            self.audio.play('buy')
        elif act == 'feed':
            pen['fed'] = True
            if self._is_test_mode:
                pen['stage'] = RANCH_FEED_MAX
            self.messages.append((t('ranch_fed', t('animal_' + pen['animal'])), 'good'))
            self.animator.particles.emit_heal(self.player.x, self.player.y)
            self.audio.play('use_item')
        elif act == 'collect':
            self._ranch_collect(pen)
        elif act == 'sell':
            refund = self._livestock_cost(pen['animal']) // 2
            self.player.gold += refund
            self._gold_flash_ms = 220
            self.messages.append((t('ranch_sold', t('animal_' + pen['animal']),
                                    refund), 'info'))
            pen['animal'] = None; pen['fed'] = False; pen['stage'] = 0
            self.audio.play('pickup')
        ranch[self._ranch_menu_pen] = pen
        self._records['ranch'] = ranch
        if not self._is_test_mode:
            save_records(self._records)
        # 멀티플레이: 목장 변경 동기화 (호스트=브로드캐스트, 클라=인텐트)
        if self.net is not None and self._in_town:
            if self.net.is_host:
                self.net.push_world()
            else:
                self.net.send_world_action({
                    'kind': 'ranch', 'act': act,
                    'pen': self._ranch_menu_pen,
                    'animal': pen.get('animal'),
                })
        self.state = 'playing'

    def _livestock_cost(self, animal):
        return next((c for (k, c, p, g) in self.LIVESTOCK if k == animal), 60)

    def _ranch_collect(self, pen):
        """생산물 수확 — 크기/품질 등급 산출 + 아이템(채집품) + 골드, 가축은 남아 재생산(먹이 필요)."""
        animal = pen['animal']
        spec = next((s for s in self.LIVESTOCK if s[0] == animal), None)
        if not spec:
            return
        _k, _c, pkey, pgold = spec
        # 크기(생산물 단위) + 품질 등급 산출 — 클수록 등급↑ → 골드 배율↑, 최고기록 갱신
        lo, hi, unit = self.LIVESTOCK_SIZE_RANGE.get(animal, (0.1, 1.0, 'kg'))
        size, frac = self._roll_skewed(lo, hi)
        size = round(size, 1 if unit == 'g' else 2)
        grade = self._size_grade(frac)
        best = self._records.setdefault('ranch_best', {})
        prev = best.get(animal)
        new_record = prev is None or size > prev.get('size', 0)
        if new_record:
            best[animal] = {'size': size, 'unit': unit, 'grade': grade}
        gold = int(pgold * getattr(self, '_gold_mult', 1.0) * self._SIZE_GRADE_MUL[grade])
        self.player.gold += gold
        self._gold_flash_ms = 220
        added = self._give_inventory_item(pkey)
        pen['fed'] = False; pen['stage'] = 0          # 재생산 위해 다시 먹이 필요
        self._records['ranch_total'] = int(self._records.get('ranch_total', 0)) + 1
        counts = self._ranch_counts(); counts[animal] += 1
        self._ach_unlock('ACH_RANCH_FIRST')      # 첫 목장 수확
        self._check_life_master()
        if added:
            self.messages.append((t('ranch_collect_item', added, gold), 'good'))
        else:
            self.messages.append((t('ranch_collect', t('animal_' + animal), gold), 'good'))
        size_line = (t('life_new_record_tag') if new_record else '') + \
                    t('ranch_size', size, unit)
        self.messages.append((size_line, 'good' if new_record else 'info'))
        if new_record:
            self.animator.add(BannerAnim(t('life_new_record'), (255, 224, 110), size=24))
            self.audio.play('levelup')
        elif grade >= 2:
            self.animator.add(BannerAnim(t('ranch_grade_' + str(grade)),
                                         self.SIZE_GRADE_COL[grade], size=22))
            self.audio.play('levelup')
        else:
            self.animator.add(BannerAnim(t('ranch_collect_banner'), (230, 210, 120), size=22))
            self.audio.play('buy')
        self.animator.particles.emit_levelup(self.player.x, self.player.y)

    def _ranch_counts(self) -> dict:
        c = self._records.get('ranch_caught')
        if not isinstance(c, dict):
            c = {}
        counts = {k: int(c.get(k, 0)) for (k, *_r) in self.LIVESTOCK}
        self._records['ranch_caught'] = counts
        return counts

    def _render_ranch_menu(self):
        if self._ranch_menu_pen is None or not self._town:
            return
        pen = self._town.ranch[self._ranch_menu_pen]
        opts = self._ranch_options(pen)
        s = self.screen
        empty = not pen.get('animal')
        bw = 236
        bh = 52 + len(opts) * 26 + 40
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        pygame.draw.rect(s, (26, 20, 12), (bx, by, bw, bh), border_radius=6)
        pygame.draw.rect(s, (206, 168, 96), (bx, by, bw, bh), 2, border_radius=6)
        # 상태 헤더
        if empty:
            status = t('ranch_status_empty')
        else:
            ready = self._pen_ready(pen)
            sk = ('ranch_status_ready' if ready else
                  ('ranch_status_grow' if pen.get('fed') else 'ranch_status_hungry'))
            status = t('animal_' + pen['animal']) + ' — ' + t(sk)
        title = self.hud.font_sm.render(status, True, (238, 216, 160))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 9))
        pygame.draw.line(s, (96, 74, 44), (bx + 12, by + 28), (bx + bw - 12, by + 28), 1)
        y = by + 36
        for i, opt in enumerate(opts):
            enabled = self._ranch_action_enabled(pen, opt)
            sel = (i == self._ranch_menu_idx)
            if sel:
                pygame.draw.rect(s, (60, 46, 26), (bx + 10, y, bw - 20, 23), border_radius=4)
                pygame.draw.rect(s, (220, 184, 110), (bx + 10, y, bw - 20, 23), 1, border_radius=4)
                pygame.draw.polygon(s, (220, 184, 110),
                                    [(bx + 16, y + 6), (bx + 16, y + 16), (bx + 22, y + 11)])
            if opt['act'] == 'buy':
                label = t('animal_' + opt['animal']) + f"  {opt['cost']}G"
            else:
                label = t('ranch_btn_' + opt['act'])
            col = (240, 232, 210) if enabled else (110, 100, 84)
            lbl = self.hud.font_sm.render(label, True, col)
            s.blit(lbl, (bx + 28, y + 4))
            y += 26
        codex_hint = self.hud.font_sm.render(t('life_codex_hint'), True, (150, 130, 90))
        s.blit(codex_hint, (bx + (bw - codex_hint.get_width()) // 2, by + bh - 33))
        hint = self.hud.font_sm.render(t('ranch_menu_hint'), True, (140, 122, 92))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 16))

    # ── 농사 팝업 메뉴 (씨앗뿌리기/물주기/수확하기/뽑고버리기) ──────────
    FARM_ACTIONS = ('plant', 'water', 'harvest', 'uproot')
    _CROP_PRODUCE = {'wheat': 'food_bread', 'tomato': 'food_soup',
                     'pumpkin': 'food_pie', 'carrot': 'food_stew'}
    _CROP_SEED = {'wheat': 'seed_wheat', 'tomato': 'seed_tomato',
                  'pumpkin': 'seed_pumpkin', 'carrot': 'seed_carrot'}
    _SEED_CROP = {v: k for k, v in _CROP_SEED.items()}
    # 작물별 수확 무게(kg) 범위 — 수확할 때마다 이 범위 내에서 치우친 분포로 랜덤
    CROP_SIZE_RANGE = {'wheat': (0.05, 0.3), 'tomato': (0.05, 0.4),
                       'pumpkin': (1.0, 20.0), 'carrot': (0.02, 0.25)}

    # ── 목장(가축 사육) ─────────────────────────────────────────────────────
    # (key, 구입가, 생산물 아이템, 생산 골드) — 가축 그림은 town._draw_animal 재사용
    LIVESTOCK = (('chicken', 60,  'egg',        18),
                 ('sheep',   130, 'mutton',     34),
                 ('pig',     170, 'pork_belly', 42),
                 ('cow',     240, 'milk',       55))
    _LIVESTOCK_COL = {'chicken': (238, 232, 214), 'sheep': (226, 226, 230),
                      'pig': (232, 176, 180), 'cow': (86, 74, 66)}
    RANCH_ACTIONS = ('feed', 'collect', 'sell')
    # 가축별 생산물 크기 범위 + 단위 — 수확할 때마다 치우친 분포로 랜덤
    LIVESTOCK_SIZE_RANGE = {'chicken': (40.0, 90.0, 'g'), 'sheep': (2.0, 12.0, 'kg'),
                            'pig': (1.5, 10.0, 'kg'), 'cow': (1.0, 8.0, 'L')}

    # ── 희귀식물(고대 제단) ────────────────────────────────────────────────
    # 수확 시 낮은 확률로 등장 → 영구 스탯 강화 재료 & 고대 무기 교환 재료.
    RARE_PLANTS = ('sunbloom', 'ironvine', 'galeleaf')   # 공격/방어/회피 계열
    _RARE_STAT  = {'sunbloom': 'atk', 'ironvine': 'def', 'galeleaf': 'eva'}
    _RELIC_CAP  = {'atk': 15, 'def': 12, 'eva': 12}       # 영구 강화 상한
    _RARE_BASE_CHANCE = 0.12                              # 기본 희귀 드랍 확률
    # 고대 무기 교환: 3단계, 각 (희귀식물 총량 요구, 지급 무기 key)
    ALTAR_WEAPONS = (('ancient_dagger', 12), ('ancient_glaive', 24),
                     ('ancient_ragnarok', 40))

    def _apply_relic_bonus(self):
        """기록의 영구 희귀식물 보너스를 현재 플레이어에 반영."""
        rb = (self._records or {}).get('relic_bonus') or {}
        if getattr(self, 'player', None):
            self.player.relic_atk = int(rb.get('atk', 0))
            self.player.relic_def = int(rb.get('def', 0))
            self.player.relic_eva = int(rb.get('eva', 0))

    def _rare_counts(self) -> dict:
        rp = self._records.get('rare_plants')
        if not isinstance(rp, dict):
            rp = {}
        counts = {k: int(rp.get(k, 0)) for k in self.RARE_PLANTS}
        self._records['rare_plants'] = counts
        return counts

    def _relic_bonus(self) -> dict:
        rb = self._records.get('relic_bonus')
        if not isinstance(rb, dict):
            rb = {}
        bonus = {k: int(rb.get(k, 0)) for k in ('atk', 'def', 'eva')}
        self._records['relic_bonus'] = bonus
        return bonus

    def _relic_cost(self, stat) -> int:
        """다음 +1에 필요한 희귀식물 개수 — 누적(현재 레벨 + 2)."""
        return self._relic_bonus()[stat] + 2

    def _plot_ready(self, plot):
        """수확 가능 여부 — 테스트 모드에선 심자마자 즉시 수확 가능."""
        from core.town import FARM_GROW_MAX
        if not plot.get('crop'):
            return False
        return self._is_test_mode or plot.get('stage', 0) >= FARM_GROW_MAX

    def _farm_action_enabled(self, plot, act):
        crop = plot.get('crop')
        ready = self._plot_ready(plot)
        if act == 'plant':   return not crop
        if act == 'water':   return bool(crop) and not ready and not plot.get('watered')
        if act == 'harvest': return ready
        if act == 'uproot':  return bool(crop)
        return False

    def _handle_farm_menu_action(self, action):
        ty = action['type']
        if ty == 'move':
            d = action.get('dy') or action.get('dx')
            if d:
                self._farm_menu_idx = (self._farm_menu_idx + d) % len(self.FARM_ACTIONS)
                self.audio.play('menu_select')
        elif ty in ('confirm', 'attack', 'interact'):
            self._farm_do(self.FARM_ACTIONS[self._farm_menu_idx])

    def _farm_do(self, act):
        from core.town import CROPS
        from core.save_load import save_records
        import random
        farm = self._town.farm
        plot = farm[self._farm_menu_plot]
        if not self._farm_action_enabled(plot, act):
            self.messages.append((t('farm_cant'), 'warn'))
            self.audio.play('no_gold')
            return                                          # 불가 → 메뉴 유지
        crop = plot.get('crop')
        if act == 'plant':
            from core.town import FARM_GROW_MAX
            cid, _c, _v = random.choice(CROPS)
            plot['crop'] = cid; plot['watered'] = False
            plot['stage'] = FARM_GROW_MAX if self._is_test_mode else 0  # 테스트: 즉시 수확
            self.messages.append((t('farm_planted', t('crop_' + cid)), 'good'))
            self.animator.particles.emit_heal(self.player.x, self.player.y)
            self.audio.play('use_item')
        elif act == 'water':
            plot['watered'] = True
            self.messages.append((t('farm_watered', t('crop_' + crop)), 'good'))
            self.animator.particles.emit_heal(self.player.x, self.player.y)
            self.audio.play('use_item')
        elif act == 'harvest':
            self._farm_harvest(plot, crop)
        elif act == 'uproot':
            plot['crop'] = None; plot['stage'] = 0; plot['watered'] = False
            self.messages.append((t('farm_uprooted'), 'info'))
            self.audio.play('pickup')
        farm[self._farm_menu_plot] = plot
        self._records['farm'] = farm
        if not self._is_test_mode:
            save_records(self._records)
        # 멀티플레이: 밭 변경을 동기화 (호스트=즉시 브로드캐스트, 클라=인텐트 전송)
        if self.net is not None and self._in_town:
            if self.net.is_host:
                self.net.push_world()
            else:
                self.net.send_world_action({
                    'kind': 'farm', 'act': act,
                    'plot': self._farm_menu_plot,
                    'crop': plot.get('crop'),
                })
        self.state = 'playing'                              # 액션 후 메뉴 닫기

    def _farm_harvest(self, plot, crop):
        """수확 — 무게/품질 등급 산출 + 치유 아이템(수확물) 인벤 지급 + 골드 + 농사 진척."""
        from core.town import CROPS
        from entities.item import Item
        val = next((v for (cid, c, v) in CROPS if cid == crop), 30)
        # 무게(kg) + 품질 등급 산출 — 무거울수록 등급↑ → 골드 배율↑, 최고기록 갱신
        lo, hi = self.CROP_SIZE_RANGE.get(crop, (0.1, 1.0))
        weight, frac = self._roll_skewed(lo, hi)
        weight = round(weight, 2)
        grade = self._size_grade(frac)
        best = self._records.setdefault('farm_best', {})
        prev = best.get(crop)
        new_record = prev is None or weight > prev.get('wt', 0)
        if new_record:
            best[crop] = {'wt': weight, 'grade': grade}
        counts = self._farm_counts(); counts[crop] += 1
        gold = int(val * getattr(self, '_gold_mult', 1.0) * 0.5 * self._SIZE_GRADE_MUL[grade])
        self.player.gold += gold
        self._gold_flash_ms = 220
        pkey = self._CROP_PRODUCE.get(crop)
        added = None
        if pkey and pkey in self._item_data:
            d = dict(self._item_data[pkey]); d['key'] = pkey
            it = Item(0, 0, d)
            if self.player.add_item(it):
                added = it.name
        plot['crop'] = None; plot['stage'] = 0; plot['watered'] = False
        if added:
            self.messages.append((t('farm_harvest_item', added, gold), 'good'))
        else:
            self.messages.append((t('farm_harvest', t('crop_' + crop), gold), 'good'))
        size_line = (t('life_new_record_tag') if new_record else '') + \
                    t('farm_size', weight)
        self.messages.append((size_line, 'good' if new_record else 'info'))
        # 채집품: 씨앗을 인벤토리에 지급 (밭에서 다시 심을 수 있음)
        seed = self._give_inventory_item(self._CROP_SEED.get(crop))
        if seed:
            self.messages.append((t('farm_seed_get', seed), 'info'))
        self.animator.particles.emit_levelup(self.player.x, self.player.y)
        if new_record:
            self.animator.add(BannerAnim(t('life_new_record'), (255, 224, 110), size=24))
            self.audio.play('levelup')
        elif grade >= 2:
            self.animator.add(BannerAnim(t('farm_grade_' + str(grade)),
                                         self.SIZE_GRADE_COL[grade], size=22))
            self.audio.play('levelup')
        else:
            self.audio.play('buy')
        self._farm_quest_progress()
        self._roll_rare_plant(crop, val)

    def _farm_counts(self) -> dict:
        from core.town import CROPS
        c = self._records.get('farm_harvested')
        if not isinstance(c, dict):
            c = {}
        counts = {cid: int(c.get(cid, 0)) for (cid, _col, _val) in CROPS}
        self._records['farm_harvested'] = counts
        return counts

    def _roll_rare_plant(self, crop, val):
        """수확 시 낮은 확률로 희귀식물 획득 — 작물 가치가 높을수록 확률↑."""
        import random
        chance = self._RARE_BASE_CHANCE + max(0, val - 30) * 0.004   # 최대 ~+12%p
        if random.random() >= chance:
            return
        rp = random.choice(self.RARE_PLANTS)
        counts = self._rare_counts()
        counts[rp] += 1
        self.messages.append((t('rare_found', t('rare_' + rp)), 'good'))
        self.animator.add(BannerAnim(t('rare_banner'), (210, 150, 235), size=22))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self.audio.play('levelup')

    def _farm_quest_progress(self):
        """수확 누적(퀘스트형) — 5회마다 농부의 인정 보너스."""
        n = int(self._records.get('harvest_total', 0)) + 1
        self._records['harvest_total'] = n
        self._ach_unlock('ACH_FARM_FIRST')       # 첫 수확
        self._ach_stat('harvest')                # 수확 100회 카운터
        self._check_life_master()
        if n % 5 == 0:
            bonus = 100 * (n // 5)
            self.player.gold += bonus
            self.messages.append((t('farm_quest_milestone', n, bonus), 'good'))
            self.animator.add(BannerAnim(t('farm_quest_banner'), (120, 210, 90), size=24))
            self.audio.play('levelup')

    def _render_farm_menu(self):
        if self._farm_menu_plot is None or not self._town:
            return
        plot = self._town.farm[self._farm_menu_plot]
        s = self.screen
        bw, bh = 214, 178
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        pygame.draw.rect(s, (16, 22, 12), (bx, by, bw, bh), border_radius=6)
        pygame.draw.rect(s, (120, 185, 90), (bx, by, bw, bh), 2, border_radius=6)
        crop = plot.get('crop')
        if crop:
            ready = self._plot_ready(plot)
            sk = ('farm_status_ready' if ready else
                  ('farm_status_grow' if plot.get('watered') else 'farm_status_dry'))
            status = t('crop_' + crop) + ' — ' + t(sk)
        else:
            status = t('farm_status_empty')
        title = self.hud.font_sm.render(status, True, (200, 235, 170))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 9))
        pygame.draw.line(s, (60, 90, 44), (bx + 12, by + 28), (bx + bw - 12, by + 28), 1)
        labels = {'plant': t('farm_btn_plant'), 'water': t('farm_btn_water'),
                  'harvest': t('farm_btn_harvest'), 'uproot': t('farm_btn_uproot')}
        y = by + 36
        for i, act in enumerate(self.FARM_ACTIONS):
            enabled = self._farm_action_enabled(plot, act)
            sel = (i == self._farm_menu_idx)
            if sel:
                pygame.draw.rect(s, (40, 62, 30), (bx + 10, y, bw - 20, 25), border_radius=4)
                pygame.draw.rect(s, (150, 220, 110), (bx + 10, y, bw - 20, 25), 1, border_radius=4)
                pygame.draw.polygon(s, (150, 220, 110),
                                    [(bx + 16, y + 7), (bx + 16, y + 18), (bx + 22, y + 12)])
            col = (238, 246, 214) if enabled else (92, 98, 86)
            lbl = self.hud.font_sm.render(labels[act], True, col)
            s.blit(lbl, (bx + 28, y + 6))
            y += 28
        codex_hint = self.hud.font_sm.render(t('life_codex_hint'), True, (110, 150, 100))
        s.blit(codex_hint, (bx + (bw - codex_hint.get_width()) // 2, by + bh - 32))
        hint = self.hud.font_sm.render(t('farm_menu_hint'), True, (110, 130, 100))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 16))

    # ── 고대 제단 — 희귀식물 영구강화 & 고대 무기 교환 ────────────────────
    def _open_altar(self):
        self._altar_idx = 0
        self.state = 'altar'
        self.audio.play('shop_open')

    def _altar_options(self):
        """제단 메뉴 항목 — 스탯강화 3종 + 다음 미획득 고대 무기 1종."""
        counts = self._rare_counts()
        bonus = self._relic_bonus()
        opts = []
        for plant in self.RARE_PLANTS:
            stat = self._RARE_STAT[plant]
            cap = self._RELIC_CAP[stat]
            cur = bonus[stat]
            cost = self._relic_cost(stat)
            maxed = cur >= cap
            opts.append({'kind': 'stat', 'stat': stat, 'plant': plant,
                         'cost': cost, 'cur': cur, 'cap': cap, 'maxed': maxed,
                         'have': counts[plant],
                         'can': (not maxed) and counts[plant] >= cost})
        claimed = self._records.get('altar_claimed') or []
        total = sum(counts.values())
        for (wkey, need) in self.ALTAR_WEAPONS:
            if wkey in claimed:
                continue
            opts.append({'kind': 'weapon', 'wkey': wkey, 'need': need,
                         'total': total, 'can': total >= need})
            break
        return opts

    def _handle_altar_action(self, action):
        ty = action['type']
        opts = self._altar_options()
        if not opts:
            return
        if ty == 'move':
            d = action.get('dy') or action.get('dx')
            if d:
                self._altar_idx = (self._altar_idx + d) % len(opts)
                self.audio.play('menu_select')
        elif ty in ('confirm', 'attack', 'interact'):
            self._altar_do(opts[self._altar_idx % len(opts)])

    def _altar_do(self, opt):
        from core.save_load import save_records
        if not opt.get('can'):
            self.messages.append((t('altar_cant'), 'warn'))
            self.audio.play('no_gold')
            return
        counts = self._rare_counts()
        if opt['kind'] == 'stat':
            counts[opt['plant']] -= opt['cost']
            bonus = self._relic_bonus()
            bonus[opt['stat']] += 1
            self._apply_relic_bonus()
            self.messages.append((t('altar_stat_up',
                                    t('relic_stat_' + opt['stat']), bonus[opt['stat']]), 'good'))
            self.animator.add(BannerAnim(t('altar_stat_banner'), (235, 200, 90), size=24))
            self.animator.particles.emit_levelup(self.player.x, self.player.y)
            self.audio.play('levelup')
        else:
            self._consume_rare(opt['need'])
            self._grant_ancient_weapon(opt['wkey'])
            claimed = self._records.setdefault('altar_claimed', [])
            if opt['wkey'] not in claimed:
                claimed.append(opt['wkey'])
        if not self._is_test_mode:
            save_records(self._records)
        opts = self._altar_options()
        self._altar_idx = min(self._altar_idx, max(0, len(opts) - 1))

    def _consume_rare(self, n):
        """희귀식물 총 n개를 균등(보유 많은 순)으로 차감."""
        counts = self._rare_counts()
        for _ in range(n):
            k = max(self.RARE_PLANTS, key=lambda p: counts[p])
            if counts[k] <= 0:
                break
            counts[k] -= 1

    def _grant_ancient_weapon(self, wkey, get_key='altar_weapon_get',
                              banner_key='altar_weapon_banner'):
        """고대 무기/유물을 영구 창고에 지급 (없는 키면 무시)."""
        from core.save_load import save_storage
        if wkey not in self._item_data:
            return
        name = self._item_data[wkey].get('name', wkey)
        if self._storage_add(wkey):
            save_storage(self._storage, self._storage_cap)
            self.messages.append((t(get_key, name), 'good'))
            self.animator.add(BannerAnim(t(banner_key), (240, 190, 110), size=26))
            self.audio.play('levelup')
        else:
            self.messages.append((t('storage_cap_full'), 'warn'))

    # ── 낚시 미니게임 (입질 타이밍) & 낚시 노인(고대 유물 교환) ────────────
    # (key, grade, gold, weight)   grade: 0 일반 · 1 희귀 · 2 정예 · 3 전설
    FISH_SPECIES = (('minnow', 0, 12, 42), ('carp', 0, 18, 34),
                    ('trout', 1, 42, 16), ('koi', 1, 60, 8),
                    ('golden_koi', 2, 130, 4), ('ancient_fish', 3, 320, 1))
    # 어종별 길이(cm)/무게(kg) 범위 — 잡을 때마다 이 범위 내에서 랜덤(치우친 분포)
    FISH_SIZE_RANGE = {
        'minnow':       (4.0, 9.0,    0.01, 0.05),
        'carp':         (20.0, 55.0,  0.5,  4.5),
        'trout':        (25.0, 45.0,  0.3,  1.8),
        'koi':          (30.0, 70.0,  1.0,  6.0),
        'golden_koi':   (40.0, 90.0,  2.0,  9.5),
        'ancient_fish': (80.0, 220.0, 15.0, 120.0),
    }
    FISH_GRADE_COL = {0: (176, 200, 214), 1: (120, 206, 150),
                      2: (242, 200, 108), 3: (212, 150, 236)}
    _FISH_POINTS = {0: 1, 1: 3, 2: 8, 3: 20}      # 등급별 교환 포인트
    _BITE_WINDOW_MS = 750                          # 입질 후 챔질 허용시간
    # 고대 유물(장신구) 교환 3단계 — (아이템 key, 요구 물고기 포인트)
    ANGLER_RELICS = (('relic_charm', 20), ('relic_pendant', 48), ('relic_crown', 95))

    def _give_inventory_item(self, key, count=1):
        """아이템 count개 인벤토리 지급(소모품은 스택). 성공 시 이름, 실패 시 None."""
        from entities.item import Item
        if key not in self._item_data:
            return None
        d = dict(self._item_data[key]); d['key'] = key; d['count'] = count
        it = Item(0, 0, d)
        if not self.player.add_item(it):
            return None
        return it.name

    def _open_fishing(self):
        import random
        self._fish = {'phase': 'cast', 't': 0.0,
                      'wait': random.uniform(1000, 2600),
                      'result': None, 'grade': None, 'gold': 0}
        self.state = 'fishing'
        self.audio.play('menu_select')

    # 릴 감기: 어종 등급 → (목표 밴드 반폭, 커서 속도 fraction/ms)
    _REEL_DIFF = {0: (0.20, 0.0011), 1: (0.15, 0.0014),
                  2: (0.11, 0.0018), 3: (0.085, 0.0024)}
    _REEL_LIMIT_MS = 4200

    def _update_fishing(self, dt):
        f = self._fish
        if not f:
            return
        f['t'] += dt
        ph = f['phase']
        if ph == 'cast' and f['t'] >= 350:
            f['phase'] = 'wait'; f['t'] = 0.0
        elif ph == 'wait' and f['t'] >= f['wait']:
            f['phase'] = 'bite'; f['t'] = 0.0
            self.audio.play('button')                    # 입질 신호
        elif ph == 'bite' and f['t'] >= self._BITE_WINDOW_MS:
            f['phase'] = 'result'; f['result'] = 'miss'; f['t'] = 0.0
            self.audio.play('no_gold')
        elif ph == 'reel':
            f['cursor'] += f['dir'] * f['speed'] * dt
            if f['cursor'] <= 0.0:
                f['cursor'] = 0.0; f['dir'] = 1
            elif f['cursor'] >= 1.0:
                f['cursor'] = 1.0; f['dir'] = -1
            if f['t'] >= self._REEL_LIMIT_MS:            # 너무 오래 끌면 도망
                f['phase'] = 'result'; f['result'] = 'escape'; f['t'] = 0.0
                self.audio.play('no_gold')

    def _handle_fishing_action(self, action):
        f = self._fish
        if not f:
            return
        ty = action['type']
        confirm = ty in ('confirm', 'attack', 'interact')
        if f['phase'] == 'result':
            if confirm:
                self._open_fishing()                     # 다시 던지기
            return
        if not confirm:
            return
        if f['phase'] in ('cast', 'wait'):
            f['phase'] = 'result'; f['result'] = 'early'  # 너무 일찍 챔
            self.audio.play('no_gold')
        elif f['phase'] == 'bite':
            self._fish_hook()                            # 챔질 성공 → 릴 감기 단계
        elif f['phase'] == 'reel':
            if abs(f['cursor'] - f['band_c']) <= f['band_w']:
                self._fish_land(*f['pending'])           # 타이밍 명중 → 낚음!
            else:
                f['phase'] = 'result'; f['result'] = 'escape'
                self.audio.play('no_gold')

    def _fish_hook(self):
        """챔질 성공 — 어종을 뽑고 등급별 난이도로 릴 감기 미니게임 시작."""
        import random
        keys = [s[0] for s in self.FISH_SPECIES]
        weights = [s[3] for s in self.FISH_SPECIES]
        key = random.choices(keys, weights=weights, k=1)[0]
        spec = next(s for s in self.FISH_SPECIES if s[0] == key)
        grade = spec[1]
        gold = int(spec[2] * getattr(self, '_gold_mult', 1.0))
        band_w, spd = self._REEL_DIFF[grade]
        f = self._fish
        f.update({'phase': 'reel', 't': 0.0,
                  'cursor': random.uniform(0.1, 0.9),
                  'dir': random.choice((-1, 1)), 'speed': spd,
                  'band_c': random.uniform(0.24, 0.76), 'band_w': band_w,
                  'pending': (key, grade, gold), 'grade': grade})
        self.audio.play('button')

    # 생활 콘텐츠(낚시/농사/목장) 공용 — 결과물 크기 등급 (0~3) 표시색/골드 배율
    SIZE_GRADE_COL = {0: (190, 195, 200), 1: (120, 206, 150),
                      2: (242, 200, 108), 3: (222, 140, 235)}
    _SIZE_GRADE_MUL = (1.0, 1.3, 1.7, 2.5)

    @staticmethod
    def _roll_skewed(lo, hi, mode_frac=0.22):
        """[lo,hi] 구간에서 치우친 분포로 값을 뽑는다 — 대부분 소형, 가끔 대물.
        반환: (값, 0~1 사이의 상대 위치 프랙션) — 프랙션은 등급 산정에 사용."""
        frac = random.triangular(0.0, 1.0, mode_frac)
        return lo + (hi - lo) * frac, frac

    @staticmethod
    def _size_grade(frac: float) -> int:
        """크기 프랙션(0~1) → 품질 등급(0 일반·1 상급·2 특상·3 전설)."""
        if frac >= 0.92: return 3
        if frac >= 0.75: return 2
        if frac >= 0.45: return 1
        return 0

    def _roll_fish_size(self, key):
        """어종별 길이(cm)/무게(kg)를 치우친 분포로 랜덤 산출 — 대부분 소형, 가끔 대물."""
        lo_l, hi_l, lo_w, hi_w = self.FISH_SIZE_RANGE[key]
        frac = random.triangular(0.0, 1.0, 0.22)
        length = round(lo_l + (hi_l - lo_l) * frac, 1)
        weight = round(lo_w + (hi_w - lo_w) * frac, 2)
        return length, weight

    def _fish_land(self, key, grade, gold):
        """릴 감기 성공 — 보상 지급(골드/카운터/구운 생선) + 크기 기록 + 결과 화면."""
        from core.save_load import save_records
        f = self._fish
        self.player.gold += gold
        self._gold_flash_ms = 220
        counts = self._fish_counts()
        counts[key] += 1
        self._records['fish_total'] = int(self._records.get('fish_total', 0)) + 1
        self._ach_unlock('ACH_FISH_FIRST')       # 첫 낚시
        self._ach_stat('fish')                   # 물고기 50마리 카운터
        self._check_life_master()
        # 크기(길이/무게) 산출 + 도감 최고기록 갱신
        length, weight = self._roll_fish_size(key)
        best = self._records.setdefault('fish_best', {})
        prev = best.get(key)
        new_record = prev is None or weight > prev.get('wt', 0)
        if new_record:
            best[key] = {'len': length, 'wt': weight}
        f['len'] = length; f['wt'] = weight; f['new_record'] = new_record
        # 채집품: 구운 생선을 인벤토리에 지급(고급 어종은 특상 생선구이)
        f['food'] = self._give_inventory_item('deluxe_fish' if grade >= 2 else 'grilled_fish')
        if f['food']:
            self.messages.append((t('fish_food_get', f['food']), 'info'))
        f['phase'] = 'result'; f['result'] = key; f['grade'] = grade; f['gold'] = gold
        if new_record:
            self.animator.add(BannerAnim(t('fish_new_record'), (255, 224, 110), size=24))
            self.audio.play('levelup')
        elif grade >= 2:
            self.animator.add(BannerAnim(t('fish_grade_' + str(grade)),
                                         self.FISH_GRADE_COL[grade], size=24))
            self.audio.play('levelup')
        else:
            self.audio.play('buy')
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        if not self._is_test_mode:
            save_records(self._records)

    def _fish_counts(self) -> dict:
        c = self._records.get('fish_caught')
        if not isinstance(c, dict):
            c = {}
        counts = {s[0]: int(c.get(s[0], 0)) for s in self.FISH_SPECIES}
        self._records['fish_caught'] = counts
        return counts

    def _fish_points(self) -> int:
        counts = self._fish_counts()
        grade = {s[0]: s[1] for s in self.FISH_SPECIES}
        return sum(counts[k] * self._FISH_POINTS[grade[k]] for k in counts)

    def _consume_fish_points(self, need):
        """낮은 등급 물고기부터 소비해 need 포인트 충당(고급 어종 보존)."""
        counts = self._fish_counts()
        grade = {s[0]: s[1] for s in self.FISH_SPECIES}
        remain = need
        for k in sorted(counts, key=lambda kk: grade[kk]):
            while counts[k] > 0 and remain > 0:
                counts[k] -= 1
                remain -= self._FISH_POINTS[grade[k]]

    def _open_angler(self):
        self._angler_idx = 0
        self.state = 'angler'
        self.audio.play('shop_open')

    def _angler_options(self):
        """다음 미획득 고대 유물 1종 + 현재 물고기 포인트."""
        pts = self._fish_points()
        claimed = self._records.get('angler_claimed') or []
        opts = []
        for (rkey, need) in self.ANGLER_RELICS:
            if rkey in claimed:
                continue
            opts.append({'rkey': rkey, 'need': need, 'pts': pts, 'can': pts >= need})
            break
        return opts, pts

    def _handle_angler_action(self, action):
        ty = action['type']
        opts, _ = self._angler_options()
        if not opts:
            return
        if ty == 'move':
            d = action.get('dy') or action.get('dx')
            if d:
                self._angler_idx = (self._angler_idx + d) % len(opts)
                self.audio.play('menu_select')
        elif ty in ('confirm', 'attack', 'interact'):
            self._angler_do(opts[self._angler_idx % len(opts)])

    def _angler_do(self, opt):
        from core.save_load import save_records
        if not opt['can']:
            self.messages.append((t('angler_cant'), 'warn'))
            self.audio.play('no_gold')
            return
        self._consume_fish_points(opt['need'])
        self._grant_ancient_weapon(opt['rkey'], 'angler_relic_get', 'angler_relic_banner')
        claimed = self._records.setdefault('angler_claimed', [])
        if opt['rkey'] not in claimed:
            claimed.append(opt['rkey'])
        if not self._is_test_mode:
            save_records(self._records)
        self._angler_idx = 0

    def _render_fishing(self):
        f = self._fish or {}
        s = self.screen
        bw, bh = 260, 180
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        pygame.draw.rect(s, (14, 20, 30), (bx, by, bw, bh), border_radius=7)
        pygame.draw.rect(s, (110, 170, 220), (bx, by, bw, bh), 2, border_radius=7)
        # 물 + 찌
        wx, wy, ww, wh = bx + 16, by + 40, bw - 32, 78
        pygame.draw.rect(s, (32, 74, 110), (wx, wy, ww, wh), border_radius=5)
        for i in range(3):
            yy = wy + 16 + i * 22 + int(3 * math.sin(pygame.time.get_ticks() * 0.003 + i))
            pygame.draw.line(s, (60, 108, 150), (wx + 8, yy), (wx + ww - 8, yy), 1)
        ph = f.get('phase')
        cx = wx + ww // 2
        dip = 0
        if ph in ('bite', 'reel'):
            dip = 8 if (pygame.time.get_ticks() // 90) % 2 == 0 else 3
        bob_y = wy + 20 + dip
        pygame.draw.line(s, (220, 220, 230), (cx, wy - 18), (cx, bob_y), 1)
        pygame.draw.circle(s, (232, 96, 84), (cx, bob_y), 4)
        pygame.draw.circle(s, (250, 220, 210), (cx - 1, bob_y - 1), 1)
        # ── 릴 감기 바 (좌우로 움직이는 커서를 초록 밴드에 맞춰 E) ──────
        if ph == 'reel':
            rx, rw = wx + 12, ww - 24
            ry = wy + wh - 22
            pygame.draw.rect(s, (18, 40, 58), (rx, ry, rw, 12), border_radius=6)
            bc = f.get('band_c', 0.5); bwd = f.get('band_w', 0.15)
            band_x = int(rx + (bc - bwd) * rw)
            band_w = max(4, int(2 * bwd * rw))
            in_band = abs(f.get('cursor', 0) - bc) <= bwd
            bandcol = (90, 220, 130) if in_band else (70, 170, 100)
            pygame.draw.rect(s, bandcol, (band_x, ry, band_w, 12), border_radius=6)
            curx = int(rx + f.get('cursor', 0) * rw)
            pygame.draw.rect(s, (255, 244, 180), (curx - 2, ry - 4, 4, 20), border_radius=2)
        # 상단/하단 텍스트
        title = self.hud.font_sm.render(t('fish_title'), True, (200, 224, 246))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 9))
        big = self.hud.font_md
        if ph == 'cast':
            msg, col = t('fish_cast'), (180, 210, 230)
        elif ph == 'wait':
            msg, col = t('fish_wait'), (180, 210, 230)
        elif ph == 'bite':
            flash = (pygame.time.get_ticks() // 100) % 2 == 0
            msg = t('fish_bite')
            col = (255, 236, 120) if flash else (255, 170, 60)
        elif ph == 'reel':
            flash = (pygame.time.get_ticks() // 120) % 2 == 0
            msg = t('fish_reel')
            col = (150, 240, 170) if flash else (110, 200, 140)
        else:
            res = f.get('result')
            size_line = None
            if res == 'miss':
                msg, col = t('fish_miss'), (200, 150, 150)
            elif res == 'early':
                msg, col = t('fish_early'), (220, 170, 120)
            elif res == 'escape':
                msg, col = t('fish_escape'), (210, 160, 150)
            else:
                grade = f.get('grade', 0)
                col = self.FISH_GRADE_COL.get(grade, (220, 230, 240))
                msg = t('fish_got', t('fish_' + res), f.get('gold', 0))
                size_line = (t('fish_new_record_tag') if f.get('new_record') else '') + \
                            t('fish_size', f.get('len', 0), f.get('wt', 0))
            mt = big.render(msg, True, col)
            s.blit(mt, (bx + (bw - mt.get_width()) // 2, by + bh - 54))
            if size_line:
                szcol = (255, 224, 110) if f.get('new_record') else (170, 195, 210)
                sz = self.hud.font_sm.render(size_line, True, szcol)
                s.blit(sz, (bx + (bw - sz.get_width()) // 2, by + bh - 32))
            hint = self.hud.font_sm.render(t('fish_hint_menu'), True, (120, 150, 170))
            s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 16))
            return
        mt = big.render(msg, True, col)
        s.blit(mt, (bx + (bw - mt.get_width()) // 2, by + bh - 40))
        hint = self.hud.font_sm.render(t('fish_hint_menu'), True, (120, 150, 170))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 18))

    def _render_angler(self):
        opts, pts = self._angler_options()
        counts = self._fish_counts()
        s = self.screen
        bw, bh = 320, 200
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        pygame.draw.rect(s, (14, 22, 26), (bx, by, bw, bh), border_radius=7)
        pygame.draw.rect(s, (120, 180, 200), (bx, by, bw, bh), 2, border_radius=7)
        title = self.hud.font_sm.render(t('angler_title'), True, (198, 226, 234))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 8))
        pts_txt = self.hud.font_sm.render(t('angler_points', pts), True, (150, 210, 230))
        s.blit(pts_txt, (bx + (bw - pts_txt.get_width()) // 2, by + 26))
        pygame.draw.line(s, (54, 74, 84), (bx + 12, by + 44), (bx + bw - 12, by + 44), 1)
        # 어종 보유 요약 (등급색, 2열)
        for i, s0 in enumerate(self.FISH_SPECIES):
            key, grade = s0[0], s0[1]
            col = self.FISH_GRADE_COL[grade]
            ln = self.hud.font_sm.render(f"{t('fish_' + key)} x{counts[key]}", True, col)
            s.blit(ln, (bx + 18 + (i % 2) * 152, by + 50 + (i // 2) * 20))
        yb = by + 122
        if opts:
            opt = opts[0]
            sel = True
            pygame.draw.rect(s, (34, 50, 56), (bx + 12, yb, bw - 24, 34), border_radius=5)
            pygame.draw.rect(s, (150, 210, 226), (bx + 12, yb, bw - 24, 34), 1, border_radius=5)
            name = self._item_data.get(opt['rkey'], {}).get('name', opt['rkey'])
            col = (238, 232, 210) if opt['can'] else (140, 150, 150)
            ln = self.hud.font_sm.render(t('angler_relic_opt', name), True, col)
            s.blit(ln, (bx + 22, yb + 5))
            sub = self.hud.font_sm.render(f"{t('angler_relic_need')} {opt['pts']}/{opt['need']}",
                                          True, (170, 210, 160) if opt['can'] else (140, 130, 130))
            s.blit(sub, (bx + 22, yb + 18))
        else:
            done = self.hud.font_sm.render(t('angler_done'), True, (180, 210, 200))
            s.blit(done, (bx + (bw - done.get_width()) // 2, yb + 8))
        codex_hint = self.hud.font_sm.render(t('life_codex_hint'), True, (150, 200, 190))
        s.blit(codex_hint, (bx + (bw - codex_hint.get_width()) // 2, by + bh - 30))
        hint = self.hud.font_sm.render(t('angler_hint'), True, (120, 150, 160))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 17))

    def _codex_tab_rows(self, tab):
        """탭(0=물고기,1=작물,2=목장)별 도감 행을 통일된 형식으로 반환:
        [(표시이름, 보유여부, 점색, 부가텍스트_또는_None), ...]"""
        rows = []
        if tab == 0:
            counts = self._fish_counts()
            best = self._records.get('fish_best') or {}
            for key, grade, *_r in self.FISH_SPECIES:
                caught = counts[key] > 0
                col = self.FISH_GRADE_COL[grade] if caught else (90, 96, 104)
                name = t('fish_' + key) if caught else t('fish_codex_unknown')
                sub = None
                if caught:
                    sub = t('fish_codex_caught', counts[key])
                    b = best.get(key)
                    if b:
                        sub += '  ' + t('fish_codex_best', b['len'], b['wt'])
                rows.append((name, caught, col, sub))
        elif tab == 1:
            from core.town import CROPS
            counts = self._farm_counts()
            best = self._records.get('farm_best') or {}
            for cid, _col, _val in CROPS:
                caught = counts[cid] > 0
                b = best.get(cid)
                grade = b['grade'] if (caught and b) else 0
                col = self.SIZE_GRADE_COL[grade] if caught else (90, 96, 104)
                name = t('crop_' + cid) if caught else t('fish_codex_unknown')
                sub = None
                if caught:
                    sub = t('fish_codex_caught', counts[cid])
                    if b:
                        sub += '  ' + t('farm_codex_best', b['wt'])
                rows.append((name, caught, col, sub))
        else:
            counts = self._ranch_counts()
            best = self._records.get('ranch_best') or {}
            for k, *_r in self.LIVESTOCK:
                caught = counts[k] > 0
                b = best.get(k)
                grade = b['grade'] if (caught and b) else 0
                col = self.SIZE_GRADE_COL[grade] if caught else (90, 96, 104)
                name = t('animal_' + k) if caught else t('fish_codex_unknown')
                sub = None
                if caught:
                    sub = t('fish_codex_caught', counts[k])
                    if b:
                        sub += '  ' + t('ranch_codex_best', b['size'], b['unit'])
                rows.append((name, caught, col, sub))
        return rows

    def _handle_life_codex_action(self, action):
        if action['type'] == 'move' and action.get('dx'):
            self._codex_tab = (self._codex_tab + action['dx']) % 3
            self.audio.play('menu_select')

    def _render_life_codex(self):
        """생활 도감 — 물고기/작물/목장 3탭. 미확인 항목은 '???'로 가려짐."""
        rows = self._codex_tab_rows(self._codex_tab)
        s = self.screen
        bw, bh = 330, 270
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        pygame.draw.rect(s, (16, 20, 26), (bx, by, bw, bh), border_radius=7)
        pygame.draw.rect(s, (150, 190, 210), (bx, by, bw, bh), 2, border_radius=7)
        title = self.hud.font_sm.render(t('life_codex_title'), True, (210, 228, 240))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 8))
        # 탭 3개
        tab_keys = ('life_codex_tab_fish', 'life_codex_tab_farm', 'life_codex_tab_ranch')
        tab_w = (bw - 24) // 3
        for i, tk in enumerate(tab_keys):
            tx = bx + 12 + i * tab_w
            sel = i == self._codex_tab
            if sel:
                pygame.draw.rect(s, (40, 62, 70), (tx, by + 24, tab_w - 4, 20), border_radius=4)
            col = (255, 235, 160) if sel else (150, 165, 175)
            ts_ = self.hud.font_sm.render(t(tk), True, col)
            s.blit(ts_, (tx + (tab_w - 4 - ts_.get_width()) // 2, by + 26))
        discovered = sum(1 for r in rows if r[1])
        prog = self.hud.font_sm.render(
            t('fish_codex_progress', discovered, len(rows)), True, (150, 200, 190))
        s.blit(prog, (bx + (bw - prog.get_width()) // 2, by + 48))
        pygame.draw.line(s, (54, 66, 78), (bx + 12, by + 64), (bx + bw - 12, by + 64), 1)
        row_h = 30
        for i, (name, caught, col, sub) in enumerate(rows):
            ry = by + 70 + i * row_h
            pygame.draw.circle(s, col, (bx + 22, ry + 9), 6)
            nm = self.hud.font_sm.render(name, True, col if caught else (120, 124, 130))
            s.blit(nm, (bx + 34, ry))
            if sub:
                subs = self.hud.font_sm.render(sub, True, (150, 165, 175))
                s.blit(subs, (bx + 34, ry + 14))
        hint = self.hud.font_sm.render(t('life_codex_nav_hint'), True, (120, 150, 160))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 16))

    _RELIC_ICON = {'atk': (232, 96, 84), 'def': (110, 168, 236), 'eva': (150, 220, 150)}

    def _render_altar(self):
        opts = self._altar_options()
        counts = self._rare_counts()
        s = self.screen
        bw, bh = 306, 226
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        pygame.draw.rect(s, (18, 14, 26), (bx, by, bw, bh), border_radius=7)
        pygame.draw.rect(s, (188, 150, 224), (bx, by, bw, bh), 2, border_radius=7)
        title = self.hud.font_sm.render(t('altar_title'), True, (224, 198, 246))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 8))
        # 보유 희귀식물 요약
        summ = '  '.join(f"{t('rare_' + p)} x{counts[p]}" for p in self.RARE_PLANTS)
        ss = self.hud.font_sm.render(summ, True, (200, 180, 150))
        s.blit(ss, (bx + (bw - ss.get_width()) // 2, by + 26))
        pygame.draw.line(s, (70, 54, 92), (bx + 12, by + 44), (bx + bw - 12, by + 44), 1)
        y = by + 52
        for i, opt in enumerate(opts):
            sel = (i == self._altar_idx)
            if sel:
                pygame.draw.rect(s, (44, 34, 60), (bx + 10, y, bw - 20, 30), border_radius=4)
                pygame.draw.rect(s, (198, 160, 234), (bx + 10, y, bw - 20, 30), 1, border_radius=4)
            if opt['kind'] == 'stat':
                ic = self._RELIC_ICON[opt['stat']]
                pygame.draw.circle(s, ic, (bx + 24, y + 15), 6)
                if opt['maxed']:
                    line = f"{t('relic_stat_' + opt['stat'])} MAX ({opt['cur']})"
                    sub = ''
                    col = (150, 140, 120)
                else:
                    line = f"{t('relic_stat_' + opt['stat'])} +1  →  {opt['cur'] + 1}/{opt['cap']}"
                    sub = f"{t('rare_' + opt['plant'])} {opt['have']}/{opt['cost']}"
                    col = (238, 230, 246) if opt['can'] else (120, 110, 130)
            else:
                pygame.draw.polygon(s, (240, 190, 110),
                                    [(bx + 20, y + 21), (bx + 24, y + 9), (bx + 28, y + 21)])
                name = self._item_data.get(opt['wkey'], {}).get('name', opt['wkey'])
                line = f"{t('altar_weapon_opt', name)}"
                sub = f"{t('altar_weapon_need')} {opt['total']}/{opt['need']}"
                col = (244, 214, 160) if opt['can'] else (140, 120, 100)
            ln = self.hud.font_sm.render(line, True, col)
            s.blit(ln, (bx + 38, y + 3))
            if sub:
                sb = self.hud.font_sm.render(sub, True,
                                             (170, 210, 150) if opt['can'] else (120, 104, 120))
                s.blit(sb, (bx + 38, y + 16))
            y += 34
        hint = self.hud.font_sm.render(t('altar_hint'), True, (120, 110, 130))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 17))

    _HOME_STYLES = ('cozy', 'noble', 'rustic', 'study', 'garden')

    def _cycle_home_style(self):
        """내 집 인테리어 스타일을 다음으로 순환 + 영구 저장."""
        from core.save_load import save_records
        cur = int(self._records.get('home_style', 0))
        nxt = (cur + 1) % len(self._HOME_STYLES)
        self._records['home_style'] = nxt
        save_records(self._records)
        if self._town:
            self._town.home_style = nxt
        self.messages.append((t('home_style_changed',
                                 t('hstyle_' + self._HOME_STYLES[nxt])), 'good'))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self.audio.play('menu_select')

    def _smith_cost(self, item) -> int:
        """대장장이 강화 비용 — 강화 단계가 오를수록 비싸진다."""
        return 40 + item.enhance_level * 35

    # ═════════════════ 마을 안내인 (초보자 팁 — 대분류/소분류 메뉴) ═════════
    # 대분류 5개 × 소분류(팁) — (대분류 이름키, [(소분류 이름키, 팁 본문키), ...])
    GUIDE_CATEGORIES = (
        ('guide_cat_controls', (('guide_topic_move', 'guide_tip_move'),
                                ('guide_topic_attack', 'guide_tip_attack'))),
        ('guide_cat_combat',   (('guide_topic_skill', 'guide_tip_skill'),
                                ('guide_topic_ultimate', 'guide_tip_ultimate'))),
        ('guide_cat_dungeon',  (('guide_topic_dungeon', 'guide_tip_dungeon'),
                                ('guide_topic_shop', 'guide_tip_shop'),
                                ('guide_topic_enchant', 'guide_tip_enchant'),
                                ('guide_topic_advance', 'guide_tip_advance'))),
        ('guide_cat_life',     (('guide_topic_farm', 'guide_tip_farm'),
                                ('guide_topic_fish', 'guide_tip_fish'),
                                ('guide_topic_ranch', 'guide_tip_ranch'))),
        ('guide_cat_town',     (('guide_topic_quest', 'guide_tip_quest'),
                                ('guide_topic_storage', 'guide_tip_storage'))),
    )

    def _open_guide_menu(self):
        """마을 안내인 — 대분류(카테고리) → 소분류(팁) 2단 메뉴를 연다."""
        self._guide_level = 0
        self._guide_cat_idx = 0
        self._guide_topic_idx = 0
        self.state = 'guide'
        self.audio.play('shop_open')

    def _handle_guide_action(self, action):
        ty = action['type']
        n_cat = len(self.GUIDE_CATEGORIES)
        if self._guide_level == 0:
            if ty == 'move' and action.get('dy'):
                self._guide_cat_idx = (self._guide_cat_idx + action['dy']) % n_cat
                self.audio.play('menu_select')
            elif ty in ('confirm', 'attack', 'interact'):
                self._guide_level = 1
                self._guide_topic_idx = 0
                self.audio.play('menu_select')
        else:
            topics = self.GUIDE_CATEGORIES[self._guide_cat_idx][1]
            if ty == 'move' and action.get('dy'):
                self._guide_topic_idx = (self._guide_topic_idx + action['dy']) % len(topics)
                self.audio.play('menu_select')

    def _render_guide_menu(self):
        """마을 안내인 메뉴 — 대분류 목록 또는 (대분류 안의) 소분류 목록 + 팁 본문."""
        s = self.screen
        bw, bh = 380, 280
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA); panel.fill((16, 18, 26, 242))
        s.blit(panel, (bx, by))
        pygame.draw.rect(s, (140, 190, 150), (bx, by, bw, bh), 2, border_radius=8)
        title = self.hud.font_md.render(t('guide_keeper'), True, (200, 230, 210))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 10))
        pygame.draw.line(s, (54, 70, 62), (bx + 14, by + 34), (bx + bw - 14, by + 34), 1)
        if self._guide_level == 0:
            for i, (cat_key, _topics) in enumerate(self.GUIDE_CATEGORIES):
                sel = i == self._guide_cat_idx
                ry = by + 44 + i * 32
                if sel:
                    pygame.draw.rect(s, (40, 62, 52), (bx + 14, ry - 3, bw - 28, 27), border_radius=5)
                col = (255, 235, 160) if sel else (200, 210, 205)
                line = f"{i + 1}. {t(cat_key)}"
                ln = self.hud.font_sm.render(line, True, col)
                s.blit(ln, (bx + 26, ry))
            hint = self.hud.font_sm.render(t('guide_hint_top'), True, (130, 160, 145))
            s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 20))
        else:
            cat_key, topics = self.GUIDE_CATEGORIES[self._guide_cat_idx]
            sub = self.hud.font_sm.render(f"{self._guide_cat_idx + 1}. {t(cat_key)}", True, (170, 210, 190))
            s.blit(sub, (bx + 14, by + 40))
            list_y = by + 62
            for i, (topic_key, _tip_key) in enumerate(topics):
                sel = i == self._guide_topic_idx
                ry = list_y + i * 24
                if sel:
                    pygame.draw.rect(s, (40, 62, 52), (bx + 14, ry - 2, bw - 28, 21), border_radius=4)
                col = (255, 235, 160) if sel else (200, 210, 205)
                line = f"{self._guide_cat_idx + 1}-{i + 1}. {t(topic_key)}"
                ln = self.hud.font_sm.render(line, True, col)
                s.blit(ln, (bx + 26, ry))
            pygame.draw.line(s, (54, 70, 62), (bx + 14, list_y + len(topics) * 24 + 4,),
                             (bx + bw - 14, list_y + len(topics) * 24 + 4), 1)
            _, tip_key = topics[self._guide_topic_idx]
            ty = list_y + len(topics) * 24 + 14
            for line in self._wrap_text(t(tip_key), self.hud.font_sm, bw - 40):
                ls = self.hud.font_sm.render(line, True, (215, 220, 225))
                s.blit(ls, (bx + 20, ty)); ty += 18
            hint = self.hud.font_sm.render(t('guide_hint_sub'), True, (130, 160, 145))
            s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 16))

    # ═════════════════ 퀘스트 (시민 의뢰) ═════════════════════════════
    def _town_visible_givers(self) -> set:
        """현재 마을에 등장한 시민 giver 집합 (층 진행·체인 기준)."""
        from core.quests import all_givers, giver_present
        mf = self._max_floor_reached
        return {g for g in all_givers()
                if giver_present(g, self._quests, mf)}

    def _open_quest_dialog(self, giver_id):
        """시민 상호작용 — 체인에서 현재 퀘스트를 골라 상태별 대사 표시."""
        from core.quests import QUESTS, qtext, giver_name, giver_current_quest
        qid = giver_current_quest(giver_id, self._quests, self._max_floor_reached)
        if qid is None:
            # 제공할 퀘스트 없음 (전부 완료 or 다음 퀘 미개방) → 잡담 (랜덤)
            from core.quests import random_chat
            self._dialog = {'qid': None, 'mode': 'info',
                            'npc_name': giver_name(giver_id),
                            'text': random_chat(giver_id) or t('quest_idle_chat'),
                            'start': pygame.time.get_ticks()}
            self.state = 'dialog'
            self.audio.play_npc_voice(giver_id, self._dialog['text'])
            return
        st = self._quests[qid]['state']
        if st == 'done':
            # 목표 달성 후 보고 — 보상 지급 + 화려한 클리어 연출
            self._claim_quest(qid)
            text, mode = qtext(qid, 'done'), 'info'
        else:
            text = qtext(qid, 'offer' if st == 'available' else 'active')
            mode = 'offer' if st == 'available' else 'info'
        self._dialog = {'qid': qid, 'mode': mode,
                        'npc_name': giver_name(QUESTS[qid]['giver']),
                        'text': text, 'start': pygame.time.get_ticks()}
        self.state = 'dialog'
        self.audio.play_npc_voice(giver_id, text)

    def _dialog_confirm(self):
        """대화창 Enter/Space — 제안이면 수락, 아니면 닫기."""
        if not self._dialog:
            self.state = 'playing'
            return
        if self._dialog['mode'] == 'offer':
            qid = self._dialog['qid']
            if self._dialog.get('coop'):
                from core.coop_quests import qtext as cq
                self._coop_quests[qid]['state'] = 'active'
                self.messages.append((t('quest_accepted', cq(qid, 'name')), 'good'))
                self.audio.play('menu_confirm')
                self._coop_quest_on_floor(int(self.floor))  # 이미 도달했으면 즉시 반영
            else:
                self._quests[qid]['state'] = 'active'
                from core.quests import qtext
                self.messages.append((t('quest_accepted', qtext(qid, 'name')), 'good'))
                self.audio.play('menu_confirm')
                # 이미 목표 층까지 내려가 있던 경우 즉시 반영
                cur_floor = (self._dungeon_session['floor']
                             if self._dungeon_session else self.floor)
                self._quest_on_floor(cur_floor)
        self._dialog_close()

    def _open_coop_board(self):
        """용병 길드 게시판 — 멀티 접속 중일 때만 협동 퀘스트 제공."""
        from core.coop_quests import (qtext, current_quest, board_name)
        bname = board_name()
        # 멀티 미접속: 안내만
        if self.net is None:
            self._dialog = {'qid': None, 'mode': 'info', 'coop': True,
                            'npc_name': bname, 'text': t('coop_board_offline'),
                            'start': pygame.time.get_ticks()}
            self.state = 'dialog'
            self.audio.play('menu_select')
            return
        qid = current_quest(self._coop_quests)
        if qid is None:
            self._dialog = {'qid': None, 'mode': 'info', 'coop': True,
                            'npc_name': bname, 'text': t('coop_board_done'),
                            'start': pygame.time.get_ticks()}
            self.state = 'dialog'
            self.audio.play('menu_select')
            return
        st = self._coop_quests[qid]['state']
        if st == 'done':
            self._claim_coop_quest(qid)
            text, mode = qtext(qid, 'done'), 'info'
        else:
            text = qtext(qid, 'offer' if st == 'available' else 'active')
            mode = 'offer' if st == 'available' else 'info'
        self._dialog = {'qid': qid, 'mode': mode, 'coop': True,
                        'npc_name': bname, 'text': text,
                        'start': pygame.time.get_ticks()}
        self.state = 'dialog'
        self.audio.play('menu_select')

    def _claim_coop_quest(self, qid):
        """협동 퀘스트 보고 — 보상 지급 + 클리어 연출 + 업적."""
        from core.coop_quests import COOP_QUESTS, qtext
        from entities.item import Item
        self._coop_quests[qid]['state'] = 'claimed'
        r = COOP_QUESTS[qid]['reward']
        gold = r.get('gold', 0)
        if gold:
            self.player.gold += gold
            self.vfx_loot.spawn_gold(self.player.x, self.player.y, gold)
        if r.get('stones'):
            self.player.enhance_stones += r['stones']
        for key in r.get('items', ()):
            if key in self._item_data and \
                    len(self.player.inventory) < self.player.max_inventory:
                d = dict(self._item_data[key]); d['key'] = key
                self.player.add_item(Item(0, 0, d))
        self.messages.append((t('quest_reward', qtext(qid, 'name'), gold), 'good'))
        self._quest_clear_ms   = 2200
        self._quest_clear_name = qtext(qid, 'name')
        self.animator.add(BannerAnim(t('quest_reward_banner'), (255, 225, 120),
                                     y=96, size=34, duration_ms=1600))
        self.animator.particles.emit_levelup(self.player.x, self.player.y)
        self._gold_flash_ms = 520
        self._start_shake(4, 300)
        self.audio.play('levelup_big')
        self.audio.play('tier_up')
        self._ach_unlock('ACH_COOP_QUEST')

    # ── 랭킹(리더보드) 화면 ───────────────────────────────────────────
    def _lb_names(self):
        from core.leaderboards import LEADERBOARDS
        return list(LEADERBOARDS.keys())

    def _open_ranking(self, return_state='playing', start_name=None):
        names = self._lb_names()
        self._rank_lb_idx = names.index(start_name) if start_name in names else 0
        self._rank_mode = 'global'
        self._rank_return = return_state
        self.state = 'ranking'
        if return_state == 'playing':
            self._lb_submit()   # 던전 진행 중이면 내 최신 기록 반영 후 조회
        self.leaderboards.refresh(names[self._rank_lb_idx], self._rank_mode)
        self.audio.play('shop_open')

    def _handle_ranking_action(self, action):
        ty = action['type']
        names = self._lb_names()
        if ty == 'move':
            dx = action.get('dx') or 0
            dy = action.get('dy') or 0
            if dx:
                self._rank_lb_idx = (self._rank_lb_idx + dx) % len(names)
                self.audio.play('menu_select')
            elif dy:
                self._rank_mode = 'friends' if self._rank_mode == 'global' else 'global'
                self.audio.play('menu_select')
            self.leaderboards.refresh(names[self._rank_lb_idx], self._rank_mode)
        elif ty in ('confirm', 'attack', 'interact'):
            self.leaderboards.refresh(names[self._rank_lb_idx], self._rank_mode)
            self.audio.play('menu_select')

    def _render_ranking(self):
        from core.leaderboards import LEADERBOARDS
        names = self._lb_names()
        name = names[self._rank_lb_idx]
        meta = LEADERBOARDS[name]
        rows = self.leaderboards.get_entries(name, self._rank_mode, count=12)
        bw, bh = 460, 384
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        s = self.screen
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
        panel.fill((14, 16, 30, 240))
        s.blit(panel, (bx, by))
        pygame.draw.rect(s, (120, 170, 235), (bx, by, bw, bh), 2, border_radius=8)
        # 제목
        title = self.hud.font_lg.render(t('lb_title'), True, (235, 226, 150)) \
            if hasattr(self.hud, 'font_lg') else self.hud.font_md.render(t('lb_title'), True, (235, 226, 150))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 12))
        cxp = bx + bw // 2
        AR = (150, 170, 210)   # 화살표 색
        # 리더보드 탭 (◀ 이름 ▶) — 좌우 화살표로 리더보드 변경
        lb_label = t(meta['label'])
        lab = self.hud.font_md.render(lb_label, True, (200, 224, 255))
        ly = by + 46
        s.blit(lab, (cxp - lab.get_width() // 2, ly))
        lcy = ly + lab.get_height() // 2
        self._draw_tri(s, cxp - lab.get_width() // 2 - 20, lcy, 7, 'left', AR)
        self._draw_tri(s, cxp + lab.get_width() // 2 + 20, lcy, 7, 'right', AR)
        # 모드 (전세계/친구) — 상하 화살표로 전환
        mg = (255, 226, 120) if self._rank_mode == 'global' else (110, 120, 140)
        mf = (255, 226, 120) if self._rank_mode == 'friends' else (110, 120, 140)
        g = self.hud.font_sm.render(t('lb_tab_global'), True, mg)
        sep = self.hud.font_sm.render(" · ", True, (110, 120, 140))
        fr = self.hud.font_sm.render(t('lb_tab_friends'), True, mf)
        parts = [g, sep, fr]
        tw = sum(p.get_width() for p in parts)
        my = by + 78
        mx = cxp - tw // 2
        mcy = my + g.get_height() // 2
        self._draw_tri(s, mx - 16, mcy, 6, 'up', AR)
        self._draw_tri(s, mx + tw + 16, mcy, 6, 'down', AR)
        for p in parts:
            s.blit(p, (mx, my)); mx += p.get_width()
        # 항목 리스트
        is_level = name == 'best_level'
        y = by + 108
        if not rows:
            empty = self.hud.font_sm.render(t('lb_empty'), True, (170, 175, 195))
            s.blit(empty, (bx + (bw - empty.get_width()) // 2, y + 40))
        for i, e in enumerate(rows):
            rank = e.get('rank') or (i + 1)
            me = e.get('me')
            rowbg = (40, 60, 100, 180) if me else (24, 28, 44, 120)
            rp = pygame.Surface((bw - 32, 22), pygame.SRCALPHA); rp.fill(rowbg)
            s.blit(rp, (bx + 16, y - 2))
            col = (255, 236, 150) if me else (222, 228, 242)
            rk = self.hud.font_sm.render(f"{rank:>3}", True, col)
            s.blit(rk, (bx + 22, y))
            disp = e.get('name', '?')
            if me:
                disp = f"{disp} ({t('lb_you')})"
            nm = self.hud.font_sm.render(disp[:22], True, col)
            s.blit(nm, (bx + 62, y))
            sc = e.get('score', 0)
            score_txt = t('lb_lvl_unit', sc) if is_level else t('lb_floor_unit', sc)
            sv = self.hud.font_sm.render(score_txt, True, col)
            s.blit(sv, (bx + bw - 24 - sv.get_width(), y))
            y += 24
        # 오프라인 안내
        if self.leaderboards._steam is None:
            off = self.hud.font_sm.render(t('lb_offline'), True, (150, 155, 175))
            s.blit(off, (bx + (bw - off.get_width()) // 2, by + bh - 44))
        # 조작 힌트 — 좌우/상하 화살표는 삼각형으로 직접 그림
        HC = (130, 140, 170)
        f = self.hud.font_sm
        t1 = f.render(" 리더보드    ", True, HC)
        t2 = f.render(" 전세계·친구    ", True, HC)
        t3 = f.render("ESC", True, HC)
        seg_lr = 26          # ◀▶ 쌍 폭
        seg_ud = 26          # ▲▼ 쌍 폭
        total = seg_lr + t1.get_width() + seg_ud + t2.get_width() + t3.get_width()
        hx = cxp - total // 2
        hy = by + bh - 22
        cyh = hy + f.get_height() // 2
        self._draw_tri(s, hx + 5, cyh, 5, 'left', HC)
        self._draw_tri(s, hx + 17, cyh, 5, 'right', HC)
        hx += seg_lr
        s.blit(t1, (hx, hy)); hx += t1.get_width()
        self._draw_tri(s, hx + 5, cyh, 5, 'up', HC)
        self._draw_tri(s, hx + 17, cyh, 5, 'down', HC)
        hx += seg_ud
        s.blit(t2, (hx, hy)); hx += t2.get_width()
        s.blit(t3, (hx, hy))

    @staticmethod
    def _draw_tri(surf, cx, cy, r, d, col):
        """작은 방향 삼각형 (폰트에 없는 ◀▶▲▼ 대체)."""
        if d == 'left':
            pts = [(cx + r, cy - r), (cx + r, cy + r), (cx - r, cy)]
        elif d == 'right':
            pts = [(cx - r, cy - r), (cx - r, cy + r), (cx + r, cy)]
        elif d == 'up':
            pts = [(cx - r, cy + r), (cx + r, cy + r), (cx, cy - r)]
        else:
            pts = [(cx - r, cy - r), (cx + r, cy - r), (cx, cy + r)]
        pygame.draw.polygon(surf, col, pts)

    def _render_advance(self):
        """전직 선택 — 2개 카드(◀▶), 이름·설명·스탯 + 되돌릴 수 없음 경고."""
        from core.subclasses import (choices_for, name_key, desc_key, SUBCLASSES)
        opts = choices_for(self.player.char_class)
        if not opts:
            self.state = 'playing'; return
        idx = self._advance_idx % len(opts)
        sid = opts[idx]
        bw, bh = 480, 360
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        s = self.screen
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA); panel.fill((16, 14, 26, 242))
        s.blit(panel, (bx, by))
        pygame.draw.rect(s, (235, 200, 110), (bx, by, bw, bh), 2, border_radius=8)
        title = (self.hud.font_lg if hasattr(self.hud, 'font_lg') else self.hud.font_md)\
            .render(t('advance_title'), True, (255, 226, 140))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 12))
        # 좌우 화살표 + 전직명
        nm = self.hud.font_lg.render(t(name_key(sid)), True, (255, 236, 170)) \
            if hasattr(self.hud, 'font_lg') else self.hud.font_md.render(t(name_key(sid)), True, (255, 236, 170))
        ny = by + 56
        s.blit(nm, (bx + (bw - nm.get_width()) // 2, ny))
        self._draw_tri(s, bx + 30, ny + nm.get_height() // 2, 9, 'left', (235, 200, 110))
        self._draw_tri(s, bx + bw - 30, ny + nm.get_height() // 2, 9, 'right', (235, 200, 110))
        pg_dot = f"({idx + 1}/{len(opts)})"
        ds = self.hud.font_sm.render(pg_dot, True, (150, 150, 175))
        s.blit(ds, (bx + (bw - ds.get_width()) // 2, ny + nm.get_height() + 2))
        # 설명 (줄바꿈)
        desc = t(desc_key(sid))
        y = by + 130
        for line in self._wrap_text(desc, self.hud.font_sm, bw - 48):
            ls = self.hud.font_sm.render(line, True, (210, 214, 230))
            s.blit(ls, (bx + 24, y)); y += 18
        # 스탯 델타
        stats = SUBCLASSES[sid]['stats']
        _lbl = {'max_hp': 'HP', 'attack': 'ATK', 'defense': 'DEF',
                'move_speed': '이동', 'attack_speed': '공속', 'evasion': '회피',
                'sp_reduce_bonus': 'SP경감'}
        segs = []
        for k, v in stats.items():
            if k == 'sp_reduce_bonus':
                segs.append(f"{_lbl[k]} +{int(v*100)}%")
            elif k == 'evasion':
                segs.append(f"{_lbl[k]} +{v}%")
            elif k in ('move_speed', 'attack_speed'):
                segs.append(f"{_lbl[k]} +{v:g}")
            else:
                segs.append(f"{_lbl.get(k,k)} +{v}")
        st = self.hud.font_sm.render("   ".join(segs), True, (150, 230, 170))
        s.blit(st, (bx + (bw - st.get_width()) // 2, by + bh - 84))
        # 경고 + 조작
        warn = self.hud.font_sm.render(t('advance_warn'), True, (255, 150, 120))
        s.blit(warn, (bx + (bw - warn.get_width()) // 2, by + bh - 56))
        hint = self.hud.font_sm.render(t('advance_hint'), True, (140, 145, 170))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 26))

    def _wrap_text(self, text, font, max_w):
        """폭 기준 단순 줄바꿈 (한글은 글자 단위, 영문은 공백 우선)."""
        lines, cur = [], ''
        for word in text.split():
            trial = (cur + ' ' + word).strip()
            if font.size(trial)[0] <= max_w:
                cur = trial
                continue
            if cur:
                lines.append(cur)
                cur = ''
            for ch in word:
                if cur and font.size(cur + ch)[0] > max_w:
                    lines.append(cur)
                    cur = ''
                cur += ch
        if cur:
            lines.append(cur)
        return lines[:4]

    # ── 협동 퀘스트 추적 훅 ───────────────────────────────────────────
    def _coop_quest_on_kill(self, enemy):
        from core.coop_quests import COOP_QUESTS
        for qid, qs in self._coop_quests.items():
            if qs['state'] != 'active' or COOP_QUESTS[qid]['kind'] != 'coop_kill':
                continue
            qs['progress'] += 1
            if qs['progress'] >= COOP_QUESTS[qid]['count']:
                self._coop_quest_complete(qid)

    def _coop_quest_on_revive(self):
        from core.coop_quests import COOP_QUESTS
        for qid, qs in self._coop_quests.items():
            if qs['state'] != 'active' or COOP_QUESTS[qid]['kind'] != 'coop_revive':
                continue
            qs['progress'] += 1
            if qs['progress'] >= COOP_QUESTS[qid]['count']:
                self._coop_quest_complete(qid)

    def _coop_quest_on_floor(self, floor):
        """협동으로 도달한 층 추적 (co-op 던전에서만 의미)."""
        if not (self._coop_dungeon and self.net is not None):
            return
        from core.coop_quests import COOP_QUESTS
        for qid, qs in self._coop_quests.items():
            if qs['state'] != 'active' or COOP_QUESTS[qid]['kind'] != 'coop_floor':
                continue
            qs['progress'] = max(qs['progress'], floor)
            if qs['progress'] >= COOP_QUESTS[qid]['floor']:
                self._coop_quest_complete(qid)

    def _coop_quest_complete(self, qid):
        from core.coop_quests import qtext
        self._coop_quests[qid]['state'] = 'done'
        self.messages.append((t('quest_complete', qtext(qid, 'name')), 'good'))
        self.animator.add(BannerAnim(t('quest_complete_banner'),
                                     (140, 255, 170), y=140, size=24,
                                     duration_ms=1100))
        self.audio.play('tier_up')

    def _dialog_close(self, declined=False):
        self.audio.stop_npc_voice()
        if declined and self._dialog and self._dialog['mode'] == 'offer':
            self.audio.play('menu_select')
        self._dialog = None
        self.state = 'playing'

    def _claim_quest(self, qid):
        """보고 → 보상 지급 + 화려한 클리어 연출 (하이라이트 순간)."""
        from core.quests import QUESTS, qtext
        from entities.item import Item
        self._quests[qid]['state'] = 'claimed'
        r = QUESTS[qid]['reward']
        gold = r.get('gold', 0)
        if gold:
            self.player.gold += gold
            self.vfx_loot.spawn_gold(self.player.x, self.player.y, gold)
        stones = r.get('stones', 0)
        if stones:
            self.player.enhance_stones += stones
        # 펫 해금 보상 (예: 사냥꾼의 20층 게이팅 퀘스트)
        pet = r.get('pet')
        if pet:
            self.unlock_pet(pet)
        for key in r.get('items', ()):
            if key in self._item_data and \
                    len(self.player.inventory) < self.player.max_inventory:
                d = dict(self._item_data[key]); d['key'] = key
                self.player.add_item(Item(0, 0, d))
        self.messages.append((t('quest_reward', qtext(qid, 'name'), gold), 'good'))
        # ── 화려한 클리어 연출 ──────────────────────────────────────
        self._quest_clear_ms   = 2200
        self._quest_clear_name = qtext(qid, 'name')
        self.animator.add(BannerAnim(t('quest_reward_banner'), (255, 225, 120),
                                     y=96, size=34, duration_ms=1600))
        self.animator.particles.emit_levelup(self.player.x, self.player.y)
        self.animator.particles.emit_combo_tier(self.player.x, self.player.y,
                                                (255, 220, 120))
        self._gold_flash_ms = 520
        self._start_shake(4, 300)
        self.juice.slowmo(360, 0.35)
        self.audio.play('levelup_big')
        self.audio.play('tier_up')

    def _quest_complete_toast(self, qid):
        """목표 달성(보고 전) — 배너 + 안내 (아직 보상 전)."""
        from core.quests import qtext
        self._quests[qid]['state'] = 'done'
        self.messages.append((t('quest_complete', qtext(qid, 'name')), 'good'))
        self.animator.add(BannerAnim(t('quest_complete_banner'),
                                     (140, 255, 170), y=140, size=24,
                                     duration_ms=1100))
        self._start_punch_zoom(0.045, 130)
        self.audio.play('tier_up')

    def _quest_on_kill(self, enemy):
        """킬 추적 — kill_any / kill_key / kill_elite 퀘스트 진행."""
        from core.quests import QUESTS
        is_elite = bool(getattr(enemy, 'elite', None))
        for qid, qs in self._quests.items():
            if qs['state'] != 'active':
                continue
            k = QUESTS[qid]['kind']
            hit = (k == 'kill_any'
                   or (k == 'kill_key' and enemy.key == QUESTS[qid].get('key'))
                   or (k == 'kill_elite' and is_elite))
            if hit:
                qs['progress'] += 1
                if qs['progress'] >= QUESTS[qid]['count']:
                    self._quest_complete_toast(qid)

    # ── 2차 전직 ──────────────────────────────────────────────────────
    def _advance_on_kill(self, enemy):
        from core.subclasses import (has_advancement, ADVANCE_LEVEL,
                                      ADVANCE_KILL_REQ, ADVANCE_BOSS_REQ)
        p = self.player
        if (p is None or p.subclass or not has_advancement(p.char_class)
                or p.level < ADVANCE_LEVEL or getattr(enemy, 'is_prop', False)):
            return
        if enemy.is_boss:
            p.advance_boss = min(ADVANCE_BOSS_REQ, p.advance_boss + 1)
        else:
            p.advance_kills = min(ADVANCE_KILL_REQ, p.advance_kills + 1)
        if self._advance_ready() and not getattr(self, '_advance_notified', False):
            self._advance_notified = True
            self.messages.append((t('advance_ready'), 'good'))
            self.animator.add(BannerAnim(t('advance_ready_banner'), (255, 220, 120),
                                         y=120, size=26, duration_ms=1700))
            self.audio.play('tier_up')

    def _advance_ready(self) -> bool:
        from core.subclasses import (has_advancement, ADVANCE_LEVEL,
                                      ADVANCE_KILL_REQ, ADVANCE_BOSS_REQ)
        p = self.player
        return bool(p and not p.subclass and has_advancement(p.char_class)
                    and p.level >= ADVANCE_LEVEL
                    and p.advance_kills >= ADVANCE_KILL_REQ
                    and p.advance_boss >= ADVANCE_BOSS_REQ)

    def _class_display_name(self) -> str:
        """현재 직업 표시명 — 전직했으면 전직명, 아니면 기본 직업명."""
        p = self.player
        if p and getattr(p, 'subclass', None):
            from core.subclasses import name_key
            return t(name_key(p.subclass))
        return t('class_' + (p.char_class if p else 'warrior'))

    def _open_advance(self):
        """전직 마스터 상호작용 — 조건 미달이면 진행도 안내, 충족이면 선택 화면."""
        from core.subclasses import (has_advancement, ADVANCE_LEVEL,
                                      ADVANCE_KILL_REQ, ADVANCE_BOSS_REQ)
        p = self.player
        if p.subclass:
            self._advance_info(t('advance_done', self._class_display_name()))
            return
        if not has_advancement(p.char_class):
            self._advance_info(t('advance_none'))       # 도끼맨 등 TBD
            return
        if p.level < ADVANCE_LEVEL:
            self._advance_info(t('advance_need_level', ADVANCE_LEVEL, p.level))
            return
        if not self._advance_ready():
            self._advance_info(t('advance_progress',
                                 min(p.advance_kills, ADVANCE_KILL_REQ), ADVANCE_KILL_REQ,
                                 min(p.advance_boss, ADVANCE_BOSS_REQ), ADVANCE_BOSS_REQ))
            return
        self._advance_idx = 0
        self.state = 'advance'
        self.audio.play('shop_open')

    def _advance_info(self, text):
        self._dialog = {'qid': None, 'mode': 'info',
                        'npc_name': t('advance_master'),
                        'text': text, 'start': pygame.time.get_ticks()}
        self.state = 'dialog'
        self.audio.play('menu_select')

    def _handle_advance_action(self, action):
        from core.subclasses import choices_for
        opts = choices_for(self.player.char_class)
        if not opts:
            self.state = 'playing'; return
        ty = action['type']
        if ty == 'move':
            d = action.get('dx') or 0
            if d:
                self._advance_idx = (self._advance_idx + d) % len(opts)
                self.audio.play('menu_select')
        elif ty in ('confirm', 'attack', 'interact'):
            self._do_advance(opts[self._advance_idx % len(opts)])

    def _apply_subclass_equips(self):
        """2차 전직에 따른 기본 장착 스킬 교체."""
        sub = getattr(self.player, 'subclass', None) if self.player else None
        if sub == 'crossbow_master':
            self._equipped_skills['W'] = 'roll_strike'      # 구르기 회피 → 다음 공격 확정 크리
        elif sub == 'magic_swordsman':
            self._equipped_skills['W'] = 'elemental_burst'  # 근처 랜덤 원소 폭발
        elif sub == 'speed_mage':
            self._equipped_skills['D'] = 'arcane_barrage'   # 초고속 연발 볼트
            # W는 기본 마법사의 점멸(arcane_blink) 그대로 — SP 소모만 대폭 절감(_use_skill 참고)
        elif sub == 'berserker':
            self._equipped_skills['S'] = 'blood_rage'       # 광폭화 → 잃은 HP 비례 폭증
        elif sub == 'stormaxe':
            self._equipped_skills['A'] = 'cyclone'          # 강철 회오리 → 회전 + 사방 도끼 방사

    def _do_advance(self, subclass_id):
        from core.subclasses import apply_subclass, name_key
        if not apply_subclass(self.player, subclass_id):
            self.state = 'playing'; return
        self._apply_subclass_equips()
        nm = t(name_key(subclass_id))
        self.messages.append((t('advance_success', nm), 'good'))
        self.animator.add(BannerAnim(t('advance_banner', nm), (255, 230, 130),
                                     y=100, size=34, duration_ms=2200))
        self.animator.particles.emit_levelup(self.player.x, self.player.y)
        self._start_shake(6, 400); self._start_punch_zoom(0.07, 180)
        self.juice.slowmo(360, 0.4)
        self.audio.play('levelup_big'); self.audio.play('tier_up')
        self.state = 'playing'
        if not self._is_test_mode:
            self._do_autosave(in_town=self._in_town)

    def _lb_submit(self):
        """현재 진행 상태를 리더보드에 반영(테스트 모드 제외)."""
        if self._is_test_mode or self.player is None:
            return
        self.leaderboards.player_name = getattr(self.player, 'char_name', 'Hero')
        self.leaderboards.submit_run(int(self.floor), int(self.player.level),
                                     self.player.char_class)

    def _quest_on_floor(self, floor):
        """층 도달 추적 — 최고 층 갱신 + reach_floor 퀘스트 진행."""
        from core.quests import QUESTS
        self._max_floor_reached = max(self._max_floor_reached, floor)
        self._lb_submit()   # 리더보드: 최고 도달 층/레벨(직업별) 갱신
        for qid, qs in self._quests.items():
            if qs['state'] != 'active':
                continue
            q = QUESTS[qid]
            if q['kind'] == 'reach_floor':
                qs['progress'] = max(qs['progress'], floor)
                if qs['progress'] >= q['floor']:
                    if qid == 'rescue_girl':
                        self.messages.append((t('quest_girl_found'), 'good'))
                    self._quest_complete_toast(qid)

    def _draw_quest_markers(self, cx, cy):
        """등장한 시민 머리 위 퀘스트 마커 — ! 노랑(제안) / ? 초록(보고)."""
        from core.quests import giver_current_quest
        ts = TILE_SIZE
        bob = int(math.sin(pygame.time.get_ticks() * 0.006) * 2)
        for npc in self._town.visible_npcs():
            if 'quest' not in npc:
                continue
            qid = giver_current_quest(npc['id'], self._quests, self._max_floor_reached)
            if qid is None:
                continue
            st = self._quests[qid]['state']
            if st == 'available':
                mark, col = '!', (255, 220, 60)
            elif st == 'done':
                mark, col = '?', (120, 255, 150)
            else:
                continue
            mx = int(npc.get('fx', npc['x'] * ts)) - cx * ts + ts // 2
            my = int(npc.get('fy', npc['y'] * ts)) - cy * ts - 26 + bob
            txt = self.hud.font_md.render(mark, True, col)
            self._game_surf.blit(txt, (mx - txt.get_width() // 2, my))
        # 용병 게시판 마커 (멀티 접속 중, 제공/보고 가능할 때)
        if self.net is not None:
            from core.coop_quests import current_quest as _cq_cur
            cqid = _cq_cur(self._coop_quests)
            if cqid is not None:
                cst = self._coop_quests[cqid]['state']
                cmark = ('!', (120, 200, 255)) if cst == 'available' else \
                        (('?', (120, 255, 150)) if cst == 'done' else None)
                if cmark:
                    for npc in self._town.npcs:
                        if npc.get('id') == 'party_board':
                            mx = int(npc.get('fx', npc['x'] * ts)) - cx * ts + ts // 2
                            my = int(npc.get('fy', npc['y'] * ts)) - cy * ts - 26 + bob
                            txt = self.hud.font_md.render(cmark[0], True, cmark[1])
                            self._game_surf.blit(txt, (mx - txt.get_width() // 2, my))
                            break

    def _draw_quest_tracker(self):
        """뷰포트 좌상단 실시간 퀘스트 목표 (active/done만)."""
        from core.quests import qtext, objective_str
        y = 8
        for qid, qs in self._quests.items():
            if qs['state'] not in ('active', 'done'):
                continue
            done = qs['state'] == 'done'
            obj = objective_str(qid, qs['progress'])
            line = f"{'✔' if done else '▸'} {qtext(qid, 'name')}  {obj}"
            txt = self.hud.font_sm.render(
                line, True, (130, 255, 160) if done else (235, 225, 180))
            bg = pygame.Surface((txt.get_width() + 10, 16), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 110))
            self._game_surf.blit(bg, (6, y - 2))
            self._game_surf.blit(txt, (11, y))
            y += 18
        # 협동 퀘스트 (멀티 중, active/done) — 파랑 계열로 구분
        if self.net is not None:
            from core.coop_quests import qtext as cqt, objective_str as cobj
            for qid, qs in self._coop_quests.items():
                if qs['state'] not in ('active', 'done'):
                    continue
                done = qs['state'] == 'done'
                line = f"{'✔' if done else '◆'} {cqt(qid, 'name')}  {cobj(qid, qs['progress'])}"
                txt = self.hud.font_sm.render(
                    line, True, (130, 255, 160) if done else (170, 210, 255))
                bg = pygame.Surface((txt.get_width() + 10, 16), pygame.SRCALPHA)
                bg.fill((0, 0, 0, 110))
                self._game_surf.blit(bg, (6, y - 2))
                self._game_surf.blit(txt, (11, y))
                y += 18

    def _draw_quest_clear_overlay(self):
        """퀘스트 보고 완료 순간의 화려한 전면 연출 (골드 방사 + 이름)."""
        k = self._quest_clear_ms / 2200.0          # 1=시작 0=끝
        cx, cy = GAME_W // 2, GAME_H // 2 - 30
        # 확장하는 골드 링 2겹
        for i in range(2):
            r = int((1 - k) * 220) + i * 30
            a = int(90 * k)
            if a > 4 and r > 2:
                ring = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
                pygame.draw.circle(ring, (255, 215, 110, a), (cx, cy), r,
                                   max(2, int(6 * k)))
                self._game_surf.blit(ring, (0, 0))
        # 방사 광선 (회전)
        rays = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        tk = pygame.time.get_ticks() * 0.001
        for n in range(12):
            a = tk + n * math.pi / 6
            x2 = cx + math.cos(a) * 260
            y2 = cy + math.sin(a) * 260
            pygame.draw.line(rays, (255, 225, 130, int(45 * k)),
                             (cx, cy), (int(x2), int(y2)), 3)
        self._game_surf.blit(rays, (0, 0))
        # "✦ QUEST CLEAR ✦" + 퀘스트 이름 (팝 인 후 유지)
        if self._quest_clear_font is None:
            from core.animator import _load_font
            self._quest_clear_font = _load_font(26)
        alpha = 255 if k > 0.25 else int(255 * k / 0.25)
        title = self._quest_clear_font.render(f"✦ {t('quest_clear')} ✦", True,
                                              (255, 235, 150))
        # per-pixel alpha 안전 페이드 (set_alpha는 일부 SDL에서 직사각형 아티팩트)
        title.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        self._game_surf.blit(title, (cx - title.get_width() // 2, cy - 24))
        nm = self.hud.font_md.render(self._quest_clear_name, True, (255, 250, 220))
        nm.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        self._game_surf.blit(nm, (cx - nm.get_width() // 2, cy + 8))

    # ── 잡화점 (마을 상인): 소모품 위주, 던전 상점보다 저렴 ───────────
    def _make_town_stock(self):
        from entities.item import Item
        stock = []
        for key, price in (('health_potion', 12), ('large_health_potion', 28),
                           ('return_scroll', 22), ('repair_kit', 34),
                           ('teleport_scroll', 30), ('whirlwind_potion', 45)):
            if key in self._item_data:
                d = dict(self._item_data[key]); d['key'] = key
                stock.append((Item(0, 0, d), price))
        return stock

    # ── 여관 (주모): 휴식 + 여관밥 ────────────────────────────────────
    def _inn_rest_cost(self) -> int:
        floor = (self._dungeon_session['floor']
                 if self._dungeon_session else self.floor)
        return 15 + floor * 5

    def _handle_inn_action(self, action):
        ty = action['type']
        if ty == 'use_item' and action.get('slot') == 0:      # [1] 휴식
            cost = self._inn_rest_cost()
            if self.player.gold < cost:
                self.messages.append((t('no_gold'), 'warn'))
                self.audio.play('no_gold')
                return
            self.player.gold -= cost
            self.player.hp = self.player.max_hp
            self.player.stamina = float(self.player.stamina_max)
            self.player.drive = float(self.player.drive_max)
            self.messages.append((t('inn_rested', cost), 'good'))
            self.animator.particles.emit_heal(self.player.x, self.player.y)
            self.audio.play('skill_heal')
            self.state = 'playing'
        elif ty == 'use_item' and action.get('slot') == 1:    # [2] 여관밥
            if getattr(self.player, 'well_fed', False):
                self.messages.append((t('inn_food_already'), 'info'))
                return
            if self.player.gold < 30:
                self.messages.append((t('no_gold'), 'warn'))
                self.audio.play('no_gold')
                return
            self.player.gold -= 30
            bonus = max(5, int(self.player.max_hp * 0.10))
            self.player.max_hp += bonus
            self.player.hp = self.player.max_hp
            self.player.well_fed = True
            self.messages.append((t('inn_food_done', bonus), 'good'))
            self.animator.particles.emit_levelup(self.player.x, self.player.y)
            self.audio.play('levelup')
            self.state = 'playing'

    # ── 창고 용량 확장 (U키) ──────────────────────────────────────────
    _STORAGE_UPGRADES = {30: 500, 60: 2000, 90: 4000}   # 현재 용량 → 확장 비용 (최대 100)
    _STORAGE_MAX_CAP  = 100

    def _upgrade_storage(self):
        from core.save_load import save_storage
        cost = self._STORAGE_UPGRADES.get(self._storage_cap)
        if cost is None:
            self.messages.append((t('storage_cap_max'), 'info'))
            return
        if self.player.gold < cost:
            self.messages.append((t('no_gold'), 'warn'))
            self.audio.play('no_gold')
            return
        self.player.gold -= cost
        self._storage_cap = min(self._STORAGE_MAX_CAP, self._storage_cap + 30)
        save_storage(self._storage, self._storage_cap)
        self.messages.append((t('storage_upgraded', self._storage_cap), 'good'))
        self.audio.play('levelup')

    def _use_repair_kit(self):
        """응급 수리 키트 — 장착 방어구 각각 최대치의 50% 회복."""
        fixed = 0
        for it in self.player.equipment.values():
            if it and it.max_durability > 0 and it.durability < it.max_durability:
                it.durability = min(it.max_durability,
                                    it.durability + it.max_durability // 2)
                fixed += 1
        self.messages.append((t('repair_kit_used', fixed), 'good'))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self.audio.play('use_item')

    def _equip_burst(self, item):
        """장착 순간 아이템 색 버스트 — 상시 오버레이 대신 '입는 쾌감'으로."""
        self.animator.particles.emit_combo_tier(self.player.x, self.player.y,
                                                item.color)

    def _buy_item(self, slot):
        if slot >= len(self.dungeon.shop_items):
            return
        item, price = self.dungeon.shop_items[slot]
        if self.player.gold < price:
            self.messages.append((t('no_gold'), 'warn')); self.audio.play('no_gold'); return
        if len(self.player.inventory) >= self.player.max_inventory:
            self.messages.append((t('inv_full'), 'warn')); return
        self.player.gold -= price
        self.player.add_item(item)
        self.dungeon.shop_items.pop(slot)
        self.messages.append((t('buy_ok', item.name, price), 'good'))
        self.audio.play('buy')

    def _use_teleport(self):
        candidates = [(x, y)
                      for y in range(self.dungeon.height)
                      for x in range(self.dungeon.width)
                      if (self.dungeon.tiles[y][x].explored and
                          not self.dungeon.tiles[y][x].blocked and
                          not self.dungeon.get_enemy_at(x, y) and
                          (x, y) != (self.player.x, self.player.y))]
        if candidates:
            self.player.x, self.player.y = random.choice(candidates)
            self.messages.append((t('teleport'), 'warn'))
            self.audio.play('teleport')
            self._start_shake(3, 150)

    # ─────────────── 스킬 ─────────────────────────────────────────────
    @property
    def _skill_atk(self) -> int:
        """스킬 데미지 기준 공격력 (장신구 강화 + 위력 인챈트 포함)."""
        return int(self.player.total_attack * self.player.skill_damage_mul * self._enchant_dmg_mul)

    # ── 드라이브 캔슬 ────────────────────────────────────────────────
    def _can_drive_cancel(self) -> bool:
        """공격 후딜(쿨다운/스윙) 중 + 드라이브 1칸 이상."""
        return ((self._atk_cd_timer > 0 or self._atk_phase != 0)
                and self.player.drive >= 1.0)

    def _do_drive_cancel(self):
        """후딜 삭제 + 게이지 소모 + CANCEL! 연출. 이어지는 공격도 보너스."""
        self.player.drive -= 1.0
        self._atk_cd_timer = 0.0
        self._atk_phase = 0
        self._atk_timer = 0
        self._cancel_bonus_ms = 1200
        self._spawn_afterimage(self.player.x, self.player.y)
        self.animator.add(CalloutAnim(self.player.x, self.player.y,
                                      'CANCEL!', (120, 230, 255)))
        self._start_punch_zoom(0.035, 90)
        self.audio.play('cancel')
        # 던전 문 관문 "투기의 문": 드라이브 캔슬 누적 횟수로 진행
        if self._gate is not None and self._gate['type'] == 'drive' and self._door_locked:
            self._gate['done'] += 1
            self.messages.append((t('gate_drive_progress', self._gate['done'],
                                    self._gate['need']), 'info'))
            self._check_gate_cleared()

    # W/A/S/D 스킬 쿨다운 시스템 비활성화 — SP(스태미나) 소모 체제로 전환.
    # True로 되돌리면 기존 쿨다운 게이트가 다시 활성화된다.
    _SKILL_COOLDOWNS_ENABLED = False

    # 스킬 카테고리별 SP 소모량
    _SKILL_STAMINA_COST = {'mobility': 15, 'defense': 20, 'attack': 22,
                           'buff': 20, 'blink': 38}

    def _skill_stamina_cost(self, skill_id, stats=None):
        sdef = ALL_SKILL_DEFS[skill_id]
        final = stats if stats is not None else self._get_skill_final_stats(skill_id)
        # Leap Smash is both damage and movement; cheap dash pricing made
        # repeated AoE slams outclass the Axeman's deliberate slow swings.
        category = 'attack' if skill_id == 'leap_smash' and self._skill_link_enabled() else sdef.get('category')
        cost = self._SKILL_STAMINA_COST.get(category, 20) * final['stamina_mul']
        if (getattr(self.player, 'subclass', None) == 'speed_mage'
                and sdef.get('category') in ('mobility', 'blink')):
            cost *= 0.005 if self._legacy_sp_policy() else 0.35
        if self._skill_link_ready(skill_id):
            cost *= 0.80
        return cost

    def _single_skill_status(self, slot):
        skill_id = self._equipped_skills.get(slot)
        sdef = ALL_SKILL_DEFS.get(skill_id)
        if not sdef:
            return {'state': 'empty', 'cost': 0}
        cost = self._effective_stamina_cost(self._skill_stamina_cost(skill_id))
        state = 'ready'
        if self.player.level < sdef['level_req']:
            state = 'locked'
        elif self._SKILL_COOLDOWNS_ENABLED and not self.skills.ready(slot):
            state = 'cooldown'
        elif self.player.stamina < cost:
            state = 'sp'
        return {'state': state, 'cost': cost, 'level_req': sdef['level_req']}

    def _use_skill(self, slot):
        skill_id = self._equipped_skills.get(slot)
        if not skill_id:
            return False
        sdef = ALL_SKILL_DEFS.get(skill_id)
        if not sdef:
            return False
        if self.player.level < sdef['level_req']:
            self.messages.append((t('skill_need_level', sdef['name'], sdef['level_req']), 'warn'))
            return False
        if self._SKILL_COOLDOWNS_ENABLED and not self.skills.ready(slot):
            self.messages.append((t('skill_cd', self.skills.remaining_sec(slot)), 'info'))
            return False
        _exec_map = {
            'flash_dash':  self._exec_flash_dash,
            'steel_whirl': self._exec_steel_whirl,
            'regen_breath': self._exec_regen_breath,
            'judgment':    self._exec_judgment,
            'shadow_step': self._exec_shadow_step,
            'iron_shell':  self._exec_iron_shell,
            'flame_strike': self._exec_flame_strike,
            'life_steal':  self._exec_life_steal,
            'war_cry':     self._exec_war_cry,
            'dark_pulse':  self._exec_dark_pulse,
            'power_shot':  self._exec_power_shot,
            'roll_strike': self._exec_roll_strike,
            'elemental_burst': self._exec_elemental_burst,
            'arcane_barrage':  self._exec_arcane_barrage,
            'arrow_rain':  self._exec_arrow_rain,
            'flame_pool':  self._exec_flame_pool,
            'summon_familiar': self._exec_summon_familiar,
            'arcane_blink': self._exec_arcane_blink,
            'axe_throw':   self._exec_axe_throw,
            'berserk':     self._exec_berserk,
            'leap_smash':  self._exec_leap_smash,
            'blood_rage':  self._exec_blood_rage,
            'cyclone':     self._exec_cyclone,
        }
        fn = _exec_map.get(skill_id)
        if not fn:
            return False

        # SP 소모 (절약 인챈트가 소모량 절감)
        final = self._get_skill_final_stats(skill_id)
        linked = self._skill_link_ready(skill_id)
        cost = self._skill_stamina_cost(skill_id, final)
        before_sp = self.player.stamina
        before_delay = self._stamina_delay_ms
        if not self._spend_stamina(cost):
            return False
        spent = before_sp - self.player.stamina

        # 드라이브 캔슬: 공격 후딜 중 스킬 발동 시 후딜 삭제 + 데미지 +15%
        cancel_ok = self._can_drive_cancel()
        self._enchant_dmg_mul = final['dmg_mul'] * (1.15 if cancel_ok else 1.0)
        result = fn(slot)
        self._enchant_dmg_mul = 1.0
        if result and cancel_ok:
            self._do_drive_cancel()
        # 탄막 증강: 스킬 시전 성공 시 8방향 추가 탄막
        if result and self._aug_skill_burst and self._survival_active:
            self._aug_fire_burst()

        if result:
            if linked:
                self._skill_link_hits = 0
                self._skill_link_ms = 0
                self.animator.add(CalloutAnim(self.player.x, self.player.y,
                                              'LINK!', (120, 240, 210)))
            if not self._SKILL_COOLDOWNS_ENABLED:
                self.skills.reset(slot)   # 실행부가 건 쿨다운 즉시 해제
            if final['arcane_eligible']:
                self._arcane_window_ms = 2000
                self._arcane_last_skill = skill_id
        else:
            # 실패한 스킬은 실제 차감분만 환불 (무한 SP/아수라장 할인 포함).
            self.player.stamina = min(self.player.stamina_max,
                                      self.player.stamina + spent)
            self._stamina_delay_ms = before_delay

        return result

    # ── 기본 장착 스킬 실행 ──────────────────────────────────────────────

    def _exec_flash_dash(self, slot):
        lvl   = self._skill_levels.get('flash_dash', 1)
        stats = ALL_SKILL_DEFS['flash_dash']['upgrades'][lvl - 1]
        tiles = stats['tiles']
        stagger_ms = stats['stagger_ms']
        dirs = {'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}
        dx, dy = dirs.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        moved = 0
        hit_enemy = False
        # 쌍검사: 관통 대시 — 경로의 적을 멈추지 않고 모두 베고, 착지 시 주변까지 광역 타격
        dual = getattr(self.player, 'subclass', None) == 'dual_blade'
        struck = set()
        for _ in range(tiles):
            nx, ny = self.player.x + dx, self.player.y + dy
            enemy = self.dungeon.get_enemy_at(nx, ny)
            if enemy:
                self._player_attack(enemy, guardable=False)
                if dual and enemy.is_alive():           # 오프핸드 추가타
                    self._player_attack(enemy, dmg_mul=0.7, guardable=False)
                enemy.staggered_ms = stagger_ms
                struck.add(id(enemy))
                self.animator.add(HitFlashAnim(nx, ny, 0, (100, 180, 255)))
                hit_enemy = True
                if not dual:
                    break                               # 기본: 첫 적에서 정지
                continue                                # 쌍검사: 관통 계속
            if not self.dungeon.is_walkable(nx, ny): break
            self.player.x, self.player.y = nx, ny; moved += 1
        if dual:                                        # 착지 지점 — 쌍검 십자 난무(광역)
            px, py = self.player.x, self.player.y
            blade = (150, 220, 255)                      # 쌍검 시그니처 시안색
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                           (1, 1), (-1, -1), (1, -1), (-1, 1)):
                self.animator.add(SlashAnim(px, py, px + ox, py + oy, blade))
            self.animator.particles.emit_basic_hit(px, py)
            for e in list(self.dungeon.enemies):
                if (e.is_alive() and id(e) not in struck
                        and max(abs(e.x - px), abs(e.y - py)) <= 1):
                    self._player_attack(e, dmg_mul=0.8, guardable=False)
                    e.staggered_ms = max(e.staggered_ms, stagger_ms)
                    hit_enemy = True
        self.animator.particles.emit_dash_trail((sx, sy), (self.player.x, self.player.y))
        self._trigger_atk_anim()
        self._gain_skill_xp('flash_dash')
        if lvl >= SKILL_MAX_LEVEL and hit_enemy:
            self.skills.reset(slot)
        else:
            self.skills.trigger(slot)
        self.audio.play('skill_dash')
        self.messages.append((t('skill_dash', moved), 'warn'))
        return True

    def _exec_roll_strike(self, slot):
        """석궁 마스터 — 빠른 회피 구르기로 스쳐 지나가며 베고(즉시 데미지),
        구른 뒤 '다음 공격 확정 치명타+기절'을 장전한다."""
        lvl   = self._skill_levels.get('roll_strike', 1)
        stats = ALL_SKILL_DEFS['roll_strike']['upgrades'][lvl - 1]
        tiles = stats['tiles']
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        moved = 0
        blocker = None
        for _ in range(tiles):
            nx, ny = self.player.x + dx, self.player.y + dy
            blocker = self.dungeon.get_enemy_at(nx, ny)
            if blocker:
                break                                  # 적 앞에서 정지(관통 X, 회피용) — 대신 스쳐 벤다
            if not self.dungeon.is_walkable(nx, ny):
                break
            self.player.x, self.player.y = nx, ny
            moved += 1
        if not self._is_test_mode:
            self.dungeon.update_visibility(self.player.x, self.player.y)
        self.camera.center_on(self.player.x, self.player.y)
        self.animator.particles.emit_dash_trail((sx, sy), (self.player.x, self.player.y))
        # 구르며 스치는 일격: 앞을 막은 적 + 도착 지점 주변 적을 즉시 타격
        px, py = self.player.x, self.player.y
        struck = set()
        if blocker is not None and blocker.is_alive():
            struck.add(id(blocker))
            self.animator.add(SlashAnim(px, py, blocker.x, blocker.y, (255, 200, 80)))
            self._player_attack(blocker, dmg_mul=0.9, guardable=False)
        for e in list(self.dungeon.enemies):
            if e.is_alive() and id(e) not in struck and max(abs(e.x - px), abs(e.y - py)) <= 1:
                struck.add(id(e))
                self.animator.add(SlashAnim(px, py, e.x, e.y, (255, 200, 80)))
                self._player_attack(e, dmg_mul=0.9, guardable=False)
        if struck:
            self.animator.particles.emit_basic_hit(px, py)
        # 다음 공격 장전: 확정 치명타 + 기절 (구르기 자체의 스침 타격에는 적용 안 됨)
        self._cbm_primed_ms  = stats['primed_ms']
        self._cbm_primed_stun = stats['stun_ms']
        self._trigger_atk_anim()
        self._gain_skill_xp('roll_strike')
        self.skills.trigger(slot)
        self.audio.play('skill_dash')
        self.messages.append((t('skill_roll_primed', moved), 'warn'))
        return True

    # 원소 폭발 원소별: (id, 색, 부가효과)
    _BURST_ELEMS = (('bolt', (255, 240, 130)), ('fire', (255, 120, 45)),
                    ('water', (90, 170, 255)), ('wind', (170, 245, 190)))

    def _exec_elemental_burst(self, slot):
        """마검사 — 주변에 랜덤 원소(번개/불/물/바람) 폭발을 여러 번 일으켜 광역 피해."""
        lvl   = self._skill_levels.get('elemental_burst', 1)
        stats = ALL_SKILL_DEFS['elemental_burst']['upgrades'][lvl - 1]
        rmax, bursts, mul = stats['radius'], stats['bursts'], stats['mul']
        p = self.player
        self._start_shake(4, 220)
        self.animator.particles.emit_power_hit(p.x, p.y)
        hit_any = False
        for _ in range(bursts):
            # 플레이어 주변 랜덤 지점에 원소 폭발
            ex = p.x + random.randint(-rmax, rmax)
            ey = p.y + random.randint(-rmax, rmax)
            if not self.dungeon.in_bounds(ex, ey):
                ex, ey = p.x, p.y
            elem, col = random.choice(self._BURST_ELEMS)
            self.animator.add(ShockwaveAnim(ex, ey, color=col, rmax=1.8, dur=340))
            self.animator.add(BoltAnim(p.x, p.y, ex, ey, col))
            self.animator.particles.emit_basic_hit(ex, ey)
            for e in list(self.dungeon.enemies):
                if e.is_alive() and max(abs(e.x - ex), abs(e.y - ey)) <= 1:
                    self._player_attack(e, dmg_mul=mul, guardable=False)
                    hit_any = True
                    if not e.is_alive():
                        continue
                    if elem == 'fire':
                        self._apply_burn(e, dps=max(2, p.total_attack // 4), ms=2200, col=col)
                    elif elem == 'water':
                        e.slowed_ms = max(getattr(e, 'slowed_ms', 0), 1800)
                    elif elem == 'bolt':
                        e.staggered_ms = max(e.staggered_ms, 500)
        self._trigger_atk_anim()
        self._gain_skill_xp('elemental_burst')
        self.skills.trigger(slot)
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_elem_burst'), 'warn'))
        return True

    def _exec_arcane_barrage(self, slot):
        """스피드 마법사 — 전방으로 마법 볼트를 초고속 연발(스피디한 스킬)."""
        lvl   = self._skill_levels.get('arcane_barrage', 1)
        stats = ALL_SKILL_DEFS['arcane_barrage']['upgrades'][lvl - 1]
        shots, rng, mul = stats['shots'], stats['range'], stats['mul']
        p = self.player
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        col = self._MAGE_BOLT_COL
        hit_any = False
        for s in range(shots):
            # 매 발마다 ±1 좌우 산탄 → 빠른 연발 느낌
            perp = (0, 0) if shots == 1 else random.choice([(-dy, dx), (0, 0), (dy, -dx)])
            end = (p.x, p.y); hit = None
            for i in range(1, rng + 1):
                cx, cy = p.x + dx * i + perp[0], p.y + dy * i + perp[1]
                if not self.dungeon.in_bounds(cx, cy) or self.dungeon.tiles[cy][cx].block_sight:
                    break
                end = (cx, cy)
                e = self.dungeon.get_enemy_at(cx, cy)
                if e and e.is_alive():
                    hit = e; break
            self.animator.add(MagicBoltAnim(p.x, p.y, end[0], end[1], self._facing, col))
            if hit:
                self._player_attack(hit, dmg_mul=mul, guardable=False)
                hit_any = True
        self._trigger_atk_anim()
        self._gain_skill_xp('arcane_barrage')
        self.skills.trigger(slot)
        self.audio.play('bow_shoot')
        self.messages.append((t('skill_barrage', shots), 'warn'))
        return True

    def _exec_arcane_blink(self, slot):
        """마법사 점멸 — 벽을 무시하고 사거리 내 가장 먼 착지 가능 칸으로 순간이동."""
        lvl   = self._skill_levels.get('arcane_blink', 1)
        stats = ALL_SKILL_DEFS['arcane_blink']['upgrades'][lvl - 1]
        tiles = stats['tiles']
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        # 먼 칸부터 검사 — 벽은 통과하되 착지는 바닥·적 없는 칸에만
        dest = None
        for i in range(tiles, 0, -1):
            nx, ny = sx + dx * i, sy + dy * i
            if not self.dungeon.in_bounds(nx, ny):
                continue
            if self.dungeon.tiles[ny][nx].blocked:
                continue
            if self.dungeon.get_enemy_at(nx, ny):
                continue
            dest = (nx, ny)
            break
        if dest is None:
            self.messages.append((t('skill_blink_fail'), 'info'))
            return False                       # 착지 불가 → 디스패치가 SP 환불
        # 순간이동 연출: 출발/도착 파티클 + 마법 궤적
        self.animator.particles.emit_death(sx, sy, (150, 110, 245))
        self.animator.add(MagicBoltAnim(sx, sy, dest[0], dest[1], self._facing,
                                        (170, 130, 250)))
        self.player.x, self.player.y = dest
        self.camera.center_on(dest[0], dest[1])
        if not self._is_test_mode:
            self.dungeon.update_visibility(dest[0], dest[1])
        self.animator.particles.emit_heal(dest[0], dest[1])
        self._trigger_atk_anim()
        self._gain_skill_xp('arcane_blink')
        self.skills.trigger(slot)
        self.audio.play('teleport')
        self.messages.append((t('skill_blink', abs(dest[0] - sx) + abs(dest[1] - sy)),
                              'warn'))
        return True

    # ── 도끼맨 전용 스킬 ──────────────────────────────────────────────
    def _apply_lifesteal(self, dmg):
        """광폭화/라그나로크 중이면 가한 피해의 일부를 흡혈로 회복."""
        p = self.player
        if p.lifesteal_ms > 0 and dmg > 0:
            p.hp = min(p.max_hp, p.hp + max(1, int(dmg * p.lifesteal_pct)))

    _AXE_ABANDON_CD = 10000   # 회수 안 하고 재투척 시 쿨타임(ms)

    def _exec_axe_throw(self, slot):
        """도끼 투척 — 직선 강타 후 바닥에 낙하.
        회수하면 즉시 재투척(+SP). 회수 안 하고 던지면 새 도끼를 쓰되 10초 쿨."""
        if self._axe_throw_cd_ms > 0:
            self.messages.append((t('axe_cd', self._axe_throw_cd_ms / 1000.0), 'info'))
            return False
        abandoned = self._thrown_axe is not None   # 회수 안 한 도끼가 있으면 버리고 새로
        lvl = self._skill_levels.get('axe_throw', 1)
        stats = ALL_SKILL_DEFS['axe_throw']['upgrades'][lvl - 1]
        rng, mul = stats['range'], stats['mul']
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        land = (sx, sy)
        hits = 0
        for i in range(1, rng + 1):
            nx, ny = sx + dx * i, sy + dy * i
            if not self.dungeon.in_bounds(nx, ny) or self.dungeon.tiles[ny][nx].blocked:
                break
            enemy = self.dungeon.get_enemy_at(nx, ny)
            if enemy:
                dmg = roll_damage(self._skill_atk, enemy.defense, mul)
                enemy.take_damage(dmg); enemy.on_hurt(sx, sy)
                self._apply_lifesteal(dmg)
                self.animator.add(HitFlashAnim(nx, ny, dmg, (255, 150, 70)))
                self.animator.particles.emit_power_hit(nx, ny)
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
            land = (nx, ny)
        self._thrown_axe = {'x': land[0], 'y': land[1]}
        self.animator.add(MagicBoltAnim(sx, sy, land[0], land[1], self._facing, (235, 170, 90)))
        self._trigger_atk_anim()
        self._gain_skill_xp('axe_throw', hits)
        self.skills.trigger(slot)
        self.audio.play('skill_whirl')
        if abandoned:
            self._axe_throw_cd_ms = self._AXE_ABANDON_CD   # 회수 안 함 → 10초 쿨
            self.messages.append((t('axe_abandon_cd'), 'warn'))
        else:
            self.messages.append((t('axe_thrown', hits) if hits else t('axe_thrown_miss'),
                                  'warn' if hits else 'info'))
        return True

    _AXE_RECALL_SP = 30   # 도끼 회수 시 SP 회복량(투척 비용보다 커서 순이득)

    def _retrieve_axe(self):
        """던져진 도끼 회수 — SP 회복 + 쿨 초기화 + 다시 던질 수 있게 됨."""
        self._thrown_axe = None
        self._axe_throw_cd_ms = 0        # 회수하면 쿨 초기화(회수 보상)
        p = self.player
        p.stamina = min(p.stamina_max, p.stamina + self._AXE_RECALL_SP)
        self.animator.add(CalloutAnim(self.player.x, self.player.y,
                                      t('axe_recall_sp', self._AXE_RECALL_SP),
                                      (245, 200, 110)))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self.audio.play('pickup')

    def _exec_berserk(self, slot):
        """광폭화 — 공속↑ + 흡혈 + 공격력↑ 자가 버프 (느린 공속 보완)."""
        lvl = self._skill_levels.get('berserk', 1)
        s = ALL_SKILL_DEFS['berserk']['upgrades'][lvl - 1]
        p = self.player
        p.aspd_buff_ms = s['dur_ms'];  p.aspd_buff_pct = s['aspd_pct']
        p.lifesteal_ms = s['dur_ms'];  p.lifesteal_pct = s['lifesteal_pct']
        p.atk_bonus_ms = max(p.atk_bonus_ms, s['dur_ms'])
        p.atk_bonus_pct = max(p.atk_bonus_pct, s['atk_pct'])
        self.animator.add(BannerAnim(t('skill_berserk'), (235, 80, 60), size=24))
        self.animator.particles.emit_power_hit(p.x, p.y)
        self._white_flash_ms = 80
        self._gain_skill_xp('berserk')
        self.skills.trigger(slot)
        self.audio.play('levelup')
        return True

    def _exec_blood_rage(self, slot):
        """피의 격노(광전사 전용) — berserk 변형: 잃은 HP 비례로 공격력·흡혈 폭증."""
        lvl = self._skill_levels.get('blood_rage', 1)
        s = ALL_SKILL_DEFS['blood_rage']['upgrades'][lvl - 1]
        p = self.player
        missing = (1.0 - p.hp / p.max_hp) if p.max_hp else 0.0
        missing = max(0.0, min(1.0, missing))
        atk = s['atk_pct'] + s['rage_atk'] * missing
        ls  = s['lifesteal_pct'] + s['rage_ls'] * missing
        p.aspd_buff_ms = s['dur_ms'];  p.aspd_buff_pct = s['aspd_pct']
        p.lifesteal_ms = s['dur_ms'];  p.lifesteal_pct = ls
        p.atk_bonus_ms = max(p.atk_bonus_ms, s['dur_ms'])
        p.atk_bonus_pct = max(p.atk_bonus_pct, atk)
        self.animator.add(BannerAnim(t('skill_blood_rage', int(atk * 100)),
                                     (200, 40, 40), size=24))
        self.animator.particles.emit_power_hit(p.x, p.y)
        self._white_flash_ms = 90
        self._start_shake(4, 180)
        self._gain_skill_xp('blood_rage')
        self.skills.trigger(slot)
        self.audio.play('levelup')
        return True

    def _exec_cyclone(self, slot):
        """사이클론(폭풍 도끼 전용) — 광역 회전 타격 + 8방향 도끼 방사."""
        lvl = self._skill_levels.get('cyclone', 1)
        s = ALL_SKILL_DEFS['cyclone']['upgrades'][lvl - 1]
        radius, mul   = s['radius'], s['mul']
        trange, tmul  = s['throw_range'], s['throw_mul']
        px, py = self.player.x, self.player.y
        hits = 0
        # 1) 광역 회전 타격 (반경 R)
        for ddx in range(-radius, radius + 1):
            for ddy in range(-radius, radius + 1):
                if ddx == 0 and ddy == 0:
                    continue
                nx, ny = px + ddx, py + ddy
                enemy = self.dungeon.get_enemy_at(nx, ny)
                if not enemy:
                    continue
                dmg = roll_damage(self._skill_atk, enemy.defense, mul)
                enemy.take_damage(dmg); enemy.on_hurt(px, py)
                self._apply_lifesteal(dmg)
                self.animator.add(HitFlashAnim(nx, ny, dmg, (255, 180, 60)))
                self.animator.particles.emit_basic_hit(nx, ny)
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
        # 2) 8방향 도끼 방사 (직선 N칸)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (1, -1), (-1, 1), (-1, -1)):
            facing = self._DIR_NAME.get((dx, dy), 'right' if dx >= 0 else 'left')
            land = (px, py)
            for i in range(1, trange + 1):
                nx, ny = px + dx * i, py + dy * i
                if not self.dungeon.in_bounds(nx, ny) or self.dungeon.tiles[ny][nx].blocked:
                    break
                enemy = self.dungeon.get_enemy_at(nx, ny)
                if enemy:
                    dmg = roll_damage(self._skill_atk, enemy.defense, tmul)
                    enemy.take_damage(dmg); enemy.on_hurt(px, py)
                    self._apply_lifesteal(dmg)
                    self.animator.add(HitFlashAnim(nx, ny, dmg, (255, 150, 70)))
                    self.animator.particles.emit_power_hit(nx, ny)
                    hits += 1
                    if not enemy.is_alive():
                        self._on_enemy_killed(enemy)
                land = (nx, ny)
            self.animator.add(MagicBoltAnim(px, py, land[0], land[1], facing, (235, 170, 90)))
        self.animator.add(WhirlAnim(px, py))
        self.animator.particles.emit_whirl(px, py)
        self._start_shake(5, 200)
        self._trigger_atk_anim()
        self._gain_skill_xp('cyclone', hits)
        self.skills.trigger(slot)
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_cyclone', hits) if hits else t('skill_whirl_m'),
                               'warn' if hits else 'info'))
        return True

    def _exec_leap_smash(self, slot):
        """도약 강타 — 방향으로 도약 후 착지 지점 광역 강타."""
        lvl = self._skill_levels.get('leap_smash', 1)
        s = ALL_SKILL_DEFS['leap_smash']['upgrades'][lvl - 1]
        tiles, radius, mul = s['tiles'], s['radius'], s['mul']
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        dest = (sx, sy)
        for i in range(1, tiles + 1):
            nx, ny = sx + dx * i, sy + dy * i
            if not self.dungeon.in_bounds(nx, ny) or self.dungeon.tiles[ny][nx].blocked:
                break
            if self.dungeon.get_enemy_at(nx, ny):
                break
            dest = (nx, ny)
        self.player.x, self.player.y = dest
        self.camera.center_on(*dest)
        if not self._is_test_mode:
            self.dungeon.update_visibility(*dest)
        self.animator.particles.emit_dash_trail((sx, sy), dest)
        hits = 0
        for ddx in range(-radius, radius + 1):
            for ddy in range(-radius, radius + 1):
                if ddx == 0 and ddy == 0:
                    continue
                nx, ny = dest[0] + ddx, dest[1] + ddy
                enemy = self.dungeon.get_enemy_at(nx, ny)
                if not enemy:
                    continue
                dmg = roll_damage(self._skill_atk, enemy.defense, mul)
                enemy.take_damage(dmg); enemy.on_hurt(*dest)
                self._apply_lifesteal(dmg)
                self.animator.add(HitFlashAnim(nx, ny, dmg, (255, 150, 70)))
                self.animator.particles.emit_basic_hit(nx, ny)
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
        self.animator.add(WhirlAnim(dest[0], dest[1]))
        self.animator.particles.emit_whirl(*dest)
        self._start_shake(6, 220)
        self._trigger_atk_anim()
        self._gain_skill_xp('leap_smash', hits)
        self.skills.trigger(slot)
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_leap', hits), 'warn'))
        return True

    _RAGNAROK_AURA_TICK = 260   # 오라 접촉 데미지 간격(ms)

    def _update_ragnarok_aura(self, dt):
        """라그나로크 중 — 인접(반경1) 적에게 주기적 접촉 데미지(닿기만 해도)."""
        self._ragnarok_aura_t += dt
        if self._ragnarok_aura_t < self._RAGNAROK_AURA_TICK:
            return
        self._ragnarok_aura_t = 0.0
        px, py = self.player.x, self.player.y
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                if ddx == 0 and ddy == 0:
                    continue
                enemy = self.dungeon.get_enemy_at(px + ddx, py + ddy)
                if not enemy or not enemy.is_alive():
                    continue
                dmg = max(1, int(roll_damage(self.player.total_attack, enemy.defense, 0.6)))
                enemy.take_damage(dmg); enemy.on_hurt(px, py)
                self._apply_lifesteal(dmg)
                self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, (255, 130, 60)))
                self.animator.particles.emit_basic_hit(enemy.x, enemy.y)
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)

    def _draw_ragnarok_aura(self, cx, cy):
        """라그나로크 중 플레이어 주위 맥동하는 화염 오라."""
        ts = TILE_SIZE
        s = self._game_surf
        px = (self.player.x - cx) * ts + ts // 2
        py = (self.player.y - cy) * ts + ts // 2
        tk = pygame.time.get_ticks()
        for ring in range(3):
            r = int(ts * (1.0 + ring * 0.55) + 4 * math.sin(tk / 130.0 + ring))
            a = int(90 - ring * 26 + 30 * math.sin(tk / 90.0 + ring * 1.7))
            if a <= 0:
                continue
            glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            col = (255, 120 - ring * 20, 40, max(0, a))
            pygame.draw.circle(glow, col, (r, r), r, 3)
            s.blit(glow, (px - r, py - r), special_flags=pygame.BLEND_ADD)

    def _ragnarok_swing(self):
        """라그나로크 중 기본 휘두르기 — 중거리(반경 2) 광역 강타."""
        if not self._pay_basic_attack(self._STAMINA_COST['slash']):
            return False
        self._trigger_atk_anim()
        px, py = self.player.x, self.player.y
        self.animator.add(WhirlAnim(px, py))
        self.animator.particles.emit_whirl(px, py)
        hits = 0
        landed = False
        for ddx in range(-2, 3):
            for ddy in range(-2, 3):
                if ddx == 0 and ddy == 0:
                    continue
                enemy = self.dungeon.get_enemy_at(px + ddx, py + ddy)
                if not enemy or not enemy.is_alive():
                    continue
                dmg = max(1, int(roll_damage(self.player.total_attack, enemy.defense, 1.4)))
                hp_before = enemy.hp
                enemy.take_damage(dmg); enemy.on_hurt(px, py)
                landed = self._basic_damage_hit(enemy, hp_before) or landed
                self._apply_lifesteal(dmg)
                self.animator.add(SlashAnim(px, py, px + ddx, py + ddy, (255, 130, 60)))
                self.animator.add(HitFlashAnim(px + ddx, py + ddy, dmg, (255, 90, 60)))
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
        self._recover_basic_sp(landed)
        self._atk_cd_timer = self.player.atk_cooldown_ms
        self.audio.play('skill_whirl')
        return True

    def _skill_ultimate_ragnarok(self):
        """라그나로크(도끼맨 R) — 수 초간 무적 + 이동·공격 강화 + 중거리 광역 휘두르기."""
        dur = 5000
        p = self.player
        p.invincible_ms = max(p.invincible_ms, dur)
        self._ragnarok_ms = dur
        self._ragnarok_aura_t = 0.0            # 접촉 오라 데미지 틱 누적
        p.aspd_buff_ms = max(p.aspd_buff_ms, dur); p.aspd_buff_pct = max(p.aspd_buff_pct, 0.8)
        p.lifesteal_ms = max(p.lifesteal_ms, dur); p.lifesteal_pct = max(p.lifesteal_pct, 0.3)
        p.move_buff_ms = max(p.move_buff_ms, dur); p.move_buff_pct = max(p.move_buff_pct, 0.6)
        self.animator.add(BannerAnim(t('ult_ragnarok'), (255, 90, 50), size=30))
        self.animator.particles.emit_levelup(p.x, p.y)
        self._start_punch_zoom(0.08, 200)
        self._start_shake(7, 400)
        self.skills.trigger('R')
        self.audio.play('levelup_big')
        self.messages.append((t('ult_ragnarok'), 'good'))
        return True

    def _exec_steel_whirl(self, slot, no_cooldown=False):
        lvl    = self._skill_levels.get('steel_whirl', 1)
        stats  = ALL_SKILL_DEFS['steel_whirl']['upgrades'][lvl - 1]
        radius = stats['radius']
        mul    = stats['mul']
        dirs = [(ddx, ddy) for ddx in range(-radius, radius+1)
                for ddy in range(-radius, radius+1)
                if not (ddx == 0 and ddy == 0)]
        hits = 0
        for ddx, ddy in dirs:
            nx, ny = self.player.x+ddx, self.player.y+ddy
            enemy = self.dungeon.get_enemy_at(nx, ny)
            if not enemy: continue
            crit = random.random() < 0.1
            dmg  = roll_damage(self._skill_atk, enemy.defense, mul)
            if crit: dmg *= 2
            enemy.take_damage(dmg)
            self.animator.add(SlashAnim(self.player.x, self.player.y, nx, ny, (255,180,60)))
            self.animator.add(HitFlashAnim(nx, ny, dmg, (255,80,80)))
            self.animator.particles.emit_basic_hit(nx, ny)
            hits += 1
            if not enemy.is_alive():
                self._on_enemy_killed(enemy)
        self.animator.add(WhirlAnim(self.player.x, self.player.y))
        self.animator.particles.emit_whirl(self.player.x, self.player.y)
        if not no_cooldown:
            self._gain_skill_xp('steel_whirl', hits)
            self.skills.trigger(slot)
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_whirl_h', hits) if hits else t('skill_whirl_m'),
                               'warn' if hits else 'info'))
        return True

    def _skill_whirl(self, no_cooldown=False):
        """whirlwind 아이템 사용 시 호환용 — steel_whirl을 A 슬롯으로 직접 발동."""
        return self._exec_steel_whirl('A', no_cooldown=no_cooldown)

    def _exec_regen_breath(self, slot):
        lvl   = self._skill_levels.get('regen_breath', 1)
        stats = ALL_SKILL_DEFS['regen_breath']['upgrades'][lvl - 1]
        amt   = max(1, int(self.player.max_hp * stats['heal_pct']))
        self.player.heal(amt)
        self.player.heal_def_bonus = stats['def_bonus']
        self.player.heal_def_ms   = stats['def_ms']
        self.animator.add(HealAnim(self.player.x, self.player.y))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self._gain_skill_xp('regen_breath')
        self.skills.trigger(slot)
        self.audio.play('skill_heal')
        self.messages.append((t('skill_heal', amt), 'good'))
        self.messages.append((t('skill_regen_def', stats['def_bonus'], stats['def_ms']//1000), 'good'))
        return True

    def _exec_judgment(self, slot):
        lvl   = self._skill_levels.get('judgment', 1)
        stats = ALL_SKILL_DEFS['judgment']['upgrades'][lvl - 1]
        mul   = stats['mul']
        crit_chance = stats['crit']
        dirs = {'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}
        dx, dy = dirs.get(self._facing, (0, 1))
        tx, ty = self.player.x + dx, self.player.y + dy
        enemy  = self.dungeon.get_enemy_at(tx, ty)
        self._trigger_atk_anim()
        self.animator.add(AttackSwingAnim(self.player.x, self.player.y, self._facing, hit=bool(enemy)))
        if not enemy:
            self.audio.play('swing')
            self.skills.trigger(slot)
            self.messages.append((t('skill_power_miss'), 'info'))
            return True
        crit = random.random() < crit_chance
        dmg  = roll_damage(self._skill_atk, enemy.defense, mul)
        if crit: dmg = int(dmg * 1.5)
        enemy.take_damage(dmg)
        self.animator.add(HitFlashAnim(tx, ty, dmg, (255, 120, 50)))
        self.animator.particles.emit_power_hit(tx, ty)
        if crit:
            self.audio.play('crit')
            self.messages.append((t('crit_hit', enemy.name, dmg), 'bad'))
        else:
            self.audio.play('attack')
            self.messages.append((t('skill_power', enemy.name, dmg), 'warn'))
        if not enemy.is_alive():
            self._on_enemy_killed(enemy)
        self._gain_skill_xp('judgment')
        self.skills.trigger(slot)
        return True

    # ── 추가 스킬 실행 ────────────────────────────────────────────────────

    def _exec_shadow_step(self, slot):
        lvl = self._skill_levels.get('shadow_step', 1)
        stats = ALL_SKILL_DEFS['shadow_step']['upgrades'][lvl - 1]
        tiles = stats['tiles']
        stagger_ms = [500, 800, 1000][lvl - 1]
        dirs = {'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}
        dx, dy = dirs.get(self._facing, (0, 1))
        sx, sy = self.player.x, self.player.y
        dest_x, dest_y = sx, sy
        for _ in range(tiles):
            nx, ny = dest_x + dx, dest_y + dy
            if not self.dungeon.is_walkable(nx, ny):
                break
            if self.dungeon.get_enemy_at(nx, ny):
                dest_x, dest_y = nx, ny
                break
            dest_x, dest_y = nx, ny
        enemy = self.dungeon.get_enemy_at(dest_x, dest_y)
        if enemy:
            enemy.staggered_ms = stagger_ms
            self.animator.add(HitFlashAnim(dest_x, dest_y, 0, (180, 100, 255)))
        else:
            self.player.x, self.player.y = dest_x, dest_y
        self.animator.particles.emit_dash_trail((sx, sy), (dest_x, dest_y))
        self._gain_skill_xp('shadow_step')
        self.skills.trigger(slot)
        self.audio.play('skill_dash')
        self.messages.append((t('skill_shadow_step'), 'warn'))
        return True

    def _exec_iron_shell(self, slot):
        lvl = self._skill_levels.get('iron_shell', 1)
        stats = ALL_SKILL_DEFS['iron_shell']['upgrades'][lvl - 1]
        self.player.damage_reduce_pct = stats['reduce']
        self.player.damage_reduce_ms  = stats['duration_ms']
        self.animator.add(HealAnim(self.player.x, self.player.y))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self._gain_skill_xp('iron_shell')
        self.skills.trigger(slot)
        self.audio.play('skill_heal')
        self.messages.append((t('skill_iron_shell', int(stats["reduce"]*100), stats["duration_ms"]//1000), 'good'))
        return True

    def _exec_flame_strike(self, slot):
        lvl = self._skill_levels.get('flame_strike', 1)
        stats = ALL_SKILL_DEFS['flame_strike']['upgrades'][lvl - 1]
        range_ = stats['range']
        mul = stats['mul']
        dirs = {'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}
        dx, dy = dirs.get(self._facing, (0, 1))
        hits = 0
        for i in range(1, range_ + 1):
            nx, ny = self.player.x + dx*i, self.player.y + dy*i
            if not self.dungeon.in_bounds(nx, ny):
                break
            self.animator.add(BoltAnim(self.player.x, self.player.y, nx, ny, (255, 140, 40)))
            if not self.dungeon.is_walkable(nx, ny) and not self.dungeon.get_enemy_at(nx, ny):
                break
            enemy = self.dungeon.get_enemy_at(nx, ny)
            if enemy:
                dmg = roll_damage(self._skill_atk, enemy.defense, mul)
                enemy.take_damage(dmg)
                self.animator.add(HitFlashAnim(nx, ny, dmg, (255, 140, 40)))
                self.animator.particles.emit_power_hit(nx, ny)
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
        self._gain_skill_xp('flame_strike', max(1, hits))
        self.skills.trigger(slot)
        self.audio.play('skill_dash')
        self.messages.append((t('skill_flame_hit', hits) if hits else t('skill_flame_miss'),
                               'warn' if hits else 'info'))
        return True

    # ── 궁수 스킬 ──────────────────────────────────────────────────────
    def _exec_power_shot(self, slot):
        lvl = self._skill_levels.get('power_shot', 1)
        stats = ALL_SKILL_DEFS['power_shot']['upgrades'][lvl - 1]
        rng, mul = stats['range'], stats['mul']
        sub = getattr(self.player, 'subclass', None)
        ice = sub == 'crossbow_master'   # 석궁마스터의 유도 강사격만 얼음화살
        px, py = self.player.x, self.player.y
        ux, uy = self._DIRS.get(self._facing, (0, 1))
        # 석궁 마스터: 관통 강사격도 유도탄처럼 가장 가까운 적을 향해 정밀 조준
        # (대각선 위치도 실수 방향벡터로 정확히 관통하도록 계산)
        if sub == 'crossbow_master':
            tgt = self._find_homing_target('nearest', require_los=False)
            if tgt is not None:
                self._facing = self._aim_dir_to(tgt.x, tgt.y)   # 캐릭터 연출 회전
                tdx, tdy = tgt.x - px, tgt.y - py
                dist = max(1.0, math.hypot(tdx, tdy))
                ux, uy = tdx / dist, tdy / dist
        end = (px, py)
        hits = 0
        hit_ids = set()
        fx, fy = float(px), float(py)
        for i in range(1, rng + 1):
            fx += ux; fy += uy
            nx, ny = round(fx), round(fy)
            if not self.dungeon.in_bounds(nx, ny) or self.dungeon.tiles[ny][nx].block_sight:
                break
            end = (nx, ny)
            e = self.dungeon.get_enemy_at(nx, ny)
            if e and id(e) not in hit_ids:
                hit_ids.add(id(e))
                dmg = roll_damage(self._skill_atk, e.defense, mul)
                e.take_damage(dmg)
                self.animator.add(HitFlashAnim(nx, ny, dmg, (255, 170, 60)))
                self.animator.particles.emit_power_hit(nx, ny)
                if ice and e.is_alive():
                    e.slowed_ms = max(getattr(e, 'slowed_ms', 0), 1400)
                hits += 1
                if not e.is_alive():
                    self._on_enemy_killed(e)
                # 관통 — 멈추지 않고 계속 진행
        col = (150, 220, 255) if ice else (255, 190, 90)
        self.animator.add(ArrowAnim(px, py, end[0], end[1], self._facing, col))
        self._trigger_atk_anim()
        self._start_shake(2, 130)
        self._gain_skill_xp('power_shot', max(1, hits))
        self.skills.trigger(slot)
        self.audio.play('bow_shoot')
        self.messages.append((t('skill_power_shot', hits) if hits
                              else t('skill_power_shot_miss'),
                              'warn' if hits else 'info'))
        return True

    def _exec_arrow_rain(self, slot):
        import random as _r
        lvl = self._skill_levels.get('arrow_rain', 1)
        stats = ALL_SKILL_DEFS['arrow_rain']['upgrades'][lvl - 1]
        radius, mul = stats['radius'], stats['mul']
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        cx = self.player.x + dx * (radius + 1)     # 전방 지역 중심
        cy = self.player.y + dy * (radius + 1)
        hits = 0
        for ddx in range(-radius, radius + 1):
            for ddy in range(-radius, radius + 1):
                if abs(ddx) + abs(ddy) > radius:
                    continue
                tx, ty = cx + ddx, cy + ddy
                if not self.dungeon.in_bounds(tx, ty):
                    continue
                e = self.dungeon.get_enemy_at(tx, ty)
                if e:
                    dmg = roll_damage(self._skill_atk, e.defense, mul)
                    e.take_damage(dmg)
                    self.animator.add(HitFlashAnim(tx, ty, dmg, (120, 200, 255)))
                    hits += 1
                    if not e.is_alive():
                        self._on_enemy_killed(e)
        for _ in range(12):                        # 화살 낙하 연출
            ox = _r.uniform(-radius, radius)
            oy = _r.uniform(-radius, radius)
            self.animator.add(ArrowAnim(cx + ox, cy - 5, cx + ox, cy + oy,
                                        'down', (150, 210, 255)))
        self.animator.particles.emit_frost_hit(cx, cy)
        self._trigger_atk_anim()
        self._gain_skill_xp('arrow_rain', max(1, hits))
        self.skills.trigger(slot)
        self.audio.play('bow_shoot')
        self.messages.append((t('skill_arrow_rain', hits) if hits
                              else t('skill_arrow_rain_miss'),
                              'warn' if hits else 'info'))
        return True

    # ── 마법사 스킬 ────────────────────────────────────────────────────
    def _exec_flame_pool(self, slot):
        lvl = self._skill_levels.get('flame_pool', 1)
        stats = ALL_SKILL_DEFS['flame_pool']['upgrades'][lvl - 1]
        r, base_dps, zone_ms = stats['radius'], stats['dps'], stats['zone_ms']
        # 스킬 공격력에 비례해 dps 스케일 (후반에도 유효)
        dps = base_dps + max(0, self._skill_atk // 8)
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        zx = self.player.x + dx * (r + 1)
        zy = self.player.y + dy * (r + 1)
        self._spawn_dot_zone(zx, zy, r, dps, zone_ms, col=(255, 120, 40))
        # 즉시 첫 점화 + 연출
        for e in self.dungeon.enemies:
            if e.is_alive() and abs(e.x - zx) <= r and abs(e.y - zy) <= r:
                self._apply_burn(e, dps=dps, ms=zone_ms, col=(255, 120, 40))
        self.animator.add(MagicBoltAnim(self.player.x, self.player.y, zx, zy,
                                        self._facing, (255, 140, 50)))
        self.animator.particles.emit_fireball_hit(zx, zy)
        self._gain_skill_xp('flame_pool', 2)
        self.skills.trigger(slot)
        self.audio.play('skill_dash')
        self.messages.append((t('skill_flame_pool'), 'warn'))
        return True

    def _exec_summon_familiar(self, slot):
        lvl = self._skill_levels.get('summon_familiar', 1)
        stats = ALL_SKILL_DEFS['summon_familiar']['upgrades'][lvl - 1]
        # 소환 상한(과다 방지)
        room = max(0, 4 - len(self._summons))
        n = min(stats['count'], room)
        if n <= 0:
            self.messages.append((t('skill_summon_full'), 'info'))
            return False
        placed = self._spawn_summon(n, stats['summon_ms'], stats['mul'])
        if not placed:
            self.messages.append((t('skill_summon_blocked'), 'info'))
            return False
        self._gain_skill_xp('summon_familiar', 2)
        self.skills.trigger(slot)
        self.audio.play('skill_heal')
        self.messages.append((t('skill_summon', placed), 'good'))
        return True

    def _exec_life_steal(self, slot):
        lvl = self._skill_levels.get('life_steal', 1)
        stats = ALL_SKILL_DEFS['life_steal']['upgrades'][lvl - 1]
        radius = stats['radius']
        steal_pct = stats['steal_pct']
        dirs = [(ddx, ddy) for ddx in range(-radius, radius+1)
                for ddy in range(-radius, radius+1)
                if not (ddx == 0 and ddy == 0)]
        total_dmg = 0
        for ddx, ddy in dirs:
            nx, ny = self.player.x+ddx, self.player.y+ddy
            enemy = self.dungeon.get_enemy_at(nx, ny)
            if not enemy: continue
            dmg = roll_damage(self._skill_atk, enemy.defense)
            enemy.take_damage(dmg)
            total_dmg += dmg
            self.animator.add(SlashAnim(self.player.x, self.player.y, nx, ny, (220, 80, 180)))
            self.animator.add(HitFlashAnim(nx, ny, dmg, (220, 80, 180)))
            if not enemy.is_alive():
                self._on_enemy_killed(enemy)
        heal = max(1, int(total_dmg * steal_pct)) if total_dmg else 0
        if heal:
            self.player.heal(heal)
            self.animator.add(HealAnim(self.player.x, self.player.y))
        self._gain_skill_xp('life_steal', max(1, total_dmg // 5 + 1))
        self.skills.trigger(slot)
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_life_hit', heal) if heal else t('skill_life_miss'),
                               'good' if heal else 'info'))
        return True

    def _exec_war_cry(self, slot):
        lvl = self._skill_levels.get('war_cry', 1)
        stats = ALL_SKILL_DEFS['war_cry']['upgrades'][lvl - 1]
        self.player.atk_bonus_pct = stats['atk_mul']
        self.player.atk_bonus_ms  = stats['duration_ms']
        self.animator.add(HealAnim(self.player.x, self.player.y))
        self.animator.particles.emit_heal(self.player.x, self.player.y)
        self._gain_skill_xp('war_cry')
        self.skills.trigger(slot)
        self.audio.play('skill_heal')
        self.messages.append((t('skill_war_cry', int(stats["atk_mul"]*100), stats["duration_ms"]//1000), 'good'))
        return True

    def _exec_dark_pulse(self, slot):
        lvl = self._skill_levels.get('dark_pulse', 1)
        stats = ALL_SKILL_DEFS['dark_pulse']['upgrades'][lvl - 1]
        radius = stats['radius']
        mul = stats['mul']
        push = stats['push']
        stagger_ms = stats.get('stagger_ms', 0)
        dirs = [(ddx, ddy) for ddx in range(-radius, radius+1)
                for ddy in range(-radius, radius+1)
                if not (ddx == 0 and ddy == 0)]
        hits = 0
        for ddx, ddy in dirs:
            nx, ny = self.player.x+ddx, self.player.y+ddy
            enemy = self.dungeon.get_enemy_at(nx, ny)
            if not enemy: continue
            dmg = roll_damage(self._skill_atk, enemy.defense, mul)
            enemy.take_damage(dmg)
            hits += 1
            if stagger_ms:
                enemy.staggered_ms = stagger_ms
            push_dx = (1 if ddx > 0 else -1) if ddx != 0 else 0
            push_dy = (1 if ddy > 0 else -1) if ddy != 0 else 0
            for _ in range(0 if enemy.anchored else push):
                px, py = enemy.x + push_dx, enemy.y + push_dy
                if self.dungeon.is_walkable(px, py) and not self.dungeon.get_enemy_at(px, py):
                    enemy.x, enemy.y = px, py
                else:
                    break
            self.animator.add(SlashAnim(self.player.x, self.player.y, nx, ny, (140, 80, 220)))
            self.animator.add(HitFlashAnim(nx, ny, dmg, (140, 80, 220)))
            self.animator.particles.emit_whirl(nx, ny)
            if not enemy.is_alive():
                self._on_enemy_killed(enemy)
        self.animator.add(WhirlAnim(self.player.x, self.player.y))
        self._gain_skill_xp('dark_pulse', max(1, hits))
        self.skills.trigger(slot)
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_dark_hit', hits) if hits else t('skill_dark_miss'),
                               'warn' if hits else 'info'))
        return True

    # ─────────────── 스킬 강화 ───────────────────────────────────────
    def _apply_skill_level_cds(self):
        cd_mul = getattr(self, '_aug_cd_mul', 1.0)
        for slot in ('W', 'A', 'S', 'D'):
            skill_id = self._equipped_skills.get(slot)
            if not skill_id:
                continue
            stats = self._get_skill_final_stats(skill_id)
            self.skills.set_cd_override(slot, max(200, int(stats['cd_ms'] * cd_mul)))

    def _get_skill_final_stats(self, skill_id: str) -> dict:
        """인챈트 반영 최종 스킬 스탯을 반환."""
        sdef = ALL_SKILL_DEFS.get(skill_id)
        if not sdef:
            return {'dmg_mul': 1.0, 'cd_ms': 0, 'sp_threshold': 100,
                    'stamina_mul': 1.0, 'arcane_eligible': False}
        lvl = self._skill_levels.get(skill_id, 1)
        upgrades = sdef['upgrades']
        udata = upgrades[min(lvl - 1, len(upgrades) - 1)]
        base_cd = udata['cd_ms']
        enc = self._skill_enchants.get(skill_id, {})
        power_lvl = enc.get('power', 0)
        haste_lvl = enc.get('haste', 0)
        effi_lvl  = enc.get('efficiency', 0)
        arcane_lvl = enc.get('arcane', 0)
        dmg_mul      = 1.0 + power_lvl * 0.15
        cd_ms        = max(500, int(base_cd * (1.0 - haste_lvl * 0.10)))
        sp_threshold = max(40, 100 - effi_lvl * 15)   # (구) 오의 임계값 — 미사용
        return {
            'dmg_mul':        dmg_mul,
            'cd_ms':          cd_ms,
            'sp_threshold':   sp_threshold,
            'stamina_mul':    max(0.4, 1.0 - effi_lvl * 0.15),  # 절약: SP 소모 절감
            'arcane_eligible': arcane_lvl >= 1,
        }

    def _gain_skill_xp(self, skill_id: str, amount: int = 1):
        """스킬 적중 → 5회 누적마다 SP +1."""
        self._skill_xp[skill_id] = self._skill_xp.get(skill_id, 0) + amount
        gained = self._skill_xp[skill_id] // 5
        if gained > 0:
            self._skill_xp[skill_id] %= 5
            self._skill_points += gained

    def _do_skill_upgrade(self, skill_id: str):
        """스킬 도감에서 U 시 호출 — SP를 소모해 스킬 레벨업."""
        lvl = self._skill_levels.get(skill_id, 1)
        sname = ALL_SKILL_DEFS.get(skill_id, {}).get('name', skill_id)
        if lvl >= SKILL_MAX_LEVEL:
            self.messages.append((t('skill_upg_maxed', sname), 'warn'))
            return
        cost = SKILL_SP_COST.get(skill_id, [5, 10])[lvl - 1]
        if self._skill_points < cost:
            self.messages.append((t('skill_upg_nosp', cost, self._skill_points), 'warn'))
            return
        self._skill_points -= cost
        self._skill_levels[skill_id] = lvl + 1
        self._apply_skill_level_cds()
        self.messages.append((t('upg_done', sname, self._skill_levels[skill_id]), 'good'))
        self.audio.play('levelup')

    def _do_enchant_upgrade(self, skill_id: str, etype: str):
        """스킬 도감에서 1-4 키 시 호출 — SP를 소모해 인챈트 레벨업."""
        if etype not in ENCHANT_TYPES:
            return
        enc = self._skill_enchants.setdefault(
            skill_id, {'power': 0, 'haste': 0, 'efficiency': 0, 'arcane': 0})
        cur = enc.get(etype, 0)
        if cur >= ENCHANT_MAX_LEVEL:
            self.messages.append((t('enc_max'), 'warn'))
            return
        edef = ENCHANT_DEFS.get(etype, {})
        sp_costs = edef.get('sp_cost', [5, 10, 20])
        cost = sp_costs[cur] if cur < len(sp_costs) else 20
        if self._skill_points < cost:
            self.messages.append((t('enc_no_sp', cost, self._skill_points), 'warn'))
            return
        self._skill_points -= cost
        enc[etype] = cur + 1
        self._apply_skill_level_cds()
        sname = ALL_SKILL_DEFS.get(skill_id, {}).get('name', skill_id)
        ename = t(f'enc_type_{etype}')
        self.messages.append((t('enc_done', sname, ename, cur + 1), 'good'))
        self.audio.play('levelup')

    def _try_arcane_art(self) -> bool:
        """오의 연계 시도 — 오의 인챈트 스킬 직후 2초 창 안에 R.

        (구 오의 SP 임계값 시스템은 스태미나 SP 도입과 함께 제거 —
         이제 스태미나를 크게 소모하는 것으로 대가를 치른다)
        """
        skill_id = self._arcane_last_skill
        if not skill_id:
            self.messages.append((t('arcane_no_skill'), 'warn'))
            return False
        stats = self._get_skill_final_stats(skill_id)
        if not stats['arcane_eligible']:
            self.messages.append((t('arcane_no_enc'), 'warn'))
            return False
        if not self._spend_stamina(50):
            return False
        self._arcane_window_ms = 0
        self._arcane_last_skill = None
        self.messages.append((t('arcane_trigger'), 'warn'))
        return self._skill_ultimate_slash()


    # ─────────────── 조합 스킬 ───────────────────────────────────────
    def _use_combo_skill(self, combo_id):
        cdef = combo_def(combo_id, self.player.char_class)
        if not cdef:
            return False
        if combo_id not in self._unlocked_combos:
            if combo_id in self._skill_books:
                self.messages.append((t('combo_need_level', cdef['name'], cdef['level_req']), 'warn'))
            else:
                self.messages.append((t('combo_no_unlock', cdef['name'], cdef['level_req']), 'warn'))
            return False
        if not self.skills.ready(combo_id):
            self.messages.append((t('skill_cd', self.skills.remaining_sec(combo_id)), 'info'))
            return False
        # 조합 스킬은 스태미나 소모 (쿨다운 통과 후, 드라이브 소모 전)
        if not self._spend_stamina(self._STAMINA_COST['combo_skill']):
            return False
        cancel_ok = self._can_drive_cancel()
        if cancel_ok:
            self._do_drive_cancel()
        axe = self.player.char_class == 'axeman'
        if combo_id == 'WS': return self._skill_fortify()
        if combo_id == 'AD':
            if self.player.char_class == 'archer': return self._skill_auto_volley()
            if axe: return self._skill_axe_storm()
            return self._skill_thunder()
        if combo_id == 'WA':
            return self._skill_earthbreaker() if axe else self._skill_frost()
        if combo_id == 'WD':
            return self._skill_axe_charge() if axe else self._skill_wind()
        return False

    def _skill_fireball(self):
        dirs = {'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}
        dx, dy = dirs.get(self._facing, (0, 1))
        px, py = self.player.x, self.player.y
        hit = False
        bolt_end = (px + dx * 5, py + dy * 5)
        for step in range(1, 6):
            tx, ty = px + dx * step, py + dy * step
            if not self.dungeon.is_walkable(tx, ty) and not self.dungeon.get_enemy_at(tx, ty):
                bolt_end = (tx, ty)
                self.animator.add(BoltAnim(px, py, tx, ty, (255, 140, 40)))
                break
            enemy = self.dungeon.get_enemy_at(tx, ty)
            if enemy:
                bolt_end = (tx, ty)
                crit = random.random() < 0.3
                dmg  = roll_damage(self._skill_atk, enemy.defense, 2.2)
                if crit: dmg = int(dmg * 1.5)
                enemy.take_damage(dmg)
                self.animator.add(BoltAnim(px, py, tx, ty, (255, 140, 40)))
                self.animator.add(HitFlashAnim(tx, ty, dmg, (255, 100, 30)))
                self.animator.particles.emit_fireball_hit(tx, ty)
                if crit:
                    self.messages.append((t('crit_hit', enemy.name, dmg), 'bad'))
                else:
                    self.messages.append((t('skill_fireball', enemy.name, dmg), 'warn'))
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
                hit = True
                break
        self.animator.particles.emit_fireball_trail((px, py), bolt_end)
        if not hit:
            self.messages.append((t('skill_fireball_m'), 'info'))
        self.audio.play('skill_dash')
        self.skills.trigger('WS')
        return True

    def _skill_thunder(self):
        targets = [e for e in self.dungeon.enemies
                   if e.is_alive() and self.dungeon.tiles[e.y][e.x].visible]
        random.shuffle(targets)
        targets = targets[:5]
        hits = 0
        for enemy in targets:
            dmg = roll_damage(self._skill_atk, enemy.defense, 1.2)
            enemy.take_damage(dmg)
            self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, (200, 160, 255)))
            self.animator.particles.emit_thunder_hit(enemy.x, enemy.y)
            hits += 1
            if not enemy.is_alive():
                self._on_enemy_killed(enemy)
        if hits:
            self._start_shake(4, 350)
            self.messages.append((t('skill_thunder', hits), 'warn'))
        else:
            self.messages.append((t('skill_thunder_m'), 'info'))
        self.audio.play('skill_whirl')
        self.skills.trigger('AD')
        return True

    # ── 궁수 자동 사격 (Auto Volley) ─────────────────────────────────────
    _AUTO_VOLLEY_INTERVAL = 480   # ms, 발사 간격
    _AUTO_VOLLEY_RANGE    = 11    # 타일 (맨해튼)

    def _skill_auto_volley(self):
        """발동 시 일정 시간 자동으로 화살을 발사하는 버프. 강화(D스킬 Lv) 연동."""
        lvl = self._skill_levels.get(self._equipped_skills.get('D', 'power_shot'), 1)
        lvl = max(1, min(3, lvl))
        dur = 10000 * lvl                         # 10 / 20 / 30초
        mul = 1.0 + 0.4 * (lvl - 1)               # Lv1 1.0 · Lv2 1.4 · Lv3 1.8
        p = self.player
        p.auto_volley_ms   = dur
        p.auto_volley_mul  = mul
        p.auto_volley_tick = 0                     # 즉시 첫 발
        # 쿨다운 = 지속시간 + 5초 (짧은 공백)
        self.skills.set_cd_override('AD', dur + 5000)
        self.skills.trigger('AD')
        self.audio.play('bow_shoot')
        self.messages.append((t('skill_auto_volley', dur // 1000), 'good'))
        self.animator.add(CalloutAnim(p.x, p.y, 'AUTO!', (120, 220, 255)))
        return True

    def _update_auto_volley(self, dt):
        p = self.player
        if getattr(p, 'auto_volley_ms', 0) <= 0:
            return
        p.auto_volley_ms = max(0, p.auto_volley_ms - dt)
        p.auto_volley_tick -= dt
        if p.auto_volley_tick > 0:
            return
        p.auto_volley_tick += self._AUTO_VOLLEY_INTERVAL
        # 가장 가까운 시야 내 생존 적
        best, bestd = None, 999
        for e in self.dungeon.enemies:
            if not e.is_alive() or not self.dungeon.tiles[e.y][e.x].visible:
                continue
            d = abs(e.x - p.x) + abs(e.y - p.y)
            if d <= self._AUTO_VOLLEY_RANGE and d < bestd:
                best, bestd = e, d
        if best is None:
            return
        dx, dy = best.x - p.x, best.y - p.y
        face = ('right' if dx > 0 else 'left') if abs(dx) >= abs(dy) \
            else ('down' if dy > 0 else 'up')
        self.animator.add(ArrowAnim(p.x, p.y, best.x, best.y, face, (150, 230, 255)))
        self.audio.play('bow_shoot')
        dmg = roll_damage(self._skill_atk, best.defense, p.auto_volley_mul)
        best.take_damage(dmg)
        self.animator.add(HitFlashAnim(best.x, best.y, dmg, (150, 230, 255)))
        self.animator.particles.emit_basic_hit(best.x, best.y)
        if not best.is_alive():
            self._on_enemy_killed(best)

    def _skill_frost(self):
        px, py = self.player.x, self.player.y
        hits = 0
        for enemy in list(self.dungeon.enemies):
            if not enemy.is_alive():
                continue
            if max(abs(enemy.x - px), abs(enemy.y - py)) <= 3:
                dmg = roll_damage(self._skill_atk, enemy.defense, 1.3)
                enemy.take_damage(dmg)
                self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, (100, 220, 255)))
                self.animator.particles.emit_frost_hit(enemy.x, enemy.y)
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
        self.animator.add(WhirlAnim(px, py))
        if hits:
            self.messages.append((t('skill_frost', hits), 'good'))
        else:
            self.messages.append((t('skill_frost_m'), 'info'))
        self.audio.play('skill_heal')
        self.skills.trigger('WA')
        return True

    def _skill_wind(self):
        dirs = {'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}
        dx, dy = dirs.get(self._facing, (0, 1))
        px, py = self.player.x, self.player.y
        hits = 0
        end_x, end_y = px, py
        for step in range(1, 9):
            tx, ty = px + dx * step, py + dy * step
            if not (0 <= tx < self.dungeon.width and 0 <= ty < self.dungeon.height):
                break
            if not self.dungeon.is_walkable(tx, ty) and not self.dungeon.get_enemy_at(tx, ty):
                end_x, end_y = tx, ty
                break
            end_x, end_y = tx, ty
            enemy = self.dungeon.get_enemy_at(tx, ty)
            if enemy and enemy.is_alive():
                dmg = roll_damage(self._skill_atk, enemy.defense, 1.8)
                enemy.take_damage(dmg)
                self.animator.add(SlashAnim(px, py, tx, ty, (160, 255, 160)))
                self.animator.add(HitFlashAnim(tx, ty, dmg, (160, 255, 160)))
                self.animator.particles.emit_wind_hit(tx, ty, dx, dy)
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
        self.animator.particles.emit_wind_sweep((px, py), (end_x, end_y), dx, dy)
        if hits:
            self.messages.append((t('skill_wind', hits), 'warn'))
        else:
            self.messages.append((t('skill_wind_m'), 'info'))
        self.audio.play('skill_dash')
        self.skills.trigger('WD')
        return True

    # ── 도끼맨 강화 스킬 (물리 도끼 기술) ──────────────────────────────
    def _skill_axe_storm(self):
        """도끼 폭풍(도끼맨 AD) — 반경3을 2연타로 휩쓰는 회전 강타."""
        px, py = self.player.x, self.player.y
        hits = 0
        for _pass in range(2):
            for enemy in list(self.dungeon.enemies):
                if not enemy.is_alive():
                    continue
                if max(abs(enemy.x - px), abs(enemy.y - py)) <= 3:
                    dmg = roll_damage(self._skill_atk, enemy.defense, 1.5)
                    enemy.take_damage(dmg); enemy.on_hurt(px, py)
                    self._apply_lifesteal(dmg)
                    self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, (255, 150, 70)))
                    self.animator.particles.emit_basic_hit(enemy.x, enemy.y)
                    hits += 1
                    if not enemy.is_alive():
                        self._on_enemy_killed(enemy)
        self.animator.add(WhirlAnim(px, py))
        self.animator.add(ShockwaveAnim(px, py, color=(220, 190, 150), rmax=3.2, dur=440))
        self.animator.particles.emit_whirl(px, py)
        self.animator.particles.emit_death(px, py, (150, 135, 108))
        self._start_shake(6, 260)
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_axe_storm', hits) if hits else t('skill_axe_storm_m'),
                              'warn' if hits else 'info'))
        self.skills.trigger('AD')
        return True

    def _skill_earthbreaker(self):
        """대지 분쇄(도끼맨 WA) — 전방 직선을 내려찍어 균열 충격파 + 경직."""
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        px, py = self.player.x, self.player.y
        hits = 0
        for step in range(1, 6):
            tx, ty = px + dx * step, py + dy * step
            if not self.dungeon.in_bounds(tx, ty) or self.dungeon.tiles[ty][tx].blocked:
                break
            self.animator.add(ShockwaveAnim(tx, ty, color=(210, 185, 140), rmax=1.25, dur=300))
            self.animator.particles.emit_death(tx, ty, (150, 135, 108))
            for wx, wy in ((tx, ty), (tx + dy, ty + dx), (tx - dy, ty - dx)):  # 폭(직교 1칸)
                enemy = self.dungeon.get_enemy_at(wx, wy)
                if enemy and enemy.is_alive():
                    dmg = roll_damage(self._skill_atk, enemy.defense, 2.2)
                    enemy.take_damage(dmg); enemy.on_hurt(px, py)
                    enemy.staggered_ms = max(getattr(enemy, 'staggered_ms', 0), 800)
                    self._apply_lifesteal(dmg)
                    self.animator.add(HitFlashAnim(wx, wy, dmg, (255, 140, 60)))
                    hits += 1
                    if not enemy.is_alive():
                        self._on_enemy_killed(enemy)
        self._start_shake(7, 300)
        self._white_flash_ms = 60
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_earthbreaker', hits) if hits else t('skill_earthbreaker_m'),
                              'warn' if hits else 'info'))
        self.skills.trigger('WA')
        return True

    def _skill_axe_charge(self):
        """광란의 강습(도끼맨 WD) — 전방으로 돌진하며 경로의 적을 베어넘김."""
        dx, dy = self._DIRS.get(self._facing, (0, 1))
        px, py = self.player.x, self.player.y
        hits = 0
        dest = (px, py)
        for step in range(1, 7):
            tx, ty = px + dx * step, py + dy * step
            if not self.dungeon.in_bounds(tx, ty) or self.dungeon.tiles[ty][tx].blocked:
                break
            enemy = self.dungeon.get_enemy_at(tx, ty)
            if enemy and enemy.is_alive():
                dmg = roll_damage(self._skill_atk, enemy.defense, 2.0)
                enemy.take_damage(dmg); enemy.on_hurt(px, py)
                enemy.staggered_ms = max(getattr(enemy, 'staggered_ms', 0), 500)
                self._apply_lifesteal(dmg)
                self.animator.add(SlashAnim(px, py, tx, ty, (255, 150, 70)))
                self.animator.add(HitFlashAnim(tx, ty, dmg, (255, 120, 50)))
                hits += 1
                if not enemy.is_alive():
                    self._on_enemy_killed(enemy)
            else:
                dest = (tx, ty)            # 관통은 하되 착지는 빈 칸까지
        self.player.x, self.player.y = dest
        self.camera.center_on(*dest)
        if not self._is_test_mode:
            self.dungeon.update_visibility(*dest)
        self.animator.particles.emit_dash_trail((px, py), dest)
        self.animator.add(ShockwaveAnim(dest[0], dest[1], color=(210, 185, 140), rmax=1.6, dur=320))
        self._start_shake(5, 220)
        self.audio.play('skill_dash')
        self.messages.append((t('skill_axe_charge', hits) if hits else t('skill_axe_charge_m'),
                              'warn' if hits else 'info'))
        self.skills.trigger('WD')
        return True

    # ─────────────── 강화술 ──────────────────────────────────────────
    def _skill_fortify(self):
        cdef = COMBO_SKILL_DEFS['WS']
        dur  = cdef['duration_ms']

        # 이미 활성 상태면 스탯 복원 후 재적용
        self._remove_fortify_buff()

        self._fortify_def_bonus  = cdef['defense_bonus']
        self._fortify_atk_bonus  = cdef['atk_speed_bonus']
        self.player.defense      += self._fortify_def_bonus
        self.player.attack_speed += self._fortify_atk_bonus
        self.input.set_move_speed(self.player.total_move_speed)

        self._fortify_effect = SkillEffect(cdef['color'], dur)

        dur_sec = dur // 1000
        self.messages.append((
            t('skill_fortify',
              f'+{self._fortify_atk_bonus:.1f}',
              f'+{self._fortify_def_bonus}',
              dur_sec),
            'good',
        ))
        self.audio.play('levelup')
        self.skills.trigger('WS')
        return True

    def _update_fortify(self, dt_ms: int):
        if self._fortify_effect is None:
            return
        self._fortify_effect.update(dt_ms)
        if not self._fortify_effect.alive:
            self._remove_fortify_buff()
            self._fortify_effect = None
            self.messages.append((t('skill_fortify_end'), 'info'))

    # ── 장비 강화 ───────────────────────────────────────────────────────────
    _ENHANCE_SLOTS  = ['head', 'body', 'weapon', 'off_hand', 'accessory', 'feet']
    _ENHANCE_MAX    = 18
    _ENHANCE_RATES  = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0,   # +0→+5
                       0.8, 0.8, 0.8,                    # +6→+8
                       0.6, 0.6, 0.6,                    # +9→+11
                       0.4, 0.4, 0.4,                    # +12→+14
                       0.2, 0.2, 0.2]                    # +15→+17

    def _skillbook_avail_skills(self):
        """현재 플레이어 레벨에서 사용 가능한 스킬 id 목록."""
        return [sid for sid, sdef in ALL_SKILL_DEFS.items()
                if self.player.level >= sdef.get('level_req', 1)]

    def _handle_skillbook_key(self, key):
        import pygame
        avail = self._skillbook_avail_skills()
        total = 4 + len(avail)
        SLOTS = ('W', 'A', 'S', 'D')

        def _exit_equip():
            self._skillbook_equip_mode = False
            self._skillbook_target_slot = None
            self._skillbook_equip_skill_id = None

        if self._skillbook_equip_mode:
            if self._skillbook_equip_skill_id is not None:
                # ── pick_slot 모드: 스킬 → 슬롯 선택 ──────────────────
                if key in (pygame.K_UP, pygame.K_w):
                    self._skillbook_equip_cursor = (self._skillbook_equip_cursor - 1) % 4
                elif key in (pygame.K_DOWN, pygame.K_s):
                    self._skillbook_equip_cursor = (self._skillbook_equip_cursor + 1) % 4
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    slot = SLOTS[self._skillbook_equip_cursor]
                    sid  = self._skillbook_equip_skill_id
                    self._equipped_skills[slot] = sid
                    sname = ALL_SKILL_DEFS[sid]['name']
                    self.messages.append((t('skill_equip_slot', slot, sname), 'good'))
                    self._apply_skill_level_cds()
                    _exit_equip()
                elif key == pygame.K_ESCAPE:
                    _exit_equip()
            else:
                # ── pick_skill 모드: 슬롯 → 스킬 선택 ─────────────────
                if key in (pygame.K_UP, pygame.K_w):
                    self._skillbook_equip_cursor = (self._skillbook_equip_cursor - 1) % max(1, len(avail))
                elif key in (pygame.K_DOWN, pygame.K_s):
                    self._skillbook_equip_cursor = (self._skillbook_equip_cursor + 1) % max(1, len(avail))
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    if avail and self._skillbook_equip_cursor < len(avail):
                        chosen = avail[self._skillbook_equip_cursor]
                        target = self._skillbook_target_slot
                        if target:
                            self._equipped_skills[target] = chosen
                            sname = ALL_SKILL_DEFS[chosen]['name']
                            self.messages.append((t('skill_equip_slot', target, sname), 'good'))
                            self._apply_skill_level_cds()
                    _exit_equip()
                elif key == pygame.K_ESCAPE:
                    _exit_equip()
        else:
            # ── 일반 탐색 ───────────────────────────────────────────────
            if key in (pygame.K_UP, pygame.K_w):
                self._skillbook_cursor = (self._skillbook_cursor - 1) % max(1, total)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self._skillbook_cursor = (self._skillbook_cursor + 1) % max(1, total)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                if self._skillbook_cursor < 4:
                    # 슬롯 행 → pick_skill 모드 진입
                    self._skillbook_equip_mode = True
                    self._skillbook_target_slot = SLOTS[self._skillbook_cursor]
                    self._skillbook_equip_skill_id = None
                    self._skillbook_equip_cursor = 0
                else:
                    avail_idx = self._skillbook_cursor - 4
                    if avail_idx < len(avail):
                        # 스킬 행 → pick_slot 모드 진입
                        self._skillbook_equip_mode = True
                        self._skillbook_equip_skill_id = avail[avail_idx]
                        self._skillbook_target_slot = None
                        self._skillbook_equip_cursor = 0
            elif key == pygame.K_u:
                # U 키: SP 소모 스킬 레벨업
                if self._skillbook_cursor < 4:
                    slot = SLOTS[self._skillbook_cursor]
                    sid = self._equipped_skills.get(slot)
                    if sid:
                        self._do_skill_upgrade(sid)
                else:
                    avail_idx = self._skillbook_cursor - 4
                    if avail_idx < len(avail):
                        self._do_skill_upgrade(avail[avail_idx])
            elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                # 1-4 키: 인챈트 업그레이드 (위력/신속/절약/오의)
                etype_idx = key - pygame.K_1
                etype = ENCHANT_TYPES[etype_idx]
                if self._skillbook_cursor < 4:
                    slot = SLOTS[self._skillbook_cursor]
                    sid = self._equipped_skills.get(slot)
                    if sid:
                        self._do_enchant_upgrade(sid, etype)
                else:
                    avail_idx = self._skillbook_cursor - 4
                    if avail_idx < len(avail):
                        self._do_enchant_upgrade(avail[avail_idx], etype)
            elif key in (pygame.K_ESCAPE, pygame.K_k):
                self._skillbook_open = False

    def _handle_enhance_key(self, key):
        import pygame
        slots = self._ENHANCE_SLOTS
        if key in (pygame.K_UP, pygame.K_w):
            self._enhance_cursor = (self._enhance_cursor - 1) % len(slots)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self._enhance_cursor = (self._enhance_cursor + 1) % len(slots)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self._do_enhance(slots[self._enhance_cursor])
        elif key == pygame.K_r and self._enhance_mode == 'gold':
            self._do_repair(slots[self._enhance_cursor])      # 대장장이: 선택 수리
        elif key == pygame.K_t and self._enhance_mode == 'gold':
            self._do_repair_all()                             # 대장장이: 전체 수리
        elif key in (pygame.K_ESCAPE, pygame.K_p):
            self._enhance_open = False

    # ── 대장장이 수리 (내구도) ────────────────────────────────────────
    def _repair_cost(self, item) -> int:
        return (item.max_durability - item.durability) * 2

    def _do_repair(self, slot: str) -> bool:
        item = self.player.equipment.get(slot)
        if not item or item.max_durability <= 0:
            self.messages.append((t('enhance_no_item'), 'warn'))
            return False
        missing = item.max_durability - item.durability
        if missing <= 0:
            self.messages.append((t('repair_full'), 'info'))
            return False
        cost = self._repair_cost(item)
        if self.player.gold < cost:
            self.messages.append((t('no_gold'), 'warn'))
            self.audio.play('no_gold')
            return False
        self.player.gold -= cost
        item.durability = item.max_durability
        self.messages.append((t('repair_done', item.name, cost), 'good'))
        # 수리 연출: 망치질 스파크 (자리: 히트스톱/모루 사운드 확장 가능)
        self.animator.particles.emit_basic_hit(self.player.x, self.player.y)
        self.audio.play('buy')
        return True

    def _do_repair_all(self):
        repaired = 0
        for slot in self._ENHANCE_SLOTS:
            item = self.player.equipment.get(slot)
            if item and item.max_durability > 0 and item.durability < item.max_durability:
                if not self._do_repair(slot):
                    break
                repaired += 1
        if repaired == 0:
            self.messages.append((t('repair_full'), 'info'))

    def _do_enhance(self, slot: str):
        import random
        import pygame as _pg
        item = self.player.equipment.get(slot)
        if not item:
            self.messages.append((t('enhance_no_item'), 'warn'))
            return
        if item.enhance_level >= self._ENHANCE_MAX:
            self.messages.append((t('enhance_max', item.name), 'warn'))
            return
        if self._enhance_mode == 'gold':
            # 대장장이: 골드 소모 (단계 비례 가격)
            cost = self._smith_cost(item)
            if self.player.gold < cost:
                self.messages.append((t('no_gold'), 'warn'))
                self.audio.play('no_gold')
                return
            self.player.gold -= cost
        else:
            if self.player.enhance_stones < 1:
                self.messages.append((t('enhance_no_stone'), 'warn'))
                return
            self.player.enhance_stones -= 1
        rate = self._ENHANCE_RATES[item.enhance_level]
        if random.random() < rate:
            item.enhance_level += 1
            if item.enhance_level >= 10:
                self._ach_unlock('ACH_ENHANCE_10')
            self.messages.append((t('enhance_success', item.name, item.enhance_level), 'good'))
            self.audio.play('levelup')
            self._start_shake(3, 200)
            self.animator.add(HitFlashAnim(self.player.x, self.player.y, 0, (255, 215, 0)))
            self.animator.particles.emit_heal(self.player.x, self.player.y)
            self._enhance_result = ('success', _pg.time.get_ticks(), self._enhance_cursor)
        else:
            self.messages.append((t('enhance_fail', item.name, item.enhance_level), 'warn'))
            self._start_shake(7, 380)
            self.animator.add(HitFlashAnim(self.player.x, self.player.y, 0, (200, 40, 40)))
            self.audio.play('player_hit')
            self._enhance_result = ('fail', _pg.time.get_ticks(), self._enhance_cursor)

    def _do_respawn(self):
        """보스·버닝 스테이지를 제외한 일반 층에서 몬스터 1마리 리스폰."""
        import random as _rnd
        from map.generator import _enemy_pool, _scale_enemy
        from entities.enemy import Enemy

        # 플레이어 시야 밖의 빈 바닥 타일 후보 수집 (거리 5 이상, 시야 밖 우선)
        candidates = []
        fallback   = []
        for y in range(self.dungeon.height):
            for x in range(self.dungeon.width):
                tile = self.dungeon.tiles[y][x]
                if tile.blocked:
                    continue
                if self.dungeon.get_enemy_at(x, y):
                    continue
                dist = abs(x - self.player.x) + abs(y - self.player.y)
                if dist < 5:
                    continue
                if not tile.visible:
                    candidates.append((x, y))
                else:
                    fallback.append((x, y))   # 시야 안이지만 거리는 충분

        spawn_list = candidates if candidates else fallback
        if not spawn_list:
            return

        sx, sy = _rnd.choice(spawn_list)
        pool = _enemy_pool(self.floor, getattr(self.dungeon, 'theme_index', 0))
        if not pool:
            return

        key  = _rnd.choice(pool)
        if key not in self._enemy_data:
            return
        from map.generator import maybe_make_elite
        data = _scale_enemy(self._enemy_data[key], self.floor)
        data['key'] = key
        data = maybe_make_elite(data, self.floor)
        enemy = Enemy(sx, sy, data)
        self.dungeon.enemies.append(enemy)
        if enemy.elite:
            self.messages.append((t('elite_appear', enemy.name), 'warn'))
        else:
            self.messages.append((t('monster_appear'), 'warn'))

    def _remove_fortify_buff(self):
        if self._fortify_def_bonus or self._fortify_atk_bonus:
            self.player.defense      -= self._fortify_def_bonus
            self.player.attack_speed -= self._fortify_atk_bonus
            self.player.attack_speed  = max(0.5, self.player.attack_speed)
            self._fortify_def_bonus   = 0
            self._fortify_atk_bonus   = 0.0

    # ─────────────── 궁극기 ─────────────────────────────────────────────
    def _begin_ult(self, key: str, duration_ms: float):
        """지속형 궁극기 발동 등록 — 쿨타임은 지속 종료 후 시작(라벨 표시용)."""
        from core.skills import ultimate_def_for
        d = ultimate_def_for(key, self.player.char_class) or {}
        self._ult_active = {'key': key, 'name': d.get('name', key),
                            'color': d.get('color', (255, 220, 90)),
                            'total': float(duration_ms), 'left': float(duration_ms)}

    def _use_ultimate(self, key: str):
        # 오의 창이 열려 있으면 R키를 오의 발동으로 우선 처리
        if key == 'R' and self._arcane_window_ms > 0:
            return self._try_arcane_art()
        # 마법의 소용돌이 발동 중 같은 키를 다시 누르면 조기 붕괴(즉시 터뜨리기)
        if self._vortex is not None and key == self._vortex.get('key'):
            self._vortex_release()
            self._vortex = None
            if self._ult_active is not None and self._ult_active['key'] == key:
                self.skills.trigger(key)
                self._ult_active = None
            return True
        # 지속형 궁극기 발동 중이면 재발동 불가(쿨타임은 종료 후 시작)
        if self._ult_active is not None:
            self.messages.append((t('ult_active_wait', self._ult_active['name'],
                                    int(self._ult_active['left'] / 1000) + 1), 'info'))
            return False

        udef = ULTIMATE_SKILL_DEFS.get(key)
        if not udef:
            return False
        if self.player.level < udef['level_req']:
            self.messages.append((
                t('ult_no_level', udef['name'], udef['level_req'], self.player.level), 'warn'))
            return False
        if not self.skills.ready(key):
            self.messages.append((t('skill_cd', self.skills.remaining_sec(key)), 'info'))
            return False
        if key == 'R':
            if self.player.char_class == 'mage':
                result = self._skill_ultimate_vortex(key)
            elif self.player.char_class == 'axeman':
                result = self._skill_ultimate_ragnarok()
            elif self.player.char_class == 'archer':
                result = self._skill_ultimate_deadeye()
            else:
                result = self._skill_ultimate_breaker()
        elif key == 'Ctrl_R':
            if self.player.char_class == 'warrior':
                result = self._skill_ultimate_superhuman()
            elif self.player.char_class == 'archer':
                result = self._skill_ultimate_arrow_windmill()
            elif self.player.char_class == 'mage':
                result = self._skill_ultimate_inferno()
            else:
                result = self._skill_ultimate_slash()
        else:
            return False
        if result:
            self._ach_unlock('ACH_ULTIMATE')
        return result

    def _skill_ultimate_breaker(self):
        """귀멸의 존재(전사 R): 15초간 SP 소모 대폭 감소(완전 무료는 아님) — 스킬을 마음껏 굴린다."""
        self._breaker_cheap_sp_ms = max(self._breaker_cheap_sp_ms, 15000.0)
        self.player.stamina = self.player.stamina_max
        px, py = self.player.x, self.player.y
        for _ in range(4):
            self.animator.add(SlashAnim(px, py, px, py, (255, 150, 60)))
        self.animator.particles.emit_levelup(px, py)
        self.animator.add(BannerAnim(t('ult_kimetsu'), (255, 160, 70),
                                     y=110, size=32, duration_ms=1600))
        self._start_shake(6, 420)
        self._start_punch_zoom(0.05, 140)
        self._begin_ult('R', 15000.0)   # 쿨타임은 15초 지속 종료 후 시작
        self.audio.play('skill_whirl')
        self.messages.append((t('ult_kimetsu_msg'), 'good'))
        return True

    def _skill_ultimate_deadeye(self):
        """일발필중(궁수 R): 14초간 기본 사격이 주변 적을 자동으로 맞추고
        기본공격 SP 소모가 거의 사라진다."""
        self._archer_deadeye_ms = max(self._archer_deadeye_ms, 14000.0)
        p = self.player
        px, py = p.x, p.y
        sub = getattr(p, 'subclass', None)
        ice = sub in self._ICE_ARROW_SUBCLASSES
        col = (150, 220, 255) if ice else (240, 225, 150)
        for ang in (0, 72, 144, 216, 288):
            rad = math.radians(ang)
            self.animator.add(ArrowAnim(px, py, px + math.cos(rad) * 2,
                                        py + math.sin(rad) * 2, self._facing, color=col))
        self.animator.particles.emit_levelup(px, py)
        self.animator.add(BannerAnim(t('ult_deadeye'), col,
                                     y=110, size=32, duration_ms=1600))
        self._start_shake(4, 300)
        self._start_punch_zoom(0.04, 120)
        self._begin_ult('R', 14000.0)   # 쿨타임은 14초 지속 종료 후 시작
        self.audio.play('skill_whirl')
        self.messages.append((t('ult_deadeye_msg'), 'good'))
        return True

    def _skill_ultimate_superhuman(self):
        """초인 모드(전사 Ctrl+R): 60초 SP무제한 + 전체 50% 피해 +
        공격력2배(스킬피해2배) + 이동·공격속도 극대화."""
        p = self.player
        self._infinite_sp_ms = max(self._infinite_sp_ms, 60000.0)
        p.stamina = p.stamina_max
        # 데미지 2배(공격력 +100%) + 이동/공격속도 극대화 (60초)
        p.atk_bonus_pct = max(p.atk_bonus_pct, 1.0); p.atk_bonus_ms = max(p.atk_bonus_ms, 60000)
        p.move_buff_pct = max(p.move_buff_pct, 1.0); p.move_buff_ms = max(p.move_buff_ms, 60000)
        p.aspd_buff_pct = max(p.aspd_buff_pct, 1.0); p.aspd_buff_ms = max(p.aspd_buff_ms, 60000)
        # 던전 전체 적에게 최대 HP의 50% 피해
        hits = 0
        for e in list(self.dungeon.enemies):
            if e.is_alive():
                dmg = max(1, int(e.max_hp * 0.5))
                e.take_damage(dmg)
                if self.dungeon.tiles[e.y][e.x].visible:
                    self.animator.add(HitFlashAnim(e.x, e.y, dmg, (255, 240, 120)))
                hits += 1
                if not e.is_alive():
                    self._on_enemy_killed(e)
        px, py = p.x, p.y
        self.animator.add(WhirlAnim(px, py))
        self.animator.add(BannerAnim(t('ult_superhuman'), (255, 220, 90),
                                     y=104, size=34, duration_ms=1900))
        self.animator.particles.emit_levelup(px, py)
        self._start_shake(10, 640); self._start_punch_zoom(0.07, 190)
        self.juice.slowmo(320, 0.4)
        self._begin_ult('Ctrl_R', 60000.0)   # 쿨타임은 60초 지속 종료 후 시작
        self.audio.play('skill_whirl')
        self.messages.append((t('ult_superhuman_msg', hits), 'bad'))
        return True

    def _skill_ultimate_inferno(self):
        """인페르노(마법사 R): 화면 전역에 화염 장판 도배 + 전 적 강점화 + 정령 소환."""
        cx, cy = self.camera.x, self.camera.y
        dps = 20 + max(0, self._skill_atk // 5)
        # 시야 격자 곳곳에 장판
        for gy in range(2, VIEWPORT_TILES_Y - 1, 3):
            for gx in range(2, VIEWPORT_TILES_X - 1, 3):
                wx, wy = cx + gx, cy + gy
                if self.dungeon.in_bounds(wx, wy) and self.dungeon.tiles[wy][wx].visible \
                        and not self.dungeon.tiles[wy][wx].blocked:
                    self._spawn_dot_zone(wx, wy, 1, dps, 6000, col=(255, 110, 35))
        # 화면 내 전 적 즉시 강점화 + 초기 타격
        hits = 0
        for e in self.dungeon.enemies:
            if e.is_alive() and self.dungeon.tiles[e.y][e.x].visible:
                self._hurt_enemy(e, roll_damage(self._skill_atk, e.defense, 1.5),
                                 (255, 120, 40))
                self._apply_burn(e, dps=dps, ms=6000, col=(255, 110, 35))
                hits += 1
        # 정령 지원군 + 시야 내 균열 벽 붕괴
        self._spawn_summon(min(3, max(0, 4 - len(self._summons))), 10000, 0.9)
        self._break_cracked_walls_near(self.player.x, self.player.y, 12)
        self._start_shake(8, 520)
        self._start_punch_zoom(0.06, 160)
        self.skills.trigger('R')
        self.audio.play('skill_whirl')
        self.messages.append((t('skill_inferno'), 'bad'))
        return True

    def _skill_ultimate_slash(self):
        """진(眞) 일도양단: 2초 무적 + 화면 내 모든 적에게 공격력 10배."""
        self.player.invincible_ms = 2000
        targets = [e for e in self.dungeon.enemies
                   if e.is_alive() and self.dungeon.tiles[e.y][e.x].visible]
        hits = 0
        for enemy in targets:
            dmg = roll_damage(self._skill_atk, enemy.defense, 10)
            enemy.take_damage(dmg)
            self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, (255, 255, 255)))
            self.animator.particles.emit_thunder_hit(enemy.x, enemy.y)
            hits += 1
            if not enemy.is_alive():
                self._on_enemy_killed(enemy)
        px, py = self.player.x, self.player.y
        self.animator.add(WhirlAnim(px, py))
        self.animator.add(SlashAnim(px, py, px, py, (255, 255, 255)))
        self._start_shake(10, 600)
        self.skills.trigger('Ctrl_R')
        self.audio.play('crit')
        msg = t('ult_slash_hit', hits) if hits else t('ult_slash_miss')
        self.messages.append((msg, 'warn'))
        return True

    def _skill_ultimate_arrow_windmill(self):
        """화살 바람개비(궁수 Ctrl+R): 30초간 화살이 사방으로 회오리처럼 계속 뿜어져 나가
        시야 내 모든 적을 지속 강타(crossbow_master/twin_bow는 얼음화살로 슬로우 추가)."""
        self._windmill_ms = 30000.0
        self._windmill_tick_ms = 0.0     # 발동 즉시 첫 틱 발사
        p = self.player
        self.animator.particles.emit_levelup(p.x, p.y)
        self.animator.add(BannerAnim(t('ult_windmill'), (240, 225, 150),
                                     y=110, size=32, duration_ms=1600))
        self._start_shake(6, 380)
        self._start_punch_zoom(0.05, 150)
        self._begin_ult('Ctrl_R', 30000.0)   # 쿨타임은 30초 지속 종료 후 시작
        self.audio.play('skill_whirl')
        self.messages.append((t('ult_windmill_msg'), 'warn'))
        return True

    def _windmill_tick(self):
        """화살 바람개비 지속 효과 한 틱 — 회전 사격 연출 + 사거리 내 전체 적 타격."""
        p = self.player
        sub = getattr(p, 'subclass', None)
        ice = sub in self._ICE_ARROW_SUBCLASSES
        col = (150, 220, 255) if ice else (240, 225, 150)
        shots = 12
        spin = (pygame.time.get_ticks() * 0.25) % 360
        for i in range(shots):
            ang = math.radians(360 / shots * i + spin)
            ex = p.x + math.cos(ang) * self._ARCHER_RANGE
            ey = p.y + math.sin(ang) * self._ARCHER_RANGE
            self.animator.add(ArrowAnim(p.x, p.y, ex, ey, self._facing, color=col))
        targets = [e for e in self.dungeon.enemies
                   if e.is_alive() and self.dungeon.tiles[e.y][e.x].visible
                   and max(abs(e.x - p.x), abs(e.y - p.y)) <= self._ARCHER_RANGE]
        for enemy in targets:
            dmg = roll_damage(self._skill_atk, enemy.defense, 0.9)
            enemy.take_damage(dmg)
            self.animator.add(HitFlashAnim(enemy.x, enemy.y, dmg, col))
            self.animator.particles.emit_basic_hit(enemy.x, enemy.y)
            if ice:
                enemy.slowed_ms = max(getattr(enemy, 'slowed_ms', 0), 1200)
            if not enemy.is_alive():
                self._on_enemy_killed(enemy)
        if targets:
            self.audio.play('bow_shoot')

    # ─────────────── 마법사 궁극기: 마법의 소용돌이 ──────────────────────
    _VORTEX_COL = (180, 90, 230)

    def _skill_ultimate_vortex(self, key='R'):
        """마법의 소용돌이(마법사 R): 플레이어를 따라다니는 블랙홀을 소환해 30초간
        주변 적을 중심으로 끌어당긴다 — 중심에 닿은 적은 흡수되어 즉사, 지속시간이
        끝나거나(혹은 같은 키를 다시 눌러 조기 붕괴시키면) 흡수한 적 수에 비례한
        폭발 데미지를 방출한다."""
        p = self.player
        self._vortex = {'x': p.x, 'y': p.y, 'r': 4, 'ms': 30000.0,
                        'tick_ms': 0.0, 'absorbed': 0, 'key': key}
        self.animator.add(ShockwaveAnim(p.x, p.y, self._VORTEX_COL, rmax=4.5, dur=700))
        self.animator.particles.emit_levelup(p.x, p.y)
        self.animator.add(BannerAnim(t('ult_vortex'), self._VORTEX_COL,
                                     y=110, size=32, duration_ms=1600))
        self._start_shake(6, 380)
        self._start_punch_zoom(0.05, 150)
        self._begin_ult(key, 30000.0)   # 쿨타임은 30초 지속 종료 후(또는 조기 붕괴 시) 시작
        self.audio.play('skill_whirl')
        self.messages.append((t('ult_vortex_msg'), 'warn'))
        return True

    def _vortex_tick(self):
        """소용돌이 지속 효과 한 틱 — 반경 내 적을 중심으로 한 칸씩 끌어당기고
        피해를 입히며, 중심에 도달한 적은 흡수되어 즉사한다."""
        v = self._vortex
        vx, vy, r = v['x'], v['y'], v['r']
        self.animator.particles.emit_basic_hit(vx, vy)
        for e in list(self.dungeon.enemies):
            if not e.is_alive():
                continue
            if max(abs(e.x - vx), abs(e.y - vy)) > r:
                continue
            if e.tactical_ai and e.is_boss:
                # A boss may be damaged by the ultimate, never teleported or
                # insta-deleted by its ordinary-enemy absorption mechanic.
                dmg = roll_damage(self._skill_atk, e.defense, 0.4)
                e.take_damage(dmg)
                self.animator.add(HitFlashAnim(e.x, e.y, dmg, self._VORTEX_COL))
                if not e.is_alive():
                    self._on_enemy_killed(e)
                continue
            if e.x == vx and e.y == vy:            # 중심 도달 — 흡수(즉사)
                e.take_damage(e.hp)
                self.animator.particles.emit_death(e.x, e.y, self._VORTEX_COL)
                v['absorbed'] += 1
                if not e.is_alive():
                    self._on_enemy_killed(e)
                continue
            ddx = (vx > e.x) - (vx < e.x)
            ddy = (vy > e.y) - (vy < e.y)
            nx, ny = e.x + ddx, e.y + ddy
            if nx == vx and ny == vy:               # 이번 틱에 중심 도달 — 즉시 흡수
                e.take_damage(e.hp)
                self.animator.particles.emit_death(e.x, e.y, self._VORTEX_COL)
                v['absorbed'] += 1
                if not e.is_alive():
                    self._on_enemy_killed(e)
                continue
            if (self.dungeon.in_bounds(nx, ny) and self.dungeon.is_walkable(nx, ny)
                    and not self.dungeon.get_enemy_at(nx, ny)):
                e.x, e.y = nx, ny
            dmg = roll_damage(self._skill_atk, e.defense, 0.4)
            e.take_damage(dmg)
            self.animator.add(HitFlashAnim(e.x, e.y, dmg, self._VORTEX_COL))
            if not e.is_alive():
                v['absorbed'] += 1
                self._on_enemy_killed(e)

    def _vortex_release(self):
        """소용돌이 소멸 — 흡수한 적의 수에 비례한 폭발 데미지를 반경 내에 방출."""
        v = self._vortex
        vx, vy, r, absorbed = v['x'], v['y'], v['r'], v['absorbed']
        self.animator.add(ShockwaveAnim(vx, vy, self._VORTEX_COL, rmax=r + 1.5, dur=650))
        self.animator.particles.emit_levelup(vx, vy)
        self._start_shake(8, 500)
        self.audio.play('skill_whirl')
        if absorbed <= 0:
            self.messages.append((t('ult_vortex_release_empty'), 'info'))
            return
        mul = 0.5 * min(absorbed, 12)
        hits = 0
        for e in list(self.dungeon.enemies):
            if e.is_alive() and max(abs(e.x - vx), abs(e.y - vy)) <= r:
                dmg = roll_damage(self._skill_atk, e.defense, mul)
                e.take_damage(dmg)
                self.animator.add(HitFlashAnim(e.x, e.y, dmg, self._VORTEX_COL))
                self.animator.particles.emit_basic_hit(e.x, e.y)
                hits += 1
                if not e.is_alive():
                    self._on_enemy_killed(e)
        self.messages.append((t('ult_vortex_release', absorbed, hits), 'good'))

    # ─────────────── 보스 처치 ────────────────────────────────────────
    def _boss_escape_tiles(self, start, target=None, excluded=None):
        """Reachable corridor tiles, treating the proposed exit as a terminal.
        No visibility/map changes and no existing portal restriction: the
        boss reward will move/replace that portal after a safe choice.
        """
        from collections import deque
        d = self.dungeon
        if start == excluded or not d.in_bounds(*start):
            return set()
        reached = {start}
        q = deque([start])
        while q:
            x, y = q.popleft()
            if (x, y) == target:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xy = (x + dx, y + dy)
                if xy == excluded or xy in reached or not d.in_bounds(*xy):
                    continue
                tile = d.tiles[xy[1]][xy[0]]
                if xy != target and tile.tile_type in (
                        TileType.DOOR, TileType.BURNING_DOOR, TileType.LOCKED_DOOR,
                        TileType.ALTAR, TileType.SHOP):
                    continue
                if xy != target and tile.blocked and tile.tile_type != TileType.SHIFT_WALL:
                    continue
                reached.add(xy)
                q.append(xy)
        return reached

    def _safe_boss_portal_pos(self):
        """Choose a reachable floor tile that cannot cut off the boss exit.
        Prefer adjacent tiles as before. Never turn a corridor into a forced
        town trip; avoid cutting off other reachable loot and passageways too.
        """
        d = self.dungeon
        start = (self.player.x, self.player.y)
        target = d.stairs_pos
        reachable = self._boss_escape_tiles(start, target)
        if target not in reachable:
            return None
        sx, sy = start
        neighbors = [(sx + dx, sy + dy) for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))]
        ordered = neighbors + sorted(reachable.difference(neighbors, {start}),
                                     key=lambda xy: (abs(xy[0]-sx)+abs(xy[1]-sy), xy))
        def is_floor(pos):
            return (pos in reachable and pos != target and
                    d.tiles[pos[1]][pos[0]].tile_type == TileType.FLOOR and
                    d.get_enemy_at(*pos) is None)
        for pos in ordered:
            if is_floor(pos) and reachable.difference({pos}) <= self._boss_escape_tiles(start, target, pos):
                return pos
        # In a one-tile corridor, the start tile may be the only safe portal.
        # The player can walk away toward the exit and step back to use it;
        # don't use it if it would split the remaining traversable region.
        if is_floor(start):
            for pos in neighbors:
                if is_floor(pos) and reachable.difference({start}) <= self._boss_escape_tiles(pos, target, start):
                    return start
        return None

    def _check_boss_cleared(self):
        if (self.dungeon.is_boss_floor and
                self.dungeon.boss and
                not self.dungeon.boss.is_alive() and
                self.dungeon.stairs_pos is None):
            bx, by = self.dungeon.boss.x, self.dungeon.boss.y
            # Solo dungeon progression only; preserve co-op/survival placement rules.
            safe_exit = not (self._coop_dungeon or self._survival_active or self._burning_active)
            start = (self.player.x, self.player.y)
            placed = False
            for ddx, ddy in [(0, -1), (0, 1), (-1, 0), (1, 0),
                             (0, -2), (0, 2), (-2, 0), (2, 0)]:
                wx, wy = bx + ddx, by + ddy
                if (self.dungeon.in_bounds(wx, wy) and
                        self.dungeon.tiles[wy][wx].tile_type == TileType.WALL and
                        self.dungeon.is_walkable(bx+ddx//2 if abs(ddx)==2 else bx,
                                                 by+ddy//2 if abs(ddy)==2 else by)):
                    if safe_exit and (wx, wy) not in self._boss_escape_tiles(start, (wx, wy)):
                        continue
                    self.dungeon.tiles[wy][wx] = Tile.door()
                    self.dungeon.stairs_pos = (wx, wy)
                    placed = True
                    break
            if not placed:
                target = (bx, by)
                if safe_exit and (target == start or target not in self._boss_escape_tiles(start, target)):
                    # Unusual moved-boss layout: don't open inside a separated room
                    # or under the player's feet if a reachable floor is available.
                    choices = [xy for xy in self._boss_escape_tiles(start)
                               if xy != start and self.dungeon.tiles[xy[1]][xy[0]].tile_type == TileType.FLOOR]
                    if choices:
                        target = min(choices, key=lambda xy: (abs(xy[0]-bx)+abs(xy[1]-by), xy))
                    else:
                        target = start
                self.dungeon.tiles[target[1]][target[0]] = Tile.door()
                self.dungeon.stairs_pos = target
            self.messages.append((t('boss_clear'), 'good'))
            self.audio.play('stairs')
            self._start_shake(6, 400)
            # 구역(보스) 클리어 보상: 마을 귀환 포탈 자동 개방
            if safe_exit:
                pos = self._safe_boss_portal_pos()
                if pos is not None:
                    self._spawn_town_portal(*pos)
                else:
                    # Exit access beats convenience when no safe floor remains.
                    # An older scroll portal must not still block the new door.
                    self.dungeon.town_portal_pos = None
            else:
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)):
                    px_, py_ = self.player.x + ddx, self.player.y + ddy
                    if (self.dungeon.is_walkable(px_, py_)
                            and (px_, py_) != self.dungeon.stairs_pos):
                        self._spawn_town_portal(px_, py_)
                        break

    # ─────────────── 버닝 스테이지 ──────────────────────────────────
    def _enter_burning_stage(self):
        self._burning_floor       = self.floor
        self._burning_active      = True
        self._burning_timer_ms    = BURNING_DURATION_MS
        self._burning_spawn_timer = 500            # 0.5초 후 첫 파도
        self._burning_wave        = 0
        self._burning_warned_10s  = False

        dungeon, start, _layout = generate_arena()
        self.dungeon = dungeon
        self._theme  = BURNING_THEME

        self.player.x, self.player.y = start
        self.player.hp = self.player.max_hp        # 체력 완전 회복

        self.camera = Camera(ARENA_WIDTH, ARENA_HEIGHT)
        self.camera.center_on(self.player.x, self.player.y)

        self.messages.clear()
        self.messages.append((t('burning_enter'), 'bad'))
        self.audio.play('boss_appear')
        self._start_shake(6, 500)

    def _update_burning(self, dt_ms: int):
        dt_ms = min(dt_ms, 200)   # 한 프레임이 타이머를 200ms 이상 삭감하지 않도록
        self._burning_timer_ms    -= dt_ms
        self._burning_spawn_timer -= dt_ms

        # 10초 경고
        if (not self._burning_warned_10s and
                self._burning_timer_ms <= 10_000):
            self._burning_warned_10s = True
            self.messages.append((t('burning_10sec'), 'bad'))
            self._start_shake(4, 300)

        # 생존 달성
        if self._burning_timer_ms <= 0:
            self._exit_burning_stage(survived=True)
            return

        # 파도 스폰
        live = sum(1 for e in self.dungeon.enemies if e.is_alive())
        if self._burning_spawn_timer <= 0 and live < MAX_LIVE_ENEMIES:
            self._burning_spawn_timer = SPAWN_INTERVAL_MS
            self._burning_wave       += 1
            new_enemies = spawn_wave(
                self.dungeon, self._enemy_data,
                self._burning_floor, self._burning_wave,
            )
            self.dungeon.enemies.extend(new_enemies)
            self.messages.append((t('burning_wave', self._burning_wave), 'warn'))

        # 오래된 dead 적 정리 (성능)
        if len(self.dungeon.enemies) > MAX_LIVE_ENEMIES * 2:
            self.dungeon.enemies = [e for e in self.dungeon.enemies if e.is_alive()]

    def _exit_burning_stage(self, survived: bool):
        self._burning_active = False
        self._fortify_effect = None      # 이펙트 초기화
        self._remove_fortify_buff()

        if survived:
            self.messages.append((t('burning_survived'), 'good'))
            self.audio.play('levelup')
            self._ach_unlock('ACH_BURNING')
            # 다음 보스 층으로 이동
            boss_floor = ((self._burning_floor // 5) + 1) * 5
            self.floor = max(boss_floor, self._burning_floor + 1)
        else:
            self.messages.append((t('burning_failed'), 'info'))
            self.audio.play('death')
            self.floor = self._burning_floor
            self.player.hp = max(1, self.player.max_hp // 4)  # 25% 잔여 HP

        self._start_fade(self._load_floor)

    # ─────────────── 무한 생존 모드 (Endless Survival) ────────────────
    # 업그레이드 풀: id → (플레이어 스탯 적용). 드래프트에서 3장 중 1장 선택, 영구 누적.
    _SURV_UPGRADE_IDS = ['hp', 'atk', 'aspd', 'move', 'eva', 'def', 'heal']

    def start_survival_mode(self, char_class='warrior'):
        """무한 생존 모드 직행 (test_main.py survival). 테스트 기록 격리 + Lv10 시작.
        테스트용: DD_SURV_LEVEL 환경변수로 시작 레벨 상향(기본 SURVIVAL_START_LEVEL)."""
        self._is_test_mode = True
        from core.save_load import use_test_data
        use_test_data(True)
        self._records = load_records()
        self._storage, self._storage_cap = load_storage()
        self._gold_mult = ng_plus_gold_mult(self._records)
        self._title_badge = bool(self._records.get('active_title'))
        try:
            env_lvl = int(os.environ.get('DD_SURV_LEVEL', SURVIVAL_START_LEVEL))
        except (TypeError, ValueError):
            env_lvl = SURVIVAL_START_LEVEL
        level = max(SURVIVAL_START_LEVEL, min(99, env_lvl))
        self._begin_survival_run(char_class, char_name='TestHero', start_level=level)
        self.clock.tick()

    def _persist_survival_level(self):
        """공유 캐릭터: 무한 생존에서 올린 레벨/XP를 세이브 슬롯에 역저장.
        레벨업분만 깔끔히 반영(아이템/장비/층 불변, 증강 왜곡 제외)."""
        if self._survival_slot is None or self.player is None or self._is_test_mode:
            return
        from core.save_load import load_game, save_raw
        from entities.player import Player
        data = load_game(self._survival_slot)
        if not data or not isinstance(data.get('player'), dict):
            return
        pl = data['player']
        start_lvl = int(self._survival_start_level)
        final_lvl = int(self.player.level)
        final_xp  = int(self.player.xp)
        cur_lvl = int(pl.get('level', 1))
        cur_xp  = int(pl.get('xp', 0))
        gained  = final_lvl - start_lvl
        # 전진(레벨↑ 또는 같은 레벨서 XP↑)일 때만 저장
        if gained <= 0 and not (final_lvl == cur_lvl and final_xp > cur_xp):
            return
        if gained > 0:
            # 저장된 스탯에 '레벨업 델타'만 적용(기어/강화 보존, 증강 제외)
            cls = data.get('char_class') or pl.get('char_class', 'warrior')
            tmp = Player(0, 0, char_class=cls if cls in CLASSES else 'warrior')
            tmp.level        = cur_lvl
            tmp.xp_next       = int(pl.get('xp_next', tmp.xp_next))
            tmp.max_hp        = int(pl.get('max_hp', tmp.max_hp))
            tmp.attack        = int(pl.get('attack', tmp.attack))
            tmp.defense       = int(pl.get('defense', tmp.defense))
            tmp.attack_speed  = float(pl.get('attack_speed', tmp.attack_speed))
            tmp.move_speed    = float(pl.get('move_speed', tmp.move_speed))
            tmp.evasion       = int(pl.get('evasion', tmp.evasion))
            for _ in range(gained):
                tmp._level_up()
            pl['level']       = tmp.level
            pl['max_hp']      = tmp.max_hp
            pl['attack']      = tmp.attack
            pl['defense']     = tmp.defense
            pl['attack_speed'] = tmp.attack_speed
            pl['move_speed']  = tmp.move_speed
            pl['evasion']     = tmp.evasion
            pl['xp_next']     = tmp.xp_next
            pl['xp']          = final_xp
            pl['hp']          = min(int(pl.get('hp', tmp.max_hp)), tmp.max_hp)
            self._survival_level_up = True
        else:
            pl['xp'] = final_xp     # 같은 레벨 내 XP 전진만
        save_raw(self._survival_slot, data)

    def _quit_game(self):
        """게임 종료 — 무한 생존 진행 중이면 도달 레벨을 먼저 저장한다."""
        if self._survival_active and self._survival_persist:
            self._persist_survival_level()
        pygame.quit(); sys.exit()

    def _launch_survival(self):
        """메뉴에서 무한 생존 진입 — 공유 캐릭터(세이브 슬롯) 선택 화면으로.
        정식 모드: 던전 캐릭터를 그대로 사용하고 레벨/XP를 공유(아이템은 비영속)."""
        if any(c.get('exists') for c in self._cards):
            self._menu_page = 'survival_select'
            self._menu_settings_sel = 0
            self.audio.play('menu_select')
        else:
            # 공유 캐릭터가 없으면 먼저 새 게임으로 캐릭터를 만들어야 한다
            self.messages.append((t('surv_need_char'), 'warn'))
            self.audio.play('player_hit')

    def _survival_select_items(self):
        """무한 생존 캐릭터 선택 항목: 기존 캐릭터들 + 뒤로 (공유 캐릭터만)."""
        items = [('slot', c['slot']) for c in self._cards if c.get('exists')]
        items.append(('back', None))
        return items

    def _handle_survival_select_action(self, action):
        items = self._survival_select_items()
        ty = action['type']
        if ty == 'move' and action.get('dy'):
            self._menu_settings_sel = (self._menu_settings_sel + action['dy']) % len(items)
            self.audio.play('menu_select')
        elif ty in ('wait', 'confirm', 'load'):
            self._activate_survival_select(self._menu_settings_sel)

    def _activate_survival_select(self, idx):
        items = self._survival_select_items()
        if not (0 <= idx < len(items)):
            return
        kind, val = items[idx]
        if kind == 'slot':
            self._begin_survival_from_slot(val)
        elif kind == 'back':
            self._menu_page = 'main'
            self.audio.play('menu_select')

    def _begin_survival_from_slot(self, slot):
        """공유 캐릭터: 세이브 슬롯의 캐릭터로 무한 생존 시작.
        캐릭터의 현재 레벨/XP/정체성을 그대로 사용하고, 종료 시 레벨/XP를 역저장."""
        from core.save_load import load_game
        data = load_game(slot)
        if not data:
            self.messages.append((t('surv_need_char'), 'warn'))
            return
        pl = data.get('player') or {}
        cls = data.get('char_class') or pl.get('char_class', 'warrior')
        if cls not in CLASSES:
            cls = 'warrior'
        app = (data.get('appearance') or pl.get('appearance')
               or {'skin': 0, 'hair': 0, 'haircol': 0})
        name = data.get('name', 'Hero')
        lvl = max(1, int(pl.get('level', 1)))
        self.audio.play('menu_select')
        self._menu_page = 'main'
        self._begin_survival_run(cls, name, app, start_level=lvl, persist=True)
        # 캐릭터의 중간 XP 진행도 반영
        if self.player is not None:
            self.player.xp = int(pl.get('xp', self.player.xp))
        self._survival_slot = slot        # 종료 시 레벨/XP 역저장 대상
        self.clock.tick()

    def _daily_menu_info(self):
        """메뉴 표시용 오늘의 챌린지 정보 — 변수 id / streak / 오늘 최고점."""
        from core import daily as _daily
        mut = _daily.daily_mutator()
        rec = self._records.get('daily') or {}
        today = _daily.daily_id()
        return {
            'mutator': mut['id'],
            'streak':  self._daily_streak(),
            'best':    int(rec.get('best', 0)) if rec.get('date') == today else 0,
            'done':    rec.get('date') == today,
        }

    def _launch_daily(self):
        """일일 챌린지 진입 — 오늘의 시드/변수로 결정론적 런 시작(전원 동일).
        레벨은 SURVIVAL_START_LEVEL 고정(공정성). 저장된 생존 캐릭터가 있으면
        직업/외형만 재사용, 없으면 워리어 기본 외형으로 즉시 시작(원클릭)."""
        from core import daily as _daily
        seed = _daily.daily_seed()
        mut  = _daily.daily_mutator()
        did  = _daily.daily_id()
        # 정체성(직업/외형)은 첫 번째 세이브 캐릭터에서 빌려온다(없으면 기본 워리어).
        # 레벨은 공정성을 위해 전원 SURVIVAL_START_LEVEL 고정.
        card = next((c for c in self._cards if c.get('exists')), None)
        cls  = (card['char_class'] if card and card.get('char_class') in CLASSES
                else 'warrior')
        app  = (card.get('appearance') if card else None) or {'skin': 0, 'hair': 0, 'haircol': 0}
        name = card['name'] if card else 'Hero'
        self.audio.play('menu_select')
        self._begin_survival_run(cls, name, app,
                                 start_level=SURVIVAL_START_LEVEL, persist=False,
                                 daily_seed=seed, mutator=mut, daily_id=did)
        # 오늘의 변수 배너
        self.messages.append(
            (t('daily_mutator_banner', t('mut_' + mut['id'])), 'warn'))
        self.clock.tick()

    def _begin_survival_run(self, char_class, char_name='Hero', appearance=None,
                            start_level=None, persist=False,
                            daily_seed=None, mutator=None, daily_id=None,
                            coop=False, seed=None):
        """무한 생존 런 셋업 — 인벤/장비/층은 저장하지 않는 일회성 런.
        start_level(기본 Lv10 또는 저장된 생존 레벨)에서 시작 + 스킬 전부 최대·
        조합 전체 해금 + 공속 극대화(아케이드 손맛). persist=True면 종료 시 레벨 저장.
        daily_seed 지정 시 일일 챌린지 — 아레나/시작 증강/변수가 결정론적.
        coop=True면 co-op 무한 생존(seed로 아레나 공유, 드래프트는 팀 동기화)."""
        if start_level is None:
            start_level = SURVIVAL_START_LEVEL
        self._survival_persist = persist
        self._survival_slot = None        # 기본: 역저장 없음(슬롯 진입 시 이후 설정)
        self._survival_start_level = start_level
        self._survival_coop = coop
        self._daily_active  = daily_seed is not None
        self._daily_seed    = daily_seed
        self._daily_mutator = mutator
        self._daily_id      = daily_id
        # 아레나 시드: co-op=공유 seed, 일일=daily_seed, 그 외=랜덤(None)
        self._survival_arena_seed = seed if coop else (daily_seed if daily_seed else None)
        self._char_class = char_class if char_class in CLASSES else 'warrior'
        self._char_name  = char_name or 'Hero'
        self._char_appearance = dict(appearance) if appearance else \
            {'skin': 0, 'hair': 0, 'haircol': 0}
        self._save_data       = None
        self.floor            = 1
        self._facing          = 'down'
        self._walk_frame      = 0
        self.messages         = []
        self.skills           = SkillManager()
        self._run_kills       = 0
        # 스킬 전부 최대 레벨 + 조합/스킬북 전체 해금
        self._skill_levels    = {sid: SKILL_MAX_LEVEL for sid in ALL_SKILL_DEFS}
        self._skill_xp        = {sid: 0 for sid in ALL_SKILL_DEFS}
        self._equipped_skills = default_equipped_for(self._char_class)
        self._apply_subclass_equips()
        self._skill_enchants  = {
            sid: {'power': 0, 'haste': 0, 'efficiency': 0, 'arcane': 0}
            for sid in ALL_SKILL_DEFS
        }
        self._unlocked_combos = set(COMBO_SKILL_DEFS.keys())
        self._skill_books     = set(COMBO_SKILL_DEFS.keys())
        self._arcane_window_ms  = 0
        self._arcane_last_skill = None
        self._combo_count = 0
        self._combo_ms    = 0.0
        self._in_town         = False
        self._coop_dungeon    = coop     # co-op이면 월드 동기화 경로 활성 유지
        self._coop_seed       = None
        if not coop:
            self._coop_diff   = None
        self._reset_downed_state()
        self._dungeon_session = None
        from core.quests import fresh_states
        self._quests = fresh_states()
        from core.coop_quests import fresh_states as _coop_fresh
        self._coop_quests = _coop_fresh()
        self._dialog = None
        self._max_floor_reached = 1
        self._load_floor(is_new_game=True)      # 레벨1 기본 플레이어 생성
        self._apply_skill_level_cds()
        p = self.player
        # 저장된 생존 레벨(최소 Lv10)에서 시작 — 레벨업 스탯 곡선 그대로 적용
        for _ in range(max(0, start_level - p.level)):
            p._level_up()
        p.hp = p.max_hp
        # 공격속도 극대화 — 손맛/스킬 회전을 시원하게
        p.attack_speed = max(p.attack_speed, 8.0)
        # 증강 상태 초기화 (매 런 새로 선택)
        self._reset_augments()
        # 일일 챌린지: 오늘의 변수(mutator)를 플레이어 시작 보정으로 반영
        if self._daily_active and mutator:
            self._apply_daily_player_effect(mutator.get('player'))
        self.state = 'playing'
        self._enter_survival()   # 초기화 누적 시간 소비 — 첫 dt 왜곡 방지
        if coop:
            # co-op: 호스트만 시작 드래프트를 개시(양쪽 동기화). 클라는 이벤트 대기.
            if self.net is not None and self.net.is_host:
                self._coop_open_draft()
            return
        # 일일: 시작 증강 3택을 결정론적으로(전원 동일) — 전역 RNG를 시드 고정
        if self._daily_active and daily_seed is not None:
            random.seed(daily_seed ^ 0x5EED)
        self._open_survival_augment()   # 런 시작 증강 드래프트 (아레나는 일시정지)
        if self._daily_active and daily_seed is not None:
            random.seed()   # 이후 게임플레이는 다시 비결정론적으로 복귀

    def _apply_daily_player_effect(self, kind):
        """오늘의 변수에 딸린 플레이어 시작 보정(증강 필드 재사용)."""
        p = self.player
        if kind == 'lifesteal':
            self._aug_lifesteal = max(self._aug_lifesteal, 0.08)
        elif kind == 'frost':
            self._aug_frost_aura = True
        elif kind == 'regen':
            self._aug_regen = max(self._aug_regen, 3.0)
        elif kind == 'giant':
            self._aug_size_scale = 1.4
            p.max_hp = int(p.max_hp * 1.6); p.hp = p.max_hp
            p.attack = int(p.attack * 1.2)

    def _apply_daily_to_enemies(self, enemies, mut):
        """오늘의 변수를 스폰된 적에 곱연산으로 반영(체력·공격·속도)."""
        hp_m  = mut.get('enemy_hp', 1.0)
        dmg_m = mut.get('enemy_dmg', 1.0)
        spd_m = mut.get('spd', 1.0)
        for e in enemies:
            if hp_m != 1.0:
                e.max_hp = max(1, int(e.max_hp * hp_m)); e.hp = e.max_hp
            if dmg_m != 1.0:
                e.attack = max(1, int(e.attack * dmg_m))
            if spd_m != 1.0:                 # 속도↑ = 간격(ms)↓
                e.move_ms   = max(120, int(e.move_ms   / spd_m))
                e.attack_ms = max(300, int(e.attack_ms / spd_m))

    def _enter_survival(self):
        self._survival_active   = True
        self._survival_wave     = 0
        self._survival_spawn_ms = 500
        self._survival_elapsed  = 0.0
        self._survival_kills0   = self._run_kills
        self._survival_score    = 0
        self._survival_upgrades = []
        self._survival_next_up  = 12       # 첫 드래프트까지 12킬
        self._survival_final    = None
        self._survival_stage    = 0
        self._survival_bonus    = 0
        self._surv_score_pulse  = 0.0
        self._surv_next_milestone = 1000
        self._fever_active      = False
        self._fever_peak        = 0
        self._fever_pulse       = 0.0

        # 시드 고정 아레나(co-op·일일=전원 동일 지형), 그 외=랜덤. 레이아웃 6종.
        _aseed = getattr(self, '_survival_arena_seed', None)
        dungeon, start, layout = generate_arena(_aseed)
        self.dungeon = dungeon
        self._survival_layout = layout
        self._theme  = BURNING_THEME
        self.player.x, self.player.y = start
        self.player.hp = self.player.max_hp
        self.camera = Camera(ARENA_WIDTH, ARENA_HEIGHT)
        self.camera.center_on(self.player.x, self.player.y)
        self.messages.clear()
        self.messages.append((t('survival_enter'), 'warn'))
        self.messages.append((t('arena_layout', t('arena_' + layout)), 'info'))
        self.audio.play('boss_appear')
        self._start_shake(5, 400)
        # 트릭 지형: 폭발 배럴 + 용암 분출구 (시드 결정론 → co-op 동일)
        self._spawn_survival_hazards(_aseed)

    # ── 트릭 지형: 폭발 배럴 + 용암 분출구 ──────────────────────────
    def _surv_free_tile(self, rng, center, clear_r=6, avoid=None):
        """아레나 내 빈 바닥 1칸(걷기 가능·적/프롭 없음·중앙 비움). 실패 시 None."""
        avoid = avoid or set()
        d = self.dungeon
        for _ in range(80):
            x = rng.randint(BORDER + 3, d.width - BORDER - 4)
            y = rng.randint(BORDER + 3, d.height - BORDER - 4)
            if not d.is_walkable(x, y):
                continue
            if max(abs(x - center[0]), abs(y - center[1])) <= clear_r:
                continue
            if (x, y) in avoid or d.get_enemy_at(x, y):
                continue
            return x, y
        return None

    def _spawn_survival_hazards(self, seed):
        """시드 결정론으로 폭발 배럴 + 용암 분출구 배치(co-op 양쪽 동일)."""
        import random as _r
        rng = _r.Random((seed if seed is not None else 0) ^ 0xBA22E1)
        center = (self.dungeon.width // 2, self.dungeon.height // 2)
        self._lava_vents = []
        used = set()
        # 폭발 배럴(파괴 프롭) — 맞으면 폭발·연쇄
        from entities.enemy import Enemy
        nid = 0
        for _ in range(rng.randint(8, 13)):
            pos = self._surv_free_tile(rng, center, avoid=used)
            if not pos:
                continue
            used.add(pos)
            d = {'name': 'Barrel', 'hp': 1, 'attack': 0, 'defense': 0, 'xp': 0,
                 'color': [210, 120, 50], 'key': 'crate', 'is_prop': True}
            e = Enemy(pos[0], pos[1], d)
            e.is_barrel = True
            e.net_id = nid; nid += 1
            self.dungeon.enemies.append(e)
        # co-op: 웨이브 적 net_id가 배럴과 겹치지 않게 카운터를 뒤로
        self._coop_enemy_next = nid
        # 용암 분출구 — 주기적으로 분출(텔레그래프 후)
        for _ in range(rng.randint(3, 5)):
            pos = self._surv_free_tile(rng, center, clear_r=7, avoid=used)
            if not pos:
                continue
            used.add(pos)
            self._lava_vents.append({'x': pos[0], 'y': pos[1], 'phase': 'idle',
                                     't': rng.randint(1500, 4000)})

    def _barrel_explode(self, ex, ey, _depth=0):
        """폭발 배럴 — 범위 피해 + 인접 배럴 연쇄(재귀 가드)."""
        if _depth > 8:
            return
        radius = 3
        dmg = 55 + self._survival_wave * 4 + self.player.level * 3
        self.animator.particles.emit_fireball_hit(ex, ey)
        self.animator.add(HitFlashAnim(ex, ey, 0, (255, 160, 60)))
        self._gold_flash_ms = max(self._gold_flash_ms, 90)
        self._start_shake(6, 220)
        self.audio.play('tier_up')
        # co-op 클라는 폭발 피해 적용 안 함(호스트 권위) — 연출만
        host_auth = not (self._coop_dungeon and self.net is not None
                         and not self.net.is_host)
        chain = []
        for e in list(self.dungeon.enemies):
            if not e.is_alive() or max(abs(e.x - ex), abs(e.y - ey)) > radius:
                continue
            if getattr(e, 'is_barrel', False) and (e.x, e.y) != (ex, ey):
                chain.append(e); continue
            if e.is_prop or not host_auth:
                continue
            e.take_damage(dmg); e.on_hurt(ex, ey)
            self.animator.add(HitFlashAnim(e.x, e.y, dmg, (255, 150, 60)))
            if not e.is_alive():
                self._on_enemy_killed(e)
        for b in chain:                       # 연쇄
            if b in self.dungeon.enemies:
                self.dungeon.enemies.remove(b)
                self._barrel_explode(b.x, b.y, _depth + 1)

    def _update_lava(self, dt):
        """용암 분출구 사이클: idle→warn(텔레그래프)→erupt(피해)→idle."""
        if not self._lava_vents:
            return
        host_auth = not (self._coop_dungeon and self.net is not None
                         and not self.net.is_host)
        for v in self._lava_vents:
            v['t'] -= dt
            if v['t'] > 0:
                continue
            if v['phase'] == 'idle':
                v['phase'] = 'warn'; v['t'] = 850
            elif v['phase'] == 'warn':
                v['phase'] = 'erupt'; v['t'] = 550
                self._lava_erupt(v, host_auth)
            else:
                v['phase'] = 'idle'; v['t'] = 2200 + (hash((v['x'], v['y'])) % 2000)

    def _lava_erupt(self, v, host_auth):
        """분출 순간 — 반경 1칸 적(호스트 권위) + 내 플레이어 피해."""
        ex, ey = v['x'], v['y']
        self.animator.particles.emit_fireball_hit(ex, ey)
        self._start_shake(4, 160)
        self.audio.play('fireball')
        dmg = 50 + self._survival_wave * 3 + self.player.level * 2
        for e in list(self.dungeon.enemies):
            if (host_auth and e.is_alive() and not e.is_prop
                    and max(abs(e.x - ex), abs(e.y - ey)) <= 1):
                e.take_damage(dmg); e.on_hurt(ex, ey)
                self.animator.add(HitFlashAnim(e.x, e.y, dmg, (255, 130, 40)))
                if not e.is_alive():
                    self._on_enemy_killed(e)
        p = self.player
        if (p and p.is_alive() and max(abs(p.x - ex), abs(p.y - ey)) <= 1
                and getattr(p, 'invincible_ms', 0) <= 0):
            pdmg = max(6, int(p.max_hp * 0.12))
            p.take_damage(pdmg)
            self.animator.add(HitFlashAnim(p.x, p.y, pdmg, (255, 80, 40)))
            self._hurt_flash_ms = 260
            self._start_shake(5, 220)

    def _draw_lava_vents(self, cx, cy):
        """용암 분출구 렌더 — idle(여린 균열)/warn(맥동 링)/erupt(화염 분출)."""
        surf = self._game_surf
        tk = pygame.time.get_ticks()
        for v in self._lava_vents:
            sx = (v['x'] - cx) * TILE_SIZE
            sy = (v['y'] - cy) * TILE_SIZE
            if not (-TILE_SIZE <= sx <= GAME_W and -TILE_SIZE <= sy <= GAME_H):
                continue
            pxp, pyp = sx + TILE_SIZE // 2, sy + TILE_SIZE // 2
            ph = v['phase']
            if ph == 'idle':
                pygame.draw.circle(surf, (90, 35, 15), (pxp, pyp), 5)
                pygame.draw.circle(surf, (150, 60, 22), (pxp, pyp), 5, 1)
            elif ph == 'warn':
                pulse = 0.5 + 0.5 * math.sin(tk * 0.02)
                r = int(TILE_SIZE * 0.5 * (0.7 + 0.3 * pulse))
                pygame.draw.circle(surf, (255, int(120 + 80 * pulse), 40),
                                   (pxp, pyp), r, 2)
                pygame.draw.circle(surf, (255, 80, 20), (pxp, pyp), 4)
            else:   # erupt
                r = int(TILE_SIZE * 0.6)
                glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow, (255, 110, 30, 180), (r, r), r)
                pygame.draw.circle(glow, (255, 220, 120, 230), (r, r), r // 2)
                surf.blit(glow, (pxp - r, pyp - r))

    def _apply_survival_aug_effects(self, dt_ms):
        """증강 상시 효과(내 캐릭터 대상) — 흡혈/서리/전역둔화/재생.
        co-op에선 각 클라가 자기 캐릭터에 대해 매 프레임 직접 적용한다."""
        if self._aug_lifesteal > 0:      # 흡혈귀: 흡혈 버프를 매 프레임 갱신(상시 유지)
            self.player.lifesteal_ms = 500
            self.player.lifesteal_pct = max(self.player.lifesteal_pct, self._aug_lifesteal)
        if self._aug_frost_aura:         # 서리 오라: 반경 내 적 둔화(진화 시 강화)
            px, py = self.player.x, self.player.y
            frad = 6 if self._evo_permafrost else 4
            fslow = 0.7 if self._evo_permafrost else 0.5
            for e in self.dungeon.enemies:
                if e.is_alive() and max(abs(e.x - px), abs(e.y - py)) <= frad:
                    e.slowed_ms = max(e.slowed_ms, 350)
                    e.slow_pct = max(e.slow_pct, fslow)
        if self._aug_global_slow > 0:    # 시간 왜곡(전설): 전역 적 둔화
            for e in self.dungeon.enemies:
                if e.is_alive():
                    e.slowed_ms = max(e.slowed_ms, 350)
                    e.slow_pct = max(e.slow_pct, self._aug_global_slow)
        if self._aug_regen > 0:          # 재생: 초당 HP 회복
            self._aug_regen_acc += dt_ms
            while self._aug_regen_acc >= 1000:
                self._aug_regen_acc -= 1000
                self.player.hp = min(self.player.max_hp,
                                     int(self.player.hp + self._aug_regen))

    def _update_survival(self, dt_ms: int):
        dt_ms = min(dt_ms, 200)
        self._survival_elapsed  += dt_ms
        self._survival_spawn_ms -= dt_ms

        # ── 증강 상시 효과(내 캐릭터) ────────────────────────────────
        self._apply_survival_aug_effects(dt_ms)

        # 난이도 자동 스케일 = 플레이어 파워(레벨 + 획득 증강) 기반.
        # 저레벨엔 적 강도·밀도·스폰수를 낮춰 순하게, 성장할수록 램프업.
        # (완만한 시간 크리프를 얹어 캠핑해도 서서히 압박이 는다.)
        power = (self.player.level - 1) + len(self._survival_augs)
        tcreep = int(self._survival_elapsed / 30000)      # 30초마다 +1
        vfloor = 1 + int(power * 0.9) + tcreep             # 적 강도
        diff   = 1 + power + tcreep                        # 적 수/강적 비율 티어
        interval = max(700, 2000 - power * 55 - int(self._survival_elapsed / 1000) * 4)
        live_cap = min(MAX_LIVE_ENEMIES, 14 + power * 4)   # 동시 활성 상한(몰살 방지)
        per_cap  = max(4, 4 + power * 2)                   # 1회 스폰 상한
        # 일일 챌린지 변수: 밀도(count) 반영
        mut = self._daily_mutator if self._daily_active else None
        if mut:
            cmul = mut.get('count', 1.0)
            live_cap = min(MAX_LIVE_ENEMIES, int(live_cap * cmul))
            per_cap  = max(3, int(per_cap * cmul))
        live = sum(1 for e in self.dungeon.enemies
                   if e.is_alive() and not e.is_prop)   # 배럴/프롭 제외
        if self._survival_spawn_ms <= 0 and live < live_cap:
            self._survival_spawn_ms = interval
            self._survival_wave += 1
            # 초반 웨이브(1~5)엔 보스급 제외 — 시작부터 보스가 쏟아지면 너무 빡세다.
            allow_boss = self._survival_wave >= 6
            if mut and mut.get('boss_early'):    # boss_rush: 이른 웨이브부터 보스
                allow_boss = self._survival_wave >= 2
            new_enemies = spawn_wave(self.dungeon, self._enemy_data, vfloor, diff,
                                     allow_boss=allow_boss)
            new_enemies = new_enemies[:per_cap]
            if mut:                              # 적 능력치/속도 변수 반영
                self._apply_daily_to_enemies(new_enemies, mut)
            if self._survival_coop:              # co-op: 인원수 난이도 + net_id 부여
                self._coop_scale_wave(new_enemies)
            self.dungeon.enemies.extend(new_enemies)

        # 킬 기반 증강 드래프트 (시작 증강과 동일한 아수라장 결로 반복)
        kills = self._run_kills - self._survival_kills0
        if kills >= self._survival_next_up:
            self._survival_next_up = kills + 12 + len(self._survival_augs) * 4
            if self._survival_coop:
                self._coop_open_draft()          # 팀 공유 일시정지 드래프트
            else:
                self._open_survival_augment()

        # 시간/단계 기반 아이템 보상 (30초마다 스테이지 상승 → 보급 패키지)
        target_stage = int(self._survival_elapsed // self._SURV_STAGE_MS)
        while self._survival_stage < target_stage:
            self._survival_stage += 1
            self._survival_stage_reward(self._survival_stage)

        # 점수 = 파도*5 + 생존 초 + 누적(킬 배율점수 + 스테이지 보너스)
        # (킬 점수는 콤보 배율로 _survival_bonus에 적립 → 도파민 극대화)
        self._survival_score = (self._survival_wave * 5
                                + int(self._survival_elapsed / 1000)
                                + self._survival_bonus)

        # 점수판 펄스 감쇠
        if self._surv_score_pulse > 0:
            self._surv_score_pulse = max(0.0, self._surv_score_pulse - dt_ms / 260.0)

        # 점수 마일스톤 연출 (1000점마다 플래시 + 배너 + 셰이크)
        while self._survival_score >= self._surv_next_milestone:
            self._survival_milestone_flash(self._surv_next_milestone)
            self._surv_next_milestone += 1000

        if len(self.dungeon.enemies) > MAX_LIVE_ENEMIES * 2:
            self.dungeon.enemies = [e for e in self.dungeon.enemies if e.is_alive()]

    _FEVER_COMBO     = 20      # 열광 돌입 연쇄 수(GODLIKE 티어와 동일선)
    _FEVER_WINDOW_MS = 5500    # 열광 중 연쇄 창(기본 4000 → 연장, 지속 보상)
    _FEVER_MULT_CAP  = 8.0     # 천장 돌파 배율 상한

    def _survival_combo_mult(self) -> float:
        """콤보 연쇄 배율 — 킬 점수를 곱한다(연쇄가 뜨거울수록 폭발).
        20연쇄(열광)부터는 천장 없이 연속 상승 → 고수의 폭주 구간 보상."""
        c = self._combo_count
        if c >= self._FEVER_COMBO:
            # 20→3.0, 30→4.0, 50→6.0 … 최대 8.0 (킬마다 +0.1)
            return min(self._FEVER_MULT_CAP, 3.0 + (c - self._FEVER_COMBO) * 0.1)
        if c >= 15: return 2.5
        if c >= 10: return 2.0
        if c >= 5:  return 1.5
        return 1.0

    def _survival_add_kill_score(self, x, y):
        """무한 생존 킬 점수 적립(콤보 배율) + '+N' 팝업 + 점수판 펄스."""
        mult = self._survival_combo_mult()
        pts = int(10 * mult)
        self._survival_bonus += pts
        self._surv_score_pulse = 1.0
        if mult >= 1.5:
            tier = self._combo_tier(self._combo_count)
            col = tier[2] if tier else (255, 230, 140)
            self.animator.add(CalloutAnim(x, y, f'+{pts}', col))

    def _survival_milestone_flash(self, milestone):
        """점수 마일스톤 도달 연출."""
        self.animator.add(BannerAnim(f'★ {milestone:,}',
                                     (255, 225, 110), y=98, size=30, duration_ms=1200))
        self._gold_flash_ms = 240
        self.audio.play('tier_up')
        self._start_shake(5, 240)

    def _survival_phoenix_revive(self):
        """불사조(전설) — 사망 순간 1회 부활: HP 50% 복구 + 주변 폭발 + 짧은 무적."""
        self._aug_phoenix -= 1
        p = self.player
        p.hp = max(1, int(p.max_hp * 0.5))
        p.stamina = p.stamina_max
        p.invincible_ms = max(getattr(p, 'invincible_ms', 0), 2200)
        # 부활 노바 — 주변 적 일소(반경 4)
        px, py = p.x, p.y
        for e in list(self.dungeon.enemies):
            if e.is_alive() and max(abs(e.x - px), abs(e.y - py)) <= 4:
                e.take_damage(999999); e.on_hurt(px, py)
                if not e.is_alive():
                    self._on_enemy_killed(e)
        self.animator.add(BannerAnim(t('aug_phoenix_proc'), (255, 150, 60),
                                     y=120, size=32, duration_ms=1600))
        self.animator.particles.emit_fireball_hit(px, py)
        self.animator.particles.emit_levelup(px, py)
        self._gold_flash_ms = 260
        self._start_shake(7, 500)
        self.audio.play('levelup_big')
        self.messages.append((t('aug_phoenix_proc'), 'good'))

    def _survival_grant_item(self, key, n=1, cap=None):
        """소비 아이템을 인벤에 지급(스택). cap이 있으면 그 개수까지만. 지급 수 반환."""
        data = self._item_data.get(key)
        if not data:
            return 0
        from entities.item import Item
        have = sum(it.count for it in self.player.inventory
                   if it.item_type == 'consumable' and it.key == key)
        given = 0
        for _ in range(n):
            if cap is not None and have >= cap:
                break
            d = dict(data); d['key'] = key; d['count'] = 1
            if not self.player.add_item(Item(self.player.x, self.player.y, d)):
                break
            have += 1; given += 1
        return given

    def _survival_stage_reward(self, stage):
        """시간/단계 보상 — 스테이지 상승 시 체력·SP 완전 회복 + 보급 아이템 패키지.
        (킬 기반=증강/빌드, 시간 기반=아이템 보급 — 두 축 분리)."""
        p = self.player
        p.hp = p.max_hp
        p.stamina = p.stamina_max
        bonus = 50 * stage
        self._survival_bonus += bonus
        # 보급 패키지 (스테이지에 따라 점증)
        self._survival_grant_item('sp_surge_potion', 1, cap=self._SP_POTION_MAX)
        self._survival_grant_item('large_health_potion', 2)
        if stage % 3 == 0:
            self._survival_grant_item('whirlwind_potion', 1)
            self._survival_grant_item('bomb', 1)
        if stage % 5 == 0:
            self._survival_grant_item('sp_surge_potion', 2, cap=self._SP_POTION_MAX)
        # 몬스터 제거 아이템 — 강력하므로 드물게(후반일수록)
        if stage % 2 == 0:
            self._survival_grant_item('cryo_bomb', 1, cap=3)
        if stage % 4 == 0:
            self._survival_grant_item('meteor_scroll', 1, cap=3)
        if stage % 6 == 0:
            self._survival_grant_item('singularity_orb', 1, cap=2)
        # 연출
        self.animator.add(BannerAnim(t('survival_stage_banner', stage),
                                     (255, 210, 90), y=120, size=28, duration_ms=1500))
        self.messages.append((t('survival_stage_reward', stage), 'good'))
        self.animator.particles.emit_levelup(p.x, p.y)
        self.audio.play('levelup_big')
        self.audio.play('tier_up')
        self._start_shake(4, 260)

    def _open_survival_upgrade(self):
        """웨이브 보상 — 업그레이드 3장 중 택1 (로그라이트 드래프트)."""
        self._surv_choices = random.sample(self._SURV_UPGRADE_IDS, 3)
        self._surv_cursor  = 0
        self.state = 'survival_upgrade'
        self.audio.play('levelup')

    def _handle_survival_upgrade_action(self, action):
        ty = action['type']
        if ty == 'use_item' and 0 <= action.get('slot', -1) < len(self._surv_choices):
            self._surv_cursor = action['slot']
            self._handle_survival_upgrade_action({'type':'confirm'})
        elif ty == 'move' and action.get('dx'):
            self._surv_cursor = (self._surv_cursor + action['dx']) % len(self._surv_choices)
            self.audio.play('menu_select')
        elif ty == 'confirm':
            uid = self._surv_choices[self._surv_cursor]
            self._survival_apply_upgrade(uid)
            self._survival_upgrades.append(uid)
            self.state = 'playing'

    def _survival_apply_upgrade(self, uid):
        p = self.player
        if uid == 'hp':
            p.max_hp += 20; p.hp = min(p.max_hp, p.hp + 20)
        elif uid == 'atk':
            p.attack += 3
        elif uid == 'aspd':
            p.attack_speed += 0.4
        elif uid == 'move':
            p.move_speed += 0.3
        elif uid == 'eva':
            p.evasion += 5
        elif uid == 'def':
            p.defense += 2
        elif uid == 'heal':
            p.hp = p.max_hp
        self.messages.append((t('survival_pick', t('surv_up_' + uid)), 'good'))
        self.animator.particles.emit_levelup(p.x, p.y)
        self.audio.play('tier_up')

    # 아수라장: SP 소모 배율(35%) + 무한 기력 물약 드랍/소지 설정
    _SURVIVAL_SP_MUL = 0.35
    _SP_POTION_KEY   = 'sp_surge_potion'
    _SP_POTION_MAX   = 5       # 기본 소지 상한
    _SP_POTION_DROP  = 0.05    # 킬당 드랍 확률(5%)
    _SURV_STAGE_MS   = 30000   # 시간/단계 보상 간격(30초마다 스테이지 ↑)
    _SURV_DRAFT_MS   = 12000   # co-op 증강 드래프트 자동선택까지 시간(12초)
    _SURV_XP_MULT    = 0.4     # 무한 생존 XP 배율 — 던전 레벨업과 5:5 밸런스(공유 캐릭터)

    # ─────────────── 증강(Augment) — 아수라장 스타일 강화 ────────────
    # 단순 스탯이 아닌 빌드를 규정하는 기믹 강화. 시작 + 강화마다 3장 중 1택.
    # 고유 변신(max 1) + 반복 강화(스택) 혼합 → 매 선택이 같은 "증강" 결.
    _SURV_AUGMENTS = [
        # 전설(legendary) — 판을 뒤집는 초강력 (희귀 등장)
        'titan', 'glass_cannon', 'speedster', 'berserker_pact', 'detonator',
        'phoenix', 'time_warp',
        # 희귀(rare) — 강력한 고유 기믹
        'vampire', 'bullet_storm', 'frost_aura', 'lifedrain', 'overclock',
        # 일반(common) — 반복 강화(스택)
        'overpower', 'frenzy', 'vitality', 'fleet', 'evasive', 'bulwark', 'regen',
    ]
    _AUG_MAX = {
        'titan': 1, 'glass_cannon': 1, 'speedster': 1, 'berserker_pact': 1,
        'detonator': 1, 'phoenix': 1, 'time_warp': 1,
        'vampire': 1, 'bullet_storm': 1, 'frost_aura': 1,
        'lifedrain': 3, 'overclock': 3,
        # 일반: overpower/frenzy/vitality는 사실상 무제한(드래프트 고갈 방지)
        'overpower': 99, 'frenzy': 99, 'vitality': 99,
        'fleet': 3, 'evasive': 3, 'bulwark': 3, 'regen': 3,
    }
    # 등급: legendary / rare / common — 드래프트 가중치·카드 비주얼에 사용
    _AUG_RARITY = {
        'titan': 'legendary', 'glass_cannon': 'legendary', 'speedster': 'legendary',
        'berserker_pact': 'legendary', 'detonator': 'legendary',
        'phoenix': 'legendary', 'time_warp': 'legendary',
        'vampire': 'rare', 'bullet_storm': 'rare', 'frost_aura': 'rare',
        'lifedrain': 'rare', 'overclock': 'rare',
        'overpower': 'common', 'frenzy': 'common', 'vitality': 'common',
        'fleet': 'common', 'evasive': 'common', 'bulwark': 'common', 'regen': 'common',
    }
    _RARITY_WEIGHT = {'legendary': 12, 'rare': 40, 'common': 100}
    _RARITY_COLOR  = {'legendary': (255, 180, 70), 'rare': (95, 160, 240),
                      'common': (170, 180, 195)}
    _AUG_COLOR = {
        'titan':          (220, 170,  90),
        'glass_cannon':   (240, 110, 110),
        'speedster':      (120, 220, 235),
        'vampire':        (210,  80, 130),
        'berserker_pact': (235, 120,  60),
        'bullet_storm':   (180, 150, 245),
        'detonator':      (255, 160,  70),
        'frost_aura':     (140, 205, 255),
        'phoenix':        (255, 140,  60),
        'time_warp':      (150, 130, 245),
        'overpower':      (240, 150,  90),
        'frenzy':         (240, 200,  90),
        'vitality':       (120, 225, 130),
        'fleet':          (150, 230, 210),
        'evasive':        (200, 220, 130),
        'bulwark':        (160, 175, 210),
        'lifedrain':      (215, 100, 150),
        'overclock':      (180, 160, 245),
        'regen':          (130, 230, 170),
    }

    def _reset_augments(self):
        self._aug_id = None
        self._survival_augs = []
        self._aug_choices = []
        self._aug_cursor = 0
        self._aug_size_scale = 1.0
        self._aug_cd_mul = 1.0
        self._aug_lifesteal = 0.0
        self._aug_skill_burst = False
        self._aug_on_kill_explode = False
        self._aug_frost_aura = False
        self._aug_regen = 0.0
        self._aug_regen_acc = 0.0
        self._aug_exploding = False
        self._aug_phoenix = 0        # 불사조 부활 충전(전설)
        self._aug_global_slow = 0.0  # 시간왜곡 전역 둔화율(전설)
        # ── 증강 진화(Evolution) — 특정 조합 보유 시 상위 합체 ──
        self._survival_evos = []     # 발동한 진화 id 목록
        self._evo_bloodstorm = False # 흡혈탄막: 탄막 사거리↑ + 흡혈탄
        self._evo_permafrost = False # 절대영도: 서리 오라 반경/둔화 강화
        self._evo_cataclysm  = False # 대재앙: 처치 폭발 반경/피해 대폭
        self._evo_warptitan  = False # 광폭 거신: 거신 크기 유지 + 민첩

    # 진화 레시피 — 필요한 증강(id: 최소 보유수). 전부 충족 시 1회 발동.
    _AUG_EVOLUTIONS = [
        {'id': 'evo_bloodstorm', 'req': {'vampire': 1, 'bullet_storm': 1}},
        {'id': 'evo_permafrost', 'req': {'frost_aura': 1, 'time_warp': 1}},
        {'id': 'evo_cataclysm',  'req': {'detonator': 1, 'overpower': 3}},
        {'id': 'evo_immortal',   'req': {'phoenix': 1, 'regen': 2}},
        {'id': 'evo_warptitan',  'req': {'titan': 1, 'berserker_pact': 1}},
    ]
    _EVO_COLOR = (255, 225, 120)   # 진화 = 황금

    def _open_survival_augment(self):
        """증강 드래프트 — 3장 중 1택(아레나 일시정지). 시작·강화 공용.
        등급 가중치로 뽑되(전설 희귀) 최대치 획득분은 제외 → 신선함 유지."""
        owned = self._survival_augs
        avail = [a for a in self._SURV_AUGMENTS
                 if owned.count(a) < self._AUG_MAX.get(a, 1)]
        if len(avail) < 3:      # 안전망(사실상 발생 안 함 — 무제한 반복형 존재)
            avail = self._SURV_AUGMENTS[:]
        # 등급 가중 비복원 추출 3장
        pool = list(avail)
        picks = []
        for _ in range(3):
            if not pool:
                break
            weights = [self._RARITY_WEIGHT.get(self._AUG_RARITY.get(a, 'common'), 100)
                       for a in pool]
            choice = random.choices(pool, weights=weights, k=1)[0]
            picks.append(choice)
            pool.remove(choice)
        self._aug_choices = picks
        self._aug_cursor = 0
        # 전설이 뜨면 특별 연출(골드 플래시 + 셰이크)
        if any(self._AUG_RARITY.get(a) == 'legendary' for a in picks):
            self._gold_flash_ms = 200
            self._start_shake(4, 220)
        self.state = 'survival_augment'
        # co-op: 방치 시 자동 랜덤 선택 카운트다운(파트너 무한 대기 방지)
        self._surv_draft_timer_ms = self._SURV_DRAFT_MS if self._survival_coop else 0.0
        self.audio.play('levelup')

    def _auto_pick_augment(self):
        """co-op 드래프트 시간 초과 — 현재 커서(또는 랜덤) 증강을 자동 확정."""
        if not self._aug_choices:
            return
        self._aug_cursor = random.randrange(len(self._aug_choices))
        self.messages.append((t('coop_surv_auto_pick'), 'info'))
        self._handle_survival_augment_action({'type': 'confirm'})

    def _handle_survival_augment_action(self, action):
        ty = action['type']
        if ty == 'use_item' and 0 <= action.get('slot', -1) < len(self._aug_choices):
            self._aug_cursor = action['slot']
            self._handle_survival_augment_action({'type': 'confirm'})
        elif ty == 'move' and action.get('dx'):
            self._aug_cursor = (self._aug_cursor + action['dx']) % len(self._aug_choices)
            self.audio.play('menu_select')
        elif ty == 'confirm':
            self._survival_apply_augment(self._aug_choices[self._aug_cursor])
            self.state = 'playing'
            if self._survival_coop and self.net is not None:
                # co-op: 내 선택 완료를 알리고 파트너 대기(전원 완료 시 재개)
                if self.net.is_host:
                    self._coop_survival_pick_done(self.net.tp.local_id())
                else:
                    self.net.send_event('surv_pick_done')
                    self._surv_wait_partner = True

    def _survival_apply_augment(self, aid):
        p = self.player
        self._aug_id = aid
        self._survival_augs.append(aid)
        # ── 고유 변신형 ──────────────────────────────────────────────
        if aid == 'titan':                       # 거신: 거대·강력하지만 굼뜸
            self._aug_size_scale = 1.6
            p.max_hp = int(p.max_hp * 2.2); p.hp = p.max_hp
            p.attack = int(p.attack * 1.4)
            p.move_speed = round(p.move_speed * 0.72, 2)
        elif aid == 'glass_cannon':              # 유리대포: 압도적 화력·종잇장 체력
            p.attack = int(p.attack * 2.3)
            p.max_hp = max(1, int(p.max_hp * 0.45)); p.hp = p.max_hp
        elif aid == 'speedster':                 # 질풍: 초고속·소형·회피
            self._aug_size_scale = 0.7
            p.move_speed = round(p.move_speed * 1.7, 2)
            p.attack_speed = round(p.attack_speed * 1.3, 2)
            p.evasion = min(60, p.evasion + 18)
        elif aid == 'vampire':                    # 흡혈귀: 상시 흡혈·낮은 체력
            self._aug_lifesteal = 0.30
            p.max_hp = max(1, int(p.max_hp * 0.8)); p.hp = p.max_hp
        elif aid == 'berserker_pact':             # 광란의 계약: 쿨↓·공속↑·무방비
            self._aug_cd_mul = 0.45
            p.attack_speed = round(p.attack_speed * 1.5, 2)
            p.attack = int(p.attack * 1.2)
            p.defense = 0
        elif aid == 'bullet_storm':               # 탄막: 스킬마다 8방향 탄막·쿨↓
            self._aug_skill_burst = True
            self._aug_cd_mul = min(self._aug_cd_mul, 0.7)
        elif aid == 'detonator':                  # 연쇄폭발: 처치 시 광역 폭발
            self._aug_on_kill_explode = True
            p.attack = int(p.attack * 1.15)
        elif aid == 'frost_aura':                 # 서리 오라: 주변 적 상시 둔화
            self._aug_frost_aura = True
            p.defense += 4
        elif aid == 'phoenix':                    # 불사조(전설): 사망 시 1회 부활
            self._aug_phoenix += 1
            p.max_hp = int(p.max_hp * 1.15); p.hp = p.max_hp
        elif aid == 'time_warp':                  # 시간 왜곡(전설): 전역 둔화 + 쿨↓
            self._aug_global_slow = max(self._aug_global_slow, 0.4)
            self._aug_cd_mul = min(self._aug_cd_mul, 0.6)
        # ── 반복 강화형 (스택) ───────────────────────────────────────
        elif aid == 'overpower':                  # 과부하: 공격력 대폭
            p.attack = int(p.attack * 1.25) + 1
        elif aid == 'frenzy':                     # 광분: 공격속도
            p.attack_speed = round(p.attack_speed + 0.7, 2)
        elif aid == 'vitality':                   # 활력: 최대 HP + 완전 회복
            p.max_hp = int(p.max_hp * 1.25) + 5; p.hp = p.max_hp
        elif aid == 'fleet':                      # 경보: 이동속도
            p.move_speed = round(p.move_speed + 0.35, 2)
        elif aid == 'evasive':                    # 회피: 회피율
            p.evasion = min(80, p.evasion + 8)
        elif aid == 'bulwark':                    # 방벽: 방어력
            p.defense += 5
        elif aid == 'lifedrain':                  # 생명 흡수: 상시 흡혈 누적
            self._aug_lifesteal = min(0.6, self._aug_lifesteal + 0.12)
        elif aid == 'overclock':                  # 과열 회로: 쿨타임 추가 단축
            self._aug_cd_mul = max(0.2, self._aug_cd_mul * 0.82)
        elif aid == 'regen':                      # 재생: 초당 HP 회복 누적
            self._aug_regen += max(2, int(p.max_hp * 0.015))
        # 쿨타임 배율 반영 (증강 후 재적용)
        self._apply_skill_level_cds()
        self.messages.append((t('survival_pick', t('aug_' + aid)), 'good'))
        self.animator.particles.emit_levelup(p.x, p.y)
        self.audio.play('tier_up')
        self._start_shake(4, 220)
        # 조합 충족 시 진화 발동
        self._check_augment_evolutions()

    def _check_augment_evolutions(self):
        """보유 증강이 진화 레시피를 충족하면 상위 진화로 합체(1회)."""
        owned = self._survival_augs
        for recipe in self._AUG_EVOLUTIONS:
            eid = recipe['id']
            if eid in self._survival_evos:
                continue
            if all(owned.count(a) >= n for a, n in recipe['req'].items()):
                self._apply_evolution(eid)

    def _evolution_hint_for(self, aid):
        """드래프트 카드용 진화 힌트 — 이 증강을 고르면 발동/근접하는 진화.
        반환 (evo_id, name, ready). ready=True면 지금 고르면 즉시 진화.
        아직 발동 안 한 레시피 중, 다른 재료를 이미 보유해 의미 있는 것만."""
        owned = self._survival_augs
        best = None
        for r in self._AUG_EVOLUTIONS:
            if r['id'] in self._survival_evos or aid not in r['req']:
                continue
            req = r['req']
            ready = all(owned.count(a) + (1 if a == aid else 0) >= n
                        for a, n in req.items())
            have_other = any(owned.count(a) >= n
                             for a, n in req.items() if a != aid)
            if not ready and not have_other:
                continue          # 다른 재료가 하나도 없으면 힌트 생략(스팸 방지)
            cand = (r['id'], t('evo_' + r['id']), ready)
            if best is None or (ready and not best[2]):
                best = cand       # ready 힌트를 우선
        return best

    def _apply_evolution(self, eid):
        """진화 증강 발동 — 강력한 보너스 + 황금 연출."""
        p = self.player
        self._survival_evos.append(eid)
        # 진화 도감: 최초 발견 영구 기록
        seen = set(self._records.get('evos_seen') or [])
        if eid not in seen:
            seen.add(eid)
            self._records['evos_seen'] = sorted(seen)
            if not self._is_test_mode:
                from core.save_load import save_records
                save_records(self._records)
        if eid == 'evo_bloodstorm':      # 흡혈탄막: 탄막 사거리↑ + 흡혈 대폭
            self._evo_bloodstorm = True
            self._aug_lifesteal = min(0.75, self._aug_lifesteal + 0.2)
        elif eid == 'evo_permafrost':    # 절대영도: 서리/전역 둔화 강화 + 방어
            self._evo_permafrost = True
            self._aug_global_slow = max(self._aug_global_slow, 0.65)
            p.defense += 6
        elif eid == 'evo_cataclysm':     # 대재앙: 처치 폭발 강화 + 공격력
            self._evo_cataclysm = True
            p.attack = int(p.attack * 1.25)
        elif eid == 'evo_immortal':      # 불멸: 부활 +1회 + 재생 대폭
            self._aug_phoenix += 1
            self._aug_regen += max(4, int(p.max_hp * 0.02))
        elif eid == 'evo_warptitan':     # 광폭 거신: 거신 유지 + 민첩·쿨↓
            self._evo_warptitan = True
            p.move_speed = round(p.move_speed * 1.6, 2)   # 거신의 굼뜸 상쇄+
            p.attack_speed = round(p.attack_speed * 1.4, 2)
            self._aug_cd_mul = min(self._aug_cd_mul, 0.4)
            p.max_hp = int(p.max_hp * 1.2); p.hp = p.max_hp
        self._apply_skill_level_cds()
        # 황금 연출 — 배너 + 강한 플래시 + 셰이크 + 큰 효과음
        self.animator.add(BannerAnim(t('evo_banner', t('evo_' + eid)),
                                     self._EVO_COLOR, y=100, size=34, duration_ms=1900))
        self.animator.particles.emit_levelup(p.x, p.y)
        self._gold_flash_ms = 300
        self._start_shake(8, 560)
        self.audio.play('levelup_big')
        self.messages.append((t('evo_banner', t('evo_' + eid)), 'good'))

    def _aug_fire_burst(self):
        """탄막 증강 — 8방향 직선 탄막 방사(스킬 시전 시). 흡혈탄막 진화 시 사거리↑."""
        px, py = self.player.x, self.player.y
        rng = 10 if self._evo_bloodstorm else 6
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (1, -1), (-1, 1), (-1, -1)):
            facing = self._DIR_NAME.get((dx, dy), 'right' if dx >= 0 else 'left')
            land = (px, py)
            for i in range(1, rng + 1):
                nx, ny = px + dx * i, py + dy * i
                if not self.dungeon.in_bounds(nx, ny) or self.dungeon.tiles[ny][nx].blocked:
                    break
                enemy = self.dungeon.get_enemy_at(nx, ny)
                if enemy:
                    dmg = roll_damage(self._skill_atk, enemy.defense, 0.7)
                    enemy.take_damage(dmg); enemy.on_hurt(px, py)
                    self._apply_lifesteal(dmg)
                    self.animator.add(HitFlashAnim(nx, ny, dmg, (190, 160, 250)))
                    self.animator.particles.emit_basic_hit(nx, ny)
                    if not enemy.is_alive():
                        self._on_enemy_killed(enemy)
                land = (nx, ny)
            self.animator.add(MagicBoltAnim(px, py, land[0], land[1], facing, (190, 160, 250)))

    def _aug_kill_explode(self, ex, ey):
        """연쇄폭발 증강 — 처치 지점 반경 폭발(재진입 가드)."""
        if self._aug_exploding:
            return
        self._aug_exploding = True
        try:
            # 대재앙(진화): 폭발 반경/피해 대폭
            radius = 3 if self._evo_cataclysm else 2
            dmg_mul = 1.3 if self._evo_cataclysm else 0.8
            self.animator.particles.emit_fireball_hit(ex, ey)
            self._start_shake(5 if self._evo_cataclysm else 4, 160)
            for ddx in range(-radius, radius + 1):
                for ddy in range(-radius, radius + 1):
                    if ddx == 0 and ddy == 0:
                        continue
                    nx, ny = ex + ddx, ey + ddy
                    enemy = self.dungeon.get_enemy_at(nx, ny)
                    if not enemy or not enemy.is_alive():
                        continue
                    dmg = roll_damage(self._skill_atk, enemy.defense, dmg_mul)
                    enemy.take_damage(dmg); enemy.on_hurt(ex, ey)
                    self.animator.add(HitFlashAnim(nx, ny, dmg, (255, 150, 60)))
                    if not enemy.is_alive():
                        self._on_enemy_killed(enemy)
        finally:
            self._aug_exploding = False

    def _end_survival(self):
        self._survival_active = False
        kills = self._run_kills - self._survival_kills0
        reached_level = self.player.level
        self._survival_final = {
            'wave':  self._survival_wave,
            'kills': kills,
            'time':  int(self._survival_elapsed / 1000),
            'score': self._survival_score,
            'level': reached_level,
            'stage': self._survival_stage,
            'fever_peak': self._fever_peak,
            'daily': self._daily_active,
            'coop':  self._survival_coop,
            'mutator': (self._daily_mutator or {}).get('id') if self._daily_active else None,
        }
        dirty = False
        if self._survival_coop:
            # co-op: 팀 점수 최고기록(전용) — 캐릭터/일일 영속 없음
            best = self._records.get('survival_coop_best', 0)
            self._survival_new_best = self._survival_score > best
            if self._survival_new_best:
                self._records['survival_coop_best'] = self._survival_score
                dirty = True
        elif self._daily_active:
            # 일일 챌린지: 오늘 날짜별 최고점 + 연속 도전 streak 기록
            dirty |= self._record_daily_result(self._survival_score)
            self._survival_new_best = getattr(self, '_daily_new_best', False)
            dirty |= self._ach_check_daily()
        else:
            best = self._records.get('survival_best', 0)
            self._survival_new_best = self._survival_score > best
            if self._survival_new_best:
                self._records['survival_best'] = self._survival_score
                dirty = True
        # 전용 생존 캐릭터: 도달 최고 레벨만 영속 저장(아이템/층은 저장 안 함)
        self._survival_level_up = False
        # 공유 캐릭터: 올린 레벨/XP를 세이브 슬롯에 역저장(아이템/층 불변)
        if self._survival_slot is not None:
            self._persist_survival_level()
        if dirty and not self._is_test_mode:
            from core.save_load import save_records
            save_records(self._records)
        # 리더보드: 최고 점수 제출(테스트 제외; Steam KeepBest)
        if not self._is_test_mode:
            self.leaderboards.player_name = self._char_name or 'Hero'
            if self._survival_coop:
                self.leaderboards.submit_coop(int(self._survival_score))
            elif self._daily_active:
                self.leaderboards.submit_daily(int(self._survival_score))
            else:
                self.leaderboards.submit_survival(int(self._survival_score))
        self.audio.play('death')
        self._start_shake(6, 500)
        self.state = 'survival_over'

    def _record_daily_result(self, score):
        """일일 챌린지 결과 기록 — 오늘의 최고점 + 연속 도전 streak.
        records['daily'] = {date, best, streak, best_streak, plays}. dirty 반환."""
        from core import daily as _daily
        today = self._daily_id or _daily.daily_id()
        rec = dict(self._records.get('daily') or {})
        self._daily_new_best = False
        if rec.get('date') == today:
            # 같은 날 재도전 — 최고점만 갱신, streak 유지
            if score > int(rec.get('best', 0)):
                rec['best'] = int(score)
                self._daily_new_best = True
            rec['plays'] = int(rec.get('plays', 0)) + 1
        else:
            # 새 날 — streak 판정(전날 도전했으면 연속, 아니면 1로 리셋)
            prev = rec.get('date')
            streak = (int(rec.get('streak', 0)) + 1
                      if prev and prev == _daily.prev_day(today) else 1)
            rec = {'date': today, 'best': int(score), 'streak': streak,
                   'best_streak': max(int(rec.get('best_streak', 0)), streak),
                   'plays': 1}
            self._daily_new_best = True
        rec['best_streak'] = max(int(rec.get('best_streak', 0)),
                                 int(rec.get('streak', 1)))
        self._records['daily'] = rec
        return True

    def _ach_check_daily(self):
        """일일 챌린지 업적 판정 — 첫 완료 / streak 3·7 / 모든 변수 경험.
        경험한 변수 집합을 records['daily_mutators_seen']에 누적. dirty 반환."""
        from core import daily as _daily
        # 첫 완료
        self._ach_unlock('ACH_DAILY_FIRST')
        # streak
        streak = int((self._records.get('daily') or {}).get('streak', 0))
        if streak >= 3:
            self._ach_unlock('ACH_DAILY_STREAK_3')
        if streak >= 7:
            self._ach_unlock('ACH_DAILY_STREAK_7')
        # 경험한 변수 누적 → 전부 경험 시 달성
        seen = set(self._records.get('daily_mutators_seen') or [])
        mid = (self._daily_mutator or {}).get('id')
        dirty = False
        if mid and mid not in seen:
            seen.add(mid)
            self._records['daily_mutators_seen'] = sorted(seen)
            dirty = True
        if len(seen) >= len(_daily.MUTATORS):
            self._ach_unlock('ACH_DAILY_ALL_MUTATORS')
        return dirty

    def _daily_streak(self):
        """오늘 기준 유효한 연속 도전 수(끊겼으면 0)."""
        from core import daily as _daily
        rec = self._records.get('daily') or {}
        today = _daily.daily_id()
        d = rec.get('date')
        if d == today:
            return int(rec.get('streak', 0))
        if d == _daily.prev_day(today):    # 어제까지 유지 — 오늘 도전하면 이어짐
            return int(rec.get('streak', 0))
        return 0

    def _survival_return_menu(self):
        self._survival_active = False
        if self._survival_coop:
            self._coop_return_town()   # co-op: 메인 메뉴 대신 협동 마을로 복귀
            return
        self.state = 'menu'
        self._menu_page = 'main'
        self.audio.play('menu_select')

    def _coop_return_town(self):
        """co-op 생존 종료 후 협동 마을로 복귀(세션 유지)."""
        self._survival_active = False
        self._survival_coop = False
        self._coop_dungeon = False
        self._surv_draft_open = False
        self._surv_wait_partner = False
        self._reset_downed_state()
        self.audio.play('menu_select')
        self._enter_town()

    def _survival_restart(self):
        """새 생존 런 즉시 재시작. 영속 캐릭터면 저장된(갱신된) 레벨서 다시 시작."""
        self.audio.play('menu_select')
        if self._survival_coop:
            # co-op: 마을로 복귀(호스트가 포탈에서 다시 개시). 개별 재시작 불가.
            self._coop_return_town()
            return
        if self._daily_active:
            self._launch_daily()      # 같은 오늘의 시드로 재도전
        elif self._survival_slot is not None:
            self._begin_survival_from_slot(self._survival_slot)  # 같은 공유 캐릭터(갱신 레벨)
        else:
            self._begin_survival_run(self._char_class, self._char_name,
                                     getattr(self, '_char_appearance', None),
                                     start_level=self._survival_start_level)
            self.clock.tick()

    def _survival_upgrade_card_rects(self):
        bw,bh=460,200
        bx=GAME_X+(GAME_W-bw)//2; by=GAME_Y+(GAME_H-bh)//2
        cw,ch,gap=132,118,14
        ox=bx+(bw-(cw*3+gap*2))//2
        return [pygame.Rect(ox+i*(cw+gap),by+44,cw,ch) for i in range(3)]

    def _gate_choice_card_rects(self):
        bw,bh=360,180
        bx=GAME_X+(GAME_W-bw)//2; by=GAME_Y+(GAME_H-bh)//2
        cw,ch,gap=90,90,16
        ox=bx+(bw-(cw*3+gap*2))//2
        return [pygame.Rect(ox+i*(cw+gap),by+62,cw,ch) for i in range(3)]

    def _render_survival_upgrade(self):
        """업그레이드 드래프트 — 3장 중 1장 선택 (월드 위 오버레이)."""
        s = self.screen
        bw, bh = 460, 200
        bx = GAME_X + (GAME_W - bw) // 2
        by = GAME_Y + (GAME_H - bh) // 2
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA); panel.fill((14, 20, 16, 246))
        s.blit(panel, (bx, by))
        pygame.draw.rect(s, (120, 220, 130), (bx, by, bw, bh), 2, border_radius=8)
        title = self.hud.font_md.render(t('survival_upgrade_title'), True, (150, 240, 160))
        s.blit(title, (bx + (bw - title.get_width()) // 2, by + 10))
        cw, ch, gap = 132, 118, 14
        total = cw * 3 + gap * 2
        ox = bx + (bw - total) // 2
        oy = by + 44
        for i, uid in enumerate(self._surv_choices):
            cx = ox + i * (cw + gap)
            sel = i == self._surv_cursor
            col = (150, 240, 160) if sel else (110, 140, 120)
            if sel:
                pygame.draw.rect(s, (28, 44, 32), (cx, oy, cw, ch), border_radius=8)
            pygame.draw.rect(s, col, (cx, oy, cw, ch), 2, border_radius=8)
            nm = self.hud.font_md.render(t('surv_up_' + uid), True, col)
            s.blit(nm, (cx + (cw - nm.get_width()) // 2, oy + 12))
            dy = oy + 40
            for line in self._wrap_text(t('surv_up_' + uid + '_d'),
                                        self.hud.font_sm, cw - 16):
                ls = self.hud.font_sm.render(line, True, (200, 220, 205))
                s.blit(ls, (cx + 8, dy)); dy += 15
            num = self.hud.font_sm.render(str(i + 1), True, col)
            s.blit(num, (cx + cw // 2 - num.get_width() // 2, oy + ch - 20))
        hint = self.hud.font_sm.render(t('survival_upgrade_hint'), True, (150, 170, 155))
        s.blit(hint, (bx + (bw - hint.get_width()) // 2, by + bh - 22))

    def _render_survival_over(self):
        """생존 종료 결과 화면."""
        s = self.screen
        f = self._survival_final or {}
        overlay = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        overlay.fill((6, 10, 8, 232))
        s.blit(overlay, (GAME_X, GAME_Y))
        cx = GAME_X + GAME_W // 2
        y = GAME_Y + 60
        is_daily = f.get('daily')
        title_txt = (t('coop_over_title') if f.get('coop')
                     else t('daily_over_title') if is_daily
                     else t('survival_over_title'))
        title = self.hud.font_lg.render(title_txt, True, (240, 120, 110))
        s.blit(title, (cx - title.get_width() // 2, y)); y += 44
        # 일일: 오늘의 변수 라벨
        if is_daily and f.get('mutator'):
            mt = self.hud.font_sm.render(
                t('daily_mutator_label', t('mut_' + f['mutator'])), True, (188, 170, 240))
            s.blit(mt, (cx - mt.get_width() // 2, y)); y += 26
        rows = [
            (t('survival_stat_level'), f"Lv {f.get('level', 0)}"),
            (t('survival_stat_stage'), str(f.get('stage', 0))),
            (t('survival_stat_wave'),  str(f.get('wave', 0))),
            (t('survival_stat_time'),  f"{f.get('time', 0)}s"),
            (t('survival_stat_kills'), str(f.get('kills', 0))),
            (t('survival_stat_combo'), f"{f.get('fever_peak', 0)}x"),
            (t('survival_stat_score'), str(f.get('score', 0))),
        ]
        for label, val in rows:
            ls = self.hud.font_md.render(label, True, (190, 200, 195))
            vs = self.hud.font_md.render(val, True, (240, 235, 150))
            s.blit(ls, (cx - 120, y))
            s.blit(vs, (cx + 120 - vs.get_width(), y))
            y += 34
        y += 6
        # 전용 생존 캐릭터 레벨 갱신 안내
        if getattr(self, '_survival_level_up', False):
            up = self.hud.font_sm.render(
                t('survival_level_saved', f.get('level', 0)), True, (120, 220, 245))
            s.blit(up, (cx - up.get_width() // 2, y)); y += 26
        if self._survival_new_best:
            nb = self.hud.font_md.render(t('survival_new_best'), True, (120, 240, 140))
            s.blit(nb, (cx - nb.get_width() // 2, y)); y += 34
        else:
            best_val = (self._records.get('survival_coop_best', 0) if f.get('coop')
                        else (self._records.get('daily') or {}).get('best', 0) if is_daily
                        else self._records.get('survival_best', 0))
            best = self.hud.font_sm.render(
                t('survival_best', best_val), True, (170, 190, 175))
            s.blit(best, (cx - best.get_width() // 2, y)); y += 30
        # 일일: 연속 도전 streak 표기(도파민 — 매일 이어가기)
        if is_daily:
            stk = self._daily_streak()
            if stk > 0:
                ss = self.hud.font_sm.render(
                    t('daily_streak', stk), True, (255, 190, 90))
                s.blit(ss, (cx - ss.get_width() // 2, y)); y += 28
        # 발동한 진화 증강(황금) 나열
        if self._survival_evos:
            evt = "✦ " + " · ".join(t('evo_' + e) for e in self._survival_evos)
            es = self.hud.font_sm.render(evt, True, self._EVO_COLOR)
            s.blit(es, (cx - es.get_width() // 2, y)); y += 28
        hint = self.hud.font_sm.render(t('survival_return_hint'), True, (160, 175, 165))
        s.blit(hint, (cx - hint.get_width() // 2, GAME_Y + GAME_H - 40))

    def _open_evo_codex(self, return_state):
        """진화 도감 열기 — 복귀 상태 기억."""
        self._codex_return = return_state
        self.state = 'evo_codex'
        self.audio.play('menu_select')

    def _render_evo_codex(self):
        """진화 도감 — 모든 진화의 레시피·효과·발견 여부(영구 기록)."""
        s = self.screen
        overlay = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        overlay.fill((8, 8, 16, 240))
        s.blit(overlay, (GAME_X, GAME_Y))
        seen = set(self._records.get('evos_seen') or [])
        active = set(getattr(self, '_survival_evos', []) or [])
        total = len(self._AUG_EVOLUTIONS)
        # 제목 + 진행도
        title = self.hud.font_lg.render(t('codex_title'), True, self._EVO_COLOR)
        s.blit(title, (GAME_X + (GAME_W - title.get_width()) // 2, GAME_Y + 26))
        prog = self.hud.font_sm.render(
            t('codex_progress', len(seen), total), True, (200, 200, 160))
        s.blit(prog, (GAME_X + (GAME_W - prog.get_width()) // 2, GAME_Y + 62))
        # 목록
        rx = GAME_X + 40
        rw = GAME_W - 80
        ry = GAME_Y + 92
        rh = 82
        for r in self._AUG_EVOLUTIONS:
            eid = r['id']
            found = eid in seen
            live = eid in active
            bd = self._EVO_COLOR if found else (70, 74, 90)
            bg = (30, 28, 18) if found else (18, 20, 28)
            pygame.draw.rect(s, bg, (rx, ry, rw, rh - 8), border_radius=8)
            pygame.draw.rect(s, bd, (rx, ry, rw, rh - 8),
                             2 if (found or live) else 1, border_radius=8)
            # 이름 (미발견은 ???)
            nm_txt = t('evo_' + eid) if found else '??????'
            nm = self.hud.font_md.render(f"✦ {nm_txt}", True,
                                         self._EVO_COLOR if found else (120, 124, 140))
            s.blit(nm, (rx + 14, ry + 8))
            if live:
                lv = self.hud.font_sm.render(t('codex_active'), True, (120, 240, 140))
                s.blit(lv, (rx + rw - lv.get_width() - 14, ry + 10))
            # 레시피 (항상 노출 — 발견 유도)
            recipe = "  +  ".join(
                (f"{t('aug_' + a)}×{n}" if n > 1 else t('aug_' + a))
                for a, n in r['req'].items())
            rc = self.hud.font_sm.render(recipe, True, (190, 200, 215))
            s.blit(rc, (rx + 14, ry + 34))
            # 효과 (발견 시만)
            if found:
                ef = self.hud.font_sm.render(t('evo_' + eid + '_d'), True, (170, 180, 165))
                s.blit(ef, (rx + 14, ry + 54))
            ry += rh
        hint = self.hud.font_sm.render(t('codex_hint'), True, (150, 160, 175))
        s.blit(hint, (GAME_X + (GAME_W - hint.get_width()) // 2, GAME_Y + GAME_H - 34))

    def _draft_card_rects(self):
        cw, ch, gap = 224, 250, 18
        ox = GAME_X + (GAME_W - (cw * 3 + gap * 2)) // 2
        return [pygame.Rect(ox + i * (cw + gap), GAME_Y + 118, cw, ch)
                for i in range(3)]

    _CHAPTER_CHOICES = ('blade', 'shield', 'swift')

    def _chapter_pick(self, idx):
        if self.state != 'chapter_blessing' or not 0 <= idx < 3:
            return
        p = self.player
        if idx == 0:
            p.attack += 3
        elif idx == 1:
            p.defense += 2
            p.max_hp += 5
            p.hp = p.max_hp
        else:
            p.move_speed += 0.20
            p.attack_speed += 0.25
        p.chapter_blessing_pending = False
        self.messages.append((t('chapter_' + self._CHAPTER_CHOICES[idx]), 'good'))
        self.state = 'playing'
        self.audio.play('levelup')
        self._do_autosave(in_town=False)

    def _handle_chapter_blessing_action(self, action):
        ty = action['type']
        if ty == 'use_item':
            self._chapter_pick(action.get('slot', -1))
        elif ty == 'move' and action.get('dx'):
            self._chapter_cursor = (self._chapter_cursor + action['dx']) % 3
        elif ty == 'confirm':
            self._chapter_pick(self._chapter_cursor)

    def _chapter_intro_button(self):
        return pygame.Rect(GAME_X + (GAME_W-260)//2, GAME_Y+410,260,48)

    def _begin_chapter_intro(self):
        if self.state != 'chapter_intro':
            return
        self.state = 'playing'
        self._opening_wait_action = True
        self._opening_grace_ms = 0.0
        self.animator.add(BannerAnim(t('chapter_one'), (255,220,150), y=110,size=16,duration_ms=3000))
        # The intro explains these actions; skip duplicative popups for this profile.
        seen = self._records.setdefault('tutorial_seen', [])
        for key in ('move','attack','skill'):
            if key not in seen:
                seen.append(key)
        if not self._is_test_mode:
            from core.save_load import save_records
            save_records(self._records)
        self.audio.play('menu_confirm')

    def _render_chapter_intro(self):
        screen = self.screen
        overlay = pygame.Surface((GAME_W,GAME_H),pygame.SRCALPHA)
        overlay.fill((5,9,17,242))
        screen.blit(overlay,(GAME_X,GAME_Y))
        # Show everything needed for the first fight before the world can advance.
        title = self.hud.font_lg.render(t('chapter_one'),True,(249,222,153))
        screen.blit(title,(GAME_X+(GAME_W-title.get_width())//2,GAME_Y+42))
        story_lines=self._wrap_text(t('chapter_intro'),self.hud.font_md,GAME_W-140)
        for j,line in enumerate(story_lines):
            ls=self.hud.font_md.render(line,True,(216,223,234))
            screen.blit(ls,(GAME_X+(GAME_W-ls.get_width())//2,GAME_Y+89+j*22))
        rows = [
            (t('intro_move_wasd' if self.input.wasd_move else 'intro_move_classic'),t('intro_move_label')),
            ('SPACE',t('intro_attack_label')),
            ('SHIFT+WASD' if self.input.wasd_move else 'W / A / S / D',t('intro_skill_label')),
            ('1',t('intro_potion_label')),
        ]
        for j,(key,label) in enumerate(rows):
            yy=GAME_Y+178+j*44
            box=pygame.Rect(GAME_X+100,yy,204,34)
            pygame.draw.rect(screen,(29,40,57),box,border_radius=5)
            pygame.draw.rect(screen,(111,139,178),box,1,border_radius=5)
            k=self.hud.font_sm.render(key,True,(240,221,174))
            screen.blit(k,(box.centerx-k.get_width()//2,box.centery-k.get_height()//2))
            for n,line in enumerate(self._wrap_text(label,self.hud.font_sm,GAME_W-350)[:2]):
                ls=self.hud.font_sm.render(line,True,(219,227,239))
                screen.blit(ls,(box.right+16,yy+4+n*17))
        goal = self.hud.font_sm.render(t('intro_goal'),True,(247,212,133))
        screen.blit(goal,(GAME_X+(GAME_W-goal.get_width())//2,GAME_Y+372))
        b=self._chapter_intro_button()
        pygame.draw.rect(screen,(92,73,36),b,border_radius=7)
        pygame.draw.rect(screen,(236,198,101),b,2,border_radius=7)
        label=self.hud.font_md.render(t('intro_begin'),True,(255,238,192))
        screen.blit(label,(b.centerx-label.get_width()//2,b.centery-label.get_height()//2))
        hint=self.hud.font_sm.render(t('intro_ready_hint'),True,(154,172,194))
        screen.blit(hint,(GAME_X+(GAME_W-hint.get_width())//2,b.bottom+13))

    def _render_chapter_route(self):
        screen = self.screen
        overlay = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        overlay.fill((6, 10, 19, 244))
        screen.blit(overlay, (GAME_X, GAME_Y))
        for key, font, dy in (('route_title', self.hud.font_lg, 35),
                               ('route_sub', self.hud.font_sm, 75),
                               ('route_hint', self.hud.font_sm, GAME_H-34)):
            surf = font.render(t(key), True, (245, 215, 157))
            screen.blit(surf, (GAME_X + (GAME_W-surf.get_width())//2, GAME_Y+dy))
        colors = ((232, 110, 95), (238, 197, 100), (111, 208, 168))
        descs = (t('route_combat_desc'), t('route_treasure_desc', self._chapter_route_cost(), self._chapter_route_gold()), t('route_recovery_desc'))
        for i,(key,rect,col,desc) in enumerate(zip(self._CHAPTER_ROUTES,self._draft_card_rects(),colors,descs)):
            enabled = i != 1 or self.player.hp > self._chapter_route_cost()
            if not enabled:
                col = (99, 103, 112)
                desc += ' / ' + t('route_need_hp')
            pygame.draw.rect(screen,(29,35,47),rect,border_radius=10)
            pygame.draw.rect(screen,col,rect,4 if i==self._chapter_route_cursor else 1,border_radius=10)
            # arched door glyph with handle (pixel geometry, no imported art)
            frame = pygame.Rect(rect.centerx-22,rect.y+15,44,65)
            pygame.draw.rect(screen,col,frame,border_radius=15)
            pygame.draw.rect(screen,(13,20,29),frame.inflate(-10,-10),border_radius=9)
            pygame.draw.circle(screen,col,(frame.right-14,frame.centery+8),3)
            title=self.hud.font_md.render(t('route_'+key),True,col)
            screen.blit(title,(rect.centerx-title.get_width()//2,rect.y+88))
            for j,line in enumerate(self._wrap_text(desc,self.hud.font_sm,rect.w-22)):
                surf=self.hud.font_sm.render(line,True,(229,235,240))
                screen.blit(surf,(rect.centerx-surf.get_width()//2,rect.y+126+j*19))
            num=self.hud.font_md.render(str(i+1),True,col)
            screen.blit(num,(rect.centerx-num.get_width()//2,rect.bottom-30))

    def _render_chapter_blessing(self):
        screen = self.screen
        overlay = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        overlay.fill((8, 10, 20, 236))
        screen.blit(overlay, (GAME_X, GAME_Y))
        for key, font, dy in (('chapter_blessing', self.hud.font_lg, 40),
                              ('chapter_blessing_sub', self.hud.font_sm, 78),
                              ('chapter_pick_hint', self.hud.font_sm, GAME_H-34)):
            surf = font.render(t(key), True, (240, 215, 155))
            screen.blit(surf, (GAME_X + (GAME_W-surf.get_width())//2, GAME_Y+dy))
        colors = ((230, 125, 105), (130, 180, 235), (130, 225, 170))
        for i, (key, rect, col) in enumerate(zip(self._CHAPTER_CHOICES, self._draft_card_rects(), colors)):
            pygame.draw.rect(screen, (32, 36, 49), rect, border_radius=10)
            pygame.draw.rect(screen, col, rect, 4 if i == self._chapter_cursor else 1, border_radius=10)
            cx, cy = rect.centerx, rect.y+54
            pygame.draw.polygon(screen, col, [(cx,cy-22),(cx+18,cy),(cx,cy+22),(cx-18,cy)])
            title = self.hud.font_md.render(t('chapter_' + key), True, col)
            screen.blit(title, (cx-title.get_width()//2, rect.y+88))
            for j,line in enumerate(self._wrap_text(t('chapter_' + key + '_desc'),self.hud.font_sm,rect.w-24)):
                surf=self.hud.font_sm.render(line,True,(230,235,245))
                screen.blit(surf,(cx-surf.get_width()//2,rect.y+126+j*20))
            num=self.hud.font_md.render(str(i+1),True,col)
            screen.blit(num,(cx-num.get_width()//2,rect.bottom-35))

    def _render_survival_augment(self):
        """런 시작 증강 드래프트 — 기믹 강화 3장 중 1택(아레나 위 오버레이)."""
        s = self.screen
        overlay = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
        overlay.fill((6, 8, 14, 236))
        s.blit(overlay, (GAME_X, GAME_Y))
        title = self.hud.font_lg.render(t('aug_title'), True, (235, 220, 150))
        s.blit(title, (GAME_X + (GAME_W - title.get_width()) // 2, GAME_Y + 40))
        sub = self.hud.font_sm.render(t('aug_sub'), True, (170, 180, 200))
        s.blit(sub, (GAME_X + (GAME_W - sub.get_width()) // 2, GAME_Y + 78))
        cw, ch, gap = 224, 250, 18
        total = cw * 3 + gap * 2
        ox = GAME_X + (GAME_W - total) // 2
        oy = GAME_Y + 118
        tk = pygame.time.get_ticks()
        for i, aid in enumerate(self._aug_choices):
            cx = ox + i * (cw + gap)
            sel = i == self._aug_cursor
            col = self._AUG_COLOR.get(aid, (200, 200, 210))
            rarity = self._AUG_RARITY.get(aid, 'common')
            rcol = self._RARITY_COLOR.get(rarity, (170, 180, 195))
            bg = (26, 30, 40) if sel else (16, 18, 26)
            # 전설: 카드 뒤 맥동 글로우
            if rarity == 'legendary':
                pulse = 0.5 + 0.5 * math.sin(tk * 0.006 + i)
                glow = pygame.Surface((cw + 16, ch + 16), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*rcol, int(40 + 70 * pulse)),
                                 (0, 0, cw + 16, ch + 16), border_radius=14)
                s.blit(glow, (cx - 8, oy - 8))
            pygame.draw.rect(s, bg, (cx, oy, cw, ch), border_radius=10)
            # 등급 색 테두리(전설/희귀 강조), 선택 시 두껍게
            bw_ = (4 if sel else 2) if rarity != 'common' else (3 if sel else 1)
            pygame.draw.rect(s, rcol, (cx, oy, cw, ch), bw_, border_radius=10)
            # 등급 라벨 (상단 바)
            rl = self.hud.font_sm.render(t('rarity_' + rarity), True, rcol)
            s.blit(rl, (cx + (cw - rl.get_width()) // 2, oy + 6))
            # 증강 아이콘: 색 마름모
            icx, icy = cx + cw // 2, oy + 52
            pygame.draw.polygon(s, col, [(icx, icy-18), (icx+16, icy), (icx, icy+18), (icx-16, icy)])
            pygame.draw.polygon(s, bg, [(icx, icy-9), (icx+8, icy), (icx, icy+9), (icx-8, icy)])
            nm = self.hud.font_md.render(t('aug_' + aid), True, col)
            s.blit(nm, (cx + (cw - nm.get_width()) // 2, oy + 82))
            dy = oy + 116
            for line in self._wrap_text(t('aug_' + aid + '_d'), self.hud.font_sm, cw - 28):
                ls = self.hud.font_sm.render(line, True, (210, 218, 228))
                s.blit(ls, (cx + 14, dy)); dy += 18
            # 진화 힌트(황금) — 이 카드를 고르면 발동/근접하는 진화
            hintv = self._evolution_hint_for(aid)
            if hintv:
                _eid, ename, ready = hintv
                htxt = (t('evo_hint_ready', ename) if ready
                        else t('evo_hint_near', ename))
                hcol = self._EVO_COLOR if ready else (185, 165, 110)
                if ready:   # 준비된 카드는 은은한 황금 맥동 배경
                    pulse = 0.5 + 0.5 * math.sin(tk * 0.008 + i)
                    hb = pygame.Surface((cw - 8, 20), pygame.SRCALPHA)
                    hb.fill((*self._EVO_COLOR, int(30 + 45 * pulse)))
                    s.blit(hb, (cx + 4, oy + ch - 54))
                hs = self.hud.font_sm.render(htxt, True, hcol)
                s.blit(hs, (cx + (cw - hs.get_width()) // 2, oy + ch - 52))
            num = self.hud.font_md.render(str(i + 1), True, col)
            s.blit(num, (cx + cw // 2 - num.get_width() // 2, oy + ch - 30))
        hint = self.hud.font_sm.render(
            t('survival_upgrade_hint') + '   ·   ' + t('codex_open_hint'),
            True, (160, 175, 195))
        s.blit(hint, (GAME_X + (GAME_W - hint.get_width()) // 2, GAME_Y + GAME_H - 34))
        # co-op: 자동선택 카운트다운(방치 방지) + 바
        if self._survival_coop and self._surv_draft_timer_ms > 0:
            secs = self._surv_draft_timer_ms / 1000.0
            frac = max(0.0, min(1.0, self._surv_draft_timer_ms / self._SURV_DRAFT_MS))
            col = (255, 120, 90) if secs <= 3 else (255, 200, 110)
            ct = self.hud.font_sm.render(t('coop_surv_draft_timer', f"{secs:0.0f}"),
                                         True, col)
            ty = GAME_Y + GAME_H - 58
            s.blit(ct, (GAME_X + (GAME_W - ct.get_width()) // 2, ty))
            bw = 240
            bx = GAME_X + (GAME_W - bw) // 2
            pygame.draw.rect(s, (40, 40, 54), (bx, ty + 18, bw, 5), border_radius=2)
            pygame.draw.rect(s, col, (bx, ty + 18, int(bw * frac), 5), border_radius=2)

    def _draw_survival_hud(self):
        """상단 생존 정보 — 도파민 점수판: 펄스 점수 + 콤보 미터 + 스테이지."""
        s = self.screen
        cx = GAME_X + GAME_W // 2
        kills = self._run_kills - self._survival_kills0
        secs  = int(self._survival_elapsed / 1000)

        # WAVE (작게 최상단)
        wave = self._font_burning_small.render(
            f"{t('survival_wave')} {self._survival_wave}", True, (150, 240, 160))
        s.blit(wave, (cx - wave.get_width() // 2, GAME_Y + 3))

        # SCORE (크게·펄스·글로우) — 증가 시 튀어오른다
        stxt = f"★ {self._survival_score:,}"
        base = self._font_burning_big.render(stxt, True, (255, 226, 120))
        scale = 1.0 + self._surv_score_pulse * 0.45
        surf = (pygame.transform.rotozoom(base, 0, scale)
                if abs(scale - 1.0) > 0.01 else base)
        sh = self._font_burning_big.render(stxt, True, (90, 45, 0))
        sh = (pygame.transform.rotozoom(sh, 0, scale)
              if abs(scale - 1.0) > 0.01 else sh)
        sx = cx - surf.get_width() // 2
        sy = GAME_Y + 18
        s.blit(sh, (sx + 2, sy + 2))
        s.blit(surf, (sx, sy))

        # 정보 줄: 시간 · 킬 · 스테이지(다음 보급 카운트다운)
        nxt = max(0, int((self._SURV_STAGE_MS - (self._survival_elapsed
                          % self._SURV_STAGE_MS)) / 1000))
        info = (f"{secs}s   ⚔{kills}   "
                f"▣{t('survival_stage_hud', self._survival_stage, nxt)}")
        info_s = self._font_burning_small.render(info, True, (200, 230, 205))
        iy = sy + surf.get_height() + 2
        s.blit(info_s, (cx - info_s.get_width() // 2, iy))

        # COMBO 미터 (연쇄 중일 때) — 티어 색·성장 크기·잔여 타이머 바
        if self._combo_count >= 2 and self._combo_ms > 0:
            tier = self._combo_tier(self._combo_count)
            col = tier[2] if tier else (255, 190, 90)
            mult = self._survival_combo_mult()
            fever = self._fever_active
            # 열광: 사인 펄스로 색을 백열·화염색 사이에서 진동시켜 '타오르는' 느낌
            if fever:
                puls = 0.5 + 0.5 * math.sin(self._fever_pulse * 11.0)
                col = (255,
                       int(130 + 110 * puls),
                       int(40 + 60 * puls))
                ctxt = f"FEVER  {self._combo_count}  ×{mult:.1f}"
            else:
                ctxt = f"{self._combo_count} COMBO  ×{mult:.1f}"
            cbase = self._font_burning_big.render(ctxt, True, col)
            cmax = 36 if fever else 30
            cgrow = 0.025 if fever else 0.02
            cscale = (0.7 + min(self._combo_count, cmax) * cgrow
                      + (0.08 * puls if fever else 0.0))
            csurf = pygame.transform.rotozoom(cbase, 0, cscale)
            ccx = cx - csurf.get_width() // 2
            ccy = iy + 18
            # 열광: 글자 뒤 화염색 글로우(가산 블렌드)로 번쩍임 강화
            if fever:
                glow = pygame.transform.rotozoom(
                    self._font_burning_big.render(ctxt, True,
                                                  (255, 90, 20)), 0, cscale * 1.14)
                glow.set_alpha(int(90 + 90 * puls))
                s.blit(glow, (cx - glow.get_width() // 2,
                              ccy - (glow.get_height() - csurf.get_height()) // 2),
                       special_flags=pygame.BLEND_ADD)
            csh = pygame.transform.rotozoom(
                self._font_burning_big.render(ctxt, True, (20, 10, 0)), 0, cscale)
            s.blit(csh, (ccx + 2, ccy + 2))
            s.blit(csurf, (ccx, ccy))
            # 잔여 타이머 바 (열광은 연장된 창 기준)
            window = self._FEVER_WINDOW_MS if fever else 4000.0
            frac = max(0.0, min(1.0, self._combo_ms / window))
            bw = int(csurf.get_width() * frac)
            by = ccy + csurf.get_height() + 2
            pygame.draw.rect(s, (40, 30, 20),
                             (ccx, by, csurf.get_width(), 4), border_radius=2)
            if bw > 0:
                pygame.draw.rect(s, col, (ccx, by, bw, 4), border_radius=2)

        # 획득 증강 표시 (좌상단): 최근 증강명 + 총 스택 수
        if self._aug_id:
            col = self._AUG_COLOR.get(self._aug_id, (200, 200, 210))
            label = f"◆ {t('aug_' + self._aug_id)}  ×{len(self._survival_augs)}"
            ab = self._font_burning_small.render(label, True, col)
            s.blit(ab, (GAME_X + 10, GAME_Y + 10))
        # 진화 증강 뱃지 (황금) — 발동한 진화 나열
        if self._survival_evos:
            ey = GAME_Y + 10 + (24 if self._aug_id else 0)
            for eid in self._survival_evos:
                et = self._font_burning_small.render(
                    f"✦ {t('evo_' + eid)}", True, self._EVO_COLOR)
                s.blit(et, (GAME_X + 10, ey))
                ey += 22
        # co-op: 파트너 증강 선택 대기 알림(중앙)
        if self._survival_coop and self._surv_wait_partner:
            wt = self.hud.font_md.render(t('coop_surv_wait'), True, (255, 220, 130))
            wsh = self.hud.font_md.render(t('coop_surv_wait'), True, (0, 0, 0))
            wx = GAME_X + (GAME_W - wt.get_width()) // 2
            wy = GAME_Y + GAME_H // 2 - 20
            s.blit(wsh, (wx + 2, wy + 2)); s.blit(wt, (wx, wy))

    # ─────────────── 실시간 적 AI ─────────────────────────────────────
    def _spawn_boss_summon(self, key: str, bx: int, by: int):
        if key not in self._enemy_data:
            return
        from entities.enemy import Enemy
        for dx, dy in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(-1,1),(1,-1),(-1,-1)]:
            nx, ny = bx + dx, by + dy
            if (self.dungeon.is_walkable(nx, ny) and
                    not self.dungeon.get_enemy_at(nx, ny) and
                    (nx, ny) != (self.player.x, self.player.y)):
                d = dict(self._enemy_data[key]); d['key'] = key
                new_e = Enemy(nx, ny, d)
                self.dungeon.enemies.append(new_e)
                self.animator.add(HitFlashAnim(nx, ny, 0, (120, 200, 160)))
                return

    def _opening_enemy_ai_ready(self, dt):
        if self._prologue is not None:
            return self._prologue.started
        # On fresh B1 only, no enemy timer advances until the player chooses
        # their first meaningful action, then a finite 1.8s onboarding grace.
        if self.floor != 1 or not self._chapter_route_enabled():
            self._opening_wait_action = False
            self._opening_grace_ms = 0.0
            return True
        if self.state == 'chapter_intro' or getattr(self,'_opening_wait_action',False):
            return False
        remaining = getattr(self,'_opening_grace_ms',0.0)
        if remaining > 0:
            self._opening_grace_ms = max(0.0, remaining-dt)
            return False
        return True

    def _update_enemies(self, dt):
        if not self._opening_enemy_ai_ready(dt):
            return
        # co-op 클라: 적 AI는 호스트 권위 → 로컬 시뮬 정지(스냅샷으로 갱신)
        if self._coop_is_client():
            return
        _coop_host = (self._coop_dungeon and self.net is not None
                      and self.net.is_host)
        tactical_campaign = (not self._coop_dungeon and not self._survival_active
                             and not self._daily_active and not self._burning_active
                             and not self._in_town and self._prologue is None)
        for enemy in list(self.dungeon.enemies):
            if not enemy.is_alive():
                continue
            # 솔로/클라: 내 캐릭터가 죽으면 적 정지(기존 동작). co-op 호스트는
            # 살아있는 파티원이 있으면 계속(다운된 나 대신 파트너를 노림).
            if not _coop_host and not self.player.is_alive():
                continue
            # 보물 고블린: 수명 만료 시 도주 성공 (연출과 함께 소멸)
            if enemy.lifetime_ms > 0:
                enemy.lifetime_ms -= dt
                if enemy.lifetime_ms <= 0:
                    self.animator.particles.emit_death(enemy.x, enemy.y, enemy.color)
                    self.dungeon.enemies.remove(enemy)
                    self.messages.append((t('goblin_escape'), 'bad'))
                    self.audio.play('teleport')
                    continue
                # 황금 반짝임 잔상 — 시야에 들어오면 눈에 확 띄게
                if (dt > 0 and random.random() < dt / 150.0
                        and self.dungeon.tiles[enemy.y][enemy.x].visible):
                    self._emit_goblin_sparkle(enemy)
            # co-op 호스트: 적은 가장 가까운 '살아있는' 파티원을 노린다.
            target_rp = None
            if _coop_host:
                tgt = self._coop_pick_target(enemy)
                if tgt is None:
                    continue                 # 살아있는 대상 없음 → 적 대기
                if tgt[0] == 'remote':
                    target_rp = tgt[1]
            if target_rp is not None:
                # 클라를 노림 — 프록시로 AI 구동 후 피해를 그 클라에 통보
                proxy = _CoopTarget(target_rp)
                result = enemy.update(dt, self.dungeon, proxy, self.messages)
                if proxy.dmg_taken > 0:
                    self.net.send_event_to(target_rp.pid, 'hit',
                                           {'dmg': int(proxy.dmg_taken)})
                    if abs(enemy.x - proxy.x) + abs(enemy.y - proxy.y) > 1:
                        self.animator.add(BoltAnim(
                            enemy.x, enemy.y, proxy.x, proxy.y,
                            (100,180,255) if enemy.key == 'wizard' else (255,140,0)))
            else:
                prev_hp = self.player.hp
                was_phase_two = enemy.phase_two
                result  = enemy.update(dt, self.dungeon, self.player, self.messages,
                                       tactical=tactical_campaign,
                                       target_facing=self._DIRS.get(self._facing, (0, 1)))
                if enemy.phase_two and not was_phase_two:
                    self.animator.add(BannerAnim(t('tactical_phase_banner'), (255, 145, 70),
                                                 y=100, size=26, duration_ms=1800))
                    self.audio.play('boss_appear')
                if self.player.hp < prev_hp:
                    dmg = prev_hp - self.player.hp
                    self.animator.add(HitFlashAnim(self.player.x, self.player.y, dmg, (255,50,50)))
                    self.audio.play('player_hit')
                    # 피해 비중에 비례한 흔들림 + 붉은 비네트
                    ratio = dmg / max(1, self.player.max_hp)
                    self._start_shake(min(8, 2 + int(ratio * 20)), 200)
                    self._hurt_flash_ms = 260
                    # 원거리 공격 볼트 연출
                    dist = abs(enemy.x - self.player.x) + abs(enemy.y - self.player.y)
                    if dist > 1:
                        self.animator.add(BoltAnim(enemy.x, enemy.y,
                                                   self.player.x, self.player.y,
                                                   (100,180,255) if enemy.key=='wizard' else (255,140,0)))
            # 보스 스킬 시각 효과
            if result:
                skill = result.get('skill')
                ex, ey = result.get('ex', enemy.x), result.get('ey', enemy.y)
                if skill == 'whirlwind':
                    self.animator.add(WhirlAnim(ex, ey))
                    self.animator.particles.emit_whirl(ex, ey)
                    self._start_shake(5, 300)
                elif skill == 'charge':
                    self.animator.particles.emit_power_hit(ex, ey)
                    self._start_shake(6, 280)
                elif skill == 'death_nova':
                    self.animator.add(WhirlAnim(ex, ey))
                    self.animator.particles.emit_thunder_hit(ex, ey)
                    self._start_shake(5, 350)
                elif skill == 'summon_undead':
                    self._spawn_boss_summon(result.get('spawn_key','skeleton'), ex, ey)
                elif skill == 'support_heal':
                    self.animator.particles.emit_heal(ex, ey)
                    self.audio.play('skill_heal')
                elif skill == 'curse':
                    self.animator.add(HitFlashAnim(self.player.x, self.player.y, 0, (160, 50, 220)))
                elif skill == 'slow':
                    self.animator.add(HitFlashAnim(self.player.x, self.player.y, 0, (80, 130, 255)))
                elif skill == 'fear':
                    self.animator.add(HitFlashAnim(self.player.x, self.player.y, 0, (255, 200, 50)))

        if self._prologue is not None:
            if not self.player.is_alive():
                prologue.loss(self)
            return

        if (not self.player.is_alive() and self.state == 'playing'
                and self._coop_dungeon and self.net is not None
                and not self._downed and not self._spectating):
            # co-op 생존: 불사조(전설) 보유 시 사망 1회 무효 후 계속
            if self._survival_coop and getattr(self, '_aug_phoenix', 0) > 0:
                self._survival_phoenix_revive()
            else:
                # co-op: 즉사 대신 '다운' — 파티원이 부활시킬 수 있다.
                self._enter_downed()
        elif (not self.player.is_alive() and self.state == 'playing'
              and not self._downed and not self._spectating):
            if self._burning_active:
                self._exit_burning_stage(survived=False)
            elif self._survival_active and getattr(self, '_aug_phoenix', 0) > 0:
                self._survival_phoenix_revive()      # 불사조(전설): 사망 1회 무효
            elif self._survival_active:
                self._end_survival()
            else:
                self._records = update_records(self.floor, self._run_kills, self.player.gold)
                # 소프트 사망: 세이브 유지 → 재시작 시 마을로 복귀, 도달 층 재도전 가능
                self.audio.play('death')
                self._ach_unlock('ACH_DIE')
                self.state = 'dead'

        # ── 몬스터 리스폰 ────────────────────────────────────────────
        if (not self._burning_active and
                not self._in_town and
                not self._coop_dungeon and       # co-op: net_id 안정성 위해 리스폰 정지
                not self.dungeon.is_boss_floor and
                self._respawn_max > 0):
            live_normal = sum(1 for e in self.dungeon.enemies
                              if e.is_alive() and not e.is_boss)
            if live_normal < self._respawn_max:
                self._respawn_timer_ms -= dt
                if self._respawn_timer_ms <= 0:
                    self._do_respawn()
                    self._respawn_timer_ms = self._RESPAWN_INTERVAL
            else:
                self._respawn_timer_ms = self._RESPAWN_INTERVAL

    # ─────────────── 렌더링 ───────────────────────────────────────────
    def _render(self):
        self.screen.fill(BLACK)

        if self.state == 'menu':
            self._menu_buttons = self.hud.render_menu(
                self.screen, self._cards,
                self._menu_sel, pygame.mouse.get_pos(),
                page=self._menu_page,
                settings=self._settings,
                settings_sel=self._menu_settings_sel,
                mp_ip=self._mp_ip,
                mp_status=self._mp_status,
                mp_banner=self._mp_mode_banner,
                mp_code=self._mp_code,
                mp_upnp=self._mp_upnp,
                mp_recent=self._settings.get('mp_recent'),
                survival_best=int(self._records.get('survival_best', 0)),
                daily_info=self._daily_menu_info(),
            )
            pygame.display.flip()
            return

        if self.state == 'char_create':
            self.hud.render_char_create(
                self.screen, self._create_class, self._create_name,
                self._create_sel, pygame.mouse.get_pos(),
                appearance=self._create_appearance(),
                locked=self._class_locked(self._create_class))
            pygame.display.flip()
            return

        if self.state == 'credits':
            self.hud.render_credits(self.screen, self._credits_scroll, self._records)
            pygame.display.flip()
            return

        self._render_dungeon()
        if self.state == 'playing':
            self._draw_map_labels()
        if self._collapse_active:
            self._draw_collapse_exit_arrow()
        if self._keys > 0 and not self._in_town:
            self._draw_key_badge()
        self.hud.wasd_move = self.input.wasd_move
        self.hud.compact_early = self._chapter_route_enabled()
        self.hud.single_skill_status = {slot: self._single_skill_status(slot) for slot in ('W','A','S','D')}
        # Renderer-only link metadata. The true cost/state comes from the existing
        # status helper; no additional SP or timer mutation occurs while drawing.
        self.hud.skill_link_hits = self._skill_link_hits if self._skill_link_enabled() else None
        self.hud.skill_link_ms = self._skill_link_ms
        self.hud.skill_link_slots = {slot for slot in ('W','A','S','D')
                                    if self._equipped_skills.get(slot) in ALL_SKILL_DEFS
                                    and self._skill_link_ready(self._equipped_skills[slot])}
        self.hud.render(self.screen, self.player, self.messages, self.floor,
                        self.dungeon, self.skills,
                        unlocked_combos=self._unlocked_combos,
                        skill_books=self._skill_books,
                        skill_levels=self._skill_levels,
                        skill_xp=self._skill_xp,
                        is_test_mode=self._is_test_mode,
                        equipped_skills=self._equipped_skills,
                        minimap_npcs=(self._town.visible_npcs()
                                      if self._in_town and self._town else None))

        # 마을·co-op던전 채팅 오버레이 (최근 피드 + 입력줄)
        if self.net is not None and (self._in_town or self._coop_dungeon):
            self._draw_chat_overlay()
        # co-op 다운/관전 오버레이 + 부활 안내
        if self._downed or self._spectating:
            self._draw_downed_overlay()
        # 발동 중 궁극기 — 이름 + 남은 시간 라벨
        if self._ult_active is not None:
            self._draw_ult_active()
        # 던전 문 관문 진행 상태 (잠긴 동안만)
        if self._door_locked and self._gate is not None:
            self._draw_gate_status()
        if self.state == 'playing' and self._chapter_route_enabled():
            self._draw_chapter_objective()
        # 신규 유저 온보딩 팁 카드
        if self._tut_active is not None and self.state == 'playing':
            self._draw_tutorial()
        # 게임 중 '친구 참가' 코드 입력 오버레이
        if self._mp_join_open:
            self._draw_join_overlay()

        if self.dungeon.is_boss_floor and self.dungeon.boss and self.dungeon.boss.is_alive():
            boss = self.dungeon.boss
            visible = self.dungeon.in_bounds(boss.x, boss.y) and self.dungeon.tiles[boss.y][boss.x].visible
            self.hud.render_boss_bar(self.screen, boss, visible=visible)

        # 층 전환 페이드 오버레이
        if self._fade_alpha > 0:
            fade_surf = pygame.Surface((GAME_W, GAME_H))
            fade_surf.fill(BLACK)
            fade_surf.set_alpha(self._fade_alpha)
            self.screen.blit(fade_surf, (GAME_X, GAME_Y))

        if self.state == 'shop':
            self.hud.render_shop(self.screen, self.dungeon.shop_items, self.player.gold)
        elif self.state == 'storage':
            self.hud.render_storage(self.screen, self.player, self._storage,
                                    self._item_data, self._storage_pane,
                                    self._storage_cursor,
                                    capacity=self._storage_cap,
                                    upgrade_cost=self._STORAGE_UPGRADES.get(self._storage_cap),
                                    carried_groups=self._inv_group_view())
        elif self.state == 'farm_menu':
            self._render_farm_menu()
        elif self.state == 'altar':
            self._render_altar()
        elif self.state == 'angler':
            self._render_angler()
        elif self.state == 'guide':
            self._render_guide_menu()
        elif self.state == 'life_codex':
            self._render_life_codex()
        elif self.state == 'evo_codex':
            self._render_evo_codex()
        elif self.state == 'gate_choice':
            self._render_gate_choice()
        elif self.state == 'coop_mode_choice':
            self._render_coop_mode_choice()
        elif self.state == 'survival_upgrade':
            self._render_survival_upgrade()
        elif self.state == 'survival_augment':
            self._render_survival_augment()
        elif self.state == 'memory_reward':
            prologue.draw_reward(self)
        elif self.state == 'chapter_intro':
            self._render_chapter_intro()
        elif self.state == 'chapter_blessing':
            self._render_chapter_blessing()
        elif self.state == 'chapter_route':
            self._render_chapter_route()
        elif self.state == 'survival_over':
            self._render_survival_over()
        elif self.state == 'fishing':
            self._render_fishing()
        elif self.state == 'ranch_menu':
            self._render_ranch_menu()
        elif self.state == 'inn':
            self.hud.render_inn(self.screen, self.player, self._inn_rest_cost())
        elif self.state == 'ranking':
            self._render_ranking()
        elif self.state == 'advance':
            self._render_advance()
        elif self.state == 'dialog' and self._dialog:
            self.hud.render_dialog(self.screen, self._dialog)
        elif self.state == 'questlog':
            self.hud.render_questlog(self.screen, self._quests,
                                     self._max_floor_reached)
        elif self.state == 'journal':
            self.hud.render_journal(self.screen, self._records,
                                    max(self.floor, self._records.get('best_floor', 0)))
        elif self.state == 'pet':
            self.hud.render_pet_status(self.screen, self.player, self._pet)
        elif self.state == 'paused':
            self.hud.render_paused(self.screen, self._settings, self._pause_sel,
                                   mouse_pos=pygame.mouse.get_pos(),
                                   tags=self._pause_tags(), mp_code=self._mp_code)
        elif self.state == 'dead':
            self.hud.render_game_over(self.screen, self.floor, self._records)
        elif self.state == 'inventory':
            self.hud.render_inventory(self.screen, self.player, self._inv_sel,
                                      mouse_pos=pygame.mouse.get_pos(),
                                      drag_idx=self._inv_drag_idx,
                                      drag_pos=self._inv_drag_pos,
                                      view=self._inv_view(),
                                      cat=self._inv_cat,
                                      cat_counts=self._inv_cat_counts())
            if self._inv_confirm_idx is not None and \
                    self._inv_confirm_idx < len(self.player.inventory):
                item_name = self.player.inventory[self._inv_confirm_idx].name
                _, yes_r, no_r = self._inv_confirm_rects()
                self.hud.render_discard_confirm(self.screen, item_name,
                                                yes_r, no_r,
                                                mouse_pos=pygame.mouse.get_pos())
        elif self.state == 'equipment':
            if self._USE_AVATAR:
                from entities.avatar import avatar_surface
                _pspr = avatar_surface(64, getattr(self.player, 'appearance', None),
                                       self.player.char_class, scale=3)
            else:
                _pspr = self._sprites.get('hero_down')
            self.hud.render_equipment(self.screen, self.player, self._equip_sel,
                                      _pspr,
                                      mouse_pos=pygame.mouse.get_pos())

        if self._skillbook_open and self.state == 'playing':
            self.hud.render_skillbook(
                self.screen,
                skill_levels=self._skill_levels,
                unlocked_combos=self._unlocked_combos,
                skill_books=self._skill_books,
                skill_points=self._skill_points,
                cursor=self._skillbook_cursor,
                player_level=self.player.level,
                equipped_skills=self._equipped_skills,
                equip_mode=self._skillbook_equip_mode,
                equip_target_slot=self._skillbook_target_slot,
                equip_skill_id=self._skillbook_equip_skill_id,
                equip_cursor=self._skillbook_equip_cursor,
                skill_enchants=self._skill_enchants,
                arcane_window=self._arcane_window_ms > 0,
            )
        if self._enhance_open and self.state == 'playing':
            self.hud.render_enhance(self.screen, self.player, self._enhance_cursor,
                                    self._enhance_result,
                                    mode=self._enhance_mode,
                                    cost_fn=self._smith_cost)

        # 버닝 스테이지 타이머 오버레이
        if self._burning_active:
            self._render_burning_hud()
        # 무한 생존 모드 HUD
        if self._survival_active and self.state == 'playing':
            self._draw_survival_hud()

        if self._prologue is not None:
            prologue.draw(self)
        pygame.display.flip()

    def _render_dungeon(self):
        from core import dungeon_art
        # The unknown region stays dark. No terrain is revealed outside visibility.
        self._game_surf.fill(self._theme['bg'] if self._in_town else
                             dungeon_art.scale(self._theme['bg'], 0.22))
        cx, cy = self.camera.x, self.camera.y

        for ty in range(VIEWPORT_TILES_Y + 1):
            for tx in range(VIEWPORT_TILES_X + 1):
                wx, wy = cx+tx, cy+ty
                if not self.dungeon.in_bounds(wx, wy): continue
                tile = self.dungeon.tiles[wy][wx]
                sx, sy = tx*TILE_SIZE, ty*TILE_SIZE
                if tile.visible:    self._draw_tile(tile, sx, sy, True)
                elif tile.explored: self._draw_tile(tile, sx, sy, False)

        if not self._in_town:
            dungeon_art.draw_atmosphere(self._game_surf,self.dungeon,cx,cy,
                                        self._theme,self.floor,pygame.time.get_ticks(),
                                        self._prologue is not None)
        if self._prologue is not None:
            prologue.draw_arena(self,cx,cy)

        for item in self.dungeon.items:
            if self.dungeon.tiles[item.y][item.x].visible:
                iox, ioy, draw_glyph = self.vfx_loot.item_render_state(item)
                if draw_glyph:
                    self._draw_item(item, (item.x-cx)*TILE_SIZE + int(iox),
                                    (item.y-cy)*TILE_SIZE + int(ioy))

        # 용암 분출구 (바닥 위, 적 아래) — 무한 생존 트릭 지형
        if self._survival_active and self._lava_vents:
            self._draw_lava_vents(cx, cy)
        # 마법사 화염 장판 (바닥 위, 적 아래)
        self._draw_dot_zones(cx, cy)
        if self._vortex is not None:
            self._draw_vortex(cx, cy)

        # 붕괴 경고 (곧 무너질 타일 균열/붉은 점멸)
        if self._collapse_active:
            self._draw_collapse_warn(cx, cy)

        # 보스 스킬 위험 구역 (예고 중 붉게 점멸)
        for enemy in self.dungeon.enemies:
            if not (enemy.is_alive() and (enemy._pending_skill or
                                            enemy.role_attack_warning or enemy.support_casting)):
                continue
            pulse = int(3 + 3 * math.sin(pygame.time.get_ticks() * 0.012))
            kind = 'support' if enemy.support_casting else (
                'attack' if enemy.role_attack_warning else 'boss')
            ov = dungeon_art.warning_tile(kind, pulse)
            for wx, wy in enemy.telegraph_tiles(self.dungeon):
                if self.dungeon.in_bounds(wx, wy) and self.dungeon.tiles[wy][wx].visible:
                    self._game_surf.blit(ov, ((wx-cx)*TILE_SIZE, (wy-cy)*TILE_SIZE))

        for enemy in self.dungeon.enemies:
            if enemy.is_alive() and self.dungeon.tiles[enemy.y][enemy.x].visible:
                ex = (enemy.x-cx)*TILE_SIZE + int(enemy.anim_ox)
                ey = (enemy.y-cy)*TILE_SIZE + int(enemy.anim_oy)
                if not self._in_town and not enemy.is_prop:
                    shadow = dungeon_art.contact_shadow(enemy.is_boss)
                    self._game_surf.blit(shadow, (ex+TILE_SIZE//2-shadow.get_width()//2,
                                                 ey+TILE_SIZE-shadow.get_height()//2))
                self._draw_enemy(enemy, ex, ey)

        # ── 마을 NPC / 귀환 포탈 ────────────────────────────────────
        if self._in_town and self._town:
            self._town.visible_givers = self._town_visible_givers()
            self._town.draw(self._game_surf, cx, cy,
                            self.player.x, self.player.y, self.hud.font_sm)
            self._draw_quest_markers(cx, cy)
        else:
            portal = getattr(self.dungeon, 'town_portal_pos', None)
            if portal and self.dungeon.tiles[portal[1]][portal[0]].visible:
                from core.town import TownScene
                TownScene.draw_portal(self._game_surf, portal, cx, cy)

        ox, oy = self.animator.player_offset
        ox += int(self._move_anim_offset[0])
        oy += int(self._move_anim_offset[1])
        px = (self.player.x - cx) * TILE_SIZE + ox
        py = (self.player.y - cy) * TILE_SIZE + oy

        # 강화술 아우라 링 (플레이어 아래)
        if self._fortify_effect and self._fortify_effect.alive:
            self._fortify_effect.draw_below(self._game_surf, px, py)

        if not self._in_town:
            self._game_surf.blit(dungeon_art.player_marker(), (px, py))
        if self._prologue is not None:
            prologue.draw_aura(self,px,py)
        self._draw_player_sprite(px, py)

        # 멀티플레이: 원격 플레이어(다른 접속자) — 마을·co-op던전
        if self.net is not None and (self._in_town or self._coop_dungeon):
            for rp in self.net.remote_players.values():
                rp.draw(self._game_surf, cx, cy)
            self._draw_chat_bubbles(cx, cy, px, py)

        # 펫 (플레이어 근처, 카메라 오프셋 적용)
        if self._pet and not self._in_town:
            self._pet.draw(self._game_surf, cx, cy)

        # 마법사 소환수
        for s in self._summons:
            s.draw(self._game_surf, cx, cy)

        # 투척 폭탄 (도화선 깜빡임 — 임박할수록 빠르게)
        for b in self._bombs:
            self._draw_bomb(b, cx, cy)

        # 도끼맨: 바닥에 박힌 도끼(회수 대기)
        if self._thrown_axe is not None:
            ax, ay = self._thrown_axe['x'], self._thrown_axe['y']
            if self.dungeon.in_bounds(ax, ay) and self.dungeon.tiles[ay][ax].visible:
                self._draw_thrown_axe(ax - cx, ay - cy)

        # 라그나로크: 플레이어 주위 화염 오라
        if self._ragnarok_ms > 0:
            self._draw_ragnarok_aura(cx, cy)

        # 강화술 상승 파티클 (플레이어 위)
        if self._fortify_effect and self._fortify_effect.alive:
            self._fortify_effect.draw_above(self._game_surf, px, py)

        self.animator.draw(self._game_surf, cx, cy)
        self.vfx_loot.draw(self._game_surf, cx, cy)   # 코인·등급 오브·이름 팝업

        # 실시간 퀘스트 트래커 (좌상단)
        self._draw_quest_tracker()

        # 퀘스트 클리어 하이라이트 오버레이 (전면 골드 링 + 이름)
        if self._quest_clear_ms > 0:
            self._draw_quest_clear_overlay()

        # 처치 연쇄 카운터 (상단 중앙) — 콤보가 쌓일수록 커지고 티어 색으로 발광
        if self._combo_count >= 2 and self._combo_ms > 0:
            if self._combo_font is None:
                from core.animator import _load_font
                self._combo_font = _load_font(24)
            alpha = min(255, int(255 * self._combo_ms / 1500))
            tier  = self._combo_tier(self._combo_count)
            color = tier[2] if tier else (255, 225, 80)
            txt = self._combo_font.render(f"COMBO x{self._combo_count}", True, color)
            # 콤보 수 비례 확대 + 상시 펄스 + 처치 직후 펀치 팝
            grow  = 1.0 + min(self._combo_count, 20) * 0.02
            pulse = 1.0 + (0.05 * math.sin(pygame.time.get_ticks() * 0.02)
                           if tier else 0.0)
            pop   = 1.3 if self._combo_ms > 3800 else 1.0
            scale = grow * pulse * pop
            w, h = txt.get_size()
            txt = pygame.transform.scale(txt, (int(w * scale), int(h * scale)))
            # 티어 진입 시 뒤에 글로우 잔광 (확대 저알파 사본)
            # NOTE: set_alpha()는 일부 SDL 블리터에서 per-pixel alpha를 무시해
            #       투명 영역(폰트색·alpha 0)이 통째로 채워진 '보라 직사각형'으로
            #       렌더된다. BLEND_RGBA_MULT로 per-pixel alpha에 곱해 확실히 처리.
            if tier:
                glow = pygame.transform.scale(txt, (txt.get_width() + 12,
                                                    txt.get_height() + 12))
                ga = max(0, min(255, alpha // 4))
                glow.fill((255, 255, 255, ga), special_flags=pygame.BLEND_RGBA_MULT)
                self._game_surf.blit(glow, ((GAME_W - glow.get_width()) // 2, 28))
            txt.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
            self._game_surf.blit(txt, ((GAME_W - txt.get_width()) // 2, 34))

        # 피격 붉은 비네트 (가장자리 테두리, 잔여 시간에 따라 옅어짐)
        if self._hurt_flash_ms > 0:
            a = max(0, int(110 * self._hurt_flash_ms / 260))
            vig = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
            pygame.draw.rect(vig, (255, 30, 30, a),      (0, 0, GAME_W, GAME_H), 14)
            pygame.draw.rect(vig, (255, 30, 30, a // 2), (14, 14, GAME_W - 28, GAME_H - 28), 12)
            self._game_surf.blit(vig, (0, 0))

        # 저체력 심장박동 비네트 (HP 25% 이하, 위기감 펄스)
        if (self.player and self.player.is_alive()
                and self.player.hp <= self.player.max_hp * 0.25):
            beat = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() * 0.007)
            a = int(35 + 55 * beat)
            vig = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
            pygame.draw.rect(vig, (200, 15, 15, a),      (0, 0, GAME_W, GAME_H), 18)
            pygame.draw.rect(vig, (200, 15, 15, a // 2), (18, 18, GAME_W - 36, GAME_H - 36), 14)
            self._game_surf.blit(vig, (0, 0))

        # 피니셔 임팩트 프레임 (한순간 흰 섬광)
        if self._white_flash_ms > 0:
            a = int(120 * self._white_flash_ms / 55)
            flash = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
            flash.fill((255, 255, 255, min(255, a)))
            self._game_surf.blit(flash, (0, 0))

        # 레벨업 골든 플래시 (짧은 전면 섬광)
        if self._gold_flash_ms > 0:
            a = int(80 * self._gold_flash_ms / 420)
            flash = pygame.Surface((GAME_W, GAME_H), pygame.SRCALPHA)
            flash.fill((255, 218, 100, a))
            self._game_surf.blit(flash, (0, 0))

        # 사인파 왜곡(수중/마법 층) → 화면 흔들림(+카메라 지진) + 펀치 줌
        src = self._apply_distortion(self._game_surf)
        sox, soy = self._shake_offset
        if self.camera:                          # 동적 지진 오프셋 합산
            sox += int(self.camera.offset_x)
            soy += int(self.camera.offset_y)
        if self._punch_zoom_ms > 0:
            k  = self._punch_zoom_ms / self._punch_zoom_max
            z  = 1.0 + self._punch_zoom_amt * k
            zw, zh = int(GAME_W * z), int(GAME_H * z)
            zoomed = pygame.transform.scale(src, (zw, zh))
            clip = self.screen.get_clip()
            self.screen.set_clip(pygame.Rect(GAME_X, GAME_Y, GAME_W, GAME_H))
            self.screen.blit(zoomed, (GAME_X - (zw - GAME_W) // 2 + sox,
                                      GAME_Y - (zh - GAME_H) // 2 + soy))
            self.screen.set_clip(clip)
        else:
            self.screen.blit(src, (GAME_X + sox, GAME_Y + soy))

    def _draw_tile(self, tile, x, y, lit):
        ts = TILE_SIZE; s = self._game_surf; tt = tile.tile_type
        th = self._theme
        if self._in_town and self._town and lit:
            from core import town_art
            wx = self.camera.x + x // ts
            wy = self.camera.y + y // ts
            if town_art.draw(s, self._town, tile, x, y, wx, wy, pygame.time.get_ticks()):
                return
        if self._chapter_route_enabled():
            th = {**th, 'wall_lit': (44,53,72), 'wall_dim': (23,30,43),
                  'wall_top':(72,81,101), 'wall_bot':(22,29,40),
                  'floor_lit':(35,42,56), 'floor_dim':(19,25,36), 'floor_edge':(44,52,67)}
        # Ordinary wall/floor art only. Town and gameplay-specific terrain remain
        # faithful to their existing colors, keys, trap and door affordances.
        if not self._in_town and tt in (TileType.WALL, TileType.FLOOR):
            from core import dungeon_art
            wx = self.camera.x + x // ts
            wy = self.camera.y + y // ts
            distance = abs(wx-self.player.x) + abs(wy-self.player.y)
            light = 8 if distance <= 2 else (3 if distance <= 4 else 0)
            dungeon_art.draw_masonry(s, 'wall' if tt == TileType.WALL else 'floor',
                                      x,y,wx,wy,th,lit,light)
            return
        if tt == TileType.WALL:
            col = th['wall_lit'] if lit else th['wall_dim']
            pygame.draw.rect(s, col, (x,y,ts,ts))
            if lit:
                pygame.draw.line(s,th['wall_top'],(x,y),(x+ts-1,y))
                pygame.draw.line(s,th['wall_top'],(x,y),(x,y+ts-1))
                pygame.draw.line(s,th['wall_bot'],(x,y+ts-1),(x+ts-1,y+ts-1))
        elif tt == TileType.CRACKED_WALL:
            self._draw_cracked_wall(s, x, y, lit, th)
        elif tt == TileType.COLLAPSED:
            # 무너진 구덩이 — 검은 심연 + 톱니 가장자리
            pygame.draw.rect(s, (6, 5, 9), (x, y, ts, ts))
            edge = (40, 34, 30) if lit else (22, 19, 17)
            pygame.draw.lines(s, edge, True,
                              [(x + 2, y + 5), (x + 7, y + 2), (x + ts - 6, y + 4),
                               (x + ts - 2, y + 9), (x + ts - 4, y + ts - 4),
                               (x + 6, y + ts - 2), (x + 3, y + ts - 7)], 2)
        elif tt == TileType.ALTAR:
            self._draw_altar(s, x, y, lit, th)
        elif tt == TileType.WATER:
            self._draw_water(s, x, y, lit, th)
        elif tt == TileType.LOCKED_DOOR:
            self._draw_locked_door(s, x, y, lit, th)
        elif tt == TileType.DOOR:
            self._draw_door(s, x, y, lit, th)
        elif tt == TileType.BURNING_DOOR:
            self._draw_burning_door(s, x, y, lit, th)
        elif tt == TileType.SHOP:
            col = (25,55,30) if lit else (12,28,15)
            pygame.draw.rect(s, col, (x,y,ts,ts))
            if lit:
                pygame.draw.rect(s, SHOP_COLOR, (x,y,ts,ts), 1)
                ccx, ccy = x+ts//2, y+ts//2
                pygame.draw.circle(s, SHOP_COLOR, (ccx, ccy), 6, 2)
                _r(s, SHOP_COLOR, ccx, ccy-1, 5, 2)
        elif tt in (TileType.CONVEYOR_LEFT, TileType.CONVEYOR_RIGHT):
            self._draw_conveyor(s, x, y, lit, tt)
        elif tt in (TileType.SPIKE_TRAP, TileType.WEB_TRAP,
                    TileType.CURSE_TRAP, TileType.RUNE_TRAP, TileType.BUTTON):
            self._draw_trap(s, x, y, lit, tt, tile)
        elif tt == TileType.SHIFT_WALL:
            self._draw_shift_wall(s, x, y, lit, tile)
        else:
            col = th['floor_lit'] if lit else th['floor_dim']
            pygame.draw.rect(s, col, (x,y,ts,ts))
            if lit:
                pygame.draw.rect(s, th['floor_edge'], (x,y,ts,ts), 1)
                if self._chapter_route_enabled() and tt == TileType.FLOOR:
                    # Small stable stone grain; no per-frame random flicker.
                    shade = (40,47,62)
                    px = 5 + ((x//ts*7+y//ts*3)%17)
                    py = 7 + ((x//ts*3+y//ts*11)%17)
                    pygame.draw.line(s,shade,(x+px,y+py),(x+px+3,y+py))
            if tt == TileType.STAIRS_DOWN:
                sc = th['stairs_lit'] if lit else th['stairs_dim']
                ccx, ccy = x+ts//2, y+ts//2
                pygame.draw.polygon(s, sc, [(ccx,ccy+7),(ccx-6,ccy-3),(ccx+6,ccy-3)])
                pygame.draw.line(s, sc, (ccx-4,ccy-3),(ccx+4,ccy-3), 2)

    def _draw_conveyor(self, s, x, y, lit, tt):
        """흐르는 바닥 — 방향 화살표(쉐브론)가 흘러가는 애니메이션."""
        ts = TILE_SIZE
        d = CONVEYOR_DIR[tt]
        base = (58, 64, 82) if lit else (32, 36, 48)
        pygame.draw.rect(s, base, (x, y, ts, ts))
        if lit:
            pygame.draw.rect(s, (86, 94, 116), (x, y, ts, ts), 1)
        arr = (150, 165, 205) if lit else (66, 74, 96)
        period = 12
        off = int(pygame.time.get_ticks() * 0.04) % period
        cy = y + ts // 2
        for i in range(-1, ts // period + 2):
            ax = x + i * period + (off if d > 0 else period - off)
            if d > 0:
                pygame.draw.lines(s, arr, False, [(ax, cy-5), (ax+5, cy), (ax, cy+5)], 2)
            else:
                pygame.draw.lines(s, arr, False, [(ax+5, cy-5), (ax, cy), (ax+5, cy+5)], 2)

    def _draw_dot_zones(self, cx, cy):
        """화염 장판 — 반경 타일에 맥동하는 반투명 원소 바닥."""
        ts = TILE_SIZE
        tnow = pygame.time.get_ticks()
        for z in self._dot_zones:
            r = z['r']; col = z['col']
            fade = min(1.0, z['ms'] / 500.0)          # 소멸 직전 페이드아웃
            pulse = 70 + int(45 * math.sin(tnow * 0.012 + z['x'] + z['y']))
            for oy in range(-r, r + 1):
                for ox in range(-r, r + 1):
                    wx, wy = z['x'] + ox, z['y'] + oy
                    if not self.dungeon.in_bounds(wx, wy):
                        continue
                    if not self.dungeon.tiles[wy][wx].visible:
                        continue
                    sx, sy = (wx - cx) * ts, (wy - cy) * ts
                    a = int(pulse * fade)
                    ov = pygame.Surface((ts, ts), pygame.SRCALPHA)
                    ov.fill((*col, a))
                    # 불꽃 코어 몇 점
                    for _ in range(2):
                        fx = sx + random.randint(4, ts - 4)
                        fy = sy + random.randint(4, ts - 4)
                        pygame.draw.circle(ov, (*[min(255, c + 60) for c in col],
                                                min(255, a + 90)),
                                           (fx - sx, fy - sy), 2)
                    self._game_surf.blit(ov, (sx, sy))

    def _draw_vortex(self, cx, cy):
        """마법의 소용돌이 — 회전하는 어두운 블랙홀 + 보라색 흡입 소용돌이 링."""
        v = self._vortex
        if not self.dungeon.in_bounds(v['x'], v['y']) or \
                not self.dungeon.tiles[v['y']][v['x']].visible:
            return
        ts = TILE_SIZE
        tnow = pygame.time.get_ticks()
        sx = int((v['x'] - cx) * ts + ts // 2)
        sy = int((v['y'] - cy) * ts + ts // 2)
        col = self._VORTEX_COL
        core_r = int(ts * 0.55)
        pygame.draw.circle(self._game_surf, (10, 5, 20), (sx, sy), core_r)
        for i in range(3):
            ang = tnow * 0.006 + i * (math.pi * 2 / 3)
            rad = core_r + 3 + (i * 2)
            for a_off in range(0, 300, 40):
                ra = ang + math.radians(a_off)
                px = sx + int(math.cos(ra) * rad)
                py = sy + int(math.sin(ra) * rad)
                pygame.draw.circle(self._game_surf, col, (px, py), 2)
        fade = max(0.35, min(1.0, v['ms'] / 2000.0))
        ring_a = int(90 * fade)
        ring = pygame.Surface((ts * 2, ts * 2), pygame.SRCALPHA)
        pygame.draw.circle(ring, (*col, ring_a), (ts, ts), core_r + 6, 2)
        self._game_surf.blit(ring, (sx - ts, sy - ts))

    def _draw_cracked_wall(self, s, x, y, lit, th):
        """균열 벽 — 벽 위에 노란 금(균열) 표시로 '부술 수 있음'을 암시."""
        ts = TILE_SIZE
        col = th['wall_lit'] if lit else th['wall_dim']
        pygame.draw.rect(s, col, (x, y, ts, ts))
        if lit:
            pygame.draw.line(s, th['wall_top'], (x, y), (x + ts - 1, y))
            pygame.draw.line(s, th['wall_top'], (x, y), (x, y + ts - 1))
            pygame.draw.line(s, th['wall_bot'], (x, y + ts - 1), (x + ts - 1, y + ts - 1))
        # 균열 (지그재그 금) — 밝을 때 또렷, 어두울 땐 은은
        crack = (210, 180, 90) if lit else (110, 96, 60)
        cx0 = x + ts // 2
        pts = [(cx0 - 5, y + 3), (cx0 + 3, y + 10), (cx0 - 3, y + 17),
               (cx0 + 4, y + 24), (cx0 - 2, y + ts - 3)]
        pygame.draw.lines(s, crack, False, pts, 2)
        pygame.draw.line(s, crack, (cx0 + 3, y + 10), (x + ts - 4, y + 8), 1)
        pygame.draw.line(s, crack, (cx0 - 3, y + 17), (x + 4, y + 20), 1)

    def _draw_altar(self, s, x, y, lit, th):
        """붕괴 제단 — 바닥 위 맥동하는 보물 제단(밟으면 붕괴)."""
        ts = TILE_SIZE
        # 바닥 베이스
        base = th['floor_lit'] if lit else th['floor_dim']
        pygame.draw.rect(s, base, (x, y, ts, ts))
        cx, cy = x + ts // 2, y + ts // 2
        if not lit:
            # 미탐색/어두움 — 제단 실루엣만
            pygame.draw.rect(s, (60, 50, 40), (cx - 6, cy - 4, 12, 10))
            return
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 260.0)
        # 바닥 광휘 (BLEND_ADD)
        gr = int(10 + 8 * pulse)
        glow = pygame.Surface((gr * 2, gr * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 180, 70, int(70 + 60 * pulse)), (gr, gr), gr)
        s.blit(glow, (cx - gr, cy - gr), special_flags=pygame.BLEND_ADD)
        # 제단 받침
        pygame.draw.rect(s, (70, 58, 44), (cx - 7, cy + 1, 14, 7))
        pygame.draw.rect(s, (110, 92, 66), (cx - 7, cy + 1, 14, 2))
        # 보물(맥동하는 보석)
        gem = (255, int(180 + 60 * pulse), 60)
        pygame.draw.polygon(s, gem, [(cx, cy - 8), (cx + 5, cy - 2),
                                     (cx, cy + 3), (cx - 5, cy - 2)])
        pygame.draw.polygon(s, (255, 245, 200), [(cx, cy - 8), (cx + 2, cy - 4),
                                                  (cx - 2, cy - 4)])

    def _draw_chapter_objective(self):
        p = self.player
        if self.floor == 1 and getattr(self,'_opening_wait_action',False):
            key = 'objective_ready'
        elif self.floor == 1 and getattr(p,'chapter_blessing_pending',False):
            key = 'objective_first'
        elif self.floor == 5:
            key = 'objective_boss' if self.dungeon.boss and self.dungeon.boss.is_alive() else 'objective_return'
        elif getattr(p,'chapter_route','') == 'combat' and self._door_locked:
            key = 'objective_combat'
        else:
            key = 'objective_door'
        text = t(key)
        font = self.hud.font_sm
        surf = font.render(text, True, (245,219,158))
        boss_bar = (self.dungeon.is_boss_floor and self.dungeon.boss
                    and self.dungeon.boss.is_alive())
        # The boss HP bar occupies the original top-left objective row.
        bx = GAME_X + 10; by = GAME_Y + (46 if boss_bar else 8)
        width = min(GAME_W-20, surf.get_width()+18)
        pygame.draw.rect(self.screen, (13,20,32), (bx,by,width,24),border_radius=4)
        pygame.draw.rect(self.screen, (133,112,79), (bx,by,width,24),1,border_radius=4)
        self.screen.blit(surf,(bx+9,by+5))
        controls = t('controls_wasd_hint' if self.input.wasd_move else 'controls_classic_hint')
        # The native hurt frames exposed the transparent glyph surface's RGB:
        # losing its alpha produces a full 243x14 rectangle of the foreground.
        # Antialias onto a real opaque dark matte instead. This is independent
        # of display alpha and remains readable over both shake and vignette.
        hint_bg = (13,20,32)
        hint = font.render(controls, True, (161,176,194), hint_bg).convert()
        # Boss bar extends through the top controls row. Keep controls below
        # the left objective, not behind the HP bar or the right-side memory/echo badges.
        hint_pos = (GAME_X+10, GAME_Y+74) if boss_bar else (GAME_X+GAME_W-hint.get_width()-10,GAME_Y+34)
        plate = hint.get_rect(topleft=hint_pos).inflate(10,4)
        pygame.draw.rect(self.screen, hint_bg, plate,border_radius=3)
        self.screen.blit(hint, hint_pos)
        if getattr(p, 'memory_journey', False) and not getattr(p, 'memory_reclaimed', False):
            goal = font.render(prologue.loc('B5: 장착 스킬 +1', 'B5: Reclaim +1 skill rank'),
                               True, (255,207,104))
            rg=pygame.Rect(GAME_X+GAME_W-goal.get_width()-20,GAME_Y+54,goal.get_width()+12,22)
            pygame.draw.rect(self.screen,(24,18,39),rg,border_radius=4)
            pygame.draw.rect(self.screen,(125,89,164),rg,1,border_radius=4)
            self.screen.blit(goal,(rg.x+6,rg.y+4))
        if (getattr(p, 'memory_journey', False) and not getattr(p, 'chapter_blessing_pending', False)):
            prologue.draw_echo(self)

    def _draw_map_labels(self):
        """상호작용 오브젝트/아이템에 작은 이름표(현지화). 적은 제외.

        · 랜덤 상자(제단)·잠긴 금고: 보이면 항상 표시(중요 랜드마크)
        · 금고 열쇠: 항상 표시(찾아야 함)
        · 그 외 아이템: 플레이어 근접(≤4칸) 시만 표시(화면 정리)
        """
        if self._in_town:
            return
        cx, cy = self.camera.x, self.camera.y
        px, py = self.player.x, self.player.y
        font = self.hud.font_sm
        labels = []
        for ty in range(VIEWPORT_TILES_Y + 1):
            for tx in range(VIEWPORT_TILES_X + 1):
                wx, wy = cx + tx, cy + ty
                if not self.dungeon.in_bounds(wx, wy):
                    continue
                tl = self.dungeon.tiles[wy][wx]
                if not tl.visible:
                    continue
                if tl.tile_type == TileType.DOOR and self._chapter_route_enabled():
                    labels.append((wx, wy, t('objective_exit_label'), (255,218,127)))
                elif tl.tile_type == TileType.ALTAR:
                    labels.append((wx, wy, t('label_box'), (255, 205, 90)))
                elif tl.tile_type == TileType.LOCKED_DOOR:
                    labels.append((wx, wy, t('label_vault'), (245, 210, 90)))
                elif tl.tile_type == TileType.SHOP and self.dungeon.has_shop:
                    labels.append((wx, wy, t('label_shop'), (120, 230, 140)))
        for it in self.dungeon.items:
            if not self.dungeon.tiles[it.y][it.x].visible:
                continue
            if it.effect == 'vault_key':
                labels.append((it.x, it.y, it.name, (245, 215, 80)))
            elif max(abs(it.x - px), abs(it.y - py)) <= 4:
                labels.append((it.x, it.y, it.name, (212, 216, 228)))
        for wx, wy, text, col in labels:
            self._label_at(font, text, wx, wy, col)

    def _label_at(self, font, text, wx, wy, col):
        """월드 타일 위에 작은 이름표를 화면에 그린다(가장자리 클램프)."""
        sx = GAME_X + (wx - self.camera.x) * TILE_SIZE + TILE_SIZE // 2
        sy = GAME_Y + (wy - self.camera.y) * TILE_SIZE
        if not (GAME_X <= sx <= GAME_X + GAME_W and GAME_Y <= sy <= GAME_Y + GAME_H):
            return
        lbl = font.render(text, True, col)
        w, h = lbl.get_size()
        lx = max(GAME_X + 1, min(int(sx - w / 2), GAME_X + GAME_W - w - 1))
        ly = max(GAME_Y + 1, int(sy - h - 3))
        bg = pygame.Surface((w + 4, h + 2), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 165))
        self.screen.blit(bg, (lx - 2, ly - 1))
        self.screen.blit(lbl, (lx, ly))

    def _draw_key_badge(self):
        """열쇠 소지 중 — 게임 화면 좌상단에 금색 열쇠 뱃지."""
        s = self.screen
        bx, by = GAME_X + 8, GAME_Y + 8
        w, h = 60, 22
        bg = pygame.Surface((w, h), pygame.SRCALPHA)
        bg.fill((30, 24, 8, 190))
        s.blit(bg, (bx, by))
        pygame.draw.rect(s, (240, 205, 70), (bx, by, w, h), 1)
        # 열쇠 아이콘
        kx, ky = bx + 12, by + h // 2
        pygame.draw.circle(s, (240, 205, 70), (kx, ky), 4, 2)
        pygame.draw.line(s, (240, 205, 70), (kx + 4, ky), (kx + 13, ky), 2)
        pygame.draw.line(s, (240, 205, 70), (kx + 11, ky), (kx + 11, ky + 4), 2)
        lbl = self.hud.font_sm.render('x%d' % self._keys, True, (245, 225, 140))
        s.blit(lbl, (bx + 32, by + 4))

    def _draw_locked_door(self, s, x, y, lit, th):
        """잠긴 금고문 — 철문 + 금색 자물쇠(열쇠 필요 암시)."""
        ts = TILE_SIZE
        body = (78, 66, 40) if lit else (40, 34, 22)
        pygame.draw.rect(s, body, (x, y, ts, ts))
        if lit:
            pygame.draw.rect(s, (120, 100, 60), (x, y, ts, ts), 1)
            # 가로 보강대
            pygame.draw.line(s, (52, 44, 28), (x + 2, y + ts // 3), (x + ts - 3, y + ts // 3), 2)
            pygame.draw.line(s, (52, 44, 28), (x + 2, y + 2 * ts // 3), (x + ts - 3, y + 2 * ts // 3), 2)
        # 자물쇠(금색)
        cx, cy = x + ts // 2, y + ts // 2
        lc = (240, 205, 70) if lit else (150, 128, 55)
        pygame.draw.arc(s, lc, (cx - 4, cy - 7, 8, 8), 3.14, 6.28, 2)   # 고리
        pygame.draw.rect(s, lc, (cx - 5, cy - 2, 10, 8))               # 몸통
        pygame.draw.circle(s, (60, 48, 20), (cx, cy + 1), 1)           # 열쇠구멍

    def _draw_water(self, s, x, y, lit, th):
        """깊은 물 — 테마색 기반 잔물결(통행 불가)."""
        ts = TILE_SIZE
        # 테마 바닥색을 어둡고 푸르게 편향
        fl = th['floor_dim']
        base = (max(0, fl[0] - 6), min(255, fl[1] + 10), min(255, fl[2] + 40))
        if not lit:
            base = (base[0] // 2, base[1] // 2, base[2] // 2)
        pygame.draw.rect(s, base, (x, y, ts, ts))
        if lit:
            hi = (min(255, base[0] + 30), min(255, base[1] + 40), min(255, base[2] + 55))
            ph = pygame.time.get_ticks() / 400.0 + (x * 0.11 + y * 0.07)
            wy = y + ts // 2 + int(2 * math.sin(ph))
            pygame.draw.line(s, hi, (x + 3, wy), (x + ts - 3, wy), 1)
            wy2 = y + ts // 3 + int(2 * math.sin(ph + 1.7))
            pygame.draw.line(s, hi, (x + 5, wy2), (x + ts - 6, wy2), 1)

    def _draw_collapse_exit_arrow(self):
        """붕괴 중 출구 방향 안내 — 게임 화면 가장자리에 계단을 가리키는 화살표."""
        exit_pos = getattr(self.dungeon, 'stairs_pos', None)
        if not exit_pos:
            return
        s = self.screen
        # 뷰포트(게임 영역) 중심 · 출구 화면 좌표
        vx0, vy0, vw, vh = GAME_X, GAME_Y, GAME_W, GAME_H
        ccx, ccy = vx0 + vw // 2, vy0 + vh // 2
        ex = vx0 + (exit_pos[0] - self.camera.x) * TILE_SIZE + TILE_SIZE // 2
        ey = vy0 + (exit_pos[1] - self.camera.y) * TILE_SIZE + TILE_SIZE // 2
        on_screen = (vx0 + 8 <= ex <= vx0 + vw - 8 and vy0 + 8 <= ey <= vy0 + vh - 8)
        col = (255, 235, 90) if (pygame.time.get_ticks() // 250) % 2 == 0 else (255, 150, 40)
        if on_screen:
            # 출구가 화면 안 — 계단 위에 반짝이는 하강 화살표
            pygame.draw.polygon(s, col, [(ex, ey - 14), (ex - 7, ey - 24), (ex + 7, ey - 24)])
            lbl = self.hud.font_sm.render(t('collapse_exit'), True, col)
            s.blit(lbl, (ex - lbl.get_width() // 2, ey - 40))
            return
        # 화면 밖 — 방향 벡터로 가장자리에 화살표 클램프
        dx, dy = ex - ccx, ey - ccy
        import math as _m
        dist = _m.hypot(dx, dy) or 1
        dx, dy = dx / dist, dy / dist
        margin = 26
        # 뷰포트 사각형과의 교점(간단 스케일)
        sx = min((vx0 + vw - margin - ccx) / dx if dx > 0 else 1e9,
                 (vx0 + margin - ccx) / dx if dx < 0 else 1e9)
        sy = min((vy0 + vh - margin - ccy) / dy if dy > 0 else 1e9,
                 (vy0 + margin - ccy) / dy if dy < 0 else 1e9)
        tscale = min(sx, sy)
        ax, ay = int(ccx + dx * tscale), int(ccy + dy * tscale)
        ang = _m.atan2(dy, dx)
        tip = (ax + int(_m.cos(ang) * 14), ay + int(_m.sin(ang) * 14))
        l = (ax + int(_m.cos(ang + 2.4) * 13), ay + int(_m.sin(ang + 2.4) * 13))
        r = (ax + int(_m.cos(ang - 2.4) * 13), ay + int(_m.sin(ang - 2.4) * 13))
        pygame.draw.circle(s, (20, 16, 24), (ax, ay), 17)
        pygame.draw.polygon(s, col, [tip, l, r])
        lbl = self.hud.font_sm.render(t('collapse_exit'), True, col)
        lx = min(max(ax - lbl.get_width() // 2, vx0 + 2), vx0 + vw - lbl.get_width() - 2)
        ly = min(max(ay - 30, vy0 + 2), vy0 + vh - 14)
        s.blit(lbl, (lx, ly))

    def _draw_collapse_warn(self, cx, cy):
        """붕괴 임박 타일 — 붉은 균열 + 흔들림으로 예고."""
        ts = TILE_SIZE
        s = self._game_surf
        t_now = self._collapse_t
        warn = self._COLLAPSE_WARN
        tnow_ticks = pygame.time.get_ticks()
        for (x, y), ct in self._crumble.items():
            left = ct - t_now
            if left <= 0 or left > warn:
                continue
            tile = self.dungeon.tiles[y][x]
            if not tile.visible or tile.blocked:
                continue
            urg = 1.0 - left / warn                    # 0→1 임박도
            sx, sy = (x - cx) * ts, (y - cy) * ts
            jitter = int(urg * 2)
            jx = random.randint(-jitter, jitter) if jitter else 0
            ov = pygame.Surface((ts, ts), pygame.SRCALPHA)
            a = int(40 + 90 * urg)
            if (tnow_ticks // max(80, int(220 * (1 - urg)))) % 2 == 0:
                ov.fill((180, 50, 30, a))
            # 균열 선
            cc = (210, 90, 60)
            pygame.draw.line(ov, cc, (ts // 2, 2), (ts // 2 - 4, ts - 2), 1)
            pygame.draw.line(ov, cc, (4, ts // 2), (ts - 3, ts // 2 + 3), 1)
            s.blit(ov, (sx + jx, sy))

    def _draw_thrown_axe(self, tx, ty):
        """바닥에 박힌 도끼 — 회수 안내(맥동 광휘 + 도끼 글리프)."""
        ts = TILE_SIZE
        s = self._game_surf
        px, py = tx * ts + ts // 2, ty * ts + ts // 2
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220.0)
        gr = int(9 + 4 * pulse)
        glow = pygame.Surface((gr * 2, gr * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (240, 170, 80, int(70 + 60 * pulse)), (gr, gr), gr)
        s.blit(glow, (px - gr, py - gr), special_flags=pygame.BLEND_ADD)
        # 자루 + 도끼날
        pygame.draw.line(s, (140, 100, 60), (px - 5, py + 6), (px + 4, py - 6), 2)
        pygame.draw.polygon(s, (210, 215, 225), [(px + 2, py - 8), (px + 8, py - 6),
                                                 (px + 7, py - 1), (px + 1, py - 3)])
        pygame.draw.polygon(s, (245, 248, 252), [(px + 2, py - 8), (px + 5, py - 7),
                                                 (px + 4, py - 4), (px + 1, py - 3)])

    def _draw_bomb(self, b, cx, cy):
        ts = TILE_SIZE
        sx = (b['x'] - cx) * ts + ts // 2
        sy = (b['y'] - cy) * ts + ts // 2
        s = self._game_surf
        # 몸통
        pygame.draw.circle(s, (36, 36, 42), (sx, sy + 2), 8)
        pygame.draw.circle(s, (70, 70, 80), (sx - 2, sy), 3)          # 하이라이트
        # 심지 + 불꽃 (임박할수록 빨리 깜빡)
        pygame.draw.line(s, (150, 120, 70), (sx + 5, sy - 6), (sx + 8, sy - 11), 2)
        blink = max(60, int(b['fuse'] / 3))
        if (pygame.time.get_ticks() // blink) % 2 == 0:
            pygame.draw.circle(s, (255, 210, 90), (sx + 8, sy - 12), 3)
            pygame.draw.circle(s, (255, 120, 40), (sx + 8, sy - 12), 2)
        # 폭발 임박 경고 링
        if b['fuse'] < 260:
            r = b['r'] * ts
            ring = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(ring, (255, 80, 40, 70), (r, r), r, 3)
            s.blit(ring, (sx - r, sy - r))

    def _draw_trap(self, s, x, y, lit, tt, tile=None):
        """트랩·압력판 — 바닥 위 위험 표식. 가시는 주기 상태(솟음/경고/숨음) 반영."""
        ts = TILE_SIZE; th = self._theme
        col = th['floor_lit'] if lit else th['floor_dim']
        pygame.draw.rect(s, col, (x, y, ts, ts))
        if lit:
            pygame.draw.rect(s, th['floor_edge'], (x, y, ts, ts), 1)
        cx, cy = x + ts // 2, y + ts // 2
        dim = 0.5 if not lit else 1.0
        pulse = 0.6 + 0.4 * abs(math.sin(pygame.time.get_ticks() * 0.004))
        def C(c): return tuple(min(255, int(v * dim * (pulse if lit else 1))) for v in c)
        if tt == TileType.SPIKE_TRAP:
            # 바닥 판(구멍) — 항상
            pygame.draw.rect(s, (int(60*dim), int(58*dim), int(70*dim)),
                             (x + 3, y + 3, ts - 6, ts - 6))
            hot  = getattr(tile, 'hot', False)
            warn = getattr(tile, 'warn', False)
            if hot:                                   # 솟음 — 위험(밝은 강철 가시)
                for sx in (-6, 0, 6):
                    pygame.draw.polygon(s, C((225, 120, 110)),
                        [(cx + sx - 4, cy + 7), (cx + sx, cy - 8), (cx + sx + 4, cy + 7)])
                    pygame.draw.polygon(s, C((255, 200, 190)),
                        [(cx + sx - 1, cy + 5), (cx + sx, cy - 7), (cx + sx + 1, cy + 5)])
            elif warn and (pygame.time.get_ticks() // 110) % 2 == 0:
                for sx in (-6, 0, 6):                 # 솟기 직전 — 붉은 예고선
                    pygame.draw.line(s, (210, 90, 70), (cx + sx, cy + 4), (cx + sx, cy - 2), 2)
            else:                                     # 숨음 — 안전(작은 홈)
                for sx in (-6, 0, 6):
                    pygame.draw.circle(s, (int(90*dim), int(84*dim), int(96*dim)),
                                       (cx + sx, cy + 3), 2)
        elif tt == TileType.WEB_TRAP:
            wc = C((200, 220, 235))
            for a in range(0, 360, 45):
                r = math.radians(a)
                pygame.draw.line(s, wc, (cx, cy),
                                 (cx + int(math.cos(r) * 8), cy + int(math.sin(r) * 8)), 1)
            pygame.draw.circle(s, wc, (cx, cy), 5, 1)
            pygame.draw.circle(s, wc, (cx, cy), 8, 1)
        elif tt == TileType.CURSE_TRAP:
            mc = C((165, 95, 220))
            pygame.draw.circle(s, mc, (cx, cy), 8, 2)
            pygame.draw.circle(s, C((120, 60, 180)), (cx, cy), 4)
            pygame.draw.line(s, mc, (cx - 4, cy - 4), (cx + 4, cy + 4), 1)
            pygame.draw.line(s, mc, (cx + 4, cy - 4), (cx - 4, cy + 4), 1)
        elif tt == TileType.RUNE_TRAP:
            # 미스터리 룬 — 색이 순환하는 마름모 + '?' (도박)
            hue = (pygame.time.get_ticks() * 0.12) % 360
            import colorsys
            rr, gg, bb = colorsys.hsv_to_rgb(hue / 360.0, 0.55, 1.0)
            rc = C((int(rr * 255), int(gg * 255), int(bb * 255)))
            dia = [(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)]
            pygame.draw.polygon(s, C((40, 40, 60)), dia)
            pygame.draw.polygon(s, rc, dia, 2)
            q = self.hud.font_sm.render('?', True, rc)
            s.blit(q, (cx - q.get_width() // 2, cy - q.get_height() // 2))
        elif tt == TileType.BUTTON:
            gc = C((255, 205, 90))
            pygame.draw.circle(s, C((90, 70, 30)), (cx, cy), 9)
            pygame.draw.circle(s, gc, (cx, cy), 9, 2)
            pygame.draw.circle(s, gc, (cx, cy), 4)

    def _draw_shift_wall(self, s, x, y, lit, tile):
        """움직이는 벽 — 닫히면 금속 기둥, 열리면 바닥 위 격자. 경고 시 깜빡."""
        ts = TILE_SIZE; th = self._theme
        if tile.blocked:
            col = th['wall_lit'] if lit else th['wall_dim']
            pygame.draw.rect(s, col, (x, y, ts, ts))
            pygame.draw.rect(s, th['wall_top'], (x, y, ts, ts), 2)
            pygame.draw.line(s, th['wall_top'], (x + 4, y + 4), (x + ts - 5, y + 4))
            pygame.draw.line(s, th['wall_bot'], (x + 4, y + ts - 5), (x + ts - 5, y + ts - 5))
        else:
            col = th['floor_lit'] if lit else th['floor_dim']
            pygame.draw.rect(s, col, (x, y, ts, ts))
            grate = (90, 100, 120) if lit else (48, 54, 68)
            # 경고 중이면 붉게 깜빡 (곧 솟아오름)
            if getattr(tile, 'warn', False) and (pygame.time.get_ticks() // 120) % 2 == 0:
                grate = (230, 110, 80)
            for gx in range(x + 3, x + ts - 2, 6):
                pygame.draw.line(s, grate, (gx, y + 3), (gx, y + ts - 3), 1)

    def _draw_door(self, s, x, y, lit, th):
        ts = TILE_SIZE
        # 벽 배경
        wall_col = th['wall_lit'] if lit else th['wall_dim']
        pygame.draw.rect(s, wall_col, (x, y, ts, ts))
        if not lit:
            # 어두운 상태에서도 희미한 빛 힌트
            pygame.draw.rect(s, (30, 20, 50), (x + 7, y + 4, 18, 26))
            return

        T = pygame.time.get_ticks() * 0.001
        cx, cy = x + ts // 2, y + ts // 2

        # 아치 내부 배경 (깊은 어둠)
        pygame.draw.rect(s, (10, 5, 20), (x + 7, y + 6, 18, 26))

        # 내부 글로우 레이어 (안쪽에서 빛이 새어나옴)
        pulse = 1.0 + math.sin(T * 2.2) * 0.18
        glow_colors = [
            (60, 20, 100),
            (90, 40, 150),
            (120, 60, 200),
            (160, 90, 255),
        ]
        if self._chapter_route_enabled():
            glow_colors = [(88,48,15),(144,85,24),(215,150,55),(255,219,138)]
        for i, gc in enumerate(glow_colors):
            r = round((5 - i) * pulse * 1.5)
            pygame.draw.circle(s, gc, (cx, cy + 4), max(1, r))

        # 아치 프레임 (돌 기둥)
        stone = th.get('wall_lit', (80, 70, 90))
        stone_h = tuple(min(255, c + 30) for c in stone)
        stone_d = tuple(max(0, c - 20) for c in stone)
        # 왼쪽 기둥
        pygame.draw.rect(s, stone_d, (x + 5, y + 8, 4, 22))
        pygame.draw.rect(s, stone_h, (x + 5, y + 8, 2, 22))
        # 오른쪽 기둥
        pygame.draw.rect(s, stone_d, (x + 23, y + 8, 4, 22))
        pygame.draw.rect(s, stone_h, (x + 23, y + 8, 2, 22))
        # 상단 아치 (반원 모양 파티클)
        for i in range(7):
            a = math.pi * i / 6
            ax = round(cx + math.cos(a) * 9)
            ay = round(y + 8 - math.sin(a) * 5)
            pygame.draw.circle(s, stone_d, (ax, ay), 3)
            pygame.draw.circle(s, stone_h, (ax, ay), 1)

        # 내부 파티클: 아래로 빨려들어가는 빛 조각들
        for i in range(6):
            phase = (T * 1.2 + i * 0.28) % 1.0
            px = cx - 5 + i * 2 + math.sin(T * 2 + i * 1.1) * 2.5
            py = y + 6 + phase * 22
            r = max(1, round(2 * (1 - phase * 0.6)))
            col_p = (
                min(255, round(160 + 90 * math.sin(T + i))),
                min(255, round(60 + 40 * math.sin(T * 0.7 + i))),
                255,
            )
            pygame.draw.circle(s, col_p, (round(px), round(py)), r)

        # 아치 상단 윤곽 강조
        pygame.draw.arc(s, stone_h,
                        (x + 6, y + 3, 20, 14), 0, math.pi, 2)

        # 바닥 문지방
        pygame.draw.rect(s, stone_d, (x + 5, y + 28, 22, 3))
        pygame.draw.rect(s, stone_h, (x + 5, y + 28, 22, 1))

        # 벽 상단 하이라이트 복원
        pygame.draw.line(s, th['wall_top'], (x, y), (x + ts - 1, y))

    def _draw_burning_door(self, s, x, y, lit, th):
        ts = TILE_SIZE
        wall_col = th['wall_lit'] if lit else th['wall_dim']
        pygame.draw.rect(s, wall_col, (x, y, ts, ts))
        if not lit:
            pygame.draw.rect(s, (50, 15, 5), (x + 7, y + 4, 18, 26))
            return

        T  = pygame.time.get_ticks() * 0.001
        cx, cy = x + ts // 2, y + ts // 2

        # 아치 내부 — 검은 배경
        pygame.draw.rect(s, (8, 3, 0), (x + 7, y + 6, 18, 26))

        # 화염 코어 글로우 (오렌지-적색)
        for i, (fc, fr) in enumerate([
            ((200, 60, 10), 6),
            ((255, 110, 20), 4),
            ((255, 200, 60), 2),
        ]):
            pulse = 1.0 + math.sin(T * 4.0 + i * 1.1) * 0.2
            pygame.draw.circle(s, fc, (cx, cy + 4), round(fr * pulse))

        # 위로 타오르는 불꽃 파티클
        for i in range(7):
            phase = (T * 1.8 + i * 0.21) % 1.0
            px_ = cx - 5 + i * 2 + math.sin(T * 3 + i * 0.9) * 2
            py_ = y + 30 - phase * 26
            heat = 1.0 - phase
            fc = (
                255,
                round(180 * heat + 30),
                round(20 * heat),
            )
            r = max(1, round(2.5 * heat))
            pygame.draw.circle(s, fc, (round(px_), round(py_)), r)

        # 불씨 스파크 (작은 점들)
        for i in range(5):
            phase = (T * 2.5 + i * 0.4) % 1.0
            if phase < 0.3:
                sp_x = cx - 6 + i * 3 + math.sin(T * 5 + i) * 3
                sp_y = y + 28 - phase * 80
                a_sp = 1 - phase / 0.3
                pygame.draw.circle(s, (round(255 * a_sp), round(220 * a_sp), 0),
                                   (round(sp_x), round(sp_y)), 1)

        # 돌 아치 프레임 (붉은 열기에 물든 석재)
        stone_h = (150, 55, 20)
        stone_d = (70,  20, 8)
        pygame.draw.rect(s, stone_d, (x + 5, y + 8, 4, 22))
        pygame.draw.rect(s, stone_h, (x + 5, y + 8, 2, 22))
        pygame.draw.rect(s, stone_d, (x + 23, y + 8, 4, 22))
        pygame.draw.rect(s, stone_h, (x + 23, y + 8, 2, 22))
        for i in range(7):
            a = math.pi * i / 6
            ax = round(cx + math.cos(a) * 9)
            ay = round(y + 8 - math.sin(a) * 5)
            pygame.draw.circle(s, stone_d, (ax, ay), 3)
            pygame.draw.circle(s, stone_h, (ax, ay), 1)
        pygame.draw.arc(s, stone_h, (x + 6, y + 3, 20, 14), 0, math.pi, 2)
        pygame.draw.rect(s, stone_d, (x + 5, y + 28, 22, 3))
        pygame.draw.rect(s, stone_h, (x + 5, y + 28, 22, 1))
        pygame.draw.line(s, th['wall_top'], (x, y), (x + ts - 1, y))

    def _render_burning_hud(self):
        """버닝 스테이지 타이머 + 파도 오버레이."""
        sec_left  = max(0, self._burning_timer_ms) // 1000
        ms_frac   = (max(0, self._burning_timer_ms) % 1000) // 10
        T         = pygame.time.get_ticks() * 0.001
        live      = sum(1 for e in self.dungeon.enemies if e.is_alive())

        # 상단 타이머 패널 (반투명)
        panel_w, panel_h = 240, 56
        panel_x = GAME_X + (GAME_W - panel_w) // 2
        panel_y = GAME_Y + 8
        panel   = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 170))
        pygame.draw.rect(panel, (200, 60, 10, 200), (0, 0, panel_w, panel_h), 2)
        self.screen.blit(panel, (panel_x, panel_y))

        # 불꽃 깜빡임 색상
        flicker = abs(math.sin(T * 6))
        timer_col = (
            255,
            round(180 + 75 * flicker) if sec_left > 10 else round(60 + 60 * flicker),
            round(30 * flicker)        if sec_left > 10 else 0,
        )

        # 타이머 텍스트
        timer_str = f'{sec_left:02d}.{ms_frac:02d}'
        ts = self._font_burning_big.render(f'* {timer_str}', True, timer_col)
        self.screen.blit(ts, (panel_x + panel_w // 2 - ts.get_width() // 2,
                               panel_y + 6))

        # 파도 / 생존 수
        info_str = f'Wave {self._burning_wave}   Enemies {live}'
        info_s = self._font_burning_small.render(info_str, True, (220, 160, 80))
        self.screen.blit(info_s, (panel_x + panel_w // 2 - info_s.get_width() // 2,
                                   panel_y + 36))

        # 화면 가장자리 화염 테두리 (마지막 10초) — 재사용 Surface로 매 프레임 할당 방지
        if sec_left <= 10:
            edge_a = min(255, round(80 + 80 * abs(math.sin(T * 4))))
            self._edge_surf.fill((0, 0, 0, 0))
            for thickness, alpha in [(8, edge_a), (4, min(255, edge_a + 60))]:
                pygame.draw.rect(self._edge_surf, (255, 80, 20, alpha),
                                 (0, 0, GAME_W, GAME_H), thickness)
            self.screen.blit(self._edge_surf, (GAME_X, GAME_Y))

    # 인게임 캐릭터를 절차적 마인크래프트 아바타로 렌더 (False면 기존 PNG 사용)
    _USE_AVATAR = True

    def _draw_player_sprite(self, x, y):
        facing = self._facing
        phase  = self._atk_phase

        # Squeeze & Stretch 스케일 (강화술 시전 순간)
        scale = 1.0
        if self._fortify_effect and self._fortify_effect.alive:
            scale = self._fortify_effect.squeeze_scale
        # 증강(거신/질풍 등) 캐릭터 크기 배율
        if self._survival_active and self._aug_size_scale != 1.0:
            scale *= self._aug_size_scale

        if self._USE_AVATAR:
            self._draw_avatar_player(x, y, facing, phase, scale)
            return

        spr = self._pick_hero_png(facing, phase)
        if scale != 1.0:
            tmp = pygame.Surface((TILE_SIZE, TILE_SIZE))
            tmp.fill(_CKEY); tmp.set_colorkey(_CKEY)
            if spr:
                tmp.blit(spr, (0, 0))
            else:
                draw_player(tmp, 0, 0, facing, self._walk_frame)
            w = round(TILE_SIZE * scale)
            h = round(TILE_SIZE * scale)
            scaled = pygame.transform.scale(tmp, (w, h))
            scaled.set_colorkey(_CKEY)
            off = (TILE_SIZE - w) // 2
            self._game_surf.blit(scaled, (x + off, y + off))
        elif spr:
            self._game_surf.blit(spr, (x, y))
        else:
            draw_player(self._game_surf, x, y, facing, self._walk_frame)

        draw_player_layered(
            self._game_surf, x, y,
            facing, self._walk_frame, phase,
            self.player.equipment,
            atk_variant=self._atk_variant,
        )
        # 궁수: 베이스 스프라이트 위에 활 오버레이 (idle/당김/발사 프레임)
        if self.player.char_class == 'archer':
            from entities.player_renderer import draw_archer_bow
            draw_archer_bow(self._game_surf, x, y, facing, phase)
        elif self.player.char_class == 'mage':
            from entities.player_renderer import draw_mage_staff
            draw_mage_staff(self._game_surf, x, y, facing, phase,
                            pygame.time.get_ticks())

    def _draw_avatar_player(self, x, y, facing, phase, scale):
        """절차적 아바타 + (궁수) 활 오버레이. 강화술 스퀴즈 스케일 지원."""
        from entities.avatar import draw_avatar_tile
        from entities.player_renderer import draw_archer_bow, draw_mage_staff
        ap  = getattr(self.player, 'appearance', None)
        cls = self.player.char_class
        sub = getattr(self.player, 'subclass', None)
        tk = pygame.time.get_ticks()
        # 2차 전직 오라 — 아바타 뒤에 맥동하는 색 글로우 ("전직한 티")
        if sub:
            from entities.avatar import SUBCLASS_AURA
            ac = SUBCLASS_AURA.get(sub)
            if ac:
                pulse = 0.5 + 0.5 * math.sin(tk * 0.006)
                glow = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                pygame.draw.circle(glow, (*ac, int(40 + 55 * pulse)),
                                   (TILE_SIZE // 2, TILE_SIZE // 2 + 2), TILE_SIZE // 2 - 1)
                self._game_surf.blit(glow, (x, y))

        def _weapon(dst, ox, oy):
            if cls == 'archer':
                draw_archer_bow(dst, ox, oy, facing, phase, subclass=sub)
            elif cls == 'mage':
                draw_mage_staff(dst, ox, oy, facing, phase, tk, subclass=sub)

        # Slightly taller silhouette, bottom anchored. Tile collision and range
        # are unchanged; the old survival-size multiplier still composes.
        campaign_size = not self._in_town and not self._survival_active and self._prologue is None
        if campaign_size:
            scale *= 1.1875
        if scale != 1.0:
            tmp = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            draw_avatar_tile(tmp, 0, 0, facing, self._walk_frame, phase, ap, cls, subclass=sub)
            _weapon(tmp, 0, 0)
            w = h = round(TILE_SIZE * scale)
            scaled = pygame.transform.scale(tmp, (w, h))
            off = (TILE_SIZE - w) // 2
            self._game_surf.blit(scaled, (x + off, y + TILE_SIZE - h if campaign_size else y + off))
        else:
            draw_avatar_tile(self._game_surf, x, y, facing, self._walk_frame,
                             phase, ap, cls, subclass=sub)
            _weapon(self._game_surf, x, y)
        # 칭호 뱃지 이펙트 (마을에서 [심연의 지배자] 반짝임)
        if getattr(self, '_title_badge', False) and self._in_town:
            self._draw_title_badge(x, y)

    def _draw_title_badge(self, x, y):
        """플레이어 머리 위 반짝이는 도트 왕관 뱃지."""
        s = self._game_surf
        tk = pygame.time.get_ticks()
        bob = int(2 * math.sin(tk * 0.005))
        cx, cy = x + TILE_SIZE // 2, y - 6 + bob
        glow = (255, 235, 120) if (tk // 250) % 2 == 0 else (235, 185, 60)
        # 작은 왕관 (도트)
        for dx in (-4, 0, 4):
            _r(s, glow, cx + dx - 1, cy - 3, 2, 2)
        _r(s, glow, cx - 5, cy, 11, 3)
        _r(s, (150, 108, 18), cx - 5, cy + 3, 11, 1)
        # 반짝임 스파클
        if (tk // 180) % 3 == 0:
            _r(s, (255, 255, 255), cx + 6, cy - 5, 1, 1)
            _r(s, (255, 255, 255), cx - 7, cy - 1, 1, 1)

    def _pick_hero_png(self, facing, phase):
        """기존 PNG 스프라이트 선택 (레거시 경로)."""
        if facing in ('left', 'right'):
            side = facing
            spr = (self._sprites.get(f'hero_attack_ready_{side}') if phase == 1 else
                   self._sprites.get(f'hero_attack_end_{side}')   if phase == 2 else None)
            return spr or self._sprites.get(f'hero_{side}') or self._sprites.get('hero')
        elif facing == 'up':
            spr = (self._sprites.get('hero_attack_ready_up') if phase == 1 else
                   self._sprites.get('hero_attack_end_up')   if phase == 2 else None)
            return (spr or self._sprites.get('hero_up')
                    or self._sprites.get('hero_back') or self._sprites.get('hero'))
        else:
            spr = (self._sprites.get('hero_attack_ready_down') if phase == 1 else
                   self._sprites.get('hero_attack_end_down')   if phase == 2 else None)
            return spr or self._sprites.get('hero_down') or self._sprites.get('hero')

    # 적/NPC를 마인크래프트 블록 스타일로 렌더 (False면 기존 아트)
    _USE_MC_MOBS = True

    def _enemy_sprite_fn(self, key):
        if self._USE_MC_MOBS:
            return _MC_SPRITE_FN.get(key) or _SPRITE_FN.get(key, mc_generic)
        return _SPRITE_FN.get(key, draw_generic)

    def _draw_enemy(self, enemy, x, y):
        fn = self._enemy_sprite_fn(enemy.key)
        ts = TILE_SIZE
        ticks = pygame.time.get_ticks()
        hurt = enemy.hurt_ms > 0
        telegraphing = enemy.windup_ms > 0 or enemy._pending_skill is not None or enemy.support_casting
        # Stable warning anchor. Do not consume simulation RNG in the renderer.
        # The sprite alone compresses on impact; health and target markers stay on the tile.
        # 엘리트 오라: 발밑에 어픽스 색 링이 맥동
        if enemy.elite:
            aura = ELITE_AFFIXES[enemy.elite]['aura']
            pulse = int(2 * math.sin(ticks * 0.008))
            pygame.draw.ellipse(self._game_surf, aura,
                                (x + 3 - pulse, y + ts - 9 - pulse // 2,
                                 ts - 6 + pulse * 2, 8 + pulse), 2)
        # 현상금 마커: 전신 붉은 맥동 링 + 머리 위 현상금 마크
        if enemy.is_bounty:
            pulse = int(3 * math.sin(ticks * 0.01))
            pygame.draw.circle(self._game_surf, (255, 70, 60),
                               (x + ts // 2, y + ts // 2), ts // 2 + 4 + pulse, 2)
            mx, my = x + ts // 2, y - 11
            pygame.draw.polygon(self._game_surf, (255, 90, 60),
                                [(mx, my - 6), (mx + 5, my), (mx, my + 6), (mx - 5, my)])
            pygame.draw.polygon(self._game_surf, (255, 205, 120),
                                [(mx, my - 3), (mx + 2, my), (mx, my + 3), (mx - 2, my)])
        # 스프라이트는 항상 실제 색으로 그린 뒤, 피격 시 흰색을 가산 블렌드해
        # '흰 실루엣' 플래시로 만든다. (col=흰색을 넘기면 checker 무늬가
        #  흰/회 체커보드 네모로 보이는 아티팩트가 있었음)
        if hurt or enemy.is_boss:
            tmp = pygame.Surface((ts, ts), pygame.SRCALPHA)
            fn(tmp, 0, 0, enemy.color, ticks)
            # A short pale flash fades into the actual sprite palette. A stronger
            # squash at the first impact frames makes the hit readable without moving
            # the collision tile or overwriting ground-warning markers.
            impact = min(1.0, max(0.0, enemy.hurt_ms / 140.0)) if hurt else 0.0
            if hurt:
                flash = int(150 * impact * impact)
                tmp.fill((flash, flash, int(flash * .78)), special_flags=pygame.BLEND_RGB_ADD)
            scale = 2 if enemy.is_boss else 1
            width = ts * scale
            height = max(1, width - int(5 * scale * impact))
            if enemy.is_boss:
                big = pygame.transform.scale(tmp, (width, height))
                blit_x, blit_y = x - ts // 2, y - ts // 2
                self._game_surf.blit(big, (blit_x, blit_y + width - height))
                bw = ts * 2 - 4
                ratio = max(0.0, enemy.hp / enemy.max_hp)
                # Float the miniature HP bar above the crown, not across the art.
                bar_y = max(2, blit_y - 6)
                _r(self._game_surf, (70, 20, 20), blit_x + 2, bar_y, bw, 4)
                if ratio > 0:
                    hc = (200 + int(55*(1-ratio)), int(210*ratio), 40)
                    _r(self._game_surf, hc, blit_x + 2, bar_y, max(1, int(bw*ratio)), 4)
            else:
                if hurt:
                    tmp = pygame.transform.scale(tmp, (width, height))
                self._game_surf.blit(tmp, (x, y + width - height))
                if not enemy.is_prop:
                    draw_hp_bar(self._game_surf, x, y, enemy.hp, enemy.max_hp)
            if hurt and not enemy.is_prop:
                # Bounded, deterministic pixel sparks surrounding the actual sprite.
                # Draw only while struck; preserve palette and advanced warning marker.
                spread = int((1.0-impact)*10)
                radius = width//2 + 2 + spread
                center_x, center_y = x+ts//2, y+ts//2
                col = (255, 219, 137) if impact > .55 else (214, 137, 87)
                for dx, dy in ((-1,-1),(1,-1),(-1,1),(1,1)):
                    sx, sy = center_x+dx*radius*3//4, center_y+dy*radius*3//4
                    pygame.draw.line(self._game_surf,col,(sx,sy),(sx+dx*3,sy+dy*3),2)
        else:
            fn(self._game_surf, x, y, enemy.color, ticks)
            if not enemy.is_prop:            # 프롭은 HP 바 없음
                draw_hp_bar(self._game_surf, x, y, enemy.hp, enemy.max_hp)
        # Directional blue shield reflects the actual damage rule.
        guard = enemy.guard_facing
        if guard:
            gx, gy = guard
            mx, my = x + ts // 2 + gx * (ts // 2 - 3), y + ts // 2 + gy * (ts // 2 - 3)
            px, py = gy * (ts // 3), -gx * (ts // 3)
            col = (210, 245, 255) if enemy.guard_flash_ms else (75, 180, 255)
            pygame.draw.line(self._game_surf, col, (mx-px, my-py), (mx+px, my+py), 3)
        if enemy.tactical_ai and enemy.guardian_recovery_ms > 0:
            pygame.draw.ellipse(self._game_surf, (80, 230, 160),
                                 (x-4, y+ts-11, ts+8, 15), 3)
        if enemy.tactical_ai and enemy.phase_two:
            pygame.draw.ellipse(self._game_surf, (255, 120, 65),
                                 (x-3, y+ts-10, ts+6, 12), 2)
        # 공격 전조 '!' 마커 (회피 타이밍 안내)
        if telegraphing:
            pygame.draw.rect(self._game_surf, (70,235,155) if enemy.support_casting else (255,155,85),
                             (x+1,y+1,ts-2,ts-2),2)
            mx = x + ts // 2
            my = y - (ts // 2 + 4 if enemy.is_boss else 2)
            _r(self._game_surf, (255, 220, 60), mx - 1, my - 9, 3, 6)
            _r(self._game_surf, (255, 220, 60), mx - 1, my - 1, 3, 2)

    _USE_MC_ITEMS = True

    def _draw_item(self, item, x, y):
        ts=TILE_SIZE; s=self._game_surf
        if self._USE_MC_ITEMS:
            # 살짝 떠오르는 부유 애니
            bob = int(2 * math.sin(pygame.time.get_ticks() * 0.004 + x))
            pygame.draw.ellipse(s, (24, 22, 30),
                                (x + 9, y + ts - 7, ts - 18, 4))   # 발밑 그림자
            from entities.item_icons import draw_mc_item
            draw_mc_item(s, x + 4, y + 2 + bob, ts - 8, item.item_type, item.color,
                         key=getattr(item, 'key', None))
            return
        ccx, ccy = x+ts//2, y+ts//2
        col = item.color
        pygame.draw.polygon(s, col, [(ccx,ccy-7),(ccx+6,ccy),(ccx,ccy+7),(ccx-6,ccy)])
        pygame.draw.polygon(s, WHITE, [(ccx,ccy-7),(ccx+6,ccy),(ccx,ccy+7),(ccx-6,ccy)], 1)
        if item.item_type == 'consumable':
            _r(s,(255,100,100),ccx-1,ccy-3,2,6); _r(s,(255,100,100),ccx-3,ccy-1,6,2)
        elif item.item_type == 'weapon':
            pygame.draw.line(s, WHITE, (ccx-3,ccy+3),(ccx+3,ccy-3), 2)
        elif item.item_type in ('armor', 'body'):
            pygame.draw.rect(s, WHITE, (ccx-2,ccy-2,4,4), 1)
        elif item.item_type == 'head':
            # 반원 (투구 모양)
            pygame.draw.arc(s, WHITE, (ccx-3, ccy-3, 6, 6), 0, 3.14159, 2)
        elif item.item_type == 'off_hand':
            # 방패: 위쪽 사각형 + 아래 삼각형
            pygame.draw.rect(s, WHITE, (ccx-3, ccy-3, 6, 4), 1)
            pygame.draw.line(s, WHITE, (ccx-3, ccy+1), (ccx, ccy+4), 1)
            pygame.draw.line(s, WHITE, (ccx+3, ccy+1), (ccx, ccy+4), 1)
        elif item.item_type == 'accessory':
            pygame.draw.circle(s, WHITE, (ccx, ccy), 3, 1)
