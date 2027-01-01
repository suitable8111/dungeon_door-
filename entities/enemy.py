import random
from collections import deque
from entities.entity import Entity
from core.combat import roll_damage
from core.constants import TILE_SIZE
from core.lang import t, localized_name


# ── 엘리트 변종 어픽스 ──────────────────────────────────────────────────
# 스탯 배수 + 오라 색. 특수 기믹: vampiric(가한 피해 50% 회복),
# volatile(사망 시 1칸 폭발 — game._on_enemy_killed에서 처리)
ELITE_AFFIXES = {
    'swift':    {'hp': 1.2, 'atk': 1.0, 'df': 1.0, 'df_add': 0,
                 'move': 0.65, 'atkspd': 0.80, 'aura': ( 80, 220, 255)},
    'ironhide': {'hp': 1.6, 'atk': 1.0, 'df': 2.0, 'df_add': 2,
                 'move': 1.25, 'atkspd': 1.00, 'aura': (205, 210, 220)},
    'berserk':  {'hp': 1.3, 'atk': 1.5, 'df': 1.0, 'df_add': 0,
                 'move': 1.00, 'atkspd': 0.85, 'aura': (255,  80,  60)},
    'vampiric': {'hp': 1.4, 'atk': 1.1, 'df': 1.0, 'df_add': 0,
                 'move': 1.00, 'atkspd': 1.00, 'aura': (190,  70, 220)},
    'volatile': {'hp': 1.1, 'atk': 1.2, 'df': 1.0, 'df_add': 0,
                 'move': 0.90, 'atkspd': 1.00, 'aura': (255, 160,  40)},
}
ELITE_XP_MUL   = 2.5
ELITE_GOLD_MUL = 3

# Candidate: named roles, not global difficulty inflation. Unknown enemies remain
# exactly on the original chase/windup pattern. Only the solo campaign opts in.
_TACTICAL_ROLES = {
    **dict.fromkeys(('shield_skeleton', 'steel_knight'), 'shield'),
    **dict.fromkeys(('bat', 'spider', 'ghost', 'shadow_stalker', 'assassin',
                     'ambusher', 'thief', 'blood_bat'), 'flanker'),
    **dict.fromkeys(('archer_skeleton', 'poison_sprite', 'wizard', 'death_mage'), 'ranged'),
    **dict.fromkeys(('bone_wizard', 'curse_mage', 'illusionist'), 'support'),
    **dict.fromkeys(('centipede', 'rock_golem', 'chain_beast', 'giant_zombie', 'orc',
                     'troll', 'grave_titan', 'mace_knight', 'stomp_exec', 'dragon'), 'bruiser'),
    **dict.fromkeys(('spear_skeleton', 'corpse_flower', 'whip_master', 'soul_absorber'), 'ranged'),
}
_CARDINAL = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Enemy(Entity):
    def __init__(self, x, y, data):
        # 언어별 이름 해석 (+ 엘리트 접두어)
        name = localized_name(data)
        elite = data.get('elite')
        if elite in ELITE_AFFIXES:
            name = t('elite_' + elite, name)
        super().__init__(
            x, y,
            name,
            data['hp'], data['hp'],
            data['attack'], data['defense'],
        )
        self.elite        = elite if elite in ELITE_AFFIXES else None
        self.key          = data.get('key', 'rat')
        self.color        = tuple(data['color'])
        self.xp_value     = data['xp']
        self.gold_drop    = data.get('gold_drop', random.randint(1, 5))
        self.is_boss      = data.get('is_boss', False)
        self.move_ms      = data.get('move_ms',   900)
        self.attack_ms    = data.get('attack_ms', 1500)
        self.attack_range = data.get('attack_range', 1)
        self.aware_range  = data.get('aware_range',  20 if data.get('is_boss') else 14)
        self.chase_range  = data.get('chase_range',  18 if data.get('is_boss') else 10)

        # 프롭(항아리 등): AI 없음 / flee(보물 고블린): 도망 + 수명 제한
        self.is_prop      = data.get('is_prop', False)
        self.flee         = data.get('flee', False)
        self.lifetime_ms  = data.get('lifetime_ms', 0)

        self.boss_skills  = data.get('boss_skills', [])
        self._skill_cd_ms = data.get('skill_cd_ms', 5000)
        self._skill_t     = random.uniform(3000, 6000)
        # 예고 중인 보스 스킬: {'skill', 'ms', 'tx', 'ty'} — 위험 구역 표시용
        self._pending_skill = None

        self.tactical_ai = False
        self.role = 'boss' if self.is_boss else _TACTICAL_ROLES.get(self.key, 'normal')
        self.phase_two = False
        self.first_guardian = False
        self.guardian_recovery_ms = 0
        self._guardian_activated = False
        self.guardian_entry_level = None
        self._last_boss_skill = None
        self._role_attack_target = None
        self._guard_facing = None
        self._guard_open_ms = 0
        self._guard_turn_ms = 0
        self.guard_flash_ms = 0
        self._retreat_cd_ms = 0
        self._role_recovery_ms = 0
        self._flank_side = -1 if (x + y) % 2 else 1
        self._support_pending = None
        self._support_cd_ms = 1800
        self._support_charges = 2

        self.is_bounty    = False  # 현상금 마커(20층+, 처치해야 던전 문이 열림)
        self.staggered_ms = 0
        self.slowed_ms    = 0     # 둔화(펫 디버프) 잔여 시간
        self.slow_pct     = 0.0   # 둔화율 (0~1)
        # 점화/중독(DoT) — 마법사. 게임 루프가 틱 처리하여 사망을 중앙 집계한다.
        self.burn_ms      = 0
        self.burn_dps     = 0
        self.burn_col     = (150, 110, 245)
        self._burn_acc    = 0.0   # 소수 피해 누적기
        self.hurt_ms      = 0     # 피격 흰 플래시 잔여 시간
        self.windup_ms    = 0     # 공격 전조(텔레그래프) 잔여 시간
        self.anim_ox      = 0.0   # 렌더 오프셋(px) — 타일 이동 슬라이드/넉백
        self.anim_oy      = 0.0

        self._move_t   = random.uniform(0, self.move_ms)
        self._attack_t = random.uniform(0, self.attack_ms)

    def configure_first_guardian(self, entry_level=5):
        """Solo B5: entry-level durability, never changes during an encounter."""
        if self.first_guardian:
            return
        self.first_guardian = True
        self.guardian_entry_level = max(1, min(8, int(entry_level)))
        # Early Lv3–5 builds get meaningful but more approachable health.
        # High Lv7–8 preserves the prior durability scale, without endless scaling.
        hp = max(360, round(self.max_hp * 3.8)) + 70 * max(0, self.guardian_entry_level - 3)
        self.max_hp = self.hp = hp
        self._skill_t = 900

    @property
    def _guardian_early(self):
        return self.first_guardian and self.guardian_entry_level is not None and self.guardian_entry_level <= 5

    # 공격 전조 시간: 빠른 적일수록 짧게, 원거리는 길게
    @property
    def _windup_total(self) -> int:
        base = 400 if self.attack_range > 1 else 280
        return min(base, int(self.attack_ms * 0.3))

    def _slide_from(self, old_x, old_y):
        """타일 이동 직후 호출 — 이전 위치에서 미끄러져 오는 렌더 오프셋."""
        self.anim_ox += (old_x - self.x) * TILE_SIZE
        self.anim_oy += (old_y - self.y) * TILE_SIZE

    def take_damage(self, amount: int):
        """피격 시 흰 플래시 + 짧은 경직 + 공격 전조 취소 (모든 데미지 공통)."""
        super().take_damage(amount)
        self.hurt_ms = 140
        self.staggered_ms = max(self.staggered_ms, 90)
        self.windup_ms = 0
        self._role_attack_target = None
        self._support_pending = None

    @property
    def guard_facing(self):
        """Blue edge is the actual shield direction; skills and side hits bypass."""
        if (self.tactical_ai and self.role == 'shield' and self._guard_open_ms <= 0
                and self.windup_ms <= 0):
            return self._guard_facing
        return None

    def guard_damage(self, amount, from_x, from_y):
        facing = self.guard_facing
        if facing is None:
            return amount
        dx, dy = from_x - self.x, from_y - self.y
        # Protect the front 90° cone; side/rear and skill paths deal full damage.
        along = dx * facing[0] + dy * facing[1]
        lateral = abs(dx * facing[1] - dy * facing[0])
        if along > lateral:
            self.guard_flash_ms = 220
            return max(1, int(amount * 0.45))
        return amount

    @property
    def support_casting(self):
        return self.tactical_ai and self._support_pending is not None

    @property
    def anchored(self):
        # Fixed telegraph should remain true to its displayed area.
        return self.tactical_ai and self.is_boss and (self.first_guardian or self._pending_skill is not None)

    @property
    def role_attack_warning(self):
        return self.tactical_ai and self._role_attack_target is not None and self.windup_ms > 0

    def on_hurt(self, from_x, from_y):
        """방향이 있는 피격(근접 등): 공격자 반대편으로 넉백."""
        kdx = 0 if self.x == from_x else (1 if self.x > from_x else -1)
        kdy = 0 if self.y == from_y else (1 if self.y > from_y else -1)
        self.anim_ox += kdx * 7
        self.anim_oy += kdy * 7

    # ------------------------------------------------------------------ #
    def update(self, dt_ms, dungeon, player, messages, *, tactical=False,
               target_facing=None):
        self.tactical_ai = bool(tactical and self.role != 'normal'
                                and not self.is_prop and not self.flee)
        if self.tactical_ai:
            self._guard_open_ms = max(0, self._guard_open_ms - dt_ms)
            self._guard_turn_ms = max(0, self._guard_turn_ms - dt_ms)
            self.guard_flash_ms = max(0, self.guard_flash_ms - dt_ms)
            self._retreat_cd_ms = max(0, self._retreat_cd_ms - dt_ms)
            self._support_cd_ms = max(0, self._support_cd_ms - dt_ms)
        else:
            self._support_pending = None
            self._role_attack_target = None
        # 렌더 오프셋 감쇠 (시야 밖/경직 중에도 항상)
        if self.anim_ox or self.anim_oy:
            factor = 0.975 ** dt_ms
            self.anim_ox *= factor
            self.anim_oy *= factor
            if abs(self.anim_ox) < 0.5: self.anim_ox = 0.0
            if abs(self.anim_oy) < 0.5: self.anim_oy = 0.0
        if self.hurt_ms > 0:
            self.hurt_ms = max(0, self.hurt_ms - dt_ms)

        dist = abs(player.x - self.x) + abs(player.y - self.y)
        if dist > self.aware_range:
            self.windup_ms = 0
            self._role_attack_target = None
            self._support_pending = None
            return None

        if self.tactical_ai and self.role == 'shield' and self._guard_turn_ms <= 0:
            dx, dy = player.x - self.x, player.y - self.y
            if dx or dy:
                self._guard_facing = self._direction_to(dx, dy)
            self._guard_turn_ms = max(550, self.move_ms)

        if self.tactical_ai and self._role_recovery_ms > 0:
            self._role_recovery_ms = max(0, self._role_recovery_ms - dt_ms)
            return None

        guardian = self.tactical_ai and self.first_guardian
        if guardian and not self._guardian_activated:
            if self.hp < self.max_hp or (dist <= 6 and dungeon._has_los(self.x, self.y, player.x, player.y)):
                self._guardian_activated = True
                self._skill_t = 1400 if self._guardian_early else 900
            else:
                # Stay in the guardian room until the hero has line of sight.
                # Other enemies remain real threats and can be cleared first.
                return None
        if guardian and self.guardian_recovery_ms > 0:
            self.guardian_recovery_ms = max(0, self.guardian_recovery_ms - dt_ms)
            return None

        # HP threshold changes cadence, never instant extra damage.
        if (self.tactical_ai and self.is_boss and self.boss_skills
                and not self.phase_two and self.hp <= self.max_hp * 0.5):
            self.phase_two = True
            self._skill_t = min(self._skill_t, 1400)
            messages.append((t('tactical_boss_phase', self.name), 'warn'))

        # 보스 스킬 예고(채널링): 제자리에서 시전 — 피격으로 끊기지 않는다
        if self._pending_skill is not None:
            self._pending_skill['ms'] -= dt_ms
            if self._pending_skill['ms'] <= 0:
                pending = self._pending_skill
                self._pending_skill = None
                if self.tactical_ai:
                    self._attack_t = max(self._attack_t, 650)
                result = self._exec_boss_skill(pending['skill'], dungeon,
                                               player, messages, pending)
                if guardian:
                    self.guardian_recovery_ms = ((1500 if self.phase_two else 2100)
                                                 if self._guardian_early else (1250 if self.phase_two else 1600))
                    self._attack_t = max(self.attack_ms, self._attack_t)
                    self.windup_ms = 0
                elif self.tactical_ai:
                    self._role_recovery_ms = 800 if self.phase_two else 1100
                return result
            return None

        if self.support_casting:
            pending = self._support_pending
            pending['ms'] -= dt_ms
            if pending['ms'] > 0:
                return None
            self._support_pending = None
            ally = pending['ally']
            if (ally.is_alive() and ally in dungeon.enemies
                    and self._distance(ally.x, ally.y) <= 5
                    and dungeon._has_los(self.x, self.y, ally.x, ally.y)):
                before = ally.hp
                ally.heal(max(1, int(ally.max_hp * 0.14)))
                if ally.hp > before:
                    self._support_charges -= 1
                    messages.append((t('tactical_heal', self.name, ally.name, ally.hp-before), 'warn'))
                    return {'skill': 'support_heal', 'ex': ally.x, 'ey': ally.y}
            return None

        was_staggered = self.staggered_ms > 0
        if was_staggered:
            self.staggered_ms = max(0, self.staggered_ms - dt_ms)
            # A boss's announced special cannot be permanently denied by basic
            # hitstun. Countdown advances while staggered, but ordinary attacks
            # and movement are still suppressed; the full warning still plays.
            if self.tactical_ai and self.is_boss and self.boss_skills:
                if self._skill_t > dt_ms:
                    self._skill_t -= dt_ms
                    return None
            else:
                return None

        # 둔화(펫 디버프): 이동/공격 타이머가 느리게 감소
        move_factor = 1.0
        if self.slowed_ms > 0:
            self.slowed_ms = max(0, self.slowed_ms - dt_ms)
            move_factor = max(0.1, 1.0 - self.slow_pct)
        self._move_t   -= dt_ms * move_factor
        self._attack_t -= dt_ms * move_factor

        # 도망 AI (보물 고블린): 공격하지 않고 플레이어 반대편으로 달아난다
        if self.flee:
            if self._move_t <= 0:
                if dist <= self.chase_range:
                    self._move_away(player.x, player.y, dungeon, player)
                elif random.random() < 0.5:
                    self._move_random(dungeon, player)
                self._move_t = self.move_ms
            return None

        # 보스 스킬 쿨다운
        boss_result = None
        if self.is_boss and self.boss_skills and (not guardian or self._guardian_activated):
            self._skill_t -= dt_ms
            if self._skill_t <= 0:
                self._skill_t = self._skill_cd_ms + random.randint(-1000, 1500)
                choices = self.boss_skills
                if guardian:
                    self._skill_t = ((3300 if self.phase_two else 4500)
                                     if self._guardian_early else (2800 if self.phase_two else 3700))
                    # Phase I teaches fixed-tile curse/area nova; phase II adds
                    # slowdown (not inescapable summons). Existing bosses unaffected.
                    if self.key == 'lich':
                        choices = ['curse', 'death_nova']
                        if self.phase_two:
                            choices.append('slow')
                if self.tactical_ai:
                    if self.phase_two and not guardian:
                        self._skill_t = max(3600, int(self._skill_t * 0.76))
                    # Do not repeatedly trap the player with the same debuff.
                    alternatives = [k for k in choices if k != self._last_boss_skill]
                    choices = alternatives or choices
                skill = random.choice(choices)
                self._last_boss_skill = skill
                warn = (skill in ('charge', 'whirlwind', 'death_nova') or
                        (self.tactical_ai and skill in ('fear', 'curse', 'slow')))
                if warn:
                    ms = (850 if self.phase_two else 1000) if self.tactical_ai else 750
                    if guardian:
                        ms = ((1400 if self.phase_two else 1700)
                              if self._guardian_early else (1250 if self.phase_two else 1500))
                    self._pending_skill = {'skill': skill, 'ms': ms,
                                           'tx': player.x, 'ty': player.y}
                    if self.tactical_ai:
                        self.windup_ms = 0
                        self._role_attack_target = None
                        if skill == 'charge':
                            path, tiles = self._charge_plan(dungeon, (player.x, player.y))
                            self._pending_skill.update(path=path, tiles=tiles)
                    prep_key = ('tactical_cast' if skill in ('fear', 'curse', 'slow')
                                else 'boss_prep_' + skill)
                    messages.append((t(prep_key, self.name), 'warn'))
                    return None
                boss_result = self._exec_boss_skill(skill, dungeon, player, messages, None)
        if was_staggered:
            return boss_result

        in_range = dist <= self.attack_range
        has_los  = (self.attack_range <= 1) or dungeon._has_los(self.x, self.y, player.x, player.y)

        # 전조 진행 중: 시간이 다 되면 타격 (플레이어가 벗어났으면 헛침)
        if self.windup_ms > 0:
            self.windup_ms -= dt_ms
            if self.windup_ms <= 0:
                self.windup_ms = 0
                self._attack_t = self.attack_ms
                target = self._role_attack_target
                self._role_attack_target = None
                if self.tactical_ai and self.role == 'shield':
                    self._guard_open_ms = 720
                elif self.tactical_ai and self.role == 'bruiser':
                    self._role_recovery_ms = 850
                if in_range and has_los and (target is None or target == (player.x, player.y)):
                    # 런지: 플레이어 쪽으로 튀어나갔다 제자리로
                    ldx = player.x - self.x
                    ldy = player.y - self.y
                    mag = max(1, abs(ldx) + abs(ldy))
                    self.anim_ox += ldx / mag * TILE_SIZE * 0.45
                    self.anim_oy += ldy / mag * TILE_SIZE * 0.45
                    self._do_attack(player, messages)
                else:
                    messages.append((t('enemy_whiff', self.name), 'good'))
            return boss_result

        # A support has at most two interruptible, local heals per encounter.
        if (self.tactical_ai and self.role == 'support' and
                self._support_charges > 0 and self._support_cd_ms <= 0
                and self._try_support(dungeon, messages)):
            return boss_result

        if in_range and has_los:
            if self._attack_t <= 0:
                self.windup_ms = self._windup_total  # 공격 전조 시작
                if self.tactical_ai and (not self.is_boss or guardian):
                    min_windup = 600 if guardian else (560 if self.attack_range > 1 else 420)
                    if self.role == 'bruiser':
                        min_windup = 820
                    self.windup_ms = max(min_windup, self.windup_ms)
                    self._role_attack_target = (player.x, player.y)
            elif (self.tactical_ai and self.role in ('ranged', 'support')
                  and self._move_t <= 0 and self._retreat_cd_ms <= 0
                  and dist <= max(1, self.attack_range - 2)):
                # Retreat only during an attack's downtime, never forever.
                if self._retreat_step(dungeon, player):
                    self._move_t = self.move_ms
                    self._retreat_cd_ms = 1800
        else:
            if self._move_t <= 0:
                if dist <= self.chase_range:
                    if dist > max(1, self.attack_range - 1) or (self.tactical_ai and not has_los):
                        flanked = (self.tactical_ai and self.role == 'flanker'
                                   and 2 <= dist <= 6 and target_facing is not None
                                   and self._flank_step(dungeon, player, target_facing))
                        if not flanked:
                            self._move_toward(player.x, player.y, dungeon, player)
                elif random.random() < 0.35:
                    self._move_random(dungeon, player)
                self._move_t = self.move_ms

        return boss_result

    @staticmethod
    def _direction_to(dx, dy):
        if abs(dx) >= abs(dy) and dx:
            return (1 if dx > 0 else -1, 0)
        return (0, 1 if dy > 0 else -1)

    def _distance(self, x, y):
        return abs(x - self.x) + abs(y - self.y)

    def _retreat_step(self, dungeon, player):
        # Stay in range and keep a clear shot; do not run behind a wall.
        old = self._distance(player.x, player.y)
        candidates = []
        for dx, dy in _CARDINAL:
            nx, ny = self.x + dx, self.y + dy
            d = abs(nx-player.x) + abs(ny-player.y)
            if (old < d <= self.attack_range and dungeon.is_walkable(nx, ny)
                    and not dungeon.get_enemy_at(nx, ny)
                    and dungeon._has_los(nx, ny, player.x, player.y)):
                candidates.append((dx, dy))
        return self._try_steps(candidates, dungeon, player)

    def _flank_step(self, dungeon, player, facing):
        # A short occupancy-aware route to either side of the hero. If the
        # side is inaccessible/expensive, normal approach remains available.
        fx, fy = facing
        side = (-fy * self._flank_side, fx * self._flank_side)
        goals = [(player.x + side[0], player.y + side[1]),
                 (player.x - side[0], player.y - side[1])]
        occupied = {(e.x, e.y) for e in dungeon.enemies
                    if e is not self and e.is_alive()}
        occupied.add((player.x, player.y))
        # A route through the hero's front/rear would terminate early at melee
        # range, so route around those two squares when trying a lateral attack.
        occupied.add((player.x + fx, player.y + fy))
        occupied.add((player.x - fx, player.y - fy))
        start = (self.x, self.y)
        max_depth = min(8, self._distance(player.x, player.y) + 2)
        q = deque([(start, None, 0)])
        seen = {start}
        routes = {}
        while q:
            cur, first, depth = q.popleft()
            if cur in goals and first is not None:
                routes[cur] = first
            if depth >= max_depth or len(routes) == 2:
                continue
            for dx, dy in _CARDINAL:
                pos = (cur[0] + dx, cur[1] + dy)
                if (pos in seen or pos in occupied
                        or not dungeon.is_walkable(*pos)):
                    continue
                seen.add(pos)
                q.append((pos, first or (dx, dy), depth + 1))
        for goal in goals:
            if goal in routes:
                return self._try_steps([routes[goal]], dungeon, player)
        return False

    def _try_support(self, dungeon, messages):
        allies = [a for a in dungeon.enemies
                  if a is not self and a.is_alive() and not a.is_boss
                  and not a.is_prop and not a.flee and a.role != 'support'
                  and a.hp <= a.max_hp * 0.65
                  and self._distance(a.x, a.y) <= 4
                  and dungeon._has_los(self.x, self.y, a.x, a.y)]
        if not allies:
            return False
        target = min(allies, key=lambda a: a.hp / a.max_hp)
        self._support_pending = {'ms': 900, 'ally': target}
        self._support_cd_ms = 4800
        messages.append((t('tactical_heal_prep', self.name), 'warn'))
        return True

    def _charge_plan(self, dungeon, target):
        # Snapshot the actual two-step path and final threatened tile.
        # Later movement never homes to the player's new position.
        sx, sy = self.x, self.y
        tx, ty = target
        path = []
        for _ in range(2):
            if abs(tx-sx) + abs(ty-sy) <= 1:
                break
            dx, dy = self._direction_to(tx-sx, ty-sy)
            nx, ny = sx + dx, sy + dy
            if not dungeon.is_walkable(nx, ny) or dungeon.get_enemy_at(nx, ny):
                break
            sx, sy = nx, ny
            path.append((sx, sy))
        tiles = list(path)
        if abs(tx-sx) + abs(ty-sy) == 1:
            tiles.append(target)
        return path, tiles

    def _tactical_charge(self, dungeon, player, messages, pending):
        target = (player.x, player.y)
        hit = False
        for pos in pending['path']:
            if not dungeon.is_walkable(*pos) or dungeon.get_enemy_at(*pos):
                break
            if pos == target:
                hit = True
                break
            ox, oy = self.x, self.y
            self.x, self.y = pos
            self._slide_from(ox, oy)
        if target in pending['tiles'] and self._distance(*target) <= 1:
            hit = True
        if hit:
            if random.random() < player.total_evasion / 100:
                messages.append((t('boss_charge_ev', self.name), 'good'))
            else:
                dmg = roll_damage(self.attack, player.total_defense, 1.7)
                player.take_damage(dmg)
                messages.append((t('boss_charge_hit', self.name, dmg), 'bad'))
        else:
            messages.append((t('boss_charge_use', self.name), 'warn'))
        return {'skill': 'charge', 'ex': self.x, 'ey': self.y}


    # ------------------------------------------------------------------ #
    def telegraph_tiles(self, dungeon):
        """예고 중인 스킬의 위험 구역 타일 목록 (렌더링용)."""
        if self.support_casting:
            a = self._support_pending['ally']
            return [(a.x, a.y)] if a.is_alive() else []
        if self.role_attack_warning:
            return [self._role_attack_target]
        if not self._pending_skill:
            return []
        sk = self._pending_skill['skill']
        if self.tactical_ai:
            if sk == 'charge' and 'tiles' in self._pending_skill:
                return self._pending_skill['tiles']
            if sk in ('fear', 'curse', 'slow'):
                return [(self._pending_skill['tx'], self._pending_skill['ty'])]
        if sk == 'charge':
            tiles = []
            sx, sy = self.x, self.y
            tx, ty = self._pending_skill['tx'], self._pending_skill['ty']
            for _ in range(3):
                dx, dy = tx - sx, ty - sy
                if dx == 0 and dy == 0:
                    break
                step_x = (1 if dx > 0 else -1) if abs(dx) >= abs(dy) else 0
                step_y = (1 if dy > 0 else -1) if abs(dy) > abs(dx) else 0
                sx, sy = sx + step_x, sy + step_y
                if not dungeon.is_walkable(sx, sy):
                    break
                tiles.append((sx, sy))
            return tiles
        radius = {'whirlwind': 3, 'death_nova': (3 if self.first_guardian and self.tactical_ai else 5)}.get(sk, 0)
        return [(self.x + dx, self.y + dy)
                for dx in range(-radius, radius + 1)
                for dy in range(-radius, radius + 1)
                if abs(dx) + abs(dy) <= radius
                and dungeon.is_walkable(self.x + dx, self.y + dy)]

    def _exec_boss_skill(self, skill, dungeon, player, messages, pending):
        if (self.tactical_ai and pending and skill in ('fear', 'curse', 'slow')
                and (player.x, player.y) != (pending['tx'], pending['ty'])):
            messages.append((t('enemy_whiff', self.name), 'good'))
            return None
        if skill == 'charge':
            if self.tactical_ai and pending and 'path' in pending:
                return self._tactical_charge(dungeon, player, messages, pending)
            target = (pending['tx'], pending['ty']) if pending else None
            return self._skill_charge(dungeon, player, messages, target)
        elif skill == 'whirlwind':
            return self._skill_whirlwind(player, messages)
        elif skill == 'death_nova':
            return self._skill_death_nova(player, messages)
        elif skill == 'summon_undead':
            return self._skill_summon_undead(messages)
        elif skill == 'curse':
            return self._skill_curse(player, messages)
        elif skill == 'slow':
            return self._skill_slow(player, messages)
        elif skill == 'fear':
            return self._skill_fear(player, messages)
        return None

    def _skill_charge(self, dungeon, player, messages, target=None):
        # 예고 시점에 고정된 목표 지점으로 돌진 — 예고를 보고 비키면 피한다
        px, py = target if target else (player.x, player.y)
        for _ in range(2):
            dx, dy = px - self.x, py - self.y
            if abs(dx) + abs(dy) <= 1:
                break
            step_x = (1 if dx > 0 else -1) if abs(dx) >= abs(dy) else 0
            step_y = (1 if dy > 0 else -1) if abs(dy) > abs(dx) else 0
            nx, ny = self.x + step_x, self.y + step_y
            if (dungeon.is_walkable(nx, ny) and
                    not dungeon.get_enemy_at(nx, ny) and
                    (nx, ny) != (player.x, player.y)):
                ox, oy = self.x, self.y
                self.x, self.y = nx, ny
                self._slide_from(ox, oy)
        # 명중 판정은 실제 플레이어 위치 기준
        if abs(player.x - self.x) + abs(player.y - self.y) <= 1:
            if random.random() < player.total_evasion / 100:
                messages.append((t('boss_charge_ev', self.name), 'good'))
            else:
                dmg = roll_damage(self.attack, player.total_defense, 1.7)
                player.take_damage(dmg)
                messages.append((t('boss_charge_hit', self.name, dmg), 'bad'))
        else:
            messages.append((t('boss_charge_use', self.name), 'warn'))
        return {'skill': 'charge', 'ex': self.x, 'ey': self.y}

    def _skill_whirlwind(self, player, messages):
        dist = abs(player.x - self.x) + abs(player.y - self.y)
        if dist <= 3:
            if random.random() < player.total_evasion / 100:
                messages.append((t('boss_whirl_ev', self.name), 'good'))
            else:
                dmg = roll_damage(self.attack, player.total_defense, 1.3)
                player.take_damage(dmg)
                messages.append((t('boss_whirl_hit', self.name, dmg), 'bad'))
        else:
            messages.append((t('boss_whirl_use', self.name), 'warn'))
        return {'skill': 'whirlwind', 'ex': self.x, 'ey': self.y}

    def _skill_death_nova(self, player, messages):
        dist = abs(player.x - self.x) + abs(player.y - self.y)
        radius = 3 if self.first_guardian and self.tactical_ai else 5
        if dist <= radius:
            if random.random() < player.total_evasion / 100:
                messages.append((t('boss_nova_ev', self.name), 'good'))
            else:
                dmg = roll_damage(self.attack, player.total_defense,
                                  1.2 if self.tactical_ai and self._guardian_early else 1.4)
                player.take_damage(dmg)
                messages.append((t('boss_nova_hit', self.name, dmg), 'bad'))
        else:
            messages.append((t('boss_nova_use', self.name), 'warn'))
        return {'skill': 'death_nova', 'ex': self.x, 'ey': self.y}

    def _skill_summon_undead(self, messages):
        messages.append((t('boss_summon', self.name), 'warn'))
        return {'skill': 'summon_undead', 'ex': self.x, 'ey': self.y, 'spawn_key': 'skeleton'}

    def _skill_curse(self, player, messages):
        player.cursed_ms = (3000 if self._guardian_early else 4000) if self.tactical_ai and self.first_guardian else 8000
        messages.append((t('boss_curse', self.name), 'bad'))
        return {'skill': 'curse', 'ex': self.x, 'ey': self.y}

    def _skill_slow(self, player, messages):
        player.slowed_ms = (3500 if self._guardian_early else 4500) if self.tactical_ai and self.first_guardian else 7000
        messages.append((t('boss_slow', self.name), 'bad'))
        return {'skill': 'slow', 'ex': self.x, 'ey': self.y}

    def _skill_fear(self, player, messages):
        player.feared_ms = 6000
        messages.append((t('boss_fear', self.name), 'bad'))
        return {'skill': 'fear', 'ex': self.x, 'ey': self.y}

    # ------------------------------------------------------------------ #
    def _do_attack(self, player, messages):
        # 회피 판정
        if random.random() < player.total_evasion / 100:
            messages.append((t('enemy_evade', self.name), 'good'))
            return
        dmg = roll_damage(self.attack, player.total_defense)
        player.take_damage(dmg)
        messages.append((t('enemy_atk', self.name, dmg), 'bad'))
        # 흡혈 엘리트: 가한 피해의 50% 회복
        if self.elite == 'vampiric':
            self.heal(max(1, dmg // 2))

    def _move_toward(self, tx, ty, dungeon, player):
        dx, dy = tx - self.x, ty - self.y
        steps = []
        if abs(dx) >= abs(dy):
            if dx: steps.append((1 if dx > 0 else -1, 0))
            if dy: steps.append((0, 1 if dy > 0 else -1))
        else:
            if dy: steps.append((0, 1 if dy > 0 else -1))
            if dx: steps.append((1 if dx > 0 else -1, 0))
        self._try_steps(steps, dungeon, player)

    def _move_away(self, tx, ty, dungeon, player):
        """플레이어 반대 방향 우선 이동 (막히면 수직 방향으로 우회)."""
        dx, dy = self.x - tx, self.y - ty
        steps = []
        if abs(dx) >= abs(dy):
            steps.append(((1 if dx >= 0 else -1), 0))
            steps.append((0, (1 if dy >= 0 else -1)))
            steps.append((0, (-1 if dy >= 0 else 1)))
        else:
            steps.append((0, (1 if dy >= 0 else -1)))
            steps.append(((1 if dx >= 0 else -1), 0))
            steps.append(((-1 if dx >= 0 else 1), 0))
        self._try_steps(steps, dungeon, player)

    def _move_random(self, dungeon, player):
        dirs = [(0,1),(0,-1),(1,0),(-1,0)]
        random.shuffle(dirs)
        self._try_steps(dirs, dungeon, player)

    def _try_steps(self, steps, dungeon, player):
        for sdx, sdy in steps:
            nx, ny = self.x + sdx, self.y + sdy
            if (dungeon.is_walkable(nx, ny) and
                    not dungeon.get_enemy_at(nx, ny) and
                    (nx, ny) != (player.x, player.y)):
                ox, oy = self.x, self.y
                self.x, self.y = nx, ny
                self._slide_from(ox, oy)
                return True
        return False
