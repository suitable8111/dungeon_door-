"""Isolated real Game action regression for main-dungeon SP.
Run: python3 tools/test_combat_sp.py. Never accesses real saves or Steam.
Controlled arena, genuine input/attack/damage paths, not human playtest.
"""
import os, sys, pathlib, tempfile, random
from unittest.mock import patch
os.environ.update(DD_NO_BGM='1', DD_PREVIEW_OFFLINE='1',
                  SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
temp = tempfile.TemporaryDirectory(prefix='dd-combat-sp-')
os.environ['DD_PREVIEW_DATA_DIR'] = temp.name
import pygame
pygame.init()
from core.game import Game
from entities.enemy import Enemy
from map.dungeon import Dungeon
from map.tile import Tile
from data_loader import load_enemies

g = Game()
g._settings['tips'] = False
random.seed(462)

def arena(cl='warrior', sub=None, points=((6,5),)):
    g._new_game(cl, 'CombatSP', slot=1)
    g.state = 'playing'
    g.dungeon = Dungeon(16, 16)
    for y in range(1,15):
        for x in range(1,15):
            g.dungeon.tiles[y][x] = Tile.floor()
    g.player.x,g.player.y = (5,5)
    g.player.subclass = sub
    g._facing='right'
    g._atk_cd_timer=0
    g._stamina_delay_ms=900
    g._chain_step=0
    g._chain_window_ms=0
    g.player.stamina=0
    g.player.feared_ms=0
    enemy_data = dict(load_enemies()['rat'], key='rat', hp=1200, defense=0)
    for x,y in points:
        g.dungeon.enemies.append(Enemy(x,y,enemy_data))
    g.dungeon.update_visibility(5,5)
    return g.dungeon.enemies

def hit():
    g._atk_cd_timer=0
    g._process({'type':'attack'})

# Solo skill-link is one resource benefit per three confirmed actions, not targets.
for cl in ('warrior','archer','mage','axeman'):
    targets=arena(cl)
    g.player.level=5
    skill_id=g._equipped_skills['D']
    cost=g._skill_stamina_cost(skill_id)
    for i in range(3):
        hit()
        assert g._skill_link_hits==i+1, (cl,i,g._skill_link_hits)
    assert g._skill_link_ready(skill_id)
    assert abs(g._skill_stamina_cost(skill_id)-cost*.8)<1e-6, cl
    assert g._single_skill_status('D')['cost']==g._effective_stamina_cost(cost*.8)
    g.player.stamina=100
    before=g.player.stamina
    with patch.object(g, '_can_drive_cancel', return_value=False):
        assert g._use_skill('D'), cl
    assert abs(before-g.player.stamina-g._effective_stamina_cost(cost*.8))<1e-6, cl
    assert not g._skill_link_ready() and g._skill_link_hits==0
    print('PASS',cl,'three landed basics => one 20% reduced but paid D skill; HUD equals execution')
arena(points=())
hit()
assert g._skill_link_hits==0
g._advance_skill_link(True);g._advance_skill_link(False)
assert g._skill_link_hits==0
# Ranged piercing and melee dual-blade are one action; not per-target.
targets=arena('archer','crossbow_master',points=((6,5),(7,5),(8,5)))
hit()
assert g._skill_link_hits==1
targets=arena('warrior','dual_blade')
hit();assert g._skill_link_hits==1
# Failed skill (summon cap) preserves charge and SP.
arena('mage');g.player.level=5
for _ in range(3):g._advance_skill_link(True)
g.player.stamina=100;g._summons=[None]*4
before=g.player.stamina
assert not g._use_skill('D') and g._skill_link_ready() and g.player.stamina==before
g._summons=[]
# Defensive and plain mobility preserve charge and normal full SP debit.
base=g._skill_stamina_cost(g._equipped_skills['W'])
assert not g._skill_link_ready(g._equipped_skills['W'])
assert g._use_skill('W') and g._skill_link_ready()
assert abs(before-g.player.stamina-g._effective_stamina_cost(base))<1e-6
# No scope leak to survival/daily/co-op; reset after slot/floor flow.
for flag in ('_survival_active','_daily_active','_coop_dungeon','_burning_active'):
    setattr(g,flag,True);assert not g._skill_link_ready();setattr(g,flag,False)
g._reset_character_runtime();assert g._skill_link_hits==0 and g._skill_link_ms==0
print('PASS miss, multi-hit, failure refund, mobility, mode isolation and reset')
# New enemy roles: fixed tile, dodge and punishing recovery. Boss anchoring.
from test_enemy_tactics import enemy,arena as role_arena,Hero,tick
b=enemy('rock_golem',4,5); d=role_arena(b); hero=Hero()
b._attack_t=0;tick(b,d,hero)
assert b.role=='bruiser' and b.windup_ms>=820 and b.telegraph_tiles(d)==[(5,5)]
hero.y=6; hp=hero.hp;tick(b,d,hero,1000)
assert hero.hp==hp and b._role_recovery_ms==850
xy=(b.x,b.y);b._move_t=0;tick(b,d,hero,300)
assert (b.x,b.y)==xy and not b.role_attack_warning
tick(b,d,hero,550);assert b._role_recovery_ms==0
r=enemy('spear_skeleton',4,5);d=role_arena(r);hero=Hero(6,5)
r._attack_t=0;tick(r,d,hero);assert r.role=='ranged' and r.telegraph_tiles(d)==[(6,5)]
boss=enemy('dark_knight',2,5,boss_skills=['charge']);d=role_arena(boss);hero=Hero(5,5)
boss._skill_t=0;tick(boss,d,hero);assert boss.anchored
print('PASS bruiser fixed-tile dodge and 850ms recovery, additional ranged role, boss anchor')

# Guardian anchor applies even after melee finisher, and Vortex never insta-absorbs a tactical boss.
arena()
g.dungeon.enemies.clear()
boss=enemy('lich',6,5,hp=1000);boss.tactical_ai=True;boss.configure_first_guardian(3)
g.dungeon.enemies.append(boss)
g._finisher_impact(boss,1,0);assert (boss.x,boss.y)==(6,5)
g._vortex={'x':6,'y':5,'r':4,'absorbed':0}
before=boss.hp
g._vortex_tick()
assert 0<boss.hp<before and (boss.x,boss.y)==(6,5) and g._vortex['absorbed']==0
print('PASS guardian remains anchored; tactical boss Vortex does ordinary damage, not instant kill')


# Leap Smash costs the combined damage/mobility price, preserving ordinary dash
# and older modes. HUD, linked cost, failed spawn and actual debit agree.
arena('axeman');g.player.level=5;g.player.stamina=100
sid=g._equipped_skills['D']
assert sid=='leap_smash' and g._skill_stamina_cost(sid)==22
g._survival_active=True
assert g._skill_stamina_cost(sid)==15
g._survival_active=False
for _ in range(3):g._advance_skill_link(True)
assert abs(g._skill_stamina_cost(sid)-17.6)<1e-6
before=g.player.stamina
assert g._use_skill('D')
assert abs(before-g.player.stamina-g._effective_stamina_cost(17.6))<1e-6

arena('mage');g.player.level=5
for _ in range(3):g._advance_skill_link(True)
g.player.stamina=100
with patch.object(g.dungeon,'is_walkable',return_value=False):
    assert not g._use_skill('D')
    assert not g._summons and g.player.stamina==100 and g._skill_link_ready()
assert g._use_skill('D') and len(g._summons)==1
# Fear-missed magic bolt must not burn or refill SP.
targets=arena('mage')
g.player.feared_ms=1000
with patch('core.game.random.random',return_value=0.99):
    hit()
assert not targets[0].burn_ms and g.player.stamina==0
print('PASS combined Leap cost, legacy mode price, blocked summon refund and fear miss')


# A bounded early-role encounter teaches a new pattern without inflating the
# number of enemies, rewards, or normal attack damage. Verify generated maps.
from data_loader import load_items
from core.constants import MAP_WIDTH, MAP_HEIGHT
from map.generator import generate_dungeon, introduce_chapter_encounter
from collections import deque
from map.tile import TileType
for floor,key,min_hp in ((2,'archer_skeleton',12),(4,'shield_skeleton',14)):
    inserted=0
    for seed in range(20):
        random.seed(seed)
        dg,start=generate_dungeon(MAP_WIDTH,MAP_HEIGHT,floor,load_enemies(),load_items())
        old=list(dg.enemies)
        state=random.getstate()
        changed=introduce_chapter_encounter(dg,start,floor,load_enemies())
        assert random.getstate()==state
        assert len(dg.enemies)==len(old) and sum(e.xp_value for e in old)==sum(e.xp_value for e in dg.enemies)
        assert sum(e.gold_drop for e in old)==sum(e.gold_drop for e in dg.enemies)
        if not changed:
            continue
        inserted+=1
        diff=[(a,b) for a,b in zip(old,dg.enemies) if a is not b]
        assert len(diff)==1
        before,after=diff[0]
        assert after.key==key and (after.x,after.y)==(before.x,before.y)
        assert after.attack==before.attack and after.defense==before.defense
        assert after.max_hp==max(min_hp,before.max_hp) and not after.elite
        seen={start};q=deque([start])
        while q:
            x,y=q.popleft()
            for xy in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if xy not in seen and dg.is_walkable(*xy) and dg.tiles[xy[1]][xy[0]].tile_type not in (TileType.DOOR, TileType.SHOP):
                    seen.add(xy);q.append(xy)
        assert (after.x,after.y) in seen
        assert not introduce_chapter_encounter(dg,start,floor,load_enemies())
    print('PASS',floor,inserted,'of 20 generated seeds, exact count/reward/RNG preservation and reachable position')
    assert inserted>=18

# Verify actual Game call-site, not only helper. Ordinary fresh floor opts in;
# early mode gates exclude modes with different balance rules.
arena()
g.floor=2
with patch('core.game.introduce_chapter_encounter',return_value=True) as add:
    g._configure_chapter_encounter(g.dungeon,(5,5))
    assert add.call_count==1
    for flag in ('_is_test_mode','_daily_active','_burning_active','_survival_active','_coop_dungeon','_in_town','_pending_net'):
        setattr(g,flag,True)
        g._configure_chapter_encounter(g.dungeon,(5,5))
        assert add.call_count==1,flag
        setattr(g,flag,False)
    g.floor=5;g._configure_chapter_encounter(g.dungeon,(5,5))
    assert add.call_count==1
print('PASS solo mode gate, no B5 substitution')
