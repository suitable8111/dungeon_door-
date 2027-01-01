"""Render-only encounter cues, readable HP and deterministic warning positions."""
from pathlib import Path
import os, sys, random, tempfile
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1', DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='dd-polish-') as profile:
 os.environ['DD_PREVIEW_DATA_DIR']=profile
 import pygame
 from core.game import Game
 from core.lang import set_lang,t
 from core.constants import GAME_X,GAME_Y,GAME_W,GAME_H
 pygame.init();random.seed(1043)
 g=Game();set_lang('ko');g.hud.reload_fonts();g.start_test_mode(5,'warrior',balance_level=5,boss_start=True)
 p=g.player;b=g.dungeon.boss;g.dungeon.update_visibility(p.x,p.y)
 assert g._give_inventory_item('health_potion',3) is not None
 assert g._give_inventory_item('return_scroll',5) is not None
 assert p.quick_slots()[0].count==3 and p.quick_slots()[1].count==5, p.quick_slots()
 g._tut('skill');assert any('20%' in x['body'] for x in g._tut_queue if x['key']=='skill')
 g._tut_active=None
 assert b.first_guardian
 bars=[]
 orig=(b.hp,b.x,b.y,b._attack_t,b._skill_t,p.hp,p.stamina)
 ticks=[2000];pygame.time.get_ticks=lambda:ticks[0]
 for name in ('entry','impact','threat','recovery','phase2'):
  b.hurt_ms=110 if name=='impact' else 0
  b.windup_ms=260 if name=='threat' else 0
  b.guardian_recovery_ms=400 if name=='recovery' else 0
  b.phase_two=name=='phase2'
  if name=='phase2':ticks[0]=4000
  rng=random.getstate();g._draw_enemy(b,160,160);assert random.getstate()==rng, name
  g._render()
  bars.append(pygame.image.tostring(g.screen.subsurface((GAME_X+GAME_W-300,GAME_Y+5,290,37)), 'RGB'))
  assert orig==(b.hp,b.x,b.y,b._attack_t,b._skill_t,p.hp,p.stamina),name
  pygame.image.save(g.screen,str(root/'qa'/f'combat-polish-{name}.png'))
 assert len(set(bars))>=4, 'Boss HUD must visibly distinguish encounter states'
 for lang in ('ko','en','ja','zh','ru'):
  set_lang(lang)
  for key in ('tut_skill_link_body','boss_hud_entrance','boss_hud_warning','boss_hud_opening'):
   assert t(key)!=key and t(key).strip()
 print('PASS: exact normal supply counts, link tutorial, deterministic hit and warning, boss HP/stats unchanged, five locales')
 pygame.quit()
