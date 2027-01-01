"""Real HUD and menu render comparisons on disposable profile, no GUI."""
import os,sys,pathlib,tempfile,statistics,time,random,json
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='dd-hud3-') as profile:
 os.environ['DD_PREVIEW_DATA_DIR']=profile
 import pygame
 from core.game import Game
 from core.lang import set_lang
 pygame.init();pygame.time.get_ticks=lambda:1300
 tag=sys.argv[1]; out=root/'qa';measure={};rects={}
 cards=[dict(slot=1,exists=True,char_class='warrior',name='Daniel',floor=5,level=7),
        dict(slot=2,exists=False),dict(slot=3,exists=False)]
 for lang in ('en','ko'):
  random.seed(1043);g=Game();set_lang(lang);g.hud.reload_fonts()
  def capture(name, small=False):
   path=out/f'{tag}-{lang}-{name}.png';pygame.image.save(g.screen,str(path))
   if small: pygame.image.save(pygame.transform.smoothscale(g.screen,(768,576)),str(out/f'{tag}-{lang}-{name}-small.png'))
  for page in ('main','multiplayer','settings','coop_select','survival_select'):
   btns=g.hud.render_menu(g.screen,cards,page=page)
   rects[f'{lang}-{page}']=[(list(r),str(action)) for r,action in btns]
   if page=='main': capture('menu')
  g._new_game(char_name='UI QA',play_prologue=False)
  if g.state=='chapter_intro':g._begin_chapter_intro()
  g._tut_active=None;g._render();capture('first')
  g.start_test_mode(5,char_class='warrior',balance_level=5,boss_start=True)
  g._skill_link_hits=3;g._skill_link_ms=1900
  p=g.player;p.hp=max(1,p.max_hp//3);p.stamina=25.5;p.xp=42;p.gold=923
  p.cursed_ms=2300;p.slowed_ms=1700;p.feared_ms=700
  g._tut_active=None;g.dungeon.update_visibility(p.x,p.y)
  g.messages.extend([('A nearby guardian is preparing an attack.' if lang=='en' else '수호자가 강력한 공격을 준비하고 있다.', 'warn'),
                     ('A skill missed its target.' if lang=='en' else '스킬이 적에게 적중하지 않았다.', 'bad'),
                     ('Hit confirmed; stamina recovered.' if lang=='en' else '공격 적중, 스태미나 회복!', 'good')])
  for _ in range(5):g._render()
  capture('guardian',True)
  times=[]
  for _ in range(35):
   t=time.perf_counter();g._render();times.append((time.perf_counter()-t)*1000)
  measure[lang]={'median_ms':round(statistics.median(times),2),'p95_ms':round(sorted(times)[32],2)}
  # Unchanged coordinates for interactive menu target layouts.
  assert all(r[2]>0 and r[3]>0 for k,items in rects.items() for r,a in items)
  # High values and all buffs at once: presentation stress only.
  p.level=99;p.hp=9988;p.max_hp=13245;p.stamina=0.8;p.xp=123456;p.xp_next=234567;p.gold=999999
  g._render();capture('stress')
 (out/f'{tag}-menu-rects.json').write_text(json.dumps(rects,ensure_ascii=False,indent=2))
 print(json.dumps(measure));pygame.quit()
