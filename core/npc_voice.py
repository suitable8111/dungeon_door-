"""Original, text-shaped nonverbal village chatter. Not speech or music samples.

Short voiced syllables have independently varied pitch curves, vowel resonances,
and consonant-like attacks. Language-neutral, deterministic, no global RNG.
"""
import math
import hashlib
import unicodedata
from functools import lru_cache

PROFILES = {
    'guide': (245, .92, 1.08),
    'smith': (137, 1.10, .80),
    'merchant': (277, .86, 1.00),
    'inn': (205, 1.04, 1.10),
    'angler': (155, 1.15, .85),
    'advance_master': (170, 1.04, .92),
    'villager_boy': (330, .82, 1.15),
    'villager_farmer': (175, 1.06, .92),
    'villager_granny': (212, 1.18, .88),
    'villager_hunter': (162, .94, .90),
    'villager_scholar': (232, 1.01, 1.04),
}
# F1/F2 resonances in Hz: deliberately stylized vowels (not real voice recordings).
VOWELS=((730,1190),(460,1860),(300,2250),(430,900),(320,730))
VOWEL_MAP=(0,1,0,1,1,1,1,1,3,3,1,1,3,4,4,1,2,4,2,2,2)

def vowel_for(c):
    n=ord(c)
    if 0xAC00<=n<=0xD7A3:return VOWEL_MAP[((n-0xAC00)//28)%21]
    return {'a':0,'e':1,'i':2,'o':3,'u':4}.get(c.lower(),n%5)

@lru_cache(maxsize=384)
def _syllable(profile, vowel, variant, rate):
    base,tempo,tone=PROFILES[profile]
    dur=(.072+.012*(variant%4))*tempo
    count=max(1,int(rate*dur)); form1,form2=VOWELS[vowel]
    # No fixed musical scale or borrowed sequence: small speech-like glides.
    start=base*(.90+.03*(variant%7)); end=base*(1.06-.026*(variant%5))
    phase=0.; data=[]
    # Approximate vowel color by weighting harmonics at the mid-glide frequency.
    mid=(start+end)*.5
    harmonics=[]
    for h in range(1,min(13,int(5200/mid))):
        f=h*mid
        gain=(.12+1.9*math.exp(-((f-form1*tone)/310)**2)+
              1.4*math.exp(-((f-form2*tone)/510)**2))/h**.68
        harmonics.append((h,gain))
    scale=sum(g for _,g in harmonics)
    for i in range(count):
        t=i/max(1,count-1)
        env=min(1.,t/.13,(1.-t)/.20)*(1.-.18*t)
        hz=start+(end-start)*t+base*.065*math.sin(math.pi*t)
        phase+=2*math.pi*hz/rate
        s=sum(g*math.sin(h*phase) for h,g in harmonics)/max(1.,scale)
        # A quiet breath/consonant transient, deterministic and non-musical.
        breath=.045*math.sin(2*math.pi*(2311+13*variant)*i/rate)*(1-t)**5
        data.append(int(32767*.43*env*(s+breath)))
    return tuple(data)

def chatter_pcm(npc_id, text, rate=44100):
    profile=npc_id if npc_id in PROFILES else 'guide'
    clean=[c for c in str(text or '안녕하세요') if not c.isspace() and not unicodedata.category(c).startswith('P')]
    if not clean: clean=list('안녕')
    # Compress visible text into a few nonverbal syllables, not literal reading.
    slots=min(13,max(4,(len(clean)+2)//3))
    picks=[clean[min(len(clean)-1,int(i*len(clean)/slots))] for i in range(slots)]
    seed=hashlib.blake2b((npc_id+'|'+str(text)).encode('utf-8'),digest_size=16).digest()
    out=[]
    for i,c in enumerate(picks):
        variant=(seed[i%16]+i*3)%8
        out.extend(_syllable(profile,vowel_for(c),variant,rate))
        # one longer natural phrase break near the middle
        gap=.018+(.045 if i==slots//2-1 and slots>6 else 0)
        out.extend([0]*int(rate*gap))
    # ensure short fade-to-silence when UI closes
    return out
