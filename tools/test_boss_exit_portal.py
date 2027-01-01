"""Boss exit/portal regression on synthetic corridors and real generated maps."""
import os, sys, pathlib, tempfile, random
os.environ.update(DD_NO_BGM='1', DD_PREVIEW_OFFLINE='1',
                  SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
temp=tempfile.TemporaryDirectory(prefix='dd-boss-exit-')
os.environ['DD_PREVIEW_DATA_DIR']=temp.name
import pygame
pygame.init()
from core.game import Game
from core.prologue import echo_path
from core import save_load
from map.dungeon import Dungeon
from map.tile import Tile, TileType
from entities.enemy import Enemy
from map.generator import generate_dungeon
from data_loader import load_enemies, load_items
from unittest.mock import patch
E,I=load_enemies(),load_items()
g=Game()
g._settings['tips']=False

def prepare():
    g._new_game('warrior','BossExitQA',slot=1)
    g.state='playing';g.floor=5
    g.player.chapter_blessing_pending=False
    g._chapter_blessing_pending=False
    g.player.memory_journey=True
    g.player.memory_reclaimed=False

def corridor(branch=False, coop=False, disconnected=False):
    prepare()
    g._coop_dungeon=coop
    g.dungeon=Dungeon(15,15)
    for x in range(5,8):
        g.dungeon.tiles[5][x]=Tile.floor()
    if branch:g.dungeon.tiles[6][5]=Tile.floor()
    if disconnected:
        # Simulate a boss moved to a disconnected tile: the player must still
        # get an exit from their connected region.
        g.dungeon.tiles[9][9]=Tile.floor()
    g.player.x,g.player.y=5,5
    g.dungeon.town_portal_pos=(6,5)  # existing scroll portal blocks old route
    bx,by=(9,9) if disconnected else (7,5)
    boss=Enemy(bx,by,dict(E['rat'],key='rat',hp=1,is_boss=True))
    boss.take_damage(1)
    g.dungeon.boss=boss;g.dungeon.is_boss_floor=True
    g._check_boss_cleared()
    return g.dungeon.stairs_pos, g.dungeon.town_portal_pos

def check_route():
    d=g.dungeon
    start=(g.player.x,g.player.y); exit_pos=d.stairs_pos
    assert exit_pos is not None
    assert d.tiles[exit_pos[1]][exit_pos[0]].tile_type==TileType.DOOR
    path,_=echo_path(g)
    assert path and path[-1]==exit_pos, (start,exit_pos,d.town_portal_pos,path)
    portal=d.town_portal_pos
    if portal is not None:
        assert portal != exit_pos
        assert portal not in path
        assert d.tiles[portal[1]][portal[0]].tile_type==TileType.FLOOR
        assert portal in g._boss_escape_tiles(start,portal), ('portal unreachable',portal)
        baseline=g._boss_escape_tiles(start,exit_pos)
        if start!=portal:
            assert baseline-{portal} <= g._boss_escape_tiles(start,exit_pos,portal)
        else:
            assert any(baseline-{start} <= g._boss_escape_tiles(n,exit_pos,start)
                       for n in ((start[0]+1,start[1]),(start[0]-1,start[1]),
                                 (start[0],start[1]+1),(start[0],start[1]-1))
                       if d.is_walkable(*n) and n!=exit_pos)
    return path

exit_pos,portal=corridor()
assert exit_pos==(7,4) and portal==(5,5), (exit_pos,portal)
path=check_route()
# Exercise actual movement through a formerly trapped corridor, then actual
# B5 floor reward/descent (not mocked). A start-tile portal does not trigger
# until stepped onto.
for xy in path:
    dx,dy=xy[0]-g.player.x,xy[1]-g.player.y
    g._process({'type':'move','dx':dx,'dy':dy})
assert g.floor==6 and g.player.memory_reclaimed
for _ in range(150):
    if not g._is_fading:break
    g._update_fade(16)
assert not g._in_town and g.floor==6 and g.player.memory_reclaimed
g._do_autosave()
assert save_load.load_game(1)['player']['memory_reclaimed']
print('PASS exact blocked corridor: safe start portal, genuine B5 exit → B6, memory reward + save')

exit_pos,portal=corridor(branch=True)
assert exit_pos==(7,4) and portal==(5,6)
check_route()
with patch.object(g,'_start_fade') as fade:
    g._process({'type':'move','dx':0,'dy':1})
    fade.assert_called_once_with(g._enter_town)
print('PASS side-branch portal retained and actually triggers town travel')

# No valid portal position: the start is a trap and remaining floor is a
# one-tile chokepoint. Safety takes precedence over automatic town reward.
prepare()
g.dungeon=Dungeon(15,15)
g.dungeon.tiles[5][5]=Tile(TileType.SPIKE_TRAP,blocked=False,block_sight=False)
for x in (6,7):g.dungeon.tiles[5][x]=Tile.floor()
g.player.x,g.player.y=5,5
g.dungeon.town_portal_pos=(6,5)
boss=Enemy(7,5,dict(E['rat'],key='rat',hp=1,is_boss=True))
boss.take_damage(1);g.dungeon.boss=boss;g.dungeon.is_boss_floor=True
g._check_boss_cleared()
assert g.dungeon.town_portal_pos is None
check_route()
print('PASS impossible safe portal: old obstructing portal cleared, exit remains available')


exit_pos,portal=corridor(disconnected=True)
check_route()
assert g._boss_escape_tiles((5,5),exit_pos)
print('PASS disconnected moved boss: exit moved to reachable corridor')

exit_pos,portal=corridor(coop=True)
assert portal==(6,5), 'co-op legacy placement unexpectedly changed'
print('PASS co-op placement unchanged')

# Seeded generated boss maps: approaches from spawn, boss-adjacent or moved
# corridor boss. Geography and alive enemy state come from actual generator.
prepare()
count=0;portal_count=0
for floor in (5,10,25):
    for seed in range(60):
        random.seed(920000+floor*100+seed)
        d,start=generate_dungeon(80,60,floor,E,I)
        g.dungeon=d;g.floor=floor
        g.player.x,g.player.y=start
        boss=d.boss
        assert boss and boss.is_alive()
        if seed%3==1:
            adjacent=[xy for xy in ((boss.x+1,boss.y),(boss.x-1,boss.y),
                                   (boss.x,boss.y+1),(boss.x,boss.y-1))
                      if d.is_walkable(*xy) and not d.get_enemy_at(*xy)]
            if adjacent:g.player.x,g.player.y=adjacent[0]
        elif seed%3==2:
            # Simulate boss chase toward player: move it to a seeded corridor
            # position in the actual connected walkable region.
            reachable=g._boss_escape_tiles(start)
            opts=sorted(xy for xy in reachable if xy!=start and
                        d.tiles[xy[1]][xy[0]].tile_type==TileType.FLOOR
                        and not d.get_enemy_at(*xy))
            if opts:
                boss.x,boss.y=opts[random.randrange(len(opts))]
        boss.take_damage(boss.hp)
        g._check_boss_cleared()
        check_route()
        portal_count+=d.town_portal_pos is not None
        count+=1
    print(f'PASS B{floor}: 60 generated seed/approach fixtures, door reachable and portal nonblocking')
assert count==180 and portal_count==180
print(f'ALL {count} GENERATED PORTALS RETAINED AND EXIT REACHABLE')
pygame.quit()
temp.cleanup()
