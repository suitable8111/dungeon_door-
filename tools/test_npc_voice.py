"""Offline fixture for voice routing and volume. Not human listening or live-play."""
import os,sys,tempfile,pathlib,random
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with tempfile.TemporaryDirectory(prefix='dd-npc-voice-') as prof:
 os.environ['DD_PREVIEW_DATA_DIR']=prof
 import pygame
 from core.game import Game
 from core.npc_voice import chatter_pcm,PROFILES
 pygame.init();g=Game();g.start_town_test(1,'warrior');g._tut_active=None
 a=g.audio;assert a.enabled and pygame.mixer.get_init()
 # The actual NPC interaction through game path.
 def talk_to(k):
  n=next(x for x in g._town.npcs if x['id']==k)
  g.player.x,g.player.y=n['x'],n['y']
  g._town_interact()
 talk_to('guide')
 assert a._npc_voice_key[0]=='guide',a._npc_voice_key
 assert a._npc_voice_channel.get_busy()
 assert a._npc_voice_channel.get_sound() is a._npc_voice_sound
 before=a._npc_voice_key
 g.state='playing'
 talk_to('chest')
 assert a._npc_voice_key==before, 'objects should not voice'
 g.state='playing';talk_to('smith')
 assert a._npc_voice_key[0]=='smith'
 a.set_sfx_volume(0)
 assert a._npc_voice_channel.get_volume()==0
 g.state='playing';talk_to('merchant')
 assert a._npc_voice_key[0]=='smith','mute should prevent voice start'
 a.set_sfx_volume(.8);g.state='playing';talk_to('merchant')
 assert a._npc_voice_key[0]=='merchant'
 g.state='playing';g._open_quest_dialog('villager_boy')
 assert a._npc_voice_key[0]=='villager_boy'
 assert g.state=='dialog' and g._dialog['text']
 g._dialog_close()
 pygame.time.wait(90)
 assert not a._npc_voice_channel.get_busy(), 'dialog close should fade voice'
 state=random.getstate()
 variants=[chatter_pcm(k,'반가워요! 모험을 떠날까요?') for k in PROFILES]
 assert len({hash(tuple(v)) for v in variants})==len(variants)
 assert state==random.getstate()
 print('PASS: real NPC routing, object silence, mixer mute, citizen quest, close fade, distinct speakers, RNG invariant')
 pygame.quit()
