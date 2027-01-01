"""Deterministic tactical enemy candidate checks.

Synthetic fixtures isolate each rule; actual Game input/renderer and separate
tools/qa_chapter_10min.py exercise generated campaign maps. No real user save.
"""
import os
import pathlib
import random
import sys
import tempfile
from unittest.mock import patch

root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
os.environ['DD_PREVIEW_OFFLINE'] = '1'
os.environ['DD_NO_BGM'] = '1'
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
_profile = tempfile.TemporaryDirectory(prefix='dd-enemy-role-')
os.environ['DD_PREVIEW_DATA_DIR'] = _profile.name

import pygame
from core.game import Game
from data_loader import load_enemies
from entities.enemy import Enemy
from map.dungeon import Dungeon
from map.tile import Tile

DATA = load_enemies()


class Hero:
    total_defense = 0
    total_evasion = 0
    def __init__(self, x=5, y=5):
        self.x, self.y = x, y
        self.hp = 10000
        self.cursed_ms = self.feared_ms = self.slowed_ms = 0

    def take_damage(self, amount):
        self.hp -= amount


def arena(*enemies):
    d = Dungeon(11, 11)
    for y in range(1, 10):
        for x in range(1, 10):
            d.tiles[y][x] = Tile.floor()
    d.enemies.extend(enemies)
    return d


def enemy(key, x, y, **overrides):
    return Enemy(x, y, dict(DATA[key], key=key, **overrides))


def tick(e, d, hero, dt=16, *, active=True, facing=(1, 0), messages=None):
    return e.update(dt, d, hero, [] if messages is None else messages,
                    tactical=active, target_facing=facing)


def check_guard():
    a = enemy('shield_skeleton', 4, 5)
    d, hero = arena(a), Hero()
    a._attack_t = 9999
    tick(a, d, hero)
    assert a.guard_facing == (1, 0)
    assert a.guard_damage(20, 5, 5) == 9
    assert a.guard_damage(20, 4, 6) == 20
    assert a.guard_damage(20, 3, 5) == 20
    assert a.guard_damage(20, 5, 6) == 20
    assert a.guard_flash_ms > 0
    a._attack_t = 0
    tick(a, d, hero)
    assert a.guard_facing is None and a.telegraph_tiles(d) == [(5, 5)]
    tick(a, d, hero, dt=1000)
    assert a.guard_facing is None and a._guard_open_ms == 720
    assert a.guard_damage(20, 5, 5) == 20
    tick(a, d, hero, 720)
    assert a.guard_facing == (1, 0)
    tick(a, d, hero, active=False)
    assert a.guard_facing is None and a.guard_damage(20, 5, 5) == 20
    print('PASS shield frontal 55% basic reduction; side/rear, windup/recovery, disabled paths deal full damage.')


def check_flank():
    for seed in range(12):
        random.seed(seed)
        a = enemy('bat', 8, 5)
        d, hero = arena(a), Hero()
        for _ in range(9):
            a._move_t = 0
            tick(a, d, hero, facing=(1,0))
            if abs(a.x-hero.x) + abs(a.y-hero.y) == 1:
                break
        assert (a.x, a.y) in ((5, 4), (5, 6)), (seed,a.x,a.y)
    a = enemy('shadow_stalker', 8, 5)
    d, hero = arena(a), Hero()
    d.tiles[4][5] = d.tiles[6][5] = Tile.wall()
    for _ in range(6):
        a._move_t = 0
        tick(a, d, hero)
        if (a.x,a.y) == (6,5): break
    assert (a.x,a.y) == (6,5), (a.x,a.y)
    print('PASS 12 seeded flank routes to hero side; blocked sides fall back to direct approach.')


def check_ranged():
    a = enemy('archer_skeleton', 4, 5)
    hero, d = Hero(), arena(a)
    a._move_t = 0
    a._attack_t = 1200
    tick(a, d, hero)
    assert a._distance(hero.x,hero.y) == 2
    a._move_t = 0
    tick(a, d, hero)
    assert a._distance(hero.x,hero.y) == 2, 'no infinite retreat spam'
    a._attack_t = 0
    tick(a, d, hero)
    assert a.windup_ms >= 560 and a.telegraph_tiles(d) == [(5,5)]
    start_hp = hero.hp
    hero.y += 1
    tick(a, d, hero, 1000)
    assert hero.hp == start_hp, 'locked-tile shot should miss'
    a._attack_t = 0
    tick(a, d, hero)
    assert a.telegraph_tiles(d) == [(5,6)]
    tick(a, d, hero, 1000)
    assert hero.hp < start_hp
    # Old mode still tracks within the original range, with no tactical tile.
    a._attack_t = 0
    tick(a,d,hero,active=False)
    assert a.windup_ms == a._windup_total and a.telegraph_tiles(d) == []
    before=hero.hp;hero.y -= 1
    tick(a,d,hero,1000,active=False)
    assert hero.hp < before
    print('PASS ranged keeps distance once, locks visible target tile; escape avoids, stationary target hit; legacy mode unchanged.')


def check_support():
    support = enemy('bone_wizard', 4, 5)
    ally = enemy('blade_skeleton', 5, 4, hp=100)
    ally.hp=30
    d, hero = arena(support,ally),Hero(6,5)
    support._support_cd_ms=0
    tick(support,d,hero)
    assert support.support_casting and support.telegraph_tiles(d)==[(5,4)]
    assert ally.hp==30
    support.take_damage(1)
    tick(support,d,hero,1100)
    assert ally.hp==30 and not support.support_casting
    support.staggered_ms=0
    for _ in range(2):
        support._support_cd_ms=0
        tick(support,d,hero)
        assert support.support_casting
        result=tick(support,d,hero,900)
        assert result['skill']=='support_heal'
    assert ally.hp==58 and support._support_charges==0
    support._support_cd_ms=0
    tick(support,d,hero)
    assert not support.support_casting
    print('PASS support spell warns for 900 ms, interruptible; two 14%-HP heals maximum, no healing boss/support.')


def check_boss():
    # Fixed charge target: telegraphed path and actual collision agree.
    a=enemy('dark_knight',2,5,boss_skills=['charge'])
    d,hero=arena(a),Hero(5,5)
    a._skill_t=0
    tick(a,d,hero)
    assert a.telegraph_tiles(d)==[(3,5),(4,5),(5,5)]
    hero.x,hero.y=4,6
    before=hero.hp
    tick(a,d,hero,1000)
    assert (a.x,a.y)==(4,5) and hero.hp==before
    # Enter a warned tile instead and take the hit even though charge stops.
    a=enemy('dark_knight',2,5,boss_skills=['charge'])
    d,hero=arena(a),Hero(5,5)
    a._skill_t=0;tick(a,d,hero)
    hero.x=3
    before=hero.hp;tick(a,d,hero,1000)
    assert hero.hp<before and (a.x,a.y)==(2,5)
    # New obstacle prevents movement, no hit beyond an obstructed route.
    a=enemy('dark_knight',2,5,boss_skills=['charge'])
    d,hero=arena(a),Hero(5,5)
    a._skill_t=0;tick(a,d,hero);d.tiles[5][3]=Tile.wall()
    before=hero.hp;tick(a,d,hero,1000);assert hero.hp==before
    # HP phase, cooldown and tell are stable under repeated basic hitstun.
    a=enemy('lich',3,5,boss_skills=['fear','curse','slow'])
    d,hero=arena(a),Hero(5,5)
    a.hp=a.max_hp//2
    a._skill_t=1100
    messages=[]
    for _ in range(12):
        a.take_damage(1)
        tick(a,d,hero,100,messages=messages)
        if a._pending_skill: break
    assert a.phase_two and a._pending_skill and a._pending_skill['ms']==850
    assert a._skill_t>=3600 and a.telegraph_tiles(d)==[(5,5)]
    first=a._pending_skill['skill']
    hero.y=6
    tick(a,d,hero,1000)
    assert not any((hero.feared_ms,hero.cursed_ms,hero.slowed_ms))
    a._skill_t=0
    assert a._role_recovery_ms==800
    tick(a,d,hero,100,messages=messages)
    assert a._pending_skill is None and a._role_recovery_ms==700
    tick(a,d,hero,700,messages=messages)
    assert a._pending_skill is None
    tick(a,d,hero,100,messages=messages)
    assert a._pending_skill and a._pending_skill['skill']!=first
    assert sum('phase two' in text for text,_ in messages)==1
    print('PASS fixed charge danger matches damage, block respected, phase threshold warns once, no repeated debuff or perma-stagger.')


def check_game():
    pygame.init()
    try:
        random.seed(42)
        g=Game()
        g._new_game('warrior','Role-QA',slot=1,play_prologue=False)
        g.floor=11
        g.state='playing'
        g._opening_wait_action=False;g._opening_grace_ms=0;g._respawn_max=0
        # Controlled local room in actual generated dungeon; use production AI,
        # attack, skill and renderer. Save/profile are disposable.
        p=g.player;p.x=p.y=10
        for y in range(7,14):
            for x in range(7,14):
                g.dungeon.tiles[y][x]=Tile.floor()
        shield=enemy('shield_skeleton',11,10,hp=1000)
        shield._attack_t=10000
        g.dungeon.enemies=[shield]
        g._facing='right'
        g.dungeon.update_visibility(10,10)
        g.camera.center_on(10,10)
        def shot(name):
            if os.environ.get('DD_TACTIC_QA_CAPTURE') == '1':
                out=root/'qa';out.mkdir(exist_ok=True)
                pygame.image.save(g.screen,str(out/f'enemy-role-{name}.png'))
        g._update_enemies(16)
        assert shield.tactical_ai and shield.guard_facing==(-1,0)
        g._render()
        shot('shield')
        with patch('core.game.roll_damage',return_value=20),patch('core.game.random.random',return_value=0.5):
            before=shield.hp
            g._player_attack(shield)
            assert before-shield.hp==9
        with patch('core.game.roll_damage',return_value=20),patch('core.game.random.random',return_value=0.0):
            before=shield.hp
            g._player_attack(shield)
            assert before-shield.hp==18
        with patch('core.game.roll_damage',return_value=20),patch('core.game.random.random',return_value=0.5):
            before=shield.hp
            g._exec_flash_dash('W') # production skill calls _player_attack(...,guardable=False)
            assert before-shield.hp==20
        g._render()
        if hasattr(g, '_recover_basic_sp'):
            # Cross-feature assertion: guarded partial damage still counts as a
            # successful free basic hit; paid skill bypass does not farm SP.
            g.animator=type(g.animator)();g.messages.clear()
            g._chain_step=0;g._chain_window_ms=0;g._atk_cd_timer=0
            g._atk_phase=0;g._cancel_bonus_ms=0;g.player.drive=0;g.player.stamina=0
            shield._guard_open_ms=0;shield.windup_ms=0;shield._guard_facing=(-1,0)
            shield.tactical_ai=True
            with patch('core.game.roll_damage',return_value=20),patch('core.game.random.random',return_value=0.5):
                before=shield.hp
                g._process({'type':'attack'})
                assert before-shield.hp==9 and 0<g.player.stamina<=10
            popups={a.text:a.offset_y for a in g.animator._anims if hasattr(a,'offset_y')}
            assert popups['GUARD!']<0 and popups['+10 SP']>0
            g._render();shot('guard-basic-sp')
            g._atk_cd_timer=0;g._atk_phase=0;g.player.drive=0;g.player.stamina=100
            g.player.level=5 # W is unlocked at Lv.5; exercise genuine skill gate.
            with patch('core.game.roll_damage',return_value=20),patch('core.game.random.random',return_value=0.5):
                before=shield.hp
                g._process({'type':'skill','skill':'W'})
                assert before-shield.hp==20 and g.player.stamina<100
            print('PASS integrated shield: guardable free basic hit restores bounded SP, paid W skill bypasses guard without refund.')
        # Actual AI opt-in gate; verify representative non-main modes retain old behavior.
        for flag in ('_coop_dungeon','_daily_active','_burning_active','_survival_active','_in_town'):
            old=getattr(g,flag)
            setattr(g,flag,True)
            g._update_enemies(16)
            assert not shield.tactical_ai and shield.guard_facing is None, flag
            setattr(g,flag,old)
        g._update_enemies(16)
        assert shield.tactical_ai
        print('PASS actual Game startup, shield rendering, normal/critical guard, named skill bypass, mode gate.')
        # Production renderer: amber targeted attack, green support target, red
        # boss threat tile + phase banner. Separate controlled fixtures.
        g.animator=type(g.animator)();g.messages.clear()
        archer=enemy('archer_skeleton',12,10)
        g.dungeon.enemies=[archer];archer._attack_t=0
        g._update_enemies(16);assert archer.role_attack_warning
        g._render();shot('ranged-warning')
        g.animator=type(g.animator)();g.messages.clear()
        mage=enemy('bone_wizard',12,9)
        ally=enemy('blade_skeleton',11,9,hp=200);ally.hp=50
        mage._support_cd_ms=0
        g.dungeon.enemies=[mage,ally]
        g._update_enemies(16);assert mage.support_casting
        g._render();shot('support-warning')
        g.animator=type(g.animator)();g.messages.clear()
        boss=enemy('dark_knight',12,10,boss_skills=['charge'])
        boss.hp=boss.max_hp//2;boss._skill_t=0
        g.dungeon.enemies=[boss]
        g._update_enemies(16);assert boss.phase_two and boss._pending_skill
        g._render();shot('boss-phase')
        print('PASS actual Game renderer of role threat overlays and boss phase banner.')
        # Existing survival and daily entry path, not just flag injection.
        for daily in (None, 123456):
            g._begin_survival_run('warrior','Role-QA',persist=False,daily_seed=daily)
            assert g._survival_active
            g._update_enemies(16);g._render()
            assert not any(e.tactical_ai for e in g.dungeon.enemies)
        print('PASS real survival/daily initialization and render; tactical AI disabled.')
    finally:
        pygame.quit()


if __name__ == '__main__':
    random.seed(20261228)
    check_guard()
    check_flank()
    check_ranged()
    check_support()
    check_boss()
    check_game()
    _profile.cleanup()
    print('ENEMY TACTICS PASS')
