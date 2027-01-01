"""Compare actual Game renders and verify render-only changes on fixed scenes."""
import os,sys,tempfile,random,time,pathlib,statistics,json,hashlib
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='dd-atmosphere-') as profile:
 os.environ['DD_PREVIEW_DATA_DIR']=profile
 import pygame
 from core.game import Game
 from core.animator import SmearAnim,SlashAnim
 from core.constants import TILE_SIZE,GAME_W,GAME_H
 from core.lang import set_lang
 pygame.init(); ticks=[1300];pygame.time.get_ticks=lambda:ticks[0]
 tag=sys.argv[1]; out=root/'qa'; result={}
 for scene in ('first','guardian','warning','prologue','frost','swamp','magma','underwater'):
  random.seed(1043);g=Game();set_lang('ko');g.hud.reload_fonts()
  if scene=='first':
   g._new_game(char_name='Visual QA',play_prologue=False)
   if g.state=='chapter_intro':g._begin_chapter_intro()
  elif scene=='prologue':
   g._new_game(char_name='Visual QA',play_prologue=True)
  else:
   floors={'guardian':5,'warning':5,'frost':101,'swamp':51,'magma':151,'underwater':451}
   g.start_test_mode(floors[scene],char_class='warrior',balance_level=5,boss_start=scene in ('guardian','warning'))
   if scene=='warning':
    b=g.dungeon.boss;b._skill_t=0;b.update(1400,g.dungeon,g.player,[],tactical=True)
    assert b._pending_skill and b.telegraph_tiles(g.dungeon)
  g._tut_active=None;g.dungeon.update_visibility(g.player.x,g.player.y)
  def sig():
   return hashlib.sha256(repr([(str(t.tile_type),t.blocked,t.visible,t.explored) for row in g.dungeon.tiles for t in row]).encode()).hexdigest()
  before=sig()
  for _ in range(5):g._render()
  pygame.image.save(g.screen,str(out/f'{tag}-{scene}.png'))
  # Same camera and tile visibility, only render time advances.
  ticks[0]=1500;g._render();pygame.image.save(g.screen,str(out/f'{tag}-{scene}-phase2.png'))
  assert sig()==before
  times=[]
  for i in range(35):
   ticks[0]=1600+i*16;t=time.perf_counter();g._render();times.append((time.perf_counter()-t)*1000)
  result[scene]={'signature':before,'p95_ms':round(sorted(times)[32],2),'median_ms':round(statistics.median(times),2)}
  if scene=='first':
   p=g.player
   # Existing actual VFX drawing methods; fixture, not a real hit or balance test.
   a=SmearAnim(p.x,p.y,'right','finisher');a.update(65);g.animator.add(a)
   a=SlashAnim(p.x,p.y,p.x+1,p.y);a.update(80);g.animator.add(a)
   g._render();pygame.image.save(g.screen,str(out/f'{tag}-combat-fx.png'))
 (out/f'{tag}-atmosphere-metrics.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));pygame.quit()
