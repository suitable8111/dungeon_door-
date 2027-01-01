"""Audio startup loading/caching regression, uses unchanged user project music builders."""
import os,sys,pathlib,time,tempfile,json,random
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy');os.environ.pop('DD_NO_BGM',None)
with tempfile.TemporaryDirectory(prefix='dd-bgm-lazy-') as p:
 os.environ['DD_PREVIEW_DATA_DIR']=p
 import pygame
 from core.game import Game
 from core.audio import BGMPlayer
 pygame.init();t=time.perf_counter();g=Game();g._render();init=time.perf_counter()-t;b=g.audio.bgm
 assert b and not b._sounds and not b._layered, list(b._sounds)
 secs={};rng=random.getstate();t=time.perf_counter();b.play('menu');secs['menu_first']=time.perf_counter()-t;assert random.getstate()==rng
 assert b._current=='menu' and set(b._sounds)=={'menu'}
 seen=[];original=b._theme_0_combat
 def reviewed(r,ch):
  seen.append(1);return original(r,ch)
 b._theme_0_combat=reviewed
 for name in ('theme_0','boss','town','shop','theme_19'):
  b.stop();rng=random.getstate();t=time.perf_counter();b.play(name);secs[name+'_first']=time.perf_counter()-t;assert random.getstate()==rng,name
  if name in ('theme_0','boss','theme_19'):
   a=b._layered[name];assert len(a['calm'].get_raw())==len(a['combat'].get_raw()),name
   assert b._layered_active==name
   b.set_intensity(.8);b.update(1000);assert b._intensity>0
  else:assert b._sounds[name]
 assert seen==[1], 'reviewed theme_0 builder must remain in use'
 # Repeated play must not regenerate and mute works; a deliberately failed track must not retry each frame.
 t=time.perf_counter();b.play('theme_19');secs['theme_19_repeat']=time.perf_counter()-t
 assert b._layered_active=='theme_19'; b.set_volume(0);assert b._vol==0
 b.stop();g.audio.set_sfx_volume(0);assert g.audio._sfx_vol==0
 count=[0]
 def fail():count[0]+=1;raise RuntimeError('fixture')
 b._track_builders['theme_18']=fail;b.play('theme_18');b.play('theme_18');assert count==[1]
 # Warm instance only loads requested cache; no new synthesis accepted for cached menu.
 fresh=BGMPlayer(b._rate,b._ch);fresh._track_builders['menu']=fail
 t=time.perf_counter();fresh.play('menu');secs['menu_warm']=time.perf_counter()-t
 assert fresh._current=='menu' and count==[1]
 print(json.dumps({'initial_menu_render_seconds':round(init,3),'scene_seconds':{k:round(v,3) for k,v in secs.items()},'loaded_tracks':sorted(b._sounds),'layers':sorted(b._layered)},ensure_ascii=False),flush=True)
 print('PASS: deferred BGM registry, only requested tracks loaded; exact layer lengths, intensity, mute, cached reload, bounded failure.')
 pygame.quit()
