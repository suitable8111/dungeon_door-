"""Real rendering with deterministic town snapshots and inventory hit rectangles."""
import os,sys,random,tempfile,pathlib,json,time,statistics
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='dd-town-qa-') as prof:
 os.environ['DD_PREVIEW_DATA_DIR']=prof
 import pygame
 from core.game import Game
 from core.lang import set_lang
 from core.constants import WINDOW_WIDTH as W, WINDOW_HEIGHT as H
 from entities.avatar import draw_avatar
 from entities.item import Item
 pygame.init(); random.seed(1043)
 tag=sys.argv[1]; g=Game()
 g.start_town_test(1,'warrior'); g._tut_active=None
 town=g._town
 result={}
 def capture(name):
  pygame.image.save(g.screen,str(root/'qa'/f'{tag}-{name}.png'))
 def town_at(name,x,y):
  g.player.x,g.player.y=x,y;g.camera.center_on(x,y)
  g._render();capture(name)
  ts=[]
  for _ in range(24):
   t=time.perf_counter();g._render();ts.append((time.perf_counter()-t)*1000)
  result[name]={'median_ms':round(statistics.median(ts),2),'p95_ms':round(sorted(ts)[22],2)}
 set_lang('ko');g.hud.reload_fonts()
 for name,x,y in [('arrival',64,85),('square',64,44),('market',65,19),('river',65,55),('farm',22,47),('house',39,50)]:
  town_at(name,x,y)
 # Capture original item glyphs, hit tests and tooltip rendering via actual HUD.
 g._new_game(char_name='QA',play_prologue=False)
 g.player.inventory.insert(0,Item(0,0,{'key':'qa_armor','name':'가죽 갑옷','name_en':'Reinforced Leather Armor','type':'armor','effect':'defense_up','value':3,'color':[204,150,90]}))
 import hashlib
 for lang in ('ko','en'):
  set_lang(lang);g.hud.reload_fonts()
  g._render();g.hud.render_inventory(g.screen,g.player,0);capture(lang+'-inventory')
  pw,ph,bx,by=g._inv_layout()
  for i in range(20):
   x=bx+g._INV_PAD+(i%g._INV_COLS)*g._INV_CELL+g._INV_CELL//2
   y=by+g._INV_GRID_DY+(i//g._INV_COLS)*g._INV_CELL+g._INV_CELL//2
   assert g._inv_slot_at((x,y))==i
  assert g._inv_slot_at(g._inv_trash_rect().center) is None
  assert 0<=bx and bx+pw<=W and 0<=by and by+ph<=H
  result[lang+'-inventory']={'slots':20,'panel':[bx,by,pw,ph]}
  g.screen.fill((20,24,35))
  for j,c in enumerate(('warrior','archer','mage','axeman')):
   draw_avatar(g.screen,128+j*256,384,10,{},c)
  capture(lang+'-avatars')
 result['town_signature']=hashlib.sha256(repr([(str(t.tile_type),t.blocked) for row in town.dungeon.tiles for t in row]).encode()).hexdigest()
 (root/'qa'/f'{tag}-metrics.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result))
 pygame.quit()
