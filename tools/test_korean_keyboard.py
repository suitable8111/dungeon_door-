"""R17: Korean SDL keycodes from actual macOS input, physical shortcuts, text isolation."""
import os, sys, pathlib, tempfile, random
from unittest.mock import patch
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
profile=tempfile.TemporaryDirectory(prefix='dd-ime-');os.environ['DD_PREVIEW_DATA_DIR']=profile.name
import pygame
pygame.init()
from core.game import Game
from core.input_handler import InputHandler
from core.constants import CLASSES
# Mac SDL event diagnostic: S -> 12596, scan 22; D -> 12615, scan 7.
class Keys:
 def __init__(self, *keys):self.keys=set(keys)
 def __getitem__(self,k):return k in self.keys

def event(letter,hangul,typ=pygame.KEYDOWN):
 return pygame.event.Event(typ,key=ord(hangul),unicode='',mod=0,scancode=getattr(pygame,'KSCAN_'+letter.upper()))

def actions(ih,*keys):
 with patch.object(pygame.key,'get_pressed',return_value=Keys(*keys)):
  return ih.update(16)

ih=InputHandler()
for letter,h in [('w','ㅈ'),('a','ㅁ'),('s','ㄴ'),('d','ㅇ')]:
 ev=event(letter,h);ih.observe_event(ev);assert ev.key==ord(letter)
 assert {'type':'skill','skill':letter.upper()} in actions(ih,ord(h))
 assert not actions(ih,ord(h)), 'held skill must fire once'
 assert not actions(ih), 'release clears held state'
 assert {'type':'skill','skill':letter.upper()} in actions(ih,ord(h))
 actions(ih)
# Ctrl combo, Shift skills in WASD movement layout, ordinary Latin unchanged.
assert {'type':'combo_skill','combo':'WS'} in actions(ih,ord('ㄴ'),pygame.K_LCTRL);actions(ih)
ih.set_control_layout('wasd');assert {'type':'move','dx':0,'dy':1} in actions(ih,ord('ㄴ'));actions(ih)
assert {'type':'skill','skill':'D'} in actions(ih,ord('ㅇ'),pygame.K_LSHIFT);actions(ih)
ih.set_control_layout('classic')
assert {'type':'skill','skill':'S'} in actions(ih,pygame.K_s);actions(ih)
# Raw letter shortcut and original text stay separate.
for letter,h in [('h','ㅗ'),('e','ㄷ'),('i','ㅑ'),('f','ㄹ'),('r','ㄱ')]:
 original=event(letter,h);ih.observe_event(original,text_input=True);assert original.key==ord(h)
 normal=event(letter,h);ih.observe_event(normal);assert normal.key==ord(letter)
assert {'type':'interact'} in actions(ih,ord('ㄷ'));actions(ih)
assert {'type':'inventory'} in actions(ih,ord('ㅑ'));actions(ih)
ih.observe_event(pygame.event.Event(pygame.WINDOWFOCUSLOST));assert not actions(ih,ord('ㄷ'))
# Check genuine Game event dispatcher in all four practice classes.
g=Game()
for c in CLASSES:
 g._new_game(c,'IME',slot=1,play_prologue=True);g.input.set_control_layout('classic')
 pygame.event.post(event('s','ㄴ'))
 with patch.object(pygame.key,'get_pressed',return_value=Keys(ord('ㄴ'))):g._handle_events(16)
 assert g._prologue.practiced_skill,c
 with patch.object(pygame.key,'get_pressed',return_value=Keys()):g._handle_events(16)
 print('PASS Korean physical skill in practice:',c)
# Normal route direct H command and inventory shortcut.
random.seed(1043);g._new_game('warrior','IME',slot=2);g.player.memory_journey=True;g.player.chapter_blessing_pending=False;g.state='playing'
pygame.event.post(event('h','ㅗ'))
with patch.object(pygame.key,'get_pressed',return_value=Keys(ord('ㅗ'))):g._handle_events(16)
assert g._echo_hint_ms>0
pygame.event.post(event('i','ㅑ'))
with patch.object(pygame.key,'get_pressed',return_value=Keys(ord('ㅑ'))):g._handle_events(16)
assert g.state=='inventory'
# Name-entry dispatch keeps typed text intact (non-ASCII not remapped).
g.state='char_create';g._create_name='';g._create_sel=4
pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=ord('ㄴ'),unicode='한',mod=0,scancode=pygame.KSCAN_S))
with patch.object(pygame.key,'get_pressed',return_value=Keys(ord('ㄴ'))):g._handle_events(16)
assert g._create_name=='한'
print('PASS Korean shortcuts, physical WASD movement/modifiers, focus loss, raw text preservation')
pygame.quit();profile.cleanup()
