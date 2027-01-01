"""Offline deterministic integration tests. No real profile or Steam access."""
import os, sys, pathlib, tempfile, random, json
os.environ['DD_NO_BGM']='1'
os.environ['DD_PREVIEW_OFFLINE']='1'
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
temp=tempfile.TemporaryDirectory(prefix='dd-prologue-')
os.environ['DD_PREVIEW_DATA_DIR']=temp.name
import pygame
pygame.init()
from core.game import Game
from core import prologue, save_load
from core.constants import CLASSES
from core.skills import SKILL_MAX_LEVEL
g=Game()
random.seed(123)
def raw(key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=key,unicode=''))
    g._handle_events(16)
def defeat(e):
    # Controlled damage fixture via actual attack action; no fake kill callback.
    # Move to adjacent legal tile to exercise real class attack and kill logic.
    for _ in range(30):
        if not e.is_alive(): return
        for dx,dy,name in ((0,-1,'down'),(0,1,'up'),(-1,0,'right'),(1,0,'left')):
            x,y=e.x+dx,e.y+dy
            if g.dungeon.is_walkable(x,y) and not g.dungeon.get_enemy_at(x,y):
                g.player.x,g.player.y=x,y
                g._facing=name
                break
        else: raise AssertionError('No adjacent attack tile')
        g._atk_cd_timer=0
        g.player.stamina=g.player.stamina_max
        g._process({'type':'attack'})
    assert not e.is_alive(),(g.player.char_class,e.key,e.hp)

for cl in CLASSES:
    g._new_game(cl,'QA',slot=1,appearance={'skin':1,'hair':1,'haircol':1},play_prologue=True)
    m=g._prologue
    assert g.state=='playing' and g.player.level==99 and g.player.char_class==cl
    assert m.warmup and not g.dungeon.enemies and m.wave==0
    g._update_enemies(5000);prologue.tick(g,90001)
    assert g.state=='playing' and m.elapsed==0 and g.player.hp==240
    g._render()
    # Real Enter event begins the original waves after the safe practice screen.
    raw(pygame.K_RETURN)
    m=g._prologue
    assert not m.warmup and not m.started and g.player.hp==240 and g.player.stamina==180
    assert len(g.dungeon.enemies)==prologue.WAVES[0]
    before=bytes(str(g.achievements.__dict__.get('_stats',{})), 'utf-8')
    positions=[(e.x,e.y,e.hp) for e in g.dungeon.enemies]
    g._update_enemies(5000)
    assert positions==[(e.x,e.y,e.hp) for e in g.dungeon.enemies] and not m.started
    g._do_autosave()
    assert not save_load.has_save(1)
    g._render()
    m.started=True
    # All class attacks and skills use production game paths.
    for key in ('W','A','S','D'):
        g._process({'type':'skill','skill':key})
    g._process({'type':'ultimate','key':'R'})
    for wave in range(1,4):
        for e in list(g.dungeon.enemies):
            if e.is_alive(): defeat(e)
        assert m.wave==wave
        m.wave_elapsed=prologue.WAVE_TIME_MS[wave-1]
        prologue.tick(g,1300)
    assert m.kills==sum(prologue.WAVES) and m.door
    assert not save_load.has_save(1) and g._run_kills==0 and g.player.gold==0
    assert before==bytes(str(g.achievements.__dict__.get('_stats',{})), 'utf-8')
    g.player.x,g.player.y=prologue.DOOR[0],prologue.DOOR[1]+1
    g._process({'type':'move','dx':0,'dy':-1})
    assert g.state=='prologue_loss'
    g._render()
    prologue.tick(g,1500)
    raw(pygame.K_RETURN)
    assert g._prologue is None and g.player.level==1 and g.floor==1
    assert g.player.char_class==cl and g.player.appearance['skin']==1
    assert g.player.attack<=8 and g.player.gold==0 and not g._unlocked_combos
    assert all(v==1 for v in g._skill_levels.values())
    assert g.player.memory_journey and not g.player.memory_reclaimed
    assert g._opening_wait_action
    data=save_load.load_game(1)
    assert data['player']['level']==1 and data['player']['memory_journey']
    print(f'PASS {cl}: real attacks/skills, all {m.kills} memory kills, sealed door, clean level-1 save')
    # Remove only QA-created slot fixture so next class starts clean.
    save_load.delete_save(1)
# Aborting a fresh preview must preserve an older slot's exact bytes.
g._new_game('warrior','Older',slot=2)
g._do_autosave()
path=pathlib.Path(save_load.slot_path(2)); old=path.read_bytes()
g._new_game('mage','Replace',slot=2,play_prologue=True)
g._do_autosave(); assert path.read_bytes()==old
raw(pygame.K_ESCAPE); assert g.state=='prologue_pause'
raw(pygame.K_ESCAPE); assert g.state=='playing'
raw(pygame.K_ESCAPE); raw(pygame.K_t)
assert g.state=='menu' and g._prologue is None and path.read_bytes()==old
print('PASS pause/resume/title: no old slot overwrite or level-99 save')
g._new_game('warrior','Waves',slot=1,play_prologue=True)
prologue.begin_waves(g)
g._prologue.started=True
for e in list(g.dungeon.enemies):defeat(e)
prologue.tick(g,1300)
assert g._prologue.wave==1 and len(g.dungeon.enemies)==prologue.REINFORCEMENTS[0]
prologue.abort(g)
print('PASS early wave clearance spawns reinforcements, not dead waiting time')
g._new_game('archer','Skip',slot=3,play_prologue=True)
raw(pygame.K_f); assert g.state=='prologue_loss'
raw(pygame.K_RETURN); assert g.state=='prologue_loss'
prologue.tick(g,1500); raw(pygame.K_RETURN)
assert g.state=='chapter_intro' and g.player.level==1
g._continue_game(3)
assert g._prologue is None and g.player.level==1 and g._opening_wait_action
print('PASS skip retains ordinary tutorial, confirmation input barrier, clean resume + first-action grace')
g._new_game('warrior','Limit',slot=4,play_prologue=True)
prologue.begin_waves(g)
g._prologue.started=True
prologue.tick(g,90001); assert g.state=='prologue_loss'
prologue.finish(g); g.floor=5
base={k:g._skill_levels[k] for k in set(g._equipped_skills.values())}
g._grant_floor_clear_reward(5)
assert g.player.memory_reclaimed and all(g._skill_levels[k]==v+1 for k,v in base.items())
g._grant_floor_clear_reward(5)
assert all(g._skill_levels[k]==v+1 for k,v in base.items())
g.floor=6;g._load_floor()
assert g.state=='memory_reward' and g._memory_reward
g._render()
raw(pygame.K_RETURN);assert g.state=='playing' and g._memory_reward is None
g._do_autosave(); g._continue_game(4)
assert g.player.memory_reclaimed and g.state=='playing' and g._memory_reward is None
print('PASS 90s timeout, B5 greater-memory unlock exactly once, persistent after reload')
g._new_game('warrior','Classic',slot=1)
assert g._prologue is None and g.state=='chapter_intro'
print('PASS normal direct new-game path unchanged')
pygame.quit()
