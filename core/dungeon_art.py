"""Original, cached, presentation-only pixel masonry and combat warning tiles.

No RNG globals, visibility edits, map collision or damage effects. World-space
seeds keep textures stable when the camera scrolls. Bounded caches avoid map
size-dependent memory growth. Built using pygame primitives, no new assets.
"""
from functools import lru_cache
import pygame
from core.constants import TILE_SIZE as TS

def grain(x,y):
    return ((x * 73856093) ^ (y * 19349663)) & 15

def shade(c, amount):
    return tuple(max(0,min(255,k+amount)) for k in c)

def scale(c, factor):
    return tuple(int(k*factor) for k in c)

@lru_cache(maxsize=4096)
def masonry(kind, base, top, bottom, seed, light):
    s=pygame.Surface((TS,TS))
    # Visible tile light gradation is slight so silhouettes remain readable.
    base=shade(base, light+(seed%5)-2)
    top=shade(top,light)
    bottom=shade(bottom,light)
    s.fill(bottom)
    if kind=='wall':
        # Two staggered courses with beveled stone caps and recessed mortar.
        for row in range(3):
            y=(0,10,21)[row]
            starts=(0,16) if (row+seed//4)%2==0 else (0,8,24)
            ends=(*starts[1:],TS)
            for i,(x,end) in enumerate(zip(starts,ends)):
                w=end-x-1
                h=(9,10,10)[row]
                col=shade(base,((seed+row*3+i*5)%9)-4)
                pygame.draw.rect(s,col,(x,y,w,h))
                pygame.draw.line(s,shade(top,-10),(x,y),(x+w-1,y))
                pygame.draw.line(s,shade(top,-20),(x,y),(x,y+h-1))
                pygame.draw.line(s,bottom,(x,y+h-1),(x+w-1,y+h-1))
                if w>10:
                    pygame.draw.line(s,shade(col,6),(x+4,y+3),(x+7,y+3))
        pygame.draw.line(s,top,(0,0),(31,0),2)
        if seed%5==0:
            pygame.draw.rect(s,shade(base,-10),(3,5,5,24))
            pygame.draw.line(s,shade(top,-18),(4,7),(4,26),1)
        if seed%7==1:
            pygame.draw.lines(s,shade(bottom,2),False,[(23,4),(19,10),(22,16),(18,24)],1)
    else:
        # Stone slabs: muted seams and small chips, deliberately quieter than actors.
        s.fill(base)
        pygame.draw.rect(s,shade(base,-10),(0,0,TS,TS),1)
        pygame.draw.line(s,shade(base,10),(1,1),(TS-2,1))
        pygame.draw.line(s,shade(base,6),(1,1),(1,TS-2))
        # Offset secondary stone seams, a broken slab and aged mineral patches.
        if seed%5 in (0,1):
            pygame.draw.line(s,shade(base,-10),(0,15),(31,15))
            pygame.draw.line(s,shade(base,5),(1,16),(30,16))
            pygame.draw.line(s,shade(base,-9),(12,1),(12,15))
            pygame.draw.line(s,shade(base,-9),(21,16),(21,31))
        elif seed%5==2:
            pygame.draw.polygon(s,shade(base,-3),[(3,4),(25,2),(29,12),(22,27),(5,29)])
            pygame.draw.lines(s,shade(base,5),False,[(3,4),(25,2),(29,12)],1)
        if seed%3==1:
            for k in range(4):
                px=4+(seed*3+k*5)%24;py=4+(seed*7+k*3)%24
                pygame.draw.rect(s,shade(base,-5),(px,py,3,2))
        if seed%7==0:
            pygame.draw.lines(s,shade(base,-12),False,[(2,30),(6,22),(14,20),(18,13)],1)
        if seed%3==0:
            pygame.draw.line(s,shade(base,-5),(19,0),(19,8))
            pygame.draw.line(s,shade(base,-5),(19,8),(31,8))
        dx=4+(seed*7)%21;dy=6+(seed*11)%20
        pygame.draw.line(s,shade(base,7),(dx,dy),(min(29,dx+4),dy))
        if seed%4==0:
            pygame.draw.lines(s,shade(base,-7),False,[(4,28),(8,23),(13,22)],1)
        if seed%5==1:
            pygame.draw.rect(s,shade(base,4),(22,20,3,2))
    return s

def draw_masonry(surface, kind, x,y, wx,wy, theme, lit, light):
    v=grain(wx,wy)
    if kind=='wall':
        base=theme['wall_lit' if lit else 'wall_dim']
        top=theme['wall_top'] if lit else shade(base,6)
        bottom=theme['wall_bot'] if lit else shade(base,-7)
    else:
        base=theme['floor_lit' if lit else 'floor_dim']
        top=shade(base,6);bottom=shade(base,-7)
    if not lit:
        # Remembered terrain is low-contrast, preserving tactical focus.
        # Avoid busy brick texture throughout the explored fog.
        pygame.draw.rect(surface, scale(base,0.58), (x,y,TS,TS))
        return
    surface.blit(masonry(kind,base,top,bottom,v,light),(x,y))

@lru_cache(maxsize=64)
def warning_tile(kind, intensity):
    """Shape as well as color distinguish danger from a support cast."""
    s=pygame.Surface((TS,TS),pygame.SRCALPHA)
    col={'boss':(248,76,65),'attack':(255,181,73),'support':(75,222,171)}[kind]
    s.fill((*col,34+intensity*7))
    pygame.draw.rect(s,(*col,218),(0,0,TS,TS),2)
    if kind=='support':
        pygame.draw.rect(s,(*col,178),(13,5,6,22))
        pygame.draw.rect(s,(*col,178),(5,13,22,6))
    else:
        # Perimeter chevrons/hatch, not solid warning paint over sprites.
        for x in (3,13,23):
            pygame.draw.line(s,(*col,154),(x,3),(x+5,8),2)
            pygame.draw.line(s,(*col,154),(x,23),(x+5,28),2)
        if kind=='boss':
            pygame.draw.lines(s,(*col,178),False,[(11,16),(16,11),(21,16),(16,21),(11,16)],2)
    return s

@lru_cache(maxsize=8)
def contact_shadow(boss=False):
    w,h=(54,20) if boss else (26,10)
    s=pygame.Surface((w,h),pygame.SRCALPHA)
    pygame.draw.ellipse(s,(1,4,9,80),(0,0,w,h))
    pygame.draw.ellipse(s,(1,4,9,150),(3,2,w-6,h-4))
    return s

@lru_cache(maxsize=8)
def player_marker():
    s=pygame.Surface((TS,TS),pygame.SRCALPHA)
    pygame.draw.ellipse(s,(2,5,11,145),(1,19,30,12))
    pygame.draw.ellipse(s,(125,200,211,175),(1,19,30,12),1)
    return s

# World-space, deterministic, visibility-respecting atmosphere. No global RNG,
# collision, floor layout, resources, hazard, or combat state changes.
@lru_cache(maxsize=48)
def _sconce_glow(color, frame):
    # Smooth additive lighting, pre-rendered into a bounded tile-aligned texture.
    size=7*TS; c=size//2; r=c
    s=pygame.Surface((size,size));s.fill((0,0,0))
    strength=(1.0,.91,.96,.88)[frame]
    for rr in range(r,0,-2):
        k=(1-rr/r)**1.7*strength
        pygame.draw.circle(s,tuple(int(v*k) for v in color),(c,c),rr)
    return s

@lru_cache(maxsize=64)
def _sconce(color,frame,crystal):
    s=pygame.Surface((TS,TS),pygame.SRCALPHA)
    # Recessed wall bracket with metal edges and 2px-pixel silhouette.
    pygame.draw.rect(s,(19,20,28),(10,7,12,22),border_radius=3)
    pygame.draw.rect(s,(80,78,77),(11,8,10,19),1,border_radius=2)
    pygame.draw.rect(s,(102,83,56),(13,18,6,10))
    pygame.draw.rect(s,(179,147,91),(13,18,2,9))
    hi=tuple(min(255,v+90) for v in color)
    if crystal:
        pygame.draw.polygon(s,tuple(min(255,v*3) for v in color),
                            [(16,2),(23,12),(19,20),(11,20),(9,12)])
        pygame.draw.polygon(s,hi,[(16,3),(18,10),(15,15),(12,11)])
        pygame.draw.line(s,(239,249,255),(16,5),(16,11),2)
    else:
        tip=(9,7,5,8)[frame]
        pygame.draw.polygon(s,(213,92,32),[(9,17),(11,11),(15,tip),(17,9),(21,7+(frame%2)*3),(23,14),(21,20),(12,20)])
        pygame.draw.polygon(s,(255,185,65),[(12,17),(14,10),(17,8+frame%2),(19,15),(20,19),(14,20)])
        pygame.draw.polygon(s,(253,238,150),[(15,18),(16,12),(18,15),(18,19)])
    # Small rising ember/spark constrained to the same visible wall tile.
    sx=11+(frame*3)%10;sy=2+(3-frame)*2
    pygame.draw.rect(s,(225,205,148) if not crystal else (174,232,249),(sx,sy,2,2))
    return s

def _edge_mask(d,x,y):
    from map.tile import TileType
    mask=0
    for bit,dx,dy in ((1,0,-1),(2,-1,0),(4,0,1),(8,1,0)):
        nx,ny=x+dx,y+dy
        if d.in_bounds(nx,ny) and d.tiles[ny][nx].tile_type==TileType.WALL:
            mask|=bit
    return mask

@lru_cache(maxsize=64)
def _edge_shadows(mask):
    s=pygame.Surface((TS,TS),pygame.SRCALPHA)
    # Contact occlusion under masonry, not a solid obstacle graphic.
    for i in range(6):
        a=48-i*7
        if mask&1:pygame.draw.line(s,(5,8,15,a),(0,i),(31,i))
        if mask&2:pygame.draw.line(s,(5,8,15,a),(i,0),(i,31))
    if mask&4:pygame.draw.line(s,(135,136,120,30),(2,30),(29,30))
    if mask&8:pygame.draw.line(s,(135,136,120,24),(30,2),(30,29))
    return s

def draw_atmosphere(s,d,cx,cy,theme,floor,ticks,prologue=False):
    from map.tile import TileType
    # Themes keep their base hues; use magical crystals in frost/underwater,
    # forest and arcane worlds (never an underwater flame).
    band=(max(1,floor)-1)//50
    crystal=prologue or band in (1,2,4,5,9,10,11,12,13,14,15,16,17,18,19)
    light=(49,30,11)
    if crystal:
        light=(18,38,51) if band in (2,9,10) else (23,45,23) if band==1 else (37,23,50)
    if prologue:light=(32,18,47)
    w,h=s.get_size();tw=w//TS+1;th=h//TS+1
    lamps=[]
    for wy in range(max(0,cy-3),min(d.height,cy+th+3)):
        for wx in range(max(0,cx-3),min(d.width,cx+tw+3)):
            tl=d.tiles[wy][wx]
            if not tl.visible or tl.tile_type!=TileType.WALL:continue
            if prologue:continue # the prologue already has its own torch sprites.
            # Deterministic spacing along room boundary, not on trapped/special terrain.
            candidates=[]
            for dx,dy,mod in ((0,1,wx),(1,0,wy),(-1,0,wy),(0,-1,wx)):
                nx,ny=wx+dx,wy+dy
                if (mod+(wy if dy else wx)*2)%6==0 and d.in_bounds(nx,ny):
                    nb=d.tiles[ny][nx]
                    if nb.visible and nb.tile_type==TileType.FLOOR:candidates.append((dx,dy))
            if candidates:
                # North and side walls only; avoid dense corner mounts.
                lamps.append((wx,wy))
    for ty in range(th):
        for tx in range(tw):
            wx,wy=cx+tx,cy+ty
            if not d.in_bounds(wx,wy):continue
            tl=d.tiles[wy][wx]
            if not tl.visible or tl.tile_type!=TileType.FLOOR:continue
            mask=_edge_mask(d,wx,wy)
            if mask:s.blit(_edge_shadows(mask),(tx*TS,ty*TS))
            # A few slow drifting dust pixels, deliberately low contrast.
            seed=grain(wx,wy)
            if seed in (0,5):
                phase=(ticks//210+wx*3+wy*5)%17
                qx=tx*TS+6+(seed*5+phase)%20;qy=ty*TS+8+(16-phase)%17
                pygame.draw.rect(s,(81,79,73) if not crystal else (74,83,99),(qx,qy,1,1))
    for wx,wy in lamps:
        frame=(ticks//160+wx*3+wy)%4
        halo=_sconce_glow(light,frame)
        # Tile-level clipping guarantees darkness outside explored visibility and
        # prevents lights/dust from overwriting doors, traps or warning overlays.
        for dy in range(-3,4):
            for dx in range(-3,4):
                nx,ny=wx+dx,wy+dy
                sx,sy=(nx-cx)*TS,(ny-cy)*TS
                if not (0<=sx<w and 0<=sy<h and d.in_bounds(nx,ny)):continue
                tile=d.tiles[ny][nx]
                if tile.visible and tile.tile_type in (TileType.WALL,TileType.FLOOR):
                    s.blit(halo,(sx,sy),((dx+3)*TS,(dy+3)*TS,TS,TS),special_flags=pygame.BLEND_RGB_ADD)
        sx,sy=(wx-cx)*TS,(wy-cy)*TS
        if 0<=sx<w and 0<=sy<h:
            s.blit(_sconce(light,frame,crystal),(sx,sy))
