"""Offline randomized route-guide checks: no map mutation, reachable target."""
import random,sys,pathlib
from types import SimpleNamespace as NS
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from map.generator import generate_dungeon
from map.tile import TileType
from data_loader import load_enemies,load_items
from core.prologue import echo_path
E,I=load_enemies(),load_items()
for floor in range(1,6):
 for seed in range(60):
  random.seed(6000+floor*100+seed)
  d,pos=generate_dungeon(80,60,floor,E,I)
  d.update_visibility(*pos)
  snapshot=lambda:tuple((tile.visible,tile.explored,tile.blocked,tile.tile_type) for row in d.tiles for tile in row)
  before=snapshot()
  g=NS(dungeon=d,player=NS(x=pos[0],y=pos[1]),_door_locked=False,_gate=None)
  path,name=echo_path(g)
  target=(d.boss.x,d.boss.y) if d.boss and d.boss.is_alive() else d.stairs_pos
  assert path and path[-1]==target,(floor,seed,target,path)
  assert before==snapshot(),(floor,seed,'guide mutated visibility')
  for a,b in zip((pos,)+path,path):
   assert abs(a[0]-b[0])+abs(a[1]-b[1])==1
   assert d.is_walkable(*b) or d.tiles[b[1]][b[0]].tile_type==TileType.SHIFT_WALL or b==target
  if floor<5:
   choices=[e for e in d.enemies if e.is_alive() and not e.is_prop]
   if choices:
    enemy=choices[0];enemy.is_bounty=True
    g._door_locked=True;g._gate={'type':'bounty'}
    path,_=echo_path(g)
    assert path and path[-1]==(enemy.x,enemy.y),(floor,seed,'bounty')
    assert before==snapshot()
 print(f'PASS B{floor}: 60 seeds, objective-connected steps; unchanged visibility and tiles')
