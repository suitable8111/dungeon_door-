"""R11: real Game skill gate/HUD, hotbar action and save/migration checks."""
import os,sys,pathlib,tempfile
from unittest.mock import patch
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.update(DD_PREVIEW_OFFLINE='1',DD_NO_BGM='1',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
profile=tempfile.TemporaryDirectory(prefix='dd-hotbar-');os.environ['DD_PREVIEW_DATA_DIR']=profile.name
import pygame
pygame.init()
from core.game import Game
from core.save_load import save_game,load_game
from entities.player import Player
from core.skills import ALL_SKILL_DEFS
from map.dungeon import Dungeon
from map.tile import Tile

def keys(p):return [i.key if i else None for i in p.quick_slots()]
g=Game();g._settings['tips']=False
for cl,mobility in (('warrior','W'),('archer','W'),('mage','W'),('axeman','D')):
    g._new_game(cl,'Early-QA',slot=1)
    g.state='playing';p=g.player
    assert sum(g._single_skill_status(slot)['state']=='ready' for slot in 'WASD')>=2
    assert g._single_skill_status(mobility)['state']==('locked' if cl=='axeman' else 'ready')
    if cl=='axeman':p._level_up()
    g.dungeon=Dungeon(18,18)
    for x in range(1,17):
        for y in range(1,17):g.dungeon.tiles[y][x]=Tile.floor()
    p.x,p.y=5,5;g._facing='right';g.dungeon.update_visibility(5,5)
    before=p.stamina;cost=g._single_skill_status(mobility)['cost']
    assert g._use_skill(mobility) and p.x>5 and abs((before-p.stamina)-cost)<0.01,(cl,p.x,p.stamina,cost)
    p.stamina=0
    assert g._single_skill_status(mobility)['state']=='sp'
    assert not g._use_skill(mobility)
    g._render();assert g.hud.single_skill_status[mobility]['state']=='sp'
    print('PASS early mobility + actual SP/HUD agreement',cl)

g._new_game('warrior','Hotbar',slot=1);g.state='playing';p=g.player
assert g._single_skill_status('A')['state']=='locked' and g._single_skill_status('A')['level_req']==4
assert not g._use_skill('A')
for _ in range(3):p._level_up()
assert g._single_skill_status('A')['state']=='ready'
assert g._single_skill_status('S')['state']=='locked' and g._single_skill_status('S')['level_req']==6
assert g._single_skill_status('A')['cost']>0
with patch.object(g,'_SKILL_COOLDOWNS_ENABLED',True):
    g.skills.set_cd_override('A',5000);g.skills.trigger('A')
    assert g._single_skill_status('A')['state']=='cooldown'
    g.skills.reset('A')
g._render();print('PASS level and cooldown indicators')

assert keys(p)==['health_potion','return_scroll',None,None,None]
g._give_inventory_item('large_health_potion',count=1);g._give_inventory_item('bomb',count=1)
assert keys(p)==['health_potion','return_scroll','large_health_potion','bomb',None]
for _ in range(3):
    p.hp=1
    assert g._use_item(0) and p.hp>1
assert keys(p)==[None,'return_scroll','large_health_potion','bomb',None]
with patch.object(g,'_spawn_town_portal') as portal:
    assert not g._use_item(0) and not g._use_item(-1) and not g._use_item(5)
    portal.assert_not_called()
    assert g._use_item(1);portal.assert_called_once()
assert keys(p)==[None,'return_scroll','large_health_potion','bomb',None]
p.hp=1;assert g._use_item(2)
assert keys(p)==[None,'return_scroll',None,'bomb',None]
g._render();assert p.quick_slot_keys()==['health_potion','return_scroll','large_health_potion','bomb',None]
assert save_game(p,1,g.skills,slot=1)
data=load_game(1)['player'];r=Player.from_save(5,5,data,g._item_data)
assert keys(r)==[None,'return_scroll',None,'bomb',None]
assert r.quick_slot_keys()==p.quick_slot_keys()
g.player=r;g._give_inventory_item('health_potion');g._give_inventory_item('large_health_potion')
assert keys(r)==['health_potion','return_scroll','large_health_potion','bomb',None]
# Legacy saves had compact inventory only. Even if no potions remain,
# scroll cannot migrate onto #1; actual previous item order is preserved otherwise.
legacy=dict(data);legacy.pop('quick_slot_keys')
r=Player.from_save(5,5,legacy,g._item_data)
assert keys(r)==[None,'return_scroll','bomb',None,None]
assert r.quick_slot_keys()[0]=='health_potion'
print('PASS stable hotbar via real Game actions: depletion, no unintended portal, save/restore, restock, old saves')
pygame.quit();print('EARLY UI / QUICK SLOTS PASS')
