"""Reproduce sustained one-monster/one-skill resource loop versus v3.5.0.

DD_QA_SOURCE_ROOT=/path/to/original python3 tools/test_combat_sp_curve.py
python3 tools/test_combat_sp_curve.py

Controlled encounter fixture using genuine Game._process skill/basic paths;
no real save access or wall-clock recharge, XP, or simulated hit results.
"""
import os, sys, pathlib, tempfile, random, json
root = pathlib.Path(os.environ.get('DD_QA_SOURCE_ROOT', str(pathlib.Path(__file__).resolve().parents[1])))
sys.path.insert(0,str(root))
os.environ.update(DD_NO_BGM='1', DD_PREVIEW_OFFLINE='1',
                  SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
temp=tempfile.TemporaryDirectory(prefix='dd-sp-curve-')
os.environ['DD_PREVIEW_DATA_DIR']=temp.name
import pygame
pygame.init()
from core.game import Game
from entities.enemy import Enemy
from map.dungeon import Dungeon
from map.tile import Tile
from data_loader import load_enemies
random.seed(458)
g=Game()
g._settings['tips']=False
def arena(survival=False):
    g._new_game('warrior','Curve',slot=1)
    g.state='playing'
    g.player.chapter_blessing_pending=False
    g._chapter_blessing_pending=False
    g.dungeon=Dungeon(16,16)
    for y in range(1,15):
        for x in range(1,15):
            g.dungeon.tiles[y][x]=Tile.floor()
    g.player.x,g.player.y=5,5
    g._facing='right'
    g.player.level=5
    g.player.stamina=100
    g.player.xp_next=10**9
    g._survival_active=survival

def target(hp=1, elite=None, boss=False, prop=False):
    data=dict(load_enemies()['rat'], hp=hp, key='rat', xp=0, gold_drop=0)
    e=Enemy(6,5,data)
    e.elite=elite
    e.is_boss=boss
    e.is_prop=prop
    g.dungeon.enemies=[e]
    return e

def do_skill():
    g._process({'type':'skill','skill':'D'})

def do_basic():
    g._atk_cd_timer=0
    g._process({'type':'attack'})

def skill_only(survival=False):
    arena(survival)
    trace=[round(g.player.stamina,2)]
    failed=None
    for i in range(1,13):
        e=target()
        do_skill()
        trace.append(round(g.player.stamina,2))
        if e.is_alive():
            failed=i
            break
    return trace,failed

main_trace,main_fail=skill_only()
surv_trace,surv_fail=skill_only(True)
print('SKILL_ONLY_MAIN',json.dumps(main_trace),'first_failure',main_fail)
print('SKILL_ONLY_SURV',json.dumps(surv_trace),'first_failure',surv_fail)
arena()
g.player.stamina=0
g.player.drive=0
e=target(hp=5000)
g._chain_step=0
g._chain_window_ms=0
basic_trace=[0]
for _ in range(3):
    do_basic()
    basic_trace.append(round(g.player.stamina,2))
# Finisher can knock it off-tile; fixture places same surviving enemy back for skill.
e.x,e.y=6,5
before=g.player.stamina
do_skill()
after=g.player.stamina
print('BASIC_AT_ZERO',json.dumps(basic_trace),'skill_after',round(after,2),'skill_cost',round(before-after,2))
if hasattr(g,'_recover_basic_sp'):
    assert main_fail and main_fail <= 9 and min(main_trace)<22
    assert surv_fail is None
    assert all(y>x for x,y in zip(basic_trace,basic_trace[1:]))
    assert after < before and e.is_alive()
    # First-kill category payouts independently (no chain, XP or basic reward).
    for elite,boss,prop,expected in ((None,False,False,5),('swift',False,False,15),
                                     (None,True,False,100),(None,False,True,0)):
        arena()
        g.player.stamina=0
        g._combo_count=3 if prop else 0
        e=target(elite=elite,boss=boss,prop=prop)
        # Keep actual prop path, but no floor/stairs fixture needed for regular/boss.
        if boss:
            # Boss floor progression is outside this SP test.
            # Probe actual kill handler but allow its normal route to execute with map.
            g.dungeon.is_boss_floor=True
            g.dungeon.boss=e
        e.take_damage(100)
        g._on_enemy_killed(e)
        assert g.player.stamina==expected, (elite,boss,prop,g.player.stamina)
    print('PASS main category payouts 5/15/100%; props do not refill even in chain')
pygame.quit()
temp.cleanup()
