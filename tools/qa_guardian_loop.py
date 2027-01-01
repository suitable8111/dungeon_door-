"""Exploratory fixed-step Game.run, actual input handler. Not direct UI or human timing.
No stat/loot/HP changes: realistic boss-entry fixture, original generated map/adds.
Fixed 16ms simulated game clock, render suppressed, decision cadence >=180ms.
"""
import collections, json, os, pathlib, random, sys, tempfile
root=pathlib.Path(os.getenv('DD_QA_ROOT',str(pathlib.Path(__file__).resolve().parents[1])));sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
profile=tempfile.TemporaryDirectory(prefix='dd-guardian-loop-');os.environ['DD_PREVIEW_DATA_DIR']=profile.name
import pygame
from core.game import Game
from entities.player import Player
from map.tile import TileType,TRAP_TYPES
pygame.init()
class Stop(Exception):pass
class Keys:
 def __init__(self,k=()):self.keys=k
 def __getitem__(self,k):return k in self.keys
dirs=((1,0,pygame.K_RIGHT),(-1,0,pygame.K_LEFT),(0,1,pygame.K_DOWN),(0,-1,pygame.K_UP))
def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def run(cl,lv,seed):
 random.seed(seed);g=Game();g.start_test_mode(5,char_class=cl,balance_level=lv,boss_start=True)
 g._settings['tips']=False
 p=g.player;b=g.dungeon.boss;d=g.dungeon
 ref=Player(0,0,char_class=cl)
 while ref.level<lv:ref._level_up()
 assert (p.level,p.max_hp,p.attack,p.defense)==(ref.level,ref.max_hp,ref.attack,ref.defense)
 if os.getenv('DD_QA_STARTER_POTS')=='1':
  # Standard new-character carryover ceiling, not earned gear or extra healing.
  g._give_inventory_item('health_potion',count=3)
  g._give_inventory_item('return_scroll',count=5)
 initial_hp=b.max_hp; start=(p.x,p.y); starting_inventory=[(x.key,x.count) for x in p.inventory]
 # Ensure real visibility is updated after fixture relocation; no map reveal-all.
 d.update_visibility(p.x,p.y)
 now=0; next_at=0; held=Keys();counts=collections.Counter();prior=(p.hp,b.hp);phase=None;pending=None;warn_time=0;damage=0;last_visible_pos=None
 old_ticks=pygame.time.get_ticks;old_pressed=pygame.key.get_pressed
 class Clock:
  def tick(self,*_):
   nonlocal now
   now+=16;return 16
 g.clock=Clock()
 def tree():
  pos=(p.x,p.y);q=collections.deque([pos]);seen={pos:(0,None)}
  while q:
   xy=q.popleft();n,first=seen[xy]
   if n>=12:continue
   for dx,dy,key in dirs:
    dst=(xy[0]+dx,xy[1]+dy)
    if dst in seen or not d.in_bounds(*dst):continue
    tile=d.tiles[dst[1]][dst[0]]
    if not tile.explored or not d.is_walkable(*dst) or tile.tile_type in TRAP_TYPES or tile.tile_type==TileType.DOOR:continue
    if d.get_enemy_at(*dst):continue
    seen[dst]=(n+1,first or key);q.append(dst)
  return seen
 def decide():
  nonlocal warn_time
  pos=(p.x,p.y); foes=[e for e in d.enemies if e.is_alive() and not e.is_prop and not e.flee and d.tiles[e.y][e.x].visible]
  if p.hp<=p.max_hp*.60 and p.quick_slots()[0]:
   counts['potion_inputs']+=1;return {pygame.K_1}
  # Read visible warnings only; policy waits one 200ms decision interval after new special.
  danger=set()
  for e in foes:
   if not e.support_casting: danger.update(e.telegraph_tiles(d))
  if pos in danger and now>=warn_time+int(os.getenv('DD_QA_DODGE_REACTION_MS','200')):
   safe=[(n,-dist(xy,(b.x,b.y)),xy,key) for xy,(n,key) in tree().items() if key and xy not in danger]
   if safe:
    counts['dodge_inputs']+=1;return {min(safe)[3]}
  if not foes:return set()
  # Clear nearby adds; boss otherwise. Ranged characters remain aligned and attack at range.
  tgt=min(foes,key=lambda e:(e.is_boss,dist(pos,(e.x,e.y))))
  tar=(tgt.x,tgt.y);distance=dist(pos,tar);fx,fy=g._DIRS[g._facing];aligned=(fx*(tar[0]-pos[0])+fy*(tar[1]-pos[1])==distance)
  ranged=cl in ('archer','mage')
  if os.getenv('DD_QA_CLASS_AWARE')=='1':
   # A mage's default D is a stationary summon; don't cast into full cap.
   # Flame Pool reaches the facing lane between 1 and 3 tiles, not arbitrarily.
   # Avoid spending on overlapping zones or summoning every decision tick.
   if cl=='mage' and aligned and distance<=3 and g._single_skill_status('A')['state']=='ready' and p.stamina>=40:
    if not any(abs(tar[0]-z['x'])<=z['r'] and abs(tar[1]-z['y'])<=z['r'] for z in g._dot_zones):
     counts['pool_inputs']+=1;return {pygame.K_a}
   if cl=='mage' and distance<=4 and p.stamina>=45 and len(g._summons)<2 and g._single_skill_status('D')['state']=='ready':
    counts['summon_inputs']+=1;return {pygame.K_d}
   if cl=='mage' and p.hp<=p.max_hp*.75 and p.stamina>=40 and getattr(p,'heal_def_ms',0)<=0 and g._single_skill_status('S')['state']=='ready':
    counts['heal_inputs']+=1;return {pygame.K_s}
  if aligned and (distance<=1 or ranged and distance<=6) and g._atk_cd_timer<=0:
   # Use offensive D on melee and ranged when within 3; conserve SP for dash if low.
   if not (os.getenv('DD_QA_CLASS_AWARE')=='1' and cl=='mage') and distance<=2 and g._single_skill_status('D')['state']=='ready' and p.stamina>=45 and counts['basic_inputs']>=2 and counts['basic_inputs']%3==2:
    counts['skill_inputs']+=1;return {pygame.K_d}
   counts['basic_inputs']+=1;return {pygame.K_SPACE}
  if distance==1 and g._atk_cd_timer<=0:
   for dx,dy,k in dirs:
    if (pos[0]+dx,pos[1]+dy)==tar:
     counts['bump_inputs']+=1;return {k}
  if g._atk_cd_timer>0 and (distance==1 or ranged and aligned and distance<=6):return set()
  # Walk to adjacent tile, or an aligned ranged LOS tile.
  options=[]
  for xy,(n,k) in tree().items():
   if not k:continue
   if xy in danger:continue
   if dist(xy,tar)==1 or (ranged and (xy[0]==tar[0] or xy[1]==tar[1]) and 2<=dist(xy,tar)<=6 and d._has_los(*xy,*tar)):
    options.append((n,-dist(xy,tar) if ranged else 0,xy,k))
  if options:
   counts['move_inputs']+=1;return {min(options)[3]}
  return set()
 def render():
  nonlocal held,next_at,phase,pending,warn_time,prior,damage,last_visible_pos
  if last_visible_pos!=(p.x,p.y):
   d.update_visibility(p.x,p.y);last_visible_pos=(p.x,p.y)
  if b._pending_skill is not pending:
   if b._pending_skill:
    warn_time=now;counts['special_warnings']+=1
   elif pending:counts['special_resolved']+=1
   pending=b._pending_skill
  if b.phase_two and phase is None:phase=now
  if p.hp<prior[0]:damage+=prior[0]-p.hp;counts['damage_events']+=1
  prior=(p.hp,b.hp)
  if not b.is_alive() or p.hp<=0 or g.state=='dead' or now>=120000:raise Stop()
  if held.keys:held=Keys();return
  if now>=next_at:
   held=Keys(decide());next_at=now+int(os.getenv('DD_QA_DECISION_MS','192'))
 pygame.time.get_ticks=lambda:now
 pygame.key.get_pressed=lambda:held
 g._render=render
 try:g.run()
 except Stop:pass
 finally:pygame.time.get_ticks=old_ticks;pygame.key.get_pressed=old_pressed
 return dict(cls=cl,level=lv,seed=seed,start_hp=ref.max_hp,start_attack=ref.attack,start_defense=ref.defense,start_inventory=starting_inventory,spawn=start,boss_max_hp=initial_hp,boss_hp=b.hp,player_hp=p.hp,player_max_hp=p.max_hp,sim_seconds=round(now/1000,2),phase2_seconds=None if phase is None else round(phase/1000,2),status='clear' if not b.is_alive() else 'dead' if p.hp<=0 or g.state=='dead' else 'timeout',damage=damage,actions=dict(counts),final_level=p.level,final_inventory=[(x.key,x.count) for x in p.inventory],decision_ms=int(os.getenv('DD_QA_DECISION_MS','192')),dodge_reaction_ms=int(os.getenv('DD_QA_DODGE_REACTION_MS','200')))
if __name__=='__main__':
 seed=int(os.getenv('DD_QA_SEED','1043'));classes=sys.argv[1:] or ['warrior','archer','mage','axeman']
 for cl in classes:
  for lv in map(int,os.getenv('DD_QA_LEVELS','3,5,7').split(',')):
   print(json.dumps(run(cl,lv,seed),ensure_ascii=False),flush=True)
 pygame.quit()
