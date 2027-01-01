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

for cl in ('warrior','archer','mage','axeman'):
    targets=arena(cl)
    before=targets[0].hp
    hit()
    assert targets[0].hp < before, cl
    assert g.player.stamina == 10 and g._stamina_delay_ms == 900, cl
    g._render()
    assert g._atk_cd_timer > 0
    g._process({'type':'attack'})
    assert g.player.stamina == 10, (cl,'cooldown bypass')
    print(f'PASS {cl}: empty-SP basic hit +10; immediate repeated input blocked')
arena()
for i, expected in enumerate((10,20,36)):
    hit()
    assert g.player.stamina == expected, i
assert g._chain_step == 0
print('PASS melee three-hit chain: +10/+10/+16, returns to step 1')
arena(points=())
g.player.stamina=24
hit()
assert g.player.stamina==24 and g._stamina_delay_ms==900
print('PASS whiff: free, no SP reward, delay unchanged')
arena()
g.player.feared_ms=500
with patch('core.game.random.random',return_value=.99):
    hit()
assert g.player.stamina == 0
print('PASS fear miss: no reward')
arena()
g.dungeon.enemies[0].is_prop=True
hit()
assert g.player.stamina==0
print('PASS nonliving props: no basic-hit reward')
for cl, sub, points in (
    ('warrior','dual_blade',((6,5),)),
    ('warrior','magic_swordsman',((6,5),)),
    ('archer','twin_bow',((6,5),)),
    ('archer','crossbow_master',((6,5),(7,5))),
    ('mage','battle_mage',((6,5),(5,6),(6,6))),
    ('axeman',None,((6,5),(5,6),(6,6))),
):
    targets=arena(cl, sub, points)
    if cl=='axeman': g._ragnarok_ms=1000
    hit()
    assert g.player.stamina==10, (cl,sub,g.player.stamina)
    print(f'PASS {cl}/{sub or "Ragnarok"}: multi-hit action capped at +10')
arena()
g.player.stamina=96
hit()
assert g.player.stamina == 100
print('PASS max SP cap')
arena()
g.player.attack_speed=100
assert g.player.atk_cooldown_ms==100
hit()
assert g.player.stamina==2
print('PASS max attack speed: refill scales with cadence (+2, not +10)')

arena()
g.player.level=5
g.player.stamina=60
g.player.drive=2
# Cost-based dash hits target; no basic-hit refund (nonlethal fixture), cancel preserves combo.
hit()
assert g.player.stamina==70
before=g.player.stamina
g._process({'type':'skill','skill':'W'})
assert g.player.stamina < before and g._cancel_bonus_ms > 0 and g._atk_cd_timer == 0
print(f'PASS skill spends SP ({before:.1f}->{g.player.stamina:.1f}); drive cancel')
arena()
g.player.stamina=50
with patch.object(g,'_held_move_dir',return_value=(-1,0)):
    hit()
assert g.player.stamina < 50
print(f'PASS backstep consumes SP ({50}->{g.player.stamina:.1f})')
arena()
g.player.stamina=0
with patch.object(g,'_held_move_dir',return_value=(-1,0)):
    hit()
assert g.player.x==5 and g.player.stamina==0
print('PASS unaffordable dodge cannot move; still able to use basic afterward')
hit()
assert g.player.stamina==10
arena()
g.player.stamina=15
g._survival_active=True
legacy_cost=10*g._SURVIVAL_SP_MUL*(1-g.player.total_sp_reduce)
hit()
assert abs(g.player.stamina-(15-legacy_cost)) < 1e-5
print('PASS endless survival legacy SP cost preserved')
g._survival_active=False
arena()
g.player.level=5
g._infinite_sp_ms=500
g.player.stamina=35
with patch.object(g,'_exec_flash_dash',return_value=False):
    assert not g._use_skill('W')
assert g.player.stamina==35
print('PASS failed skill refunds only actual debit; no free-SP exploit')
arena()
g.player.level=5
g.player.stamina=50
g._stamina_delay_ms=200
with patch.object(g,'_exec_flash_dash',return_value=False):
    assert not g._use_skill('W')
assert abs(g.player.stamina-50)<1e-5 and g._stamina_delay_ms==200
print('PASS failed skill restores original recovery delay')
arena('mage','speed_mage',points=())
g.player.level=5
g.player.stamina=50
expected=38*0.35*(1-g.player.total_sp_reduce)
g._process({'type':'skill','skill':'W'})
assert g.player.x>5 and abs(g.player.stamina-(50-expected))<1e-5
arena('mage','speed_mage',points=())
g.player.level=5
g.player.stamina=3
g._process({'type':'skill','skill':'W'})
assert g.player.x==5 and g.player.stamina==3
arena('mage','speed_mage',points=())
g.player.level=5
g.player.stamina=50
g._survival_active=True
expected=38*0.005*g._SURVIVAL_SP_MUL*(1-g.player.total_sp_reduce)
g._process({'type':'skill','skill':'W'})
assert g.player.x>5 and abs(g.player.stamina-(50-expected))<1e-5
print('PASS speed mage discounted paid main blink, insufficient SP blocks, survival legacy rate')
g._survival_active=False

# Authored Lv99 prologue keeps its original basic costs/frame recharge policy.
g._new_game('warrior','PrologueSP',slot=1,play_prologue=True)
assert g._prologue and g._legacy_sp_policy()
g.player.stamina=100
before=g.player.stamina
assert g._pay_basic_attack(10)
assert abs(g.player.stamina-(before-10*(1-g.player.total_sp_reduce)))<1e-5
assert g._recover_basic_sp(True)==0
g._combo_count=7
before=g.player.stamina
g._bump_kill_combo()
assert abs(g.player.stamina-min(g.player.stamina_max,before+8))<1e-5
from core import prologue
prologue.abort(g)
print('PASS prologue legacy basic cost, zero basic refill and combo bonus')

# Real daily and survival entry keep original resource policy.
daily_game=Game()
daily_game._launch_daily()
assert daily_game._daily_active and daily_game._survival_active
daily_game._render()
daily_game.player.stamina=50
cost=10*daily_game._SURVIVAL_SP_MUL*(1-daily_game.player.total_sp_reduce)
assert daily_game._pay_basic_attack(10)
assert abs(daily_game.player.stamina-(50-cost))<1e-5
assert daily_game._recover_basic_sp(True)==0
print('PASS daily challenge entry/render: old SP policy')

# Real co-op loopback client attack: local hit prediction, host owns HP.
from net_coop_combat_smoke import make_pair, pump, eid
host, client, h, c = make_pair(4,4)
ce = next(e for e in client.dungeon.enemies if not e.is_prop and e.is_alive())
he = eid(host,ce.net_id)
for dx,dy,face in ((1,0,'left'),(-1,0,'right'),(0,1,'up'),(0,-1,'down')):
    xy=(ce.x+dx,ce.y+dy)
    if client.dungeon.is_walkable(*xy) and not client.dungeon.get_enemy_at(*xy):
        client.player.x,client.player.y=xy
        client._facing=face
        break
else:
    raise AssertionError('No adjacent client attack tile')
before=he.hp
client.player.stamina=0
client._atk_cd_timer=0
client._process({'type':'attack'})
assert ce.hp==before, 'client modified host-authoritative HP'
assert client.player.stamina==10*min(1,client.player.atk_cooldown_ms/500),client.player.stamina
pump(client,host)
assert not he.is_alive() or he.hp<before
h.close(); c.close()
print('PASS co-op real client input: local cadence-scaled refill prediction and host damage application')
pygame.quit()
temp.cleanup()
print('ALL COMBAT SP REGRESSIONS PASS')
