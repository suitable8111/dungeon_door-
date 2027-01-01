"""Regression: opaque controls hint under hurt flashes and optional safe memory practice."""
import os, sys, pathlib, tempfile, random
from unittest.mock import patch
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
profile=tempfile.TemporaryDirectory(prefix='dd-warmup-ui-');os.environ['DD_PREVIEW_DATA_DIR']=profile.name
import pygame
pygame.init()
from core.game import Game
from core.constants import GAME_X,GAME_Y,GAME_W,CLASSES
from core.lang import set_lang,LANGS,t
from core import prologue,save_load
g=Game()
class Keys:
 def __init__(self, keys):self.keys=set(keys)
 def __getitem__(self,k):return k in self.keys
def key(*keys):
 with patch.object(pygame.key,'get_pressed',return_value=Keys(keys)):
  g._handle_events(16)
 with patch.object(pygame.key,'get_pressed',return_value=Keys(())):
  g._handle_events(16)
def enter():
 pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN,unicode=''))
 key()
random.seed(1043)
g._new_game('warrior','Older',slot=1)
g._do_autosave();old=pathlib.Path(save_load.slot_path(1)).read_bytes()
for cl in CLASSES:
 g._new_game(cl,'Practice',slot=1,play_prologue=True)
 m=g._prologue;p=g.player
 assert m.warmup and not g.dungeon.enemies and not m.started
 g._update_enemies(10000);prologue.tick(g,90001)
 assert m.elapsed==0 and p.hp==240 and g.state=='playing'
 g._render()
 before=p.x,p.y
 key(pygame.K_LEFT);assert (p.x,p.y)!=before and m.practiced_move
 key(pygame.K_SPACE);assert m.practiced_attack
 key(pygame.K_a);assert m.practiced_skill
 assert m.elapsed==0 and not g.dungeon.enemies
 g._do_autosave();assert pathlib.Path(save_load.slot_path(1)).read_bytes()==old
 enter();m=g._prologue;p=g.player
 assert not m.warmup and m.wave==1 and not m.started
 assert len(g.dungeon.enemies)==prologue.WAVES[0] and p.hp==240 and p.stamina==180
 assert (p.x,p.y)==(12,9) and not g._ult_active and g._atk_cd_timer==0
 assert pathlib.Path(save_load.slot_path(1)).read_bytes()==old
 assert g.input.wasd_move is False
 print('PASS practice',cl, 'movement, basic, skill input, timer paused, clean wave reset/save barrier')
# All two layouts, five languages and boss/no-boss. Pixel validation compares
# actual screen crop to explicitly opaque reference — no alpha dependence.
random.seed(1043)
g._new_game('warrior','Hint',slot=2);g.player.memory_journey=True
for floor in (2,5):
 g.floor=floor;g._load_floor();g.state='playing';g._fade_alpha=g._fade_dir=0;g.player.memory_journey=True
 boss=bool(g.dungeon.is_boss_floor and g.dungeon.boss and g.dungeon.boss.is_alive())
 for lang in LANGS:
  set_lang(lang)
  for layout in ('classic','wasd'):
   g.input.set_control_layout(layout)
   controls=t('controls_wasd_hint' if g.input.wasd_move else 'controls_classic_hint')
   ref=g.hud.font_sm.render(controls,True,(161,176,194),(13,20,32)).convert()
   pos=(GAME_X+10,GAME_Y+74) if boss else (GAME_X+GAME_W-ref.get_width()-10,GAME_Y+34)
   r=ref.get_rect(topleft=pos);assert r.left>=GAME_X and r.right<=GAME_X+GAME_W
   for hurt in (0,220,260):
    g._hurt_flash_ms=hurt;g._start_shake(3 if hurt else 0,220);g._render()
    screen=g.screen.subsurface(r)
    assert pygame.image.tobytes(screen,'RGB')==pygame.image.tobytes(ref,'RGB'),(floor,lang,layout,hurt)
    assert len({tuple(screen.get_at((x,y))[:3]) for x in range(r.w) for y in range(r.h)})>2
 print('PASS opaque hint',floor,'all 5 locales x 2 layouts x 3 hurt frames')
# Real handler with mocked key polling (not hardware / IME).
g.input.set_control_layout('wasd');g._new_game('warrior','WASD',slot=3,play_prologue=True)
before=(g.player.x,g.player.y)
key(pygame.K_w);assert (g.player.x,g.player.y)!=before
key(pygame.K_LSHIFT,pygame.K_a);assert g._prologue.practiced_skill
print('PASS WASD layout move and shifted skill input; native IME remains separate')
pygame.quit();profile.cleanup()
