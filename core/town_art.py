"""Town-specific original pixel art. Render only; no terrain or RNG mutation."""
from functools import lru_cache
import pygame
from core.constants import TILE_SIZE as TS
from map.tile import TileType

def _shade(c,n):
    return tuple(max(0,min(255,v+n)) for v in c)

def _seed(x,y):
    return ((x*73856093)^(y*19349663)) & 31

def ground_kind(x,y):
    # Existing marked bridge openings, facility axes and portal court only.
    if y in (56,57) and 5<=x<125: return 'bridge'
    if 15<=x<=30 and 40<=y<=53 or 83<=x<=113 and 42<=y<=54: return 'soil'
    if 51<=x<=77 and 33<=y<=48 or 58<=x<=70 and 83<=y<=90:
        # Outlined court/promenade uses only ground textures (no invisible obstacles).
        if x in (51,77,58,70) or y in (33,48,83,90): return 'border'
        if (abs(x-64)<=2 and 83<=y<=90) or (58<=x<=69 and 35<=y<=41):
            return 'ceremony'
        return 'plaza'
    if abs(x-64)<=2 or (7<=x<=122 and (abs(y-20)<=1 or abs(y-50)<=1 or abs(y-66)<=1)):
        return 'path'
    return 'grass'

@lru_cache(maxsize=1024)
def _tile(kind,seed):
    s=pygame.Surface((TS,TS))
    if kind=='grass':
        base=_shade((40,64,48),seed%7-3)
        s.fill(base)
        for i in range(5):
            x=3+(seed*7+i*11)%26; y=3+(seed*11+i*7)%26
            pygame.draw.line(s,_shade(base,10),(x,y),(x-1,y-2))
            pygame.draw.line(s,_shade(base,-8),(x+1,y+2),(x+3,y+2))
        if seed%7==0:
            pygame.draw.rect(s,(114,108,63),(20,7,2,2))
    elif kind in ('plaza','path','wall','border','ceremony'):
        base={'plaza':(116,106,86),'path':(103,91,70),'wall':(88,82,72),'border':(75,76,66),'ceremony':(124,113,88)}[kind]
        s.fill(_shade(base,-25))
        for row in range(4):
            y=row*8
            starts=range(-8 if row%2 else 0,32,16)
            for j,x in enumerate(starts):
                col=_shade(base,(seed+row*7+j*3)%13-6)
                pygame.draw.rect(s,col,(x,y,15,7))
                pygame.draw.line(s,_shade(col,13),(x,y),(x+14,y))
                if (seed+row+j)%4==0:
                    pygame.draw.line(s,_shade(col,-9),(x+4,y+4),(x+7,y+4))
        if kind=='ceremony':
            pygame.draw.lines(s,(144,127,91),True,[(16,5),(27,16),(16,27),(5,16)],1)
            pygame.draw.rect(s,(158,137,96),(14,14,4,4))
        if kind=='wall':
            pygame.draw.line(s,(120,112,93),(0,1),(31,1),2)
    elif kind=='bridge':
        s.fill((78,53,35))
        for y in range(0,32,8):
            col=_shade((151,108,65), (seed+y)%11-5)
            pygame.draw.rect(s,col,(0,y,32,7))
            pygame.draw.line(s,_shade(col,20),(0,y),(31,y))
            pygame.draw.line(s,_shade(col,-20),(7,y+4),(21,y+4))
            for x in (3,28): pygame.draw.rect(s,(69,59,45),(x,y+2,2,2))
    else:
        base=_shade((79,57,39),seed%9-4)
        s.fill(base)
        for i in range(5):
            x=(seed*7+i*11)%27;y=(seed*5+i*9)%27
            pygame.draw.line(s,_shade(base,9),(x,y),(x+3,y))
    return s

@lru_cache(maxsize=2048)
def _water(seed,edges,phase):
    s=pygame.Surface((TS,TS));base=_shade((29,79,98),seed%7-3)
    s.fill(base)
    for i in range(4):
        x=2+(seed*5+i*9+phase*2)%21;y=3+(seed*3+i*7)%26
        pygame.draw.line(s,(56,117,130),(x,y),(x+7,y))
        pygame.draw.line(s,(38,94,116),(x+3,y+2),(x+9,y+2))
    # Foam follows real water boundaries. No beach/depth gameplay changes.
    for bit,r,inner in ((1,(0,0,32,4),(0,4,32,1)),(2,(28,0,4,32),(27,0,1,32)),
                        (4,(0,28,32,4),(0,27,32,1)),(8,(0,0,4,32),(4,0,1,32))):
        if edges&bit:
            pygame.draw.rect(s,(89,125,100),r)
            pygame.draw.rect(s,(124,166,150),inner)
    return s

def draw(s,scene,tile,x,y,wx,wy,ticks):
    tt=tile.tile_type
    seed=_seed(wx,wy)
    if tt==TileType.WATER:
        edges=0
        for bit,dx,dy in ((1,0,-1),(2,1,0),(4,0,1),(8,-1,0)):
            nx,ny=wx+dx,wy+dy
            if not scene.dungeon.in_bounds(nx,ny) or scene.dungeon.tiles[ny][nx].tile_type!=TileType.WATER: edges|=bit
        s.blit(_water(seed,edges,(ticks//260)%4),(x,y))
        return True
    if tt==TileType.FLOOR:
        s.blit(_tile(ground_kind(wx,wy),seed),(x,y));return True
    if tt==TileType.WALL:
        # Solid tree/bench props retain collision but do not look like masonry.
        deco=any((wx,wy) in scene._deco[k] for k in ('tree','bench','barrel','stall'))
        s.blit(_tile(ground_kind(wx,wy) if deco else 'wall',seed),(x,y));return True
    return False

@lru_cache(maxsize=1)
def tree():
    s=pygame.Surface((32,32),pygame.SRCALPHA)
    pygame.draw.ellipse(s,(8,20,14,115),(3,22,27,8))
    pygame.draw.rect(s,(65,43,27),(13,17,7,13))
    pygame.draw.rect(s,(128,88,48),(14,17,2,11))
    for col,poly in [((21,46,31),[(3,10),(8,4),(13,1),(21,2),(28,8),(30,16),(25,23),(7,23),(1,17)]),
                     ((41,81,48),[(5,10),(11,3),(20,4),(26,10),(25,18),(18,22),(6,19)]),
                     ((58,112,62),[(5,10),(10,6),(16,4),(20,8),(17,13),(11,16),(5,14)]),
                     ((78,133,67),[(10,7),(14,5),(17,7),(14,10),(8,10)]),
                     ((32,67,41),[(17,16),(24,11),(27,15),(24,20),(18,21)])]:
        pygame.draw.polygon(s,col,poly)
    for x,y in ((8,9),(18,8),(12,14),(23,16)):
        pygame.draw.rect(s,(101,147,81),(x,y,2,1))
    return s
