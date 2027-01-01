"""Exploratory first-ten-minutes test through the real entry point.
The in-process key driver sees only explored terrain and visible actors/items.
No stats, RNG rolls, AI, map layout or time are edited. Stops at completed B5 or
600 wall-clock seconds, whichever first. Records exact timing/decisions and PNGs.
Use with DD_PREVIEW_OFFLINE=1; default actual macOS cocoa display.
"""
import os, pathlib, sys, random, time, collections, tempfile, json
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
runid=time.strftime('%Y%m%d-%H%M%S')+'-seed'+str(int(os.environ.get('DD_QA_SEED','1043')))
out=root/'qa'/'ten-minute'/runid;out.mkdir(parents=True,exist_ok=True)
os.environ['DD_PREVIEW_DATA_DIR']=tempfile.mkdtemp(prefix='dd-chapter-long-')
os.environ['DD_PREVIEW_OFFLINE']='1';os.environ['DD_NO_BGM']='1'
os.environ['DD_PREVIEW_TITLE']='Dungeon Door — isolated QA'
if os.getenv('DD_QA_FIXED_STEP')=='1':
 os.environ.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
import pygame
from core.game import Game
from core import prologue
from core.skills import ALL_SKILL_DEFS
from map.tile import TileType,TRAP_TYPES
import main
random.seed(int(os.environ.get('DD_QA_SEED','1043')))
class Keys:
 def __init__(self,k):self.keys=k
 def __getitem__(self,k):return k in self.keys
DIRECTIONS=((1,0,pygame.K_RIGHT),(-1,0,pygame.K_LEFT),(0,1,pygame.K_DOWN),(0,-1,pygame.K_UP))
st={'stage':'menu','start':time.monotonic(),'last_input':0,'pressed':False,'marks':[],
    'floor':0,'floor_enter':0,'visits':collections.Counter(),'prev_pos':None,'kills':0,'floor_kills':0,
    'level':0,'death_count':0,'last_state':None,'pause_count':0,'last_reward':0,
    'last_poll':0,'actions':collections.Counter(),'frames':0,'finished':False,'why':'running',
    'snapshots':set(),'prologue_wave':0,'prologue_kills':0,'last_hp':None,'last_gold':None,'last_inventory':None,
    'last_activity':0,'last_visit_time':0,'last_explored':0, 'last_potion':0, 'last_boost':0,
    'timed_out':False,'skill_input_at':0,'last_blessing':0,'last_route':0,'state_enter':0,'last_hint':0}
base_handle=Game._handle_events;base_render=Game._render
# Opt-in fixed-step engine timing keeps headless exploratory runs fast and
# reproducible. No acceleration of in-game cooldowns relative to input decisions.
# This is virtual input, not human screen playback. Render menu, state/hint changes,
# and regular 4Hz samples (the actual renderer, not an invented HUD).
if os.getenv('DD_QA_FIXED_STEP')=='1':
 import types
 simulated_ms=0
 real_init=Game.__init__
 real_render=base_render
 class FixedClock:
  def tick(self,*_):
   global simulated_ms
   simulated_ms+=16
   return 16
 def fixed_init(g,*a,**kw):
  real_init(g,*a,**kw)
  g.clock=FixedClock()
  pygame.time.get_ticks=lambda:simulated_ms
 def sampled_render(g):
  sig=(g.state,g.floor,g._is_fading,g._echo_hint_ms>0)
  if simulated_ms>=st.get('next_render',0) or sig!=st.get('render_sig'):
   real_render(g)
   st['next_render']=simulated_ms+250
   st['render_sig']=sig
 Game.__init__=fixed_init
 base_render=sampled_render
 time=types.SimpleNamespace(monotonic=lambda:simulated_ms/1000)
 st['start']=0

# Optional combat resource telemetry; no combat timing or stats are modified.
if os.environ.get('DD_QA_SP_TRACE')=='1':
 st['sp_trace']=collections.Counter()
 def trace_method(name):
  original=getattr(Game,name)
  def traced(g,*args,**kw):
   in_main=(g.player is not None and g._prologue is None and g.state=='playing')
   if not in_main:return original(g,*args,**kw)
   before=g.player.stamina; hp_before=g.player.hp
   result=original(g,*args,**kw)
   after=g.player.stamina
   if name=='_recover_basic_sp':
    if args and args[0]:st['sp_trace']['basic_hit_count']+=1
    if result>0:
     st['sp_trace']['basic_refill_count']+=1
     st['sp_trace']['basic_sp_gained']+=round(result,2)
    if args and args[0] and args[1:] == (True,):st['sp_trace']['finisher_hits']+=1
    if args and args[0] and kw.get('finisher'):st['sp_trace']['finisher_hits']+=1
   elif result:
    st['sp_trace'][name+'_count']+=1
    st['sp_trace'][name+'_net_sp_spent']+=round(before-after,2)
    if before>after:mark(g,'sp_exchange',action=name,before=round(before,2),
                         after=round(after,2),hp_before=hp_before)
   return result
  setattr(Game,name,traced)
 for fn in ('_recover_basic_sp','_use_skill','_cmd_backstep','_cmd_lunge'):
  trace_method(fn)
def elapsed():return round(time.monotonic()-st['start'],2)
def mark(g,event,**extra):
 p=g.player
 d={'t':elapsed(),'event':event,'floor':getattr(g,'floor',None),'state':g.state}
 if p:
  d.update(level=p.level,hp=p.hp,max_hp=p.max_hp,sp=round(p.stamina,1),gold=p.gold,
           kills=getattr(g,'_run_kills',0),attack=p.total_attack,defense=p.total_defense,
           pos=[p.x,p.y],inventory=[(x.key,x.count) for x in p.inventory])
 d.update(extra);st['marks'].append(d);print(json.dumps(d,ensure_ascii=False),flush=True)
 (out/'events.jsonl').open('a').write(json.dumps(d,ensure_ascii=False)+'\n')
def snap(g,name):
 if name in st['snapshots']:return
 st['snapshots'].add(name);pygame.image.save(g.screen,str(out/(name+'.png')))
def post(key):pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=key,unicode=''))
def click(rect):pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=rect.center))
def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def path_tree(g,known=True,allow_enemy=False,allow_hazard=False):
 """Known walkable map only, BFS around occupants. Door is terminal."""
 d=g.dungeon;p=(g.player.x,g.player.y);q=collections.deque([p]);seen={p:(None,0)}
 while q:
  cur=q.popleft();first,n=seen[cur]
  if d.tiles[cur[1]][cur[0]].tile_type==TileType.DOOR and cur!=p:continue
  for dx,dy,k in DIRECTIONS:
   to=(cur[0]+dx,cur[1]+dy)
   if to in seen or not d.in_bounds(*to):continue
   tile=d.tiles[to[1]][to[0]]
   if known and not tile.explored:continue
   if tile.tile_type in (TileType.SHOP,TileType.BURNING_DOOR,TileType.ALTAR,TileType.LOCKED_DOOR):continue
   if not allow_hazard and tile.tile_type in TRAP_TYPES:continue
   if to==getattr(d,'town_portal_pos',None):continue
   if not d.is_walkable(*to) and tile.tile_type != TileType.DOOR:continue
   enemy=d.get_enemy_at(*to)
   seen[to]=(first or k,n+1)
   if enemy and not allow_enemy:continue
   q.append(to)
 return seen
def path_to(g,target,known=True,allow_hazard=False):
 tree=path_tree(g,known=known,allow_hazard=allow_hazard)
 return tree.get(target,(None,0))[0]
def skill_available(g,slot,cost):
 sid=g._equipped_skills.get(slot)
 return sid and g.player.level>=ALL_SKILL_DEFS[sid]['level_req'] and g.player.stamina>=cost
def memory_fight(g):
 p=(g.player.x,g.player.y);m=g._prologue
 live=[e for e in g.dungeon.enemies if e.is_alive()]
 if m.door:
  k=path_to(g,prologue.DOOR,known=False);return {k} if k else set()
 if not live:return set()
 e=min(live,key=lambda e:dist(p,(e.x,e.y)))
 nearby=sum(dist(p,(x.x,x.y))<=2 for x in live)
 if nearby>=3 and g.player.stamina>=30:return {pygame.K_a}
 if nearby>=4 and g.player.stamina>=35 and g._ult_active is None and g.skills.ready('R'):return {pygame.K_r}
 k=path_to(g,(e.x,e.y),known=False)
 return {k} if k else set()
def visible_enemies(g):
 d=g.dungeon
 return [e for e in d.enemies if e.is_alive() and not e.is_prop and not e.flee and d.tiles[e.y][e.x].visible]
def act_fight(g,enemy,near):
 p=g.player;pos=(p.x,p.y);tar=(enemy.x,enemy.y);distance=dist(pos,tar)
 # Optional first guardian real-player input policy: react only to the
 # currently visible danger tiles, not hidden positions or future attacks.
 if os.environ.get('DD_QA_GUARDIAN_DODGE')=='1':
  boss=next((e for e in visible_enemies(g) if e.is_boss and e._pending_skill),None)
  if boss:
   danger=set(boss.telegraph_tiles(g.dungeon))
   if pos in danger:
    tree=path_tree(g,allow_hazard=False)
    safe=[(n,xy,key) for xy,(key,n) in tree.items() if key is not None
          and xy not in danger and g.dungeon.tiles[xy[1]][xy[0]].visible
          and not g.dungeon.get_enemy_at(*xy)]
    if safe:
     n,xy,key=min(safe)
     mark(g,'boss_dodge_input',pattern=boss._pending_skill['skill'],target=xy,steps=n)
     return {key}
 # Real cooldowns and SP. Use A for AoE, D for nearby facing or first bump.
 # Once, use a real backstep input against a nearer threat when facing it.
 if (os.environ.get('DD_QA_SP_TRACE')=='1' and not st.get('backstep_tried')
     and distance==1 and p.stamina>=20 and g._atk_cd_timer<=0):
  face=g._DIRS.get(g._facing)
  if face==(enemy.x-p.x,enemy.y-p.y):
   bx,by=p.x-face[0],p.y-face[1]
   if g.dungeon.is_walkable(bx,by) and not g.dungeon.get_enemy_at(bx,by):
    for x,y,k in DIRECTIONS:
     if (x,y)==(-face[0],-face[1]):
      st['backstep_tried']=True
      return {k,pygame.K_SPACE}
 # Use the real SPACE chain to recharge when resources run low; also try
 # at least three basic inputs early, rather than using only skills.
 if os.environ.get('DD_QA_SP_TRACE')=='1' and distance==1:
  face=g._DIRS.get(g._facing)
  if face==(enemy.x-p.x,enemy.y-p.y) and (p.stamina<45 or g._chain_step>0
                                          or st.get('combo_inputs',0)<3):
   if g._atk_cd_timer<=0:
    st['combo_inputs']=st.get('combo_inputs',0)+1
    return {pygame.K_SPACE}
   return set()
 if distance<=2 and len(near)>=2 and skill_available(g,'A',26):
  return {pygame.K_a}
 if distance==1 and skill_available(g,'D',28) and g._DIRS.get(g._facing)==(enemy.x-p.x,enemy.y-p.y):
  return {pygame.K_d}
 # Adjacent bumps are real player inputs even on temporarily blocked tile.
 if distance==1:
  for dx,dy,key in DIRECTIONS:
   if (dx,dy)==(enemy.x-p.x,enemy.y-p.y):return {key}
 k=path_to(g,tar,allow_hazard=True)
 if k:return {k}
 return set()
def campaign(g,now):
 p=g.player;d=g.dungeon;pos=(p.x,p.y)
 if p.hp<=p.max_hp*0.48 and now-st['last_potion']>0.65:
  cons=g._consumables()
  for i,item in enumerate(cons[:5]):
   if item is not None and item.effect=='heal':
    st['last_potion']=now;mark(g,'potion',key=item.key);return {pygame.K_1+i}
 if p.hp<=p.max_hp*0.60 and skill_available(g,'S',24) and now-st['last_boost']>1.5:
  st['last_boost']=now;return {pygame.K_s}
 visible=visible_enemies(g)
 near=[e for e in visible if dist(pos,(e.x,e.y))<=3]
 if near:
  for e in sorted(near,key=lambda e:dist(pos,(e.x,e.y))):
   action=act_fight(g,e,near)
   if action:return action
   # Empty action at melee distance can be intentional cooldown waiting.
   if dist(pos,(e.x,e.y))==1:return set()
  # An enemy visible through an impassable/door tile is not reachable by
  # the current path tree. Resume ordinary exploration instead of idling.

 # A new player may ask the on-screen H guide after wandering for 16s.
 # Only consume the visible next-step cue; no hidden target coordinates used.
 if (getattr(g,'_echo_hint_ms',0)>0 and getattr(g,'_echo_hint_path',())):
  nx,ny=g._echo_hint_path[0]
  dx,dy=nx-p.x,ny-p.y
  if d.in_bounds(nx,ny) and d.tiles[ny][nx].tile_type==TileType.SHIFT_WALL and d.tiles[ny][nx].blocked:
   return set()
  for x,y,k in DIRECTIONS:
   if (x,y)==(dx,dy):return {k}
 if (not getattr(p,'chapter_blessing_pending',False) and now-max(st['last_reward'],st['floor_enter'])>16
     and now-st['last_hint']>12 and getattr(g,'_echo_hint_ms',0)<=0):
  post(pygame.K_h);st['last_hint']=now;mark(g,'echo_guidance_requested');return set()
 # Move onto visible loot before leaving. Avoid intentional high-risk detours.
 tree=path_tree(g)
 if not tree:tree=path_tree(g,allow_hazard=True)
 candidates=[(tree[(i.x,i.y)][1],i) for i in d.items if d.tiles[i.y][i.x].visible and (i.x,i.y) in tree
             and tree[(i.x,i.y)][1]<=5 and i.key not in ('return_scroll',)]
 if candidates:
  _,it=min(candidates,key=lambda a:a[0]);k=tree[(it.x,it.y)][0]
  if k:return {k}
 door=d.stairs_pos
 # Door known + unlocked: proceed after at least one/two real kills.
 need=1 if g.floor==1 else 2
 if door and d.tiles[door[1]][door[0]].explored and not g._door_locked     and (st['floor_kills']>=need or p.hp<=p.max_hp*0.45 or g.floor==5):
  k=tree.get(door,(None,0))[0]
  if k:return {k}
 if visible:
  reachable=[e for e in visible if (e.x,e.y) in tree]
  reachable.sort(key=lambda e:(not e.is_boss,tree[(e.x,e.y)][1]))
  if reachable:
   k=tree[(reachable[0].x,reachable[0].y)][0]
   if k:return {k}
 # Discover nearest novel known tile; a frontier is explored walkable next to fog.
 # Tie-break by visit count, then distance. Avoid pathological oscillation.
 def choose_frontier(tr):
  opts=[]
  for xy,(key,n) in tr.items():
   if key is None or d.tiles[xy[1]][xy[0]].tile_type==TileType.DOOR:continue
   if d.get_enemy_at(*xy):continue
   x,y=xy
   frontier=any(d.in_bounds(x+dx,y+dy) and not d.tiles[y+dy][x+dx].explored
               for dx,dy,_ in DIRECTIONS)
   if frontier:
    opts.append((st['visits'][xy]*12+n, n, xy,key))
  if opts:return min(opts)[3]
  new=[(st['visits'][xy],n,xy,key) for xy,(key,n) in tr.items()
       if key is not None and d.tiles[xy[1]][xy[0]].tile_type!=TileType.DOOR and not d.get_enemy_at(*xy)]
  return min(new)[3] if new else None
 k=choose_frontier(tree)
 if k is None or st['visits'][pos]>8:
  k=choose_frontier(path_tree(g,allow_hazard=True))
 if k:return {k}
 # No known reachable frontier: try unknown adjacent tile only (not omniscient routing).
 for dx,dy,k in DIRECTIONS:
  x,y=pos[0]+dx,pos[1]+dy
  if d.in_bounds(x,y) and not d.tiles[y][x].explored:return {k}
 return set()
def handle(g,dt):
 now=time.monotonic();keys=set();stage=st['stage'];old_hint=st['last_hint']
 if (os.environ.get('DD_QA_ROLE_TRACE')=='1' and st.get('boss_defeated_at') and g.floor==5
       and now-st['boss_defeated_at']>90):
  st['why']='B5 exit not reached after 90s of normal input';mark(g,'stop',reason=st['why'])
  snap(g,'b5-exit-stalled');pygame.event.post(pygame.event.Event(pygame.QUIT))
 elif now-st['start']>=600:
  st['why']='600-second '+('virtual clock' if os.getenv('DD_QA_FIXED_STEP')=='1' else 'wall-clock')+' target';st['timed_out']=True
  mark(g,'stop',reason=st['why']);pygame.event.post(pygame.event.Event(pygame.QUIT))
 elif stage=='menu' and g.state=='menu' and g._menu_buttons:
  r=next(r for r,a in g._menu_buttons if a=='slot:1');click(r);st['stage']='create'
 elif stage=='create' and g.state=='char_create':post(pygame.K_RETURN);st['stage']='memory'
 elif g.state=='prologue_loss' and g._prologue.loss_ms>=1800:
  mark(g,'memory_loss',memory_kills=g._prologue.kills,memory_seconds=round(g._prologue.elapsed/1000,2))
  post(pygame.K_RETURN);st['stage']='campaign'
 elif g._prologue and g._prologue.warmup and g.state=='playing':post(pygame.K_RETURN)
 elif g.state=='memory_reward' and not g._is_fading:
  if not st.get('reward_observed'):
   st['reward_observed']=now;mark(g,'memory_reward_screen',ranks=g._memory_reward)
  elif now-st['reward_observed']>=2.5:post(pygame.K_RETURN)
 elif g.state=='chapter_intro':post(pygame.K_RETURN)
 elif g.state=='chapter_blessing':
  if now-st['last_blessing']>3 and now-st['state_enter']>=float(os.environ.get('DD_QA_READ_SECONDS','2')):
   # choose attack for early damage, freeze screen long enough to read on first choice
   mark(g,'blessing_choice',choice='courage');click(g._draft_card_rects()[0]);st['last_blessing']=now
 elif g.state=='chapter_route':
  if now-st['last_route']>3 and now-st['state_enter']>=float(os.environ.get('DD_QA_READ_SECONDS','2')):
   hp=g.player.hp/g.player.max_hp
   if hp<0.72:idx=2
   elif g.floor in (1,3) and g.player.hp>g._chapter_route_cost()+8:idx=1
   else:idx=0
   label=('trial','treasure','sanctuary')[idx];mark(g,'route_choice',choice=label)
   click(g._draft_card_rects()[idx]);st['last_route']=now
 elif g.state=='dead':
  st['death_count']+=1;st['why']='death (stop: first-run novice experience)';mark(g,'death')
  pygame.event.post(pygame.event.Event(pygame.QUIT))
 elif g.state in ('shop','inventory','equipment','paused','journal','dialog','gate_choice'):
  # avoid unnecessary side interactions during first chapter.
  if now-st['last_input']>0.7:keys={pygame.K_ESCAPE};st['last_input']=now
 elif g.state=='playing':
  if not g._prologue and g.floor>=6 and not g._is_fading:
   st['why']='B5 guardian and exit cleared';st['finished']=True;st['stop_floor']=g.floor;mark(g,'stop',reason=st['why'])
   pygame.event.post(pygame.event.Event(pygame.QUIT))
  elif not st['pressed'] and now-st['last_input']>=(0.14 if g._prologue else float(os.environ.get('DD_QA_INPUT_DELAY','0.30'))):
   keys=memory_fight(g) if g._prologue else campaign(g,now)
   st['pressed']=True;st['last_input']=now
   for k in keys:st['actions'][pygame.key.name(k)]+=1
  else:st['pressed']=False
 real=pygame.key.get_pressed;pygame.key.get_pressed=lambda:Keys(keys)
 try:base_handle(g,dt)
 finally:pygame.key.get_pressed=real
 if os.environ.get('DD_QA_ROLE_TRACE')=='1' and st['last_hint']!=old_hint:
  st['echo_result_pending']=True
def trace_visible_roles(g):
 if os.environ.get('DD_QA_ROLE_TRACE')!='1' or g._is_fading:return
 seen=st.setdefault('roles_seen',set()); warnings=st.setdefault('warnings_seen',set())
 active=[]
 for e in visible_enemies(g):
  if not e.tactical_ai:continue
  key=(g.floor,e.key,e.role)
  if key not in seen:
   seen.add(key);mark(g,'role_encounter',enemy=e.key,role=e.role,enemy_pos=[e.x,e.y])
   snap(g,'role-'+e.role)
  if e.phase_two and not st.get('phase_two_seen'):
   st['phase_two_seen']=True;mark(g,'boss_phase_two',enemy=e.key,boss_hp=e.hp)
   snap(g,'boss-phase-two')
  if e._pending_skill or e.role_attack_warning or e.support_casting:
   warn=(g.floor,id(e),e._pending_skill['skill'] if e._pending_skill else
         'support' if e.support_casting else 'role_attack')
   active.append(warn)
   if warn not in warnings:
    warnings.add(warn);mark(g,'role_warning',enemy=e.key,role=e.role,
         pattern=warn[2],tiles=e.telegraph_tiles(g.dungeon))
    snap(g,'role-warning-'+warn[2])
 warnings.intersection_update(active)
def render(g):
 base_render(g);st['frames']+=1
 if not g.player:return
 now=time.monotonic();p=g.player
 if g._prologue:
  if st['prologue_wave']!=g._prologue.wave:
   st['prologue_wave']=g._prologue.wave;mark(g,'memory_wave',wave=st['prologue_wave'])
   snap(g,f'memory-wave-{st["prologue_wave"]}')
  st['prologue_kills']=g._prologue.kills
  if g.state=='prologue_loss':snap(g,'memory-loss')
  return
 if st['stage']!='campaign':return
 trace_visible_roles(g)
 if st.pop('echo_result_pending',False):
  # Read after base_render: draw_echo() computes its path on this frame.
  # Diagnostic coordinates never influence the input planner.
  path=getattr(g,'_echo_hint_path',())
  door=g.dungeon.stairs_pos;portal=getattr(g.dungeon,'town_portal_pos',None)
  mark(g,'echo_guidance_result',path_length=len(path),
       portal=portal,door=door,door_explored=bool(door and g.dungeon.tiles[door[1]][door[0]].explored))
  if not path:snap(g,f'b{g.floor}-echo-empty')
 if g.floor!=st['floor'] and not g._is_fading:
  st['floor']=g.floor;st['floor_enter']=now;st['floor_kills']=0;st['visits'].clear()
  st['prev_pos']=None;st['last_explored']=0;mark(g,'floor_enter')
  snap(g,f'b{g.floor}-entry')
 if (p.x,p.y)!=st['prev_pos']:
  st['visits'][(p.x,p.y)]+=1;st['prev_pos']=(p.x,p.y)
 if g._run_kills!=st['kills']:
  delta=g._run_kills-st['kills'];st['kills']=g._run_kills;st['floor_kills']+=max(0,delta)
  mark(g,'kill',delta=delta,floor_kills=st['floor_kills'],since_reward=round(now-st['last_reward'],2) if st['last_reward'] else None)
  st['last_reward']=now
  if st['floor_kills']==1:snap(g,f'b{g.floor}-first-kill')
 if p.level!=st['level']:
  st['level']=p.level;mark(g,'level');snap(g,f'level-{p.level}')
 if g.state!=st['last_state']:
  st['last_state']=g.state;st['state_enter']=now;mark(g,'state_change')
  if g.state in ('chapter_blessing','chapter_route','memory_reward'):snap(g,f'b{g.floor}-{g.state}')
 # Snapshot when boss is first visible, then at defeat and final power recovered.
 if g.floor==5 and g.dungeon.boss:
  boss=g.dungeon.boss
  if g.dungeon.tiles[boss.y][boss.x].visible:
   if 'boss-visible' not in st['snapshots']:mark(g,'boss_visible',boss_hp=boss.hp);snap(g,'boss-visible')
  if not boss.is_alive() and 'boss-defeated' not in st['snapshots']:
   st['boss_defeated_at']=now
   mark(g,'boss_defeated',portal=getattr(g.dungeon,'town_portal_pos',None),
        door=g.dungeon.stairs_pos)
   snap(g,'boss-defeated')
 if getattr(p,'memory_reclaimed',False) and 'power-reclaimed' not in st['snapshots']:
  mark(g,'power_reclaimed');snap(g,'power-reclaimed')
 if getattr(g,'_echo_hint_ms',0)>0 and getattr(g,'_echo_hint_path',()) and f'b{g.floor}-echo-guide' not in st['snapshots']:
  snap(g,f'b{g.floor}-echo-guide')
 if now-st['last_poll']>=15:
  st['last_poll']=now
  explored=sum(t.explored for row in g.dungeon.tiles for t in row) if g.dungeon else 0
  mark(g,'progress',explored=explored,visible_enemies=len(visible_enemies(g)),floor_kills=st['floor_kills'])
Game._handle_events=handle;Game._render=render
try:
 main.main()
except SystemExit:
 pass
except KeyboardInterrupt:
 st['why']='Manually stopped for QA investigation'
finally:
 report={'stop_reason':st['why'],'time':elapsed(),'last_floor':st.get('stop_floor',st['floor']),'level':st['level'],'kills':st['kills'],
         'memory_kills':st['prologue_kills'],'deaths':st['death_count'],'actions':dict(st['actions']),
         'frames':st['frames'],'events':len(st['marks']),'screenshots':sorted(st['snapshots']),
         'completed':st['finished'],'output':str(out),'timing':'fixed-step virtual input' if os.getenv('DD_QA_FIXED_STEP')=='1' else 'wall-clock virtual input'}
 if 'sp_trace' in st:report['sp_trace']=dict(st['sp_trace'])
 (out/'summary.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
 print('SUMMARY',json.dumps(report,ensure_ascii=False),flush=True)
