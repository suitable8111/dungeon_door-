"""Real window and main.main() loop with an in-process repeatable QA keyboard.

No OS events are synthesized. The driver supplies keys to the game's InputHandler,
uses the real menu clicks/raw confirmation events, waits real cooldowns and enemy
AI, and captures the actual display surface. No enemy teleport, stat overrides,
infinite HP or mock damage. It can run headless only when requested separately.
"""
import os, pathlib, sys, random, time, collections, subprocess, shutil, tempfile
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
out=root/'qa'/'screenshots'; out.mkdir(parents=True,exist_ok=True)
data=pathlib.Path(tempfile.mkdtemp(prefix='gui-data-',dir=root/'qa'))
os.environ['DD_PREVIEW_DATA_DIR']=str(data)
os.environ['DD_PREVIEW_OFFLINE']='1'
os.environ['DD_NO_BGM']='1'
import pygame
from core.game import Game
from core import prologue
import main
random.seed(1043)
class Keys:
    def __init__(self,down): self.down=down
    def __getitem__(self,key): return key in self.down
driver={'step':'menu','frames':0,'wave':0,'release':False,'last_action':0,'last_capture':0,
        'start':time.monotonic(),'saved':set(),'video':None,'last_video':0,
        'attack':0,'skills':0,'pauses':0,'class':'warrior'}
orig_handle=Game._handle_events
orig_render=Game._render
def post(key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=key,unicode=''))
def capture(g,name):
    if name not in driver['saved']:
        pygame.image.save(g.screen,str(out/(name+'.png')))
        driver['saved'].add(name)
        print('CAPTURE',name, 'elapsed',round(time.monotonic()-driver['start'],1),flush=True)
def towards(g,target):
    start=(g.player.x,g.player.y)
    if target==start:return None
    q=collections.deque([(start,None)])
    seen={start}
    while q:
        (x,y),first=q.popleft()
        for dx,dy,k in ((1,0,pygame.K_RIGHT),(-1,0,pygame.K_LEFT),(0,1,pygame.K_DOWN),(0,-1,pygame.K_UP)):
            a=(x+dx,y+dy)
            if a in seen or not g.dungeon.in_bounds(*a):continue
            step=first or k
            if a==target:return step
            if g.dungeon.is_walkable(*a) and not g.dungeon.get_enemy_at(*a):
                seen.add(a);q.append((a,step))
    return None
def fight(g,memory):
    p=g.player
    live=[e for e in g.dungeon.enemies if e.is_alive() and not e.is_prop and not e.flee]
    if not live:return set()
    e=min(live,key=lambda e:abs(e.x-p.x)+abs(e.y-p.y))
    dist=abs(e.x-p.x)+abs(e.y-p.y)
    nearby=sum(abs(a.x-p.x)+abs(a.y-p.y)<=3 for a in live)
    # Use actual W/A/S/D moves when useful, otherwise bump attack in real direction.
    if memory and nearby>=3 and g.skills.ready('A') and p.stamina>=30:
        driver['skills']+=1;return {pygame.K_a}
    if memory and nearby>=4 and g.skills.ready('D') and p.stamina>=35:
        driver['skills']+=1;return {pygame.K_d}
    if memory and nearby>=4 and g.skills.ready('R') and p.stamina>=45 and g._ult_active is None:
        driver['skills']+=1;return {pygame.K_r}
    if dist<=1:
        driver['attack']+=1
        k=towards(g,(e.x,e.y));return {k} if k else {pygame.K_SPACE}
    step=towards(g,(e.x,e.y))
    return {step} if step else set()
def handle(g,dt):
    st=driver['step']; now=time.monotonic(); keys=set()
    # Real game update at 60 fps. Only act every ~0.14s (key-up between).
    if now-driver['start']>180:
        raise RuntimeError('QA exceeded 180s: '+str((g.state,g._prologue,st)))
    if st=='menu' and g.state=='menu' and g._menu_buttons:
        btn=next(r for r,a in g._menu_buttons if a=='slot:1')
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=btn.center))
        driver['step']='create'
    elif st=='create' and g.state=='char_create':
        post(pygame.K_RETURN); driver['step']='prelude'
    elif g.state=='playing' and g._prologue and g._prologue.warmup:
        post(pygame.K_RETURN)
    elif g.state=='playing' and g._prologue:
        if driver['wave']!=g._prologue.wave:
            driver['wave']=g._prologue.wave
            print('WAVE',driver['wave'],'hp',g.player.hp,'elapsed',round(g._prologue.elapsed/1000,1),flush=True)
        if g._prologue.kills >= 2 and driver['pauses']==0:
            post(pygame.K_ESCAPE);driver['pauses']=1
        elif not driver['release'] and now-driver['last_action']>=0.13:
            if not g._prologue.started: keys={pygame.K_SPACE}; driver['attack']+=1
            elif g._prologue.door:
                k=towards(g,prologue.DOOR)
                keys={k} if k else set()
            else:
                keys=fight(g,True)
            driver['release']=True;driver['last_action']=now
        else: driver['release']=False
    elif g.state=='prologue_pause':
        if driver['pauses']==1:
            driver['pause_time']=now;driver['pauses']=2
        elif now-driver['pause_time']>1.0:
            post(pygame.K_ESCAPE);driver['pauses']=3
    elif g.state=='prologue_loss':
        if g._prologue.loss_ms>=2500:
            print('LOSS',g._prologue.kills,'kills',round(g._prologue.elapsed/1000,1),'seconds',flush=True)
            post(pygame.K_RETURN);driver['step']='b1'
    elif st=='b1':
        if g.state=='chapter_intro':post(pygame.K_RETURN)
        elif g.state=='playing' and now-driver['last_action']>=0.3 and not driver['release']:
            keys=fight(g,False)
            driver['release']=True;driver['last_action']=now
        elif g.state=='chapter_blessing':
            if 'blessing' not in driver:driver['blessing']=now
            elif now-driver['blessing']>1.5:
                g._chapter_cursor=0
                r=g._draft_card_rects()[0]
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=r.center))
                driver['step']='route';driver['blessing_at']=now
        else:driver['release']=False
    elif st=='route':
        if g.state=='chapter_route':
            if 'route_at' not in driver: driver['route_at']=now
            elif now-driver['route_at']>1.2:
                r=g._draft_card_rects()[2]
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=r.center))
                driver['step']='complete';driver['completed_at']=now
        elif g.state=='playing' and now-driver['last_action']>=0.23 and not driver['release']:
            if g.player.hp<g.player.max_hp*0.45:
                keys={pygame.K_1}
            else:
                k=towards(g,g.dungeon.stairs_pos)
                keys={k} if k else fight(g,False)
            driver['release']=True;driver['last_action']=now
        else:driver['release']=False
    elif st=='complete' and g.floor==2 and not g._is_fading and now-driver['completed_at']>3:
        pygame.event.post(pygame.event.Event(pygame.QUIT))
    real=pygame.key.get_pressed
    pygame.key.get_pressed=lambda:Keys(keys)
    try: orig_handle(g,dt)
    finally:pygame.key.get_pressed=real
def render(g):
    orig_render(g)
    driver['frames']+=1
    now=time.monotonic()
    if g.state=='menu':capture(g,'00-menu')
    if g.state=='char_create':capture(g,'01-create')
    if g.state=='playing' and g._prologue:
        m=g._prologue
        if m.kills==0:capture(g,'02-memory-start')
        if m.kills>=3:capture(g,'03-memory-combat')
        if m.wave==2:capture(g,'04-wave2')
        if m.wave==3:capture(g,'05-wave3')
        if m.door:capture(g,'06-open-door')
    if g.state=='prologue_pause':capture(g,'03a-pause')
    if g.state=='prologue_loss' and g._prologue.loss_ms>=1600:capture(g,'07-loss')
    if g.state=='playing' and not g._prologue and g.player:
        if g.floor==1 and g.player.level==1: capture(g,'08-level1')
        if driver['step']=='route':capture(g,'10-blessing-applied')
        if g.floor==2 and not g._is_fading:capture(g,'12-b2-sanctuary')
    if g.state=='chapter_blessing':capture(g,'09-blessing')
    if g.state=='chapter_route':capture(g,'11-route-choice')
    if now-driver['last_video']>=0.1 and shutil.which('ffmpeg'):
        if driver['video'] is None:
            driver['video']=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','1024x768','-framerate','10','-i','-','-an','-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(root/'qa'/'prologue-playtest.mp4')],stdin=subprocess.PIPE)
            print('VIDEO DRIVER', pygame.display.get_driver(),flush=True)
        driver['video'].stdin.write(pygame.image.tobytes(g.screen,'RGB'))
        driver['last_video']=now
Game._handle_events=handle
Game._render=render
try:
    main.main()
except SystemExit:
    assert driver['step']=='complete',driver['step']
    print('PASS real main loop; rendered frames:',driver['frames'],'attack inputs:',driver['attack'],'skill inputs:',driver['skills'],flush=True)
finally:
    v=driver['video']
    if v:
        v.stdin.close(); v.wait(timeout=30)
    print('RENDERED',sorted(driver['saved']),flush=True)
