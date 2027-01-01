"""Offscreen real Game render; no actual player profile, no GUI."""
import os, sys, tempfile, random, time, pathlib, statistics, json
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='dd-visual-') as profile:
 os.environ['DD_PREVIEW_DATA_DIR']=profile
 import pygame
 from core.game import Game
 from core import prologue
 pygame.init()
 pygame.time.get_ticks=lambda:1300
 tag=sys.argv[1]
 measures={}
 for scene in ('first','guardian','warning','prologue','late'):
  random.seed(1043)
  g=Game()
  if scene=='first':
   g._new_game(char_name='Visual QA',play_prologue=False)
   if g.state=='chapter_intro':g._begin_chapter_intro()
  elif scene=='prologue':
   g._new_game(char_name='Visual QA',play_prologue=True)
  else:
   g.start_test_mode(5 if scene!='late' else 101,char_class='warrior',balance_level=5,boss_start=scene!='late')
   if scene=='warning':
    b=g.dungeon.boss;b._skill_t=0
    # Actual enemy tick via normal update. Test warning render with legitimate pending pattern.
    b.update(1400,g.dungeon,g.player,[],tactical=True)
    assert b._pending_skill and b.telegraph_tiles(g.dungeon), 'missing real warning'
  g._tut_active=None
  g.dungeon.update_visibility(g.player.x,g.player.y)
  for i in range(5):g._render()
  pygame.image.save(g.screen,str(root/'qa'/f'{tag}-{scene}.png'))
  times=[]
  for i in range(40):
   t=time.perf_counter();g._render();times.append((time.perf_counter()-t)*1000)
  measures[scene]={'median_ms':round(statistics.median(times),2),'p95_ms':round(sorted(times)[37],2)}
 print(json.dumps(measures))
 pygame.quit()
