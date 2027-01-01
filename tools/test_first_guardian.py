"""Focused first guardian phase/telegraph and realistic debug-level regression."""
import os, tempfile
os.environ.update(DD_PREVIEW_OFFLINE='1', DD_NO_BGM='1', SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
from test_enemy_tactics import enemy, arena, Hero, tick, pygame, Game
from entities.player import Player
a=enemy('lich',5,5)
old=a.max_hp
a.configure_first_guardian(4)
assert a.max_hp==max(360,round(old*3.8))+70
initial=a.max_hp
a.configure_first_guardian(8); assert a.max_hp==initial and a.guardian_entry_level==4
d,h=arena(a),Hero(7,5)
a._skill_t=0
tick(a,d,h,1400)
assert a._pending_skill and a._pending_skill['ms']==1700
pending=a._pending_skill['skill']; tiles=a.telegraph_tiles(d)
assert tiles
h.x,h.y=9,9
hp=h.hp
tick(a,d,h,1700)
assert h.hp==hp and a.guardian_recovery_ms==2100
a.take_damage(10); assert a.guardian_recovery_ms==2100
tick(a,d,h,2090); assert a.guardian_recovery_ms==10
tick(a,d,h,10); assert a.guardian_recovery_ms==0
a.hp=a.max_hp//2;h.x,h.y=7,5
a._skill_t=0
tick(a,d,h,16)
assert a.phase_two and a._pending_skill and a._pending_skill['ms']==1400
assert a._pending_skill['skill']!=pending
print('PASS R07: first guardian HP, nonrepeated warned attacks, escape, recovery, phase II.')
# Entrylevel profile immutable, high level remains durable. Delayed room
# activation and shortened early curse are specific to B5.
hps=[]
for lv in (3,4,5,7,8):
    b=enemy('lich',5,5);b.configure_first_guardian(lv);hps.append(b.max_hp)
    assert b.guardian_entry_level==lv
    hero=Hero(9,9);d=arena(b)
    tick(b,d,hero,10000)
    assert (b.x,b.y)==(5,5) and not b._guardian_activated and not b._pending_skill
    b.take_damage(1);tick(b,d,hero,16)
    assert b._guardian_activated  # no ranged free shots outside activation radius
    b._skill_curse(hero,[])
    assert hero.cursed_ms==(3000 if lv<=5 else 4000)
    b._skill_slow(hero,[])
    assert hero.slowed_ms==(3500 if lv<=5 else 4500)
assert hps==sorted(set(hps)) and hps[-1]-hps[0]==350
b=enemy('lich',5,5);hero=Hero();b._skill_curse(hero,[]);assert hero.cursed_ms==8000
print('PASS R07: entry Lv3/4/5/7/8 HP',hps,'; first boss only shorter curse/slow, room activation.')
pygame.init()
for cl in ('warrior','archer','mage','axeman'):
    g=Game();g.start_test_mode(5,char_class=cl,balance_level=5,boss_start=True)
    p=g.player;ref=Player(0,0,char_class=cl)
    while ref.level<5:ref._level_up()
    assert p.level==5 and (p.max_hp,p.attack,p.defense)==(ref.max_hp,ref.attack,ref.defense),cl
    b=g.dungeon.boss
    assert b.first_guardian and b.guardian_entry_level==5 and b.max_hp>=500
    assert abs(p.x-b.x)+abs(p.y-b.y)<=3
    g._render()
    print('PASS R07 realistic B5 direct:',cl,'Lv',p.level,'HP',p.max_hp,'ATK',p.attack,'DEF',p.defense,'boss HP',b.max_hp)
g=Game();g.start_test_mode(5,char_class='warrior')
assert g.player.level==99 and g.player.attack==999
pygame.quit()
print('FIRST GUARDIAN PASS')
