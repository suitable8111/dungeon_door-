"""An interactive, disposable memory; no campaign loot or progress escapes it."""
from dataclasses import dataclass
from collections import deque
import math
import random
import pygame
from core.constants import GAME_X, GAME_W, GAME_H, GAME_Y, TILE_SIZE
from core.camera import Camera
from core.lang import get_lang
from core.skills import ALL_SKILL_DEFS, SKILL_MAX_LEVEL, COMBO_SKILL_DEFS, ENCHANT_MAX_LEVEL
from core.animator import DeathAnim, BannerAnim
from entities.enemy import Enemy
from entities.item import Item
from map.dungeon import Dungeon
from map.generator import Room
from map.tile import Tile, TileType, TRAP_TYPES
from map.theme import get_theme

@dataclass
class Memory:
    wave: int = 0
    kills: int = 0
    target: int = 0
    elapsed: float = 0.0
    wave_elapsed: float = 0.0
    started: bool = False
    gap: float = 0.0
    door: bool = False
    loss_ms: float = 0.0
    skipped: bool = False
    warmup: bool = True
    practiced_move: bool = False
    practiced_attack: bool = False
    practiced_skill: bool = False

def loc(ko, en):
    return ko if get_lang() == 'ko' else en

DOOR = (12, 2)
WAVES = (8, 12, 15)
WAVE_TIME_MS = (14000, 18000, 22000)
REINFORCEMENTS = (5, 6, 7)
CAP_MS = 90000

def start(g, warmup=True):
    g._prologue = Memory(warmup=warmup)
    d = Dungeon(25, 19)
    for y in range(1, 18):
        for x in range(1, 24):
            d.tiles[y][x] = Tile.floor()
    for x, y in ((3,3),(21,3),(3,15),(21,15)):
        d.tiles[y][x] = Tile.wall()
    d.rooms = [Room(1,1,23,17)]
    d.theme_index = 0
    d.reveal_all()
    g.dungeon = d
    g._theme = dict(get_theme(1), wall_lit=(57,41,83), wall_dim=(30,22,45),
                    wall_top=(111,79,152), wall_bot=(40,26,58), floor_lit=(37,28,57),
                    floor_edge=(67,48,92), floor_dim=(24,18,37), bg=(10,7,17))
    g.camera = Camera(25,19)
    p = g.player
    p.x, p.y = 12, 9
    p.level, p.attack, p.defense = 99, 56, 16
    gear={'warrior':'great_sword','archer':'broad_sword','mage':'arcane_staff','axeman':'great_axe'}
    for key in (gear.get(p.char_class,'great_sword'),'mythril_armor','knight_helm','swift_boots'):
        item=Item(0,0,dict(g._item_data[key],key=key))
        p.equipment[item.equip_slot]=item
    # Quick-use items would be misleading in this restricted memory.
    p.inventory.clear()
    p.max_hp = p.hp = 240
    p.attack_speed, p.move_speed, p.evasion = 2.4, 1.3, 15
    p.stamina_max = p.stamina = 180
    g._skill_levels = {sid: SKILL_MAX_LEVEL for sid in ALL_SKILL_DEFS}
    g._skill_enchants = {sid: {k: ENCHANT_MAX_LEVEL for k in ('power','haste','efficiency','arcane')}
                         for sid in ALL_SKILL_DEFS}
    g._unlocked_combos = set(COMBO_SKILL_DEFS)
    g._skill_books = set(COMBO_SKILL_DEFS)
    g._apply_skill_level_cds()
    g._door_locked = False
    g._gate = None
    g._respawn_max = 0
    g._apply_map_fx()
    g._tut_active = None
    g._tut_queue.clear()
    g.messages = [(loc('잊힌 기억 — 봉인된 문을 찾으라.', 'A forgotten memory. Find the sealed door.'), 'good')]
    g.state = 'playing'
    if not warmup:
        spawn(g)

def begin_waves(g):
    """Discard the harmless warm-up instance; create exactly the original wave encounter.

    Fresh production constructor clears all practice HP/SP/cooldown/buff/particle state.
    No existing slot deletion and no Lv99 save.
    """
    if not g._prologue.warmup:
        return
    identity=(g._char_class,g._char_name,g._save_slot,dict(g._char_appearance))
    g._new_game(identity[0],identity[1],identity[2],identity[3],play_prologue=True,
                preserve_existing=True,prologue_warmup=False)


def spawn(g):
    m = g._prologue
    m.wave += 1
    m.wave_elapsed=0.0
    spawn_group(g, WAVES[m.wave-1], initial=True)
    g.animator.add(BannerAnim(loc(f'기억의 파편 {m.wave}/3',f'MEMORY WAVE {m.wave}/3'),
                             (236,185,255), y=176, size=22, duration_ms=1200))

def spawn_group(g, count, initial=False):
    m=g._prologue
    p = g.player
    positions = [(x,y) for y in range(3,17) for x in range(2,23)
                 if g.dungeon.is_walkable(x,y) and (x,y) != DOOR
                 and 2 <= abs(x-p.x)+abs(y-p.y) <= 7]
    random.shuffle(positions)
    front = (p.x,p.y+1)
    if initial and m.wave == 1 and g.dungeon.is_walkable(*front):
        positions.insert(0, front)
    keys = [k for k in ('rat','bat','skeleton','zombie','orc','goblin','slime') if k in g._enemy_data]
    if not keys:
        keys = [next(iter(g._enemy_data))]
    m.target += min(len(positions), count)
    for i, (x,y) in enumerate(positions[:count]):
        key = keys[(i+m.wave-1) % len(keys)]
        elite = initial and m.wave == 3 and i == count-1
        data = dict(g._enemy_data[key], key=key, gold_drop=0, xp=0,
                    hp=240 if elite else 28+7*m.wave, attack=25, defense=2,
                    move_ms=350 + random.randint(0,180), attack_ms=1000,
                    attack_range=1, aware_range=40, chase_range=40,
                    is_prop=False, is_boss=False, flee=False, lifetime_ms=0, boss_skills=[])
        if elite:
            data['elite']='ironhide'
            data['color']=(235,110,240)
        e=Enemy(x,y,data)
        g.dungeon.enemies.append(e)
    if not initial:
        g.animator.add(BannerAnim(loc('메아리가 밀려온다!', 'ECHOES APPROACH!'),
                                 (172,163,238), y=176, size=17, duration_ms=800))

def kill(g,e):
    m=g._prologue
    if e not in g.dungeon.enemies: return
    g.dungeon.enemies.remove(e)
    m.kills += 1
    g.animator.add(DeathAnim(e.x,e.y,g._enemy_sprite_fn(e.key),e.color,False))
    g.animator.particles.emit_death(e.x,e.y,e.color)
    g.juice.kill()
    g._bump_kill_combo()
    p=g.player
    p.stamina=min(p.stamina_max,p.stamina+25)
    p.hp=min(p.max_hp,p.hp+8)
    if not g.dungeon.enemies: m.gap=1200

def tick(g,dt):
    m=g._prologue
    if g.state == 'prologue_loss':
        m.loss_ms+=dt
        return
    if g.state != 'playing' or m.warmup or not m.started: return
    m.elapsed += dt
    if m.elapsed >= CAP_MS or not g.player.is_alive():
        loss(g)
        return
    if m.door:
        if (g.player.x,g.player.y)==DOOR: loss(g)
        return
    m.wave_elapsed += dt
    if not g.dungeon.enemies:
        m.gap -= dt
        if m.gap <= 0:
            if m.wave_elapsed < WAVE_TIME_MS[m.wave-1]:
                spawn_group(g, REINFORCEMENTS[m.wave-1])
            elif m.wave < len(WAVES): spawn(g)
            else:
                m.door=True
                g.dungeon.tiles[DOOR[1]][DOOR[0]] = Tile.floor()
                g.animator.add(BannerAnim(loc('봉인이 풀렸다!', 'THE SEAL IS BROKEN!'),
                                           (245,200,105),y=120,size=25,duration_ms=2500))
                g.audio.play('menu_confirm')
    # The door remains within reach even for a new player; no hidden objective.

def loss(g, skipped=False):
    m=g._prologue
    if g.state=='prologue_loss': return
    m.skipped=skipped
    m.loss_ms=0
    g.state='prologue_loss'
    g._start_shake(8,500)
    g.audio.play('boss_appear')
    g.animator.particles.emit_power_hit(g.player.x,g.player.y)

def finish(g):
    identity=(g._char_class,g._char_name,g._save_slot,dict(g._char_appearance))
    skipped = g._prologue.skipped
    g._new_game(identity[0],identity[1],identity[2],identity[3],play_prologue=False,
                preserve_existing=True)
    g.player.memory_journey = True
    g.player.memory_reclaimed = False
    if not skipped and g.state == 'chapter_intro':
        g._begin_chapter_intro()
    g.messages.append((loc('첫 기억은 눈앞의 적에게서, 더 큰 힘은 B5 수호자에게서.',
                           'Reclaim a fragment from your first foe; recover greater power on B5.'),'good'))
    # No high-level memory survives this constructor. Fresh campaign can be resumed.
    g._do_autosave()

def abort(g):
    from core.save_load import list_cards
    g._reset_character_runtime()
    g.player=None
    g.dungeon=None
    g.camera=None
    g._cards=list_cards()
    g._menu_page='main'
    g.state='menu'

def events(g,dt):
    m=g._prologue
    initial=g.state
    for ev in pygame.event.get():
        g.input.observe_event(ev)
        if ev.type==pygame.QUIT: g._quit_game()
        if ev.type == pygame.KEYDOWN:
            if g.state=='prologue_loss':
                if ev.key in (pygame.K_RETURN,pygame.K_KP_ENTER) and m.loss_ms>=1400: finish(g); return
            elif ev.key==pygame.K_ESCAPE:
                g.state='playing' if g.state=='prologue_pause' else 'prologue_pause'
            elif g.state == 'playing' and m.warmup and ev.key in (pygame.K_RETURN,pygame.K_KP_ENTER):
                g.input.update(dt)  # consume held Enter before the fresh arena
                begin_waves(g)
                return
            elif ev.key==pygame.K_f:
                loss(g,True)
            elif g.state=='prologue_pause' and ev.key==pygame.K_t:
                abort(g); return
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
            if g.state=='prologue_loss' and m.loss_ms>=1400 and button().collidepoint(ev.pos):
                finish(g); return
            if g.state=='playing' and skip_button().collidepoint(ev.pos): loss(g,True)
            elif g.state=='playing' and m.warmup and warmup_button().collidepoint(ev.pos):
                g.input.update(dt)
                begin_waves(g)
                return
    actions=g.input.update(dt)
    if initial==g.state=='playing':
        for action in actions:
            if action.get('type') in ('move','attack','skill','combo_skill','ultimate'):
                if m.warmup:
                    # The practice arena has no enemies or wave clock. Actual
                    # movement / attack / skill paths still execute, then are
                    # discarded when the player explicitly begins.
                    kind=action.get('type')
                    before=(g.player.x,g.player.y)
                    g._process(action)
                    if kind=='move' and before!=(g.player.x,g.player.y):
                        m.practiced_move=True
                    elif kind=='attack':
                        m.practiced_attack=True
                    elif kind in ('skill','combo_skill','ultimate'):
                        m.practiced_skill=True  # input seen; not a claim every skill hits empty air
                else:
                    m.started=True
                    g._process(action)
                if g.state!='playing': break

def button():
    return pygame.Rect(260,GAME_Y+418,280,48)
def skip_button():
    return pygame.Rect(GAME_W-132,GAME_Y+GAME_H-43,122,32)
def warmup_button():
    return pygame.Rect(GAME_W//2-107,GAME_Y+GAME_H-47,214,36)

def draw(g):
    m=g._prologue
    s=g.screen
    md,sm,lg,xl=g.hud.font_md,g.hud.font_sm,g.hud.font_lg,g.hud.font_xl
    def label(txt,font,col,x,y,center=False):
        img=font.render(txt,True,col)
        s.blit(img,img.get_rect(center=(x,y)) if center else (x,y))
    def panel(rect, border=(155,108,205), fill=(22,17,35)):
        pygame.draw.rect(s,fill,rect,border_radius=7)
        pygame.draw.rect(s,border,rect,1,border_radius=7)
    cream=(245,236,255); gold=(255,207,104); dim=(202,185,221)
    if g.state=='playing':
        left=pygame.Rect(10,GAME_Y+8,278,50)
        right=pygame.Rect(GAME_W-220,GAME_Y+8,210,50)
        panel(left);panel(right)
        label(loc('프롤로그 • 잊힌 힘','PROLOGUE • LOST POWER'),md,cream,20,GAME_Y+13)
        label(loc('기억 속 레벨 99','MEMORY LEVEL 99'),sm,gold,20,GAME_Y+34)
        if m.warmup:
            label(loc('안전 연습','SAFE PRACTICE'),md,cream,right.x+9,right.y+5)
            label(loc('적 없음 • 시간 제한 없음','NO FOES / NO TIMER'),sm,gold,right.x+9,right.y+30)
            box=pygame.Rect(16,GAME_Y+68,GAME_W-32,116)
            panel(box)
            label(loc('먼저 조작을 익혀보세요. 전투는 직접 시작합니다.',
                      'Try the controls. Start the battle when you are ready.'),md,cream,box.centerx,box.y+17,True)
            move_key='WASD' if g.input.wasd_move else loc('방향키','Arrows')
            skill_key='SHIFT+WASD' if g.input.wasd_move else 'W/A/S/D'
            prompts=((m.practiced_move,loc(f'{move_key} 이동',f'{move_key} Move')),
                     (m.practiced_attack,loc('SPACE 기본 공격','SPACE Basic attack')),
                     (m.practiced_skill,loc(f'{skill_key} 스킬 입력',f'{skill_key} Skills')))
            for row,(done,txt) in enumerate(prompts):
                label(('[OK] ' if done else '[  ] ')+txt,sm,gold if done else dim,box.x+16,box.y+37+row*19)
            label(loc('스킬은 SP를 사용합니다. R 궁극기','Skills spend SP. R Ultimate.'),sm,dim,box.x+320,box.y+38)
            label(loc('전투 시작 시 HP/SP 초기화','HP/SP reset when battle begins.'),sm,dim,box.x+320,box.y+61)
            label(loc('일부 스킬은 대상이 필요합니다.','Some skills require a target.'),sm,dim,box.x+320,box.y+84)
            panel(warmup_button(),gold,(48,30,65))
            label(loc('ENTER 전투 시작','ENTER Begin battle'),md,cream,*warmup_button().center,True)
            panel(skip_button());label(loc('F 건너뛰기','F Skip'),md,dim,*skip_button().center,True)
            return
        label(f'WAVE {m.wave}/3  |  {m.kills} K.O.',md,cream,right.x+9,right.y+5)
        r=pygame.Rect(right.x+10,right.y+30,right.w-20,6)
        pygame.draw.rect(s,(61,49,80),r,border_radius=3)
        pygame.draw.rect(s,gold,(r.x,r.y,int(r.w*min(1,m.wave_elapsed/WAVE_TIME_MS[m.wave-1])),r.h),border_radius=3)
        x,y=DOOR[0]*TILE_SIZE+16,GAME_Y+DOOR[1]*TILE_SIZE+16
        tag=pygame.Rect(x+34,y-12,112,25)
        panel(tag,gold if m.door else (122,83,170))
        label(loc('열린 문','DOOR OPEN') if m.door else loc('봉인된 문','SEALED DOOR'),sm,cream,*tag.center,True)
        bar=pygame.Rect(10,GAME_Y+GAME_H-43,GAME_W-152,32)
        panel(bar)
        if not m.started: prompt=loc('방향키 이동 • SPACE 공격 • W/A/S/D 스킬','Arrow keys move • SPACE attack • use skills') if not g.input.wasd_move else loc('WASD 이동 • SPACE 공격 • SHIFT+WASD 스킬','WASD move • SPACE attack • SHIFT+WASD skills')
        elif m.door: prompt=loc('위쪽에 열린 봉인문으로 이동하라','Enter the glowing door at the north end.')
        else:
            prompt=loc('SPACE 공격 • '+('SHIFT+WASD 스킬' if g.input.wasd_move else 'WASD 스킬')+' • R 궁극기',
                       'SPACE attack • '+('SHIFT+WASD' if g.input.wasd_move else 'WASD')+' skills • R ultimate')
        label(prompt,md,cream,bar.x+10,bar.y+7)
        panel(skip_button());label(loc('F 건너뛰기','F Skip'),md,dim,skip_button().centerx,skip_button().centery,True)
        return
    overlay=pygame.Surface((GAME_W,GAME_H),pygame.SRCALPHA)
    overlay.fill((5,3,15,225))
    if g.state=='prologue_loss' and m.loss_ms < 620:
        strength=max(0,1-m.loss_ms/620)
        overlay.fill((int(185*strength),int(124*strength),int(240*strength),220))
    s.blit(overlay,(0,GAME_Y))
    if g.state=='prologue_pause':
        panel(pygame.Rect(140,GAME_Y+175,520,230))
        label(loc('기억 일시정지','MEMORY PAUSED'),lg,cream,400,GAME_Y+222,True)
        label(loc('ESC 계속     F 건너뛰기     T 타이틀','ESC Resume     F Skip     T Title'),md,gold,400,GAME_Y+300,True)
        return
    pulse=abs(math.sin(m.loss_ms/180))
    # Arcane fractures burst out during the first 1.2 seconds.
    if m.loss_ms < 1200:
        f=m.loss_ms/1200
        for i in range(16):
            a=i*math.tau/16
            r=18+f*280
            x=400+int(math.cos(a)*r); y=GAME_Y+160+int(math.sin(a)*r*.75)
            col=(int(250-95*f),int(201-90*f),255)
            pygame.draw.line(s,col,(400+int(math.cos(a)*(r-18)),GAME_Y+160+int(math.sin(a)*(r-18)*.75)),(x,y),2)
            pygame.draw.polygon(s,col,[(x,y-5),(x+3,y),(x,y+5),(x-3,y)])
    for radius in (76,96,120):
        pygame.draw.circle(s,(100+int(pulse*35),62,165),(400,GAME_Y+160),radius,2)
    label(loc('문 너머에서 무언가가 깨어났다','SOMETHING AWOKE BEYOND THE DOOR'),md,dim,400,GAME_Y+40,True)
    label(loc('힘을 빼앗겼다','POWER STOLEN'),xl,cream,400,GAME_Y+145,True)
    label('LV. 99  →  LV. 1',lg,gold,400,GAME_Y+225,True)
    label(loc('문이 기억을 산산조각 냈다. 그러나 하나의 파편이 남았다.',
              'The door shattered your memories. One fragment remains.'),md,cream,400,GAME_Y+292,True)
    label(loc('B5 수호자를 쓰러뜨리고 잃어버린 큰 힘을 되찾아라.',
              'Defeat the B5 Guardian. Reclaim your greater power.'),md,gold,400,GAME_Y+330,True)
    label(loc('장착 스킬 레벨 +1 보상', 'Reward: +1 rank to equipped skills'),sm,dim,400,GAME_Y+358,True)
    panel(button(),gold,(48,30,65))
    label(loc('ENTER 다시 일어서기','ENTER Rise again') if m.loss_ms>=1400 else '...',md,cream,*button().center,True)


def draw_arena(g,cx,cy):
    """Small original pixel-art shrine dressing, drawn beneath real entities."""
    s=g._game_surf
    center=(12*TILE_SIZE+16,9*TILE_SIZE+16)
    # Carved circular floor sigil. Muted tones keep enemy outlines legible.
    for rad,col,w in ((152,(72,49,97),3),(144,(47,36,67),2),(92,(63,43,87),2),(86,(47,36,67),2)):
        pygame.draw.circle(s,col,center,rad,w)
    for i in range(8):
        a=i*math.pi/4
        x=center[0]+round(math.cos(a)*141); y=center[1]+round(math.sin(a)*141)
        pygame.draw.polygon(s,(97,66,129),[(x,y-7),(x+5,y),(x,y+7),(x-5,y)],1)
    for tx in (2,22):
        for ty in (3,7,11,15):
            x,y=tx*TILE_SIZE+16,ty*TILE_SIZE+16
            pygame.draw.rect(s,(30,21,43),(x-9,y+8,18,4))
            pygame.draw.rect(s,(92,66,124),(x-5,y,10,9))
            pygame.draw.rect(s,(153,106,187),(x-3,y-3,6,9))
            pulse=abs(math.sin(pygame.time.get_ticks()/220+tx+ty))
            pygame.draw.rect(s,(217,141+int(45*pulse),249),(x-2,y-8-int(3*pulse),4,8))
    # A portal silhouette with stepped masonry, pulsing runic seal, and gold opening.
    x,y=DOOR[0]*TILE_SIZE+16,DOOR[1]*TILE_SIZE+16
    m=g._prologue
    ring=(255,204,108) if m.door else (163,104,232)
    for dx in (-23,19):
        pygame.draw.rect(s,(55,39,80),(x+dx,y-25,7,48))
        pygame.draw.rect(s,(100,70,137),(x+dx+1,y-25,3,45))
    pygame.draw.rect(s,(70,48,105),(x-18,y-33,36,7))
    pygame.draw.rect(s,(100,70,137),(x-12,y-39,24,6))
    pygame.draw.rect(s,(27,17,43),(x-16,y-24,32,43))
    pulse=abs(math.sin(pygame.time.get_ticks()/240))
    pygame.draw.circle(s,ring,(x,y),int(16+pulse*5),2)
    pygame.draw.polygon(s,ring,[(x,y-14),(x+10,y),(x,y+14),(x-10,y)],2)
    pygame.draw.rect(s,ring,(x-21,y+21,42,2))
    if not m.door:
        for k in range(-12,13,8):
            pygame.draw.line(s,(108,73,152),(x+k,y-23),(x+k,y+18),2)

def draw_aura(g,px,py):
    s=g._game_surf
    pulse=abs(math.sin(pygame.time.get_ticks()/220))
    pygame.draw.ellipse(s,(115,72,168),(px-3,py+23,38,9),2)
    pygame.draw.ellipse(s,(255,194,88),(px-7,py+18,46,19),1)
    for i in range(3):
        a=pygame.time.get_ticks()/270+i*math.tau/3
        x=int(px+16+18*math.cos(a)); y=int(py+18+12*math.sin(a))
        pygame.draw.rect(s,(255,215,130),(x,y,2+int(pulse*2),3))


def echo_path(g):
    """Optional navigation hint: next few actual corridor steps, never reveal fog.
    Prefer safe routes; temporary shift walls are treated as timed passages.
    """
    d,p=g.dungeon,g.player
    start=(p.x,p.y)
    if d.is_boss_floor and d.boss and d.boss.is_alive():
        targets={(d.boss.x,d.boss.y)}
        name=loc('수호자','GUARDIAN')
    elif g._door_locked and g._gate and g._gate.get('type') in ('bounty','dual_bounty'):
        targets={(e.x,e.y) for e in d.enemies if e.is_alive() and e.is_bounty}
        name=loc('표식 적','MARKED FOE')
    else:
        targets={d.stairs_pos} if d.stairs_pos is not None else set()
        name=loc('다음 문','NEXT DOOR')
    if not targets: return (),name
    if start in targets:return (),name
    for safe in (True,False):
        seen={start:None};q=deque([start]);found=None
        while q:
            cur=q.popleft()
            if cur in targets:
                found=cur;break
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                nx,ny=cur[0]+dx,cur[1]+dy
                at=(nx,ny)
                if at in seen or not d.in_bounds(nx,ny):continue
                tile=d.tiles[ny][nx]
                if at not in targets and tile.tile_type in (TileType.DOOR,TileType.BURNING_DOOR,TileType.LOCKED_DOOR,TileType.ALTAR,TileType.SHOP):continue
                if tile.blocked and tile.tile_type!=TileType.SHIFT_WALL and at not in targets:continue
                if safe and tile.tile_type in TRAP_TYPES and at not in targets:continue
                if at==getattr(d,'town_portal_pos',None) and at not in targets:continue
                seen[at]=cur;q.append(at)
        if found is not None:
            result=[];cur=found
            while cur!=start:
                result.append(cur);cur=seen[cur]
            return tuple(reversed(result)),name
    return (),name

def draw_echo(g):
    """A light direction cue; map/visibility and combat state are unmodified."""
    s=g.screen
    p=g.player
    font=g.hud.font_sm
    txt=loc('H: 메아리 길잡이','H: Echo guidance')
    active=getattr(g,'_echo_hint_ms',0)>0
    if active:
        # Path is recomputed on movement/target change (not every render).
        b=g.dungeon.boss
        target_key=((b.x,b.y,b.is_alive()) if b else None,
                    g.dungeon.stairs_pos,g._door_locked,
                    tuple((e.x,e.y) for e in g.dungeon.enemies if e.is_alive() and e.is_bounty))
        key=(g.floor,p.x,p.y,target_key)
        if getattr(g,'_echo_hint_cache_key',None)!=key:
            g._echo_hint_path,g._echo_hint_name=echo_path(g)
            g._echo_hint_cache_key=key
        path=g._echo_hint_path
        if path:
            nx,ny=path[0]
            dx,dy=nx-p.x,ny-p.y
            directions={(0,-1):loc('↑ 위','↑ UP'),(0,1):loc('↓ 아래','↓ DOWN'),(-1,0):loc('← 왼쪽','← LEFT'),(1,0):loc('→ 오른쪽','→ RIGHT')}
            # If the very next tile is a temporarily closed wall, say wait.
            closed=g.dungeon.tiles[ny][nx].tile_type==TileType.SHIFT_WALL and g.dungeon.tiles[ny][nx].blocked
            txt=f'{g._echo_hint_name}  '+(loc('잠시 기다려','WAIT FOR GATE') if closed else directions.get((dx,dy),''))
            for i,(wx,wy) in enumerate(path[:4]):
                if not g.dungeon.tiles[wy][wx].explored:break
                sx=GAME_X+(wx-g.camera.x)*TILE_SIZE+TILE_SIZE//2
                sy=GAME_Y+(wy-g.camera.y)*TILE_SIZE+TILE_SIZE//2
                if GAME_X+4<=sx<=GAME_X+GAME_W-4 and GAME_Y+4<=sy<=GAME_Y+GAME_H-4:
                    shade=205-i*28
                    pygame.draw.polygon(s,(shade,shade//2+20,250),[(sx,sy-5),(sx+5,sy),(sx,sy+5),(sx-5,sy)],2)
        else:txt=loc('메아리가 희미하다','The echo is faint')
    color=(250,211,129) if active else (182,162,211)
    im=font.render(txt,True,color)
    box=pygame.Rect(GAME_X+GAME_W-im.get_width()-20,GAME_Y+80,im.get_width()+12,22)
    pygame.draw.rect(s,(24,18,39),box,border_radius=4)
    pygame.draw.rect(s,(155,110,205),box,1,border_radius=4)
    s.blit(im,(box.x+6,box.y+4))


def reward_button():
    return pygame.Rect(260,GAME_Y+485,280,48)

def reward_events(g,dt):
    for ev in pygame.event.get():
        g.input.observe_event(ev)
        if ev.type==pygame.QUIT:g._quit_game()
        if ((ev.type==pygame.KEYDOWN and ev.key in (pygame.K_RETURN,pygame.K_KP_ENTER))
                or (ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1
                    and reward_button().collidepoint(ev.pos))):
            g.input.update(dt)       # confirmation cannot also swing or move
            g._memory_reward=None
            g._memory_reward_axeman=False
            g.state='playing'
            g.audio.play('menu_confirm')
            return
    g.input.update(dt)

def draw_reward(g):
    s=g.screen;md,sm,lg=g.hud.font_md,g.hud.font_sm,g.hud.font_lg
    gold=(255,214,125); lavender=(215,184,255); cream=(245,235,255)
    surface=pygame.Surface((GAME_W,GAME_H),pygame.SRCALPHA)
    surface.fill((10,6,22,255));s.blit(surface,(GAME_X,GAME_Y))
    # A chapter checkpoint, echoing the prologue's magic rings in warm gold.
    cx,cy=400,GAME_Y+70
    pulse=abs(math.sin(pygame.time.get_ticks()/220))
    pygame.draw.circle(s,(135,89,166),(cx,cy),int(38+pulse*4),2)
    pygame.draw.circle(s,gold,(cx,cy),31,2)
    pygame.draw.polygon(s,gold,[(cx,cy-21),(cx+15,cy),(cx,cy+21),(cx-15,cy)],2)
    def text(t,font,col,x,y):
        img=font.render(t,True,col);s.blit(img,img.get_rect(center=(x,y)))
    text(loc('제1장 완료', 'CHAPTER I CLEARED'),lg,gold,400,GAME_Y+122)
    text(loc('잃어버린 첫 번째 큰 기억을 되찾았다!', 'YOUR FIRST GREATER MEMORY RETURNS'),md,cream,400,GAME_Y+169)
    for i,(sid,old,new) in enumerate(g._memory_reward or ()):
        y=GAME_Y+212+i*43
        box=pygame.Rect(174,y,452,35)
        pygame.draw.rect(s,(34,23,54),box,border_radius=6)
        pygame.draw.rect(s,(138,101,185),box,1,border_radius=6)
        name=ALL_SKILL_DEFS[sid]['name']
        im=md.render(name,True,cream);s.blit(im,(box.x+16,box.y+8))
        text(f'Lv. {old} → {new}',md,gold,box.right-90,box.centery)
    text(loc('다음 목표 · B10의 두 번째 수호자', 'NEXT: THE SECOND GUARDIAN ON B10'),md,lavender,400,GAME_Y+416)
    if getattr(g,'_memory_reward_axeman',False):
        text(loc('새 직업 해금 · 도끼맨', 'NEW CLASS UNLOCKED · AXEMAN'),md,gold,400,GAME_Y+447)
    box=reward_button()
    pygame.draw.rect(s,(68,44,82),box,border_radius=7)
    pygame.draw.rect(s,gold,box,2,border_radius=7)
    text(loc('ENTER · 제2장으로', 'ENTER · BEGIN CHAPTER II'),md,cream,*box.center)
