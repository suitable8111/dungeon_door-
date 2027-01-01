"""Offscreen real render plus enlarged sprite contact sheet; disposable save."""
import os,sys,pathlib,tempfile,statistics,time,random,json
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='dd-art2-') as profile:
 os.environ['DD_PREVIEW_DATA_DIR']=profile
 import pygame
 from core.game import Game
 from entities.avatar import draw_avatar_tile
 from entities.mob_sprites import MC_ENEMY_SPRITE_FNS
 from entities.player_renderer import draw_archer_bow,draw_mage_staff
 pygame.init(); pygame.time.get_ticks=lambda:1300
 tag=sys.argv[1]; measures={}
 sheet=pygame.Surface((768,544));sheet.fill((27,30,45))
 font=pygame.font.Font(None,20)
 names=('warrior','archer','mage','axeman')
 for j,cls in enumerate(names):
  sheet.blit(font.render(cls,True,(210,215,230)),(8+j*192,8))
  for i,(direction,phase) in enumerate((('down',0),('right',1),('right',2),('up',0))):
   tile=pygame.Surface((32,32),pygame.SRCALPHA)
   draw_avatar_tile(tile,0,0,direction,0,phase,None,cls)
   if cls=='archer': draw_archer_bow(tile,0,0,direction,phase)
   if cls=='mage': draw_mage_staff(tile,0,0,direction,phase,1300)
   sheet.blit(pygame.transform.scale(tile,(80,80)),(j*192+(i%2)*90+8,(i//2)*105+28))
   sheet.blit(font.render(f'{direction} {phase}',True,(140,150,170)),(j*192+(i%2)*90+8,(i//2)*105+110))
 for j,(key,col) in enumerate((('rat',(172,108,68)),('bat',(145,84,143)),('lich',(95,175,130)))):
  sheet.blit(font.render(key,True,(210,215,230)),(8+j*256,259))
  for i,ticks in enumerate((0,1300)):
   tile=pygame.Surface((32,32),pygame.SRCALPHA)
   MC_ENEMY_SPRITE_FNS[key](tile,0,0,col,ticks)
   sheet.blit(pygame.transform.scale(tile,(112,112)),(j*256+i*120+8,280))
 pygame.image.save(sheet,str(root/'qa'/f'{tag}-sprites.png'))
 for cls in names:
  random.seed(1043);g=Game();g.start_test_mode(5,char_class=cls,balance_level=5,boss_start=True)
  g._skill_link_hits=3;g._skill_link_ms=2900
  assert g._skill_link_ready()
  g._tut_active=None
  g.dungeon.update_visibility(g.player.x,g.player.y)
  for i in range(5):g._render()
  pygame.image.save(g.screen,str(root/'qa'/f'{tag}-{cls}-link.png'))
  # verify paired actual HUD costs before and after link expiry, no mutation by render
  states={slot:g._single_skill_status(slot) for slot in 'WASD'}
  assert g._skill_link_hits==3 and g._skill_link_ms==2900
  g._skill_link_ms=0
  base={slot:g._single_skill_status(slot) for slot in 'WASD'}
  assert any(states[s]['cost'] < base[s]['cost'] for s in states)
  g._skill_link_hits=2;g._skill_link_ms=1500;g._render()
  if cls=='warrior':pygame.image.save(g.screen,str(root/'qa'/f'{tag}-partial.png'))
  g._skill_link_hits=3;g._skill_link_ms=2900
  times=[]
  for i in range(35):
   t=time.perf_counter();g._render();times.append((time.perf_counter()-t)*1000)
  measures[cls]={'median_ms':round(statistics.median(times),2),'p95_ms':round(sorted(times)[32],2)}
 print(json.dumps(measures));pygame.quit()
