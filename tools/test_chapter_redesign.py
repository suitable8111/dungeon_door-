"""Deterministic chapter regression, headless, isolated temporary save files.
Run from repo root: python3 tools/test_chapter_redesign.py
Enemy AI/time is not advanced; repeated attacks use real damage and knockback
with cooldown/stamina waiting accelerated. This is not a difficulty benchmark.
"""
import os, sys, tempfile, random, collections, pathlib
os.environ.setdefault('DD_NO_BGM','1')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent))
import pygame
from unittest.mock import patch
from core.game import Game
from core.input_handler import InputHandler
from core import save_load, achievements, leaderboards
from core.lang import set_lang
from data_loader import load_enemies,load_items
from map.generator import generate_dungeon
from map.tile import TileType

def run():
    pygame.init()
    random.seed(17)
    with tempfile.TemporaryDirectory(prefix='dd-chapter-test-') as tmp:
        save_load._DATA_DIR=tmp
        save_load.SAVE_PATH=os.path.join(tmp,'savegame.json')
        save_load.SETTINGS_PATH=os.path.join(tmp,'settings.json')
        save_load.RECORDS_PATH=os.path.join(tmp,'records.json')
        save_load.STORAGE_PATH=os.path.join(tmp,'storage.json')
        achievements.ACH_PATH=os.path.join(tmp,'achievements.json')
        leaderboards.LB_PATH=os.path.join(tmp,'leaderboards.json')
        # no Steamworks network or achievements: isolate even if library is installed
        with patch.object(achievements.AchievementManager,'_init_steam',return_value=None) if hasattr(achievements.AchievementManager,'_init_steam') else patch.dict(os.environ,{}):
            g=Game()
        set_lang('en')
        g._new_game(slot=1)
        # Fresh intro freezes enemy AI and prevents game actions, even after 60s.
        assert g.state=='chapter_intro'
        hp0=g.player.hp; positions=[(e.x,e.y,e.hp) for e in g.dungeon.enemies]
        g._update_enemies(60000)
        assert g.player.hp==hp0 and positions==[(e.x,e.y,e.hp) for e in g.dungeon.enemies]
        g._render()
        pygame.image.save(g.screen,str(pathlib.Path(tmp) / 'dd-chapter-v3-intro.png'))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=g._chapter_intro_button().center))
        g._handle_events(16)
        assert g.state=='playing' and g._opening_wait_action
        g._update_enemies(60000)
        assert g.player.hp==hp0 and positions==[(e.x,e.y,e.hp) for e in g.dungeon.enemies]
        g._process({'type':'wait'})
        assert not g._opening_wait_action and g._opening_grace_ms>0
        g._update_enemies(1000);assert g.player.hp==hp0 and g._opening_grace_ms==800
        g._update_enemies(800);assert g.player.hp==hp0 and g._opening_grace_ms==0
        assert g._opening_enemy_ai_ready(16)
        # Actual enemy update is called after finite protection expires.
        with patch.object(g.dungeon.enemies[0],'update',wraps=g.dungeon.enemies[0].update) as ai:
            g._update_enemies(16)
            assert ai.called
        g._process({'type':'wait'}); assert g._opening_grace_ms==0
        print('PASS intro and pre-action idle frozen; finite 1.8s grace then enemy AI ready')
        # Starter view; actual pygame render.
        g._render()
        pygame.image.save(g.screen,str(pathlib.Path(tmp) / 'dd-chapter-v2-start.png'))
        def tree(d,start):
            q=collections.deque([start]);seen={start:None}
            while q:
                x,y=q.popleft()
                for a,b in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                    if (a,b) not in seen and d.is_walkable(a,b):
                        seen[a,b]=(x,y);q.append((a,b))
            return seen
        def path_to(target):
            s=(g.player.x,g.player.y);seen=tree(g.dungeon,s)
            assert target in seen,(g.floor,target,s)
            p=[];cur=target
            while seen[cur] is not None:
                p.append(cur);cur=seen[cur]
            return p[::-1]
        def step(dx,dy):
            g._atk_cd_timer=0
            # Advance resting time analytically, no enemy AI or combat duration claim.
            if g.player.stamina<20:
                g.player.stamina=min(g.player.stamina_max,g.player.stamina+44)
            g._process({'type':'move','dx':dx,'dy':dy})
        def move_to(target):
            for nx,ny in path_to(target):
                # B5 guardian now takes more than 100 synthetic move-attacks.
                # Preserve a hard cap plus a no-progress guard; this fixture tests
                # route/reward state, not the duration of the boss encounter.
                no_progress=0
                for _ in range(400):
                    if (g.player.x,g.player.y)==(nx,ny):break
                    if g.state!='playing' or g._is_fading:return
                    dx,dy=nx-g.player.x,ny-g.player.y
                    assert abs(dx)+abs(dy)==1
                    before=(g.player.x,g.player.y,tuple((id(e),e.hp) for e in g.dungeon.enemies if e.is_alive()))
                    step(dx,dy)
                    after=(g.player.x,g.player.y,tuple((id(e),e.hp) for e in g.dungeon.enemies if e.is_alive()))
                    no_progress=0 if before!=after else no_progress+1
                    assert no_progress<20,('no progress',g.floor,nx,ny)
                else:raise AssertionError(('stuck',g.floor,nx,ny))
        def defeat(enemy):
            for _ in range(120):
                if not enemy.is_alive():return
                move_to((enemy.x,enemy.y))
                if g.state!='playing' and enemy.is_alive():raise AssertionError((g.floor,g.state,enemy.hp))
            assert not enemy.is_alive(),(g.floor,enemy.key,enemy.hp)
        def finish_fade():
            for _ in range(100):
                if not g._is_fading:break
                g._update_fade(16)
            assert not g._is_fading
            g._render()
        def door():
            assert g.dungeon.stairs_pos
            move_to(g.dungeon.stairs_pos)
        rat=g.dungeon.enemies[0]
        # Reproduce a real finishing Space followed by other inputs in the same
        # frame and subsequent attack spam. Only deliberate card input may select.
        path=path_to((rat.x,rat.y))
        if len(path)>1: move_to(path[-2])
        g._facing=g._DIR_NAME[(rat.x-g.player.x,rat.y-g.player.y)]
        rat.hp=1; g._atk_cd_timer=0; atk=g.player.attack
        with patch.object(g.input,'update',return_value=[{'type':'attack'},{'type':'use_item','slot':2}]):
            g._handle_events(16)
        assert not rat.is_alive() and g.state=='chapter_blessing' and g.player.attack==atk
        with patch.object(g.input,'update',return_value=[{'type':'attack'},{'type':'attack'},{'type':'interact'}]):
            g._handle_events(16)
        assert g.state=='chapter_blessing' and g.player.attack==atk
        with patch.object(g.input,'update',return_value=[{'type':'use_item','slot':0},{'type':'attack'}]):
            g._handle_events(16)
        assert g.state=='playing' and g.player.attack==atk+3
        print('PASS first kill attack spam and same-frame potion key cannot auto-select blessing; explicit 1 selects')
        door();assert g.state=='chapter_route'
        with patch.object(g.input,'update',return_value=[{'type':'attack'},{'type':'interact'}]):
            g._handle_events(16)
        assert g.state=='chapter_route' and g.floor==1
        g._render();pygame.image.save(g.screen,str(pathlib.Path(tmp) / 'dd-chapter-v2-doors.png'))
        g._handle_chapter_route_action({'type':'use_item','slot':0})
        assert g.floor==2
        finish_fade();assert g._door_locked
        g._continue_game(slot=1)
        assert g.player.chapter_route=='combat' and g._door_locked
        g._render();pygame.image.save(g.screen,str(pathlib.Path(tmp) / 'dd-chapter-v2-trial.png'))
        door();assert g.state=='dialog';g._dialog_close()
        defeat(next(e for e in g.dungeon.enemies if e.is_bounty))
        assert not g._door_locked
        door();assert g.state=='chapter_route'
        g.player.hp=1;oldgold=g.player.gold
        g._chapter_route_pick(1);assert g.state=='chapter_route' and g.player.gold==oldgold
        g.player.hp=g.player.max_hp
        cost=g._chapter_route_cost();gold=g._chapter_route_gold();points=g._skill_points
        g._chapter_route_pick(1)
        assert g.floor==3 and g.player.gold==oldgold+gold+10 and g._skill_points==points+2
        assert g.player.hp==g.player.max_hp-cost
        finish_fade();before=g.player.gold
        g._continue_game(slot=1);assert g.player.gold==before
        g.player.hp=4;door();assert g.state=='chapter_route'
        # mouse selection sanctuary
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=g._draft_card_rects()[2].center))
        g._handle_events(16)
        assert g.floor==4 and g.player.hp>4
        finish_fade();door();assert g.state=='chapter_route'
        g._chapter_route_pick(0);finish_fade();assert g.floor==5
        boss=g.dungeon.boss;assert boss and boss.is_alive()
        hp=boss.hp
        defeat(boss); assert not boss.is_alive()
        door();assert g.floor==6,(g.floor,g.state)
        finish_fade();assert g._records['axeman_unlocked']
        assert g.player.chapter_route==''
        print('PASS B1–6: all 3 routes, trial lock/reload and payout, treasure low-HP rejection/once-only reward, sanctuary click, first guardian HP',hp,'defeated, Chapter II, Axeman unlock')
        # Toggle in settings and verify persistent choice, dynamic pause click.
        g._menu_settings_sel=4
        g._confirm_menu_setting()
        assert g.input.wasd_move and save_load.load_settings()['control_layout']=='wasd'
        g._confirm_menu_setting();assert not g.input.wasd_move
        def pressed(*keys):
            class K:
                def __getitem__(self,k):return k in keys
            return K()
        for layout in ('classic','wasd'):
            h=InputHandler();h.set_control_layout(layout)
            with patch('pygame.key.get_pressed',return_value=pressed(pygame.K_w)):
                actions=h.update(16)
                assert ({'type':'move','dx':0,'dy':-1} if layout=='wasd' else {'type':'skill','skill':'W'}) in actions,actions
            with patch('pygame.key.get_pressed',return_value=pressed(pygame.K_w,pygame.K_LSHIFT)):
                actions=h.update(16)
                if layout=='wasd':
                    assert {'type':'skill','skill':'W'} in actions and not any(a['type']=='move' for a in actions)
            with patch('pygame.key.get_pressed',return_value=pressed(pygame.K_w,pygame.K_LCTRL)):
                assert {'type':'combo_skill','combo':'WA'} in h.update(16)
        print('PASS classic/WASD move, Shift skill, Ctrl combo, persisted control toggle')
        for clas in ('warrior','archer','mage','axeman'):
            g.hud.render_char_create(g.screen,clas,'Hero',0)
            pygame.image.save(g.screen,str(pathlib.Path(tmp) / f'dd-chapter-v3-class-{clas}.png'))
        g.input.set_control_layout('wasd')
        # Reproduce cross-slot transients and unspent skill-point carryover.
        g._skill_points=20
        g.player.subclass='crossbow_master'
        g._gold_flash_ms=200
        g.hud._gold_shown=44
        g._new_game(slot=2)
        assert g._skill_points==0 and g.player.gold==0 and g.hud._gold_shown is None
        assert g._gold_flash_ms==0 and g.player.subclass in (None,'')
        from core.skills import default_equipped_for
        assert g._equipped_skills==default_equipped_for('warrior')
        print('PASS fresh character does not inherit previous gold display, flash, skill points, subclass skills')
        g._render()
        pygame.image.save(g.screen,str(pathlib.Path(tmp) / 'dd-chapter-v3-intro-wasd.png'))
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN,unicode='\r'))
        g._handle_events(16)
        assert g.state=='playing' and g._opening_wait_action
        g._render()
        pygame.image.save(g.screen,str(pathlib.Path(tmp) / 'dd-chapter-v3-quickitems-wasd.png'))
        # Legacy reward overlays use the same explicit selection contract.
        g.state='survival_augment'
        g._aug_choices=['overpower','vitality','frenzy'];g._aug_cursor=0
        with patch.object(g.input,'update',return_value=[{'type':'attack'},{'type':'interact'}]):
            g._handle_events(16)
        assert g.state=='survival_augment'
        with patch.object(g.input,'update',return_value=[{'type':'move','dx':1},{'type':'confirm'}]):
            g._handle_events(16)
        assert g.state=='playing' and g._aug_id=='vitality'
        g.state='survival_upgrade'
        g._surv_choices=['atk','hp','def'];g._surv_cursor=0
        with patch.object(g.input,'update',return_value=[{'type':'attack'}]):
            g._handle_events(16)
        assert g.state=='survival_upgrade'
        defense=g.player.defense
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=g._survival_upgrade_card_rects()[2].center))
        with patch.object(g.input,'update',return_value=[{'type':'attack'}]):
            g._handle_events(16)
        assert g.state=='playing' and g.player.defense==defense+2
        g.state='gate_choice';g._door_locked=True
        g._gate={'type':'blind_choice','options':['gold_bonus','full_heal','sp_refill'],'cursor':0,'resolved':False}
        with patch.object(g.input,'update',return_value=[{'type':'attack'},{'type':'interact'}]):
            g._handle_events(16)
        assert g.state=='gate_choice'
        g.player.hp=1
        with patch.object(g.input,'update',return_value=[{'type':'use_item','slot':1}]):
            g._handle_events(16)
        assert g.state=='playing' and g.player.hp==g.player.max_hp and not g._door_locked
        print('PASS explicit route/augment/upgrade/gate selection; attack and interact ignored; numeric, mouse, arrows+Enter accepted')
        # 300 static maps retain reachability after boss balancing.
        e,i=load_enemies(),load_items()
        for floor in range(1,6):
            vis=0
            for seed in range(60):
                random.seed(seed);d,start=generate_dungeon(80,60,floor,e,i)
                seen=tree(d,start);target=d.boss_room_pos if floor==5 else d.stairs_pos
                assert target in seen,(floor,seed)
                d.update_visibility(*start)
                vis+=any(d.tiles[en.y][en.x].visible for en in d.enemies)
                if floor==1:
                    assert any(en.key=='rat' and abs(en.x-start[0])+abs(en.y-start[1])==2 for en in d.enemies)
            if floor==1:assert vis==60
        print('PASS 300 B1–5 seeded maps; exit/guardian reachable, 60/60 B1 visible starter')
    pygame.quit()

if __name__=='__main__':
    run()
