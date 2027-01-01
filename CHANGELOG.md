# Changelog

## v3.6.0 — Combat, Clarity & Onboarding / 전투·시인성·초반 안내

### English
- **Korean keyboard controls** — gameplay responds to the physical letter keys when SDL reports Hangul keycodes; character-name, chat and invite input retain their original text handling.
- **A safe practice before the memory battle** — new solo characters can try movement, basic attack and skill inputs in a foe-free arena with no timer. Enter or the Start button begins the original waves with clean HP/SP and practice state discarded.
- **Readable controls when hit** — the dungeon control hint is composited on an opaque, dark matte so that transparent font color cannot turn into a solid pale rectangle; the boss hint remains clear of the HP bar.
- **Art, voice and performance** — polished pixel avatars, monster silhouettes, stone and biome lighting, title and HUD, original short resident babble, and deferred loading of existing soundtrack tracks. A successful three-hit basic chain primes a 20% attack-skill SP discount for four seconds.
- **Basic attack → SP → skill → basic** — basic attack inputs are free in campaign dungeons, successful hits restore up to 10 SP (16 for a melee finisher), adjusted for attack cadence. Misses, props, and additional targets do not multiply recovery. Skills, lunges and backsteps still consume SP; drive cancels remain available.
- **Choose when to spend** — ordinary kills restore 5% of max SP, elites 15%, bosses refill it; kill-chain bonus is capped in campaign. Failed skills refund only their actual charge. Speed Mage retains a meaningful mobility discount, instead of near-free campaign blink.
- **Distinct solo-campaign enemies** — shields mitigate frontal basic strikes without invulnerability; approach from the side, attack during their recovery, or use a paid skill. Flankers use bounded obstacle-aware routes; ranged foes retreat during downtime and mark the attack tile; support casters announce interruptible, limited heals.
- **Readable boss escalation** — participating bosses announce a second phase at half health, alternate their skills, show fixed charge danger and dodgeable hexes, and cannot have their special countdown permanently denied by basic hitstun.
- **Feedback polish** — directional blue shield, amber threat tiles, green healing marks, red boss warnings, phase banner, and separate positions for guard and SP feedback. Existing art and sound assets retained.
- **Unblocked boss exit** — the solo dungeon reward portal no longer occupies a chokepoint required to reach the exit. Existing town portals relocate safely, or are cleared when no safe placement is available.
- Memory prologue, Endless Survival and Daily retain their legacy SP economy. Tactical enemy changes are solo-campaign only; cooperative campaign uses the new basic SP rules with old enemy behavior. Existing saves use the same schema.

### 한국어
- **한글 입력 상태에서도 게임 조작** — 한글 입력기에서 SDL이 자모 키코드를 전달해도 물리 알파벳 키로 스킬과 단축키를 처리합니다. 캐릭터 이름·채팅·초대 코드 입력은 기존대로 유지합니다.
- **기억 전투 전에 안전 연습** — 신규 싱글 캐릭터는 적과 제한 시간이 없는 연습 공간에서 이동·기본 공격·스킬 입력을 익힐 수 있습니다. Enter 또는 시작 버튼을 누르면 연습 상태를 초기화하고 기존 웨이브를 시작합니다.
- **피격 순간에도 선명한 조작 안내** — 던전 조작 안내 문구를 불투명한 어두운 배경에 합성하여 투명 폰트 색이 밝은 직사각형으로 나타나는 현상을 방지합니다. 보스 체력 표시와 겹치지 않도록 유지합니다.
- **아트·주민 음성·성능** — 픽셀 캐릭터·몬스터·석조와 지역별 조명·HUD를 개선하고 주민별 짧은 오리지널 비언어 음성을 추가했습니다. 기존 배경음악 로딩은 필요한 시점으로 미뤘으며, 3타 적중 연계 시 4초 동안 공격 스킬 SP가 20% 할인됩니다.
- **기본 공격 → SP 회복 → 스킬 연계** — 본편 던전에서 기본 공격은 무료입니다. 적중당 최대 SP 10, 근접 3타 피니셔 최대 16을 회복하며 공속에 맞춰 조정합니다. 빗나감·프롭·광역 다단 적중으로 회복이 증식하지 않습니다. 스킬과 런지·백스텝은 SP를 소비하며 드라이브 캔슬은 유지됩니다.
- **자원을 쓸 타이밍의 선택** — 일반 처치 시 최대 SP의 5%, 엘리트 15%, 보스 100%를 회복합니다. 본편 연쇄 처치 회복량을 제한하고 실패한 스킬은 실제 소비량만 환불합니다. 스피드 마법사는 이동기 할인을 유지하지만 본편에서는 SP 소비가 필요합니다.
- **역할별 싱글 던전 몬스터** — 방패병은 정면 기본 공격만 완화하며 측후면, 공격 전후 빈틈, 스킬로 공략할 수 있습니다. 측면형 적은 장애물을 고려해 접근하고, 원거리 적은 공격 사이에 거리를 벌리며 목표 타일을 예고합니다. 지원형 적은 중단할 수 있는 제한된 회복 마법을 사용합니다.
- **읽을 수 있는 보스 전투** — 일부 보스는 HP 절반에서 2단계를 예고하고, 같은 기술을 연속 사용하기보다 교대합니다. 돌진과 저주를 보고 회피할 수 있으며 잦은 기본 공격만으로 보스 특수 패턴을 영구히 막을 수 없습니다.
- **피드백 정리** — 방패 방향의 파란 선, 황색 일반 공격 예고, 녹색 회복 예고, 적색 보스 범위, 2단계 배너와 겹치지 않는 GUARD/SP 표시를 추가했습니다. 기존 아트·사운드는 유지했습니다.
- **수호자 처치 후 출구 보장** — 싱글 던전의 자동 마을 귀환 포탈이 출구로 이어지는 유일한 통로를 막지 않도록 배치합니다. 안전한 위치가 없으면 출구를 우선하고 기존 방해 포탈을 정리합니다.
- 프롤로그·무한 생존·일일 도전의 기존 SP 흐름은 유지합니다. 전술 AI는 싱글 본편 한정이며 협동 본편은 새로운 기본 SP 규칙과 기존 적 AI를 사용합니다. 저장 형식은 변경하지 않았습니다.

**Release candidate:** 검증 빌드는 실제 배포 전 별도 프로필·오프라인 회귀·실제 플레이를 검증합니다.

## v3.5.0 — Echoes of Lost Power / 잊힌 힘의 메아리

### English

- **A playable prologue** — new solo characters begin in a Lv.99 memory arena. Try upgraded skills, combinations and ultimates against three waves before the sealed door strips away the borrowed power.
- **Start again as your own hero** — the character name, class and appearance are retained, but the normal Lv.1 adventure begins with clean stats, inventory, experience and progress. Memory kills and rewards never carry into the campaign.
- **Optional memory guide** — after the first blessing, press H for a brief path cue to the next door, marked foe or first guardian. The map remains hidden until explored.
- **A first-chapter milestone** — clear the B5 guardian and exit to restore up to one rank in each equipped skill. A dedicated reward screen shows the changes, any newly unlocked Axeman class and your next guardian on B10.
- **Choose how you start** — skip the memory with F, or pause to return to the title. Existing saves continue normally; co-op, Daily Challenge and Endless Survival retain their existing start flow.
- New prologue and chapter reward text is localized in English and Korean, with English fallback for other supported languages.

### 한국어

- **직접 플레이하는 프롤로그** — 새 싱글 캐릭터는 Lv.99의 기억 속 투기장에서 시작합니다. 세 차례의 몬스터 웨이브에서 강화 스킬·조합·궁극기를 체험하고, 봉인된 문에서 빌려온 힘을 잃게 됩니다.
- **나만의 영웅으로 재기** — 이름·직업·외형은 유지하면서 능력치·소지품·경험치·진행도를 일반 Lv.1 상태로 초기화합니다. 기억 속 처치나 보상은 본편에 이월되지 않습니다.
- **선택형 메아리 길잡이** — 첫 축복 이후 H키로 다음 문·표식 적·첫 수호자 방향을 잠시 확인할 수 있습니다. 탐험하지 않은 지도는 그대로 가려집니다.
- **제1장의 첫 보상** — B5 수호자를 격파하고 출구를 통과하면 장착 스킬마다 상한 내에서 1레벨을 되찾습니다. 보상 화면에서 실제 상승치, 새 도끼맨 해금 여부, B10 다음 목표를 확인합니다.
- **시작 방식 선택** — F키로 기억 전투를 건너뛰거나 일시정지 메뉴에서 타이틀로 돌아갈 수 있습니다. 기존 저장은 평소처럼 이어지며 협동·일일 도전·무한 생존 시작 방식은 유지됩니다.
- 신규 프롤로그·보상 화면은 한국어 및 영어로 지원되며, 기타 지원 언어는 영어로 표시됩니다.

## v3.4.0 — Forgotten Doors & FEVER

### The first chapter of Dungeon Door

- **Chapter I: Forgotten Doors** — a new opening story, a safe controls introduction, immediate first combat, and the first guardian on B5. The second chapter begins on B6.
- **Three memories** — defeat the first foe and choose a persistent blessing for that character: courage, protection, or wind.
- **Choose your door** — on B1–4, enter a Trial (stronger foes, a marked target and a completion reward), trade health for Treasure, or recover in a Sanctuary. Door effects are stored with the save.
- **More approachable opening** — tighter B1–5 layouts, no traps on B1–2, initial health potions, a balanced first guardian, visible objectives and fewer unavailable HUD rows. Archer and Mage open immediately; Axeman unlocks with the first guardian.
- **Optional WASD control** — move with WASD, use skills with Shift+WASD and combo skills with Ctrl+WASD. Classic arrow movement and WASD skills remain available.
- **Usability fixes** — class role descriptions, clearer potion and scroll labels, consistent pause clicks, and deliberate reward selection (1–3, click or arrows+Enter). Attack spam no longer chooses a reward. Character switching clears stale effects and skill state.
- New chapter text is available in English and Korean; existing languages use English fallback for newly added story text.

### FEVER: break the combo ceiling

Endless Survival's kill chain no longer tops out. Chaining kills used to cap the score multiplier at ×3.0 (20 combo). Now that threshold ignites **FEVER**:
- **Extended multiplier** — past 20 combo the multiplier keeps climbing (+0.1 per kill, up to ×8.0), so a hot streak pays off harder the longer you sustain it.
- **FEVER state** — hitting 20 combo erupts with a banner, gold flash, and screen shake, and your combo window stretches (4.0s → 5.5s) so the blaze is easier to keep alive.
- **Pulsing HUD** — during FEVER the combo meter burns, pulsing between white-hot and flame with an additive glow.
- **Max combo on the results screen**, carried in the run snapshot (and surfaced for co-op/daily too). Fully localized in all 5 languages.

## v3.3.0 — Screen-clearing supply items

Three powerful new consumables drop from Endless Survival supply crates to help you survive the swarm:
- **☄ Meteor Scroll** — calls down an airstrike, hammering every enemy in a wide radius.
- **🌀 Singularity Orb** — a gravity collapse that drags nearby enemies inward and crushes them in one massive burst.
- **❄ Cryo Bomb** — flash-freezes everything on screen for 4 seconds (and chips their health), buying you breathing room.

They scale with your wave and level so they stay useful deep into a run, and they're earned from stage supply drops (Cryo Bomb often, Meteor regularly, Singularity rarely). Fully localized in all 5 languages.

## v3.2.0 — Arena variety & environmental tricks

The Endless Survival arena is no longer one flat field — it fights back and gives you tools:
- **6 arena layouts** — every run rolls one of Open Plains, Pillars, Crossroads, The Ring, Labyrinth, or Islands, each changing how you kite and funnel the horde. The layout name flashes on entry.
- **Explosive barrels** — scattered red barrels detonate when hit, blasting everything nearby and **chain-reacting** into other barrels. Lure a pack next to a cluster and set it off for a massive clear.
- **Lava vents** — vents across the arena telegraph with a pulsing ring, then erupt: enemies caught on them burn, and so do you if you linger. Turn positioning into a weapon.

All deterministic by seed, so Daily Challenge and co-op runs share the same arena, barrels, and vents. Fully localized in all 5 languages.

## v3.1.0 — Endless Survival goes official (shared character)

Endless Survival is now a first-class mode built around your real heroes:
- **Shared character** — pick any of your dungeon characters and drop them into the arena. Your hero's **level and XP are shared** between the dungeon and survival: level up in either mode and the same character grows.
- **Balanced progression (~50/50)** — survival XP is tuned so an arena session advances you at a pace comparable to dungeon diving, so neither mode is the obvious grind.
- **Your save stays safe** — a survival run never changes your inventory, gear, or dungeon floor; only level/XP carry over, and only when you've made progress.
- **New hero-select screen** when you launch Survival, and the menu button now shows your best score.

## v3.0.2 — Co-op augment draft polish

Smoother augment drafts in co-op Survival:
- **Auto-pick countdown** — during a shared draft you now have 12 seconds to choose, shown with a countdown and bar; if the timer runs out, an augment is picked for you so the run never stalls on an AFK teammate.
- **No more solo play while a partner is choosing** — once you've locked in your pick, your input is held until everyone has chosen (the arena is paused for the whole team), instead of letting you wander a frozen arena.

## v3.0.1 — Co-op Survival fixes

Fixes from the first live co-op Survival playtest:
- **Downed teammate no longer freezes the fight** — enemies now chase the nearest *living* party member, so when one player goes down the monsters keep pressuring the survivor instead of stalling or clustering on the downed body.
- **The run now ends on a team wipe** — a client who hits 0 HP now correctly goes "downed" (previously only the host did), so once both players are down the game properly reaches the results screen.
- **No more stray invite code on death** — that was a side effect of the run failing to end (pausing showed the host code); with the wipe fixed it no longer appears.

## v3.0.0 — Co-op Endless Survival (Multiplayer Augments)

The biggest patch yet: **Endless Survival is now playable in co-op.** Team up and hold the arena together, each building your own augments.
- **Co-op mode select** — in the co-op town, the host steps on the portal to choose **Co-op Dungeon** or **Endless Survival**; the whole party drops into the same seeded arena.
- **Your own build, together** — augment drafts pause the arena for the whole team, and each player picks their **own** 3-card draft. A "waiting for partner" prompt shows while someone is still choosing; the run resumes once everyone has picked. Evolutions work per-player too.
- **Host-authoritative waves** — the host runs wave spawning and scoring; enemies stream to every client, and damage is reconciled on the host, so the fight stays in sync. Difficulty scales with party size.
- **Shared team score + revives** — one team score, a dedicated **Co-op Survival** leaderboard (game + Steam), downed-and-revive rescues, and a team-wipe results screen with restart-to-town.
- Fully localized in all 5 languages.

> Note: co-op requires a live 2-player session to experience; solo and Daily Challenge survival are unchanged.

## v2.35.0 — Evolution Codex

A collectible reference for Augment Evolutions, so you can chase every fusion:
- Press **[C]** on the augment draft or the survival results screen to open the **Evolution Codex**.
- It lists all Evolutions with their **recipes always visible** (so you know what to build toward), a **Discovered X / 5** counter, and marks which ones are **active this run**.
- Evolutions you've triggered are permanently recorded across runs — undiscovered ones show as **??????** with just their recipe, turning discovery into a collection goal.

Fully localized in all 5 languages.

## v2.34.0 — Evolution hints in the draft

Augment Evolutions are no longer a hidden surprise — the draft now teaches them:
- When picking a card would **complete an Evolution**, it lights up with a pulsing golden **✦ EVOLVES → [name]** badge, so you know it's a game-changing pick.
- When you already hold one piece of a combo, matching cards show a subtler **✦ [name] nearby** teaser — a breadcrumb toward the fusion.
- Hints stay quiet until they're meaningful (no spam when you own none of a recipe), and disappear once an Evolution has fired.

Fully localized in all 5 languages.

## v2.33.0 — Augment Evolutions

Augments now **fuse**. Collect the right combination in a survival run and they evolve into a golden, run-defining super-augment — with a screen-shaking banner when it triggers:
- **Bloodstorm** (Vampire + Bullet Storm) — your bullet storm becomes a long-range lifesteal barrage.
- **Permafrost** (Frost Aura + Time Warp) — a bigger, harder-biting freeze aura plus a stronger global slow.
- **Cataclysm** (Detonator + Overpower ×3) — on-kill explosions get a wider radius and far heavier damage.
- **Immortal** (Phoenix + Regen ×2) — an extra revive charge and a big regen boost.
- **Warp Titan** (Titan + Berserker Pact) — keep the giant's size and health, but move and swing fast with slashed cooldowns.

Active evolutions show as golden badges on the survival HUD and on the results screen. Fully localized in all 5 languages.

## v2.32.0 — Daily Challenge achievements

Four new achievements reward you for keeping the Daily Challenge habit:
- **Today's Challenger** — complete your first Daily Challenge.
- **Three in a Row** — reach a 3-day streak.
- **Perfect Week** — reach a 7-day streak.
- **Mutator Master** — experience all seven daily Mutators.

Unlocks fire in-game immediately with a toast, and sync to Steam automatically once live. Fully localized in all 5 languages.

## v2.31.0 — Daily Challenge

A brand-new **Daily Challenge** mode — one shared seed a day, the same run for everyone on the planet:
- **Deterministic daily seed** — the arena layout and your starting Augment offer are identical for every player that day (derived from the date), so the leaderboard is a fair head-to-head. Everyone starts at Lv10.
- **Today's Mutator** — each day rotates a run-defining rule that reshapes strategy: *The Swarm* (huge cheap hordes), *Juggernauts* (fewer, beefy hitters), *Frenzy* (blazing-fast enemies + free frost aura), *Boss Rush* (bosses early), *Glass Hell* (glass-cannon enemies), *Vampiric Night* (tanky foes + free lifesteal), and *Titanfall* (you start as a giant vs. heavy ranks).
- **Streaks** — play the challenge on consecutive days to build a 🔥 streak, shown on the menu button and the results screen.
- **Dedicated Daily leaderboard** — its own board (game + Steam), and instant one-click retry of the same day's seed from the results screen.
- Fully localized in all 5 languages.

## v2.30.0 — Augment rarity tiers

Augment drafts now have Common / Rare / Legendary rarities:
- **Weighted draws** — most picks are Common stackables; Rare gimmicks show up regularly; Legendaries are the rare, run-defining jackpots (a Legendary in your draft triggers a gold flash + screen shake).
- **Rarity on the cards** — each augment card shows a colored border and rarity label (gray / blue / gold), and Legendaries get a pulsing glow so a jackpot draw feels special.
- **Two new Legendary augments:**
  - **Phoenix** — revive once on death at 50% HP with a clearing blast and brief invulnerability (plus +15% Max HP). Your get-out-of-death card.
  - **Time Warp** — every enemy on the field is permanently slowed and your skill cooldowns are slashed 40%.
- Fully localized in all 5 languages.

## v2.29.0 — Endless Survival: dopamine scoreboard

Turned the survival scoreboard and feedback up to eleven:
- **Combo score multiplier** — chaining kills without pausing ramps a live multiplier (×1.5 at 5, ×2 at 10, ×2.5 at 15, ×3 at 20+). Every kill floats a "+N" popup and pumps your score.
- **Juiced scoreboard** — a big score that punches/scales up each time it ticks, a live COMBO meter that grows and glows through the RAMPAGE → GODLIKE tiers with a draining timer bar, plus a countdown to your next supply drop.
- **Milestone fireworks** — every 1,000 points triggers a gold screen flash, a "★ N,NNN" banner, and a screen shake; combo tier-ups now punch the screen too.

## v2.28.0 — Endless Survival: stage supply rewards

Survival now rewards you for holding out, on a second axis from the augment drafts:
- **Every 30 seconds you clear a Stage** — reaching a new stage triggers a **supply drop**: full HP + SP restore, a score bonus, and an escalating item package (Infinite Stamina Potions, large health potions, and — on higher stages — Whirlwind Potions and Bombs).
- **Two reward axes** — kills fuel your build via **Augment** drafts; time survived fuels your survival via **Stage** supplies. They stack into ever-crazier runs.
- **Stage tracked & saved** — the HUD shows your current stage and a countdown to the next drop, the results screen reports the stage you reached, and your survivor's best stage is saved to the profile.
- Fully localized in all 5 languages.

## v2.27.0 — Endless Survival leaderboard

Compete for the top survival score:
- **Global "Endless Survival" leaderboard** — your best score is submitted automatically when a run ends, and appears as a new tab in the rankings board (keeps your best; higher is better).
- **View it right from the results screen** — press **[L]** on the survival results screen to jump straight to the Endless Survival leaderboard, then **[ESC]** to return.
- Fully localized in all 5 languages. (Works offline with a local best; global rankings show through Steam.)

## v2.26.0 — Arena terrain: cover & pillars

The arena used to be a flat, empty rectangle, so a swarm could pin you with nowhere to go. It now has **scattered pillars and cover**:
- Randomized obstacle clusters (single pillars, 2×2 blocks, short walls) are strewn across the arena each run — giving you real terrain to kite around, funnel enemies through, and break up big swarms.
- Placement keeps the center (your spawn) and the outer spawn ring clear, with wide lanes between clusters, so enemies always path to you and no area is ever walled off.
- Applies to both Endless Survival and the 60-second Burning bonus stage. Every run's layout is different.

## v2.25.0 — Endless Survival: persistent survivor level

Endless Survival now has a **dedicated survivor character** with meta-progression:
- **Your level carries over between runs** — the first time you enter, you create your survivor; from then on every run starts at your saved level (minimum Lv10). Push further into a run and your **highest level reached is saved** when you die or quit.
- **Shown on the main menu** — the Endless Survival button displays your survivor's name and level, so your progress is visible at a glance.
- **Items are never saved** — only the level (and your survivor's identity) persists. Gear/inventory stays run-only; a proper time/stage-based reward system for items is planned separately.
- The results screen now shows the level you reached and flags when your survivor levels up. Fully localized in all 5 languages.

## v2.24.0 — Level-up refill + unified, expanded Augments

- **Level-up now fully restores HP *and* SP** — every level-up tops off both bars, so pushing into a level-up mid-fight is a real reset button.
- **Every Endless Survival draft is now an Augment draft** — the mid-run reward picks used to be plain stat bumps that felt unlike the flashy augment you chose at the start. Now *all* draws — start and mid-run — pull from the same Augment pool, for one consistent "arena augment" feel throughout the run.
- **Augment roster more than doubled (8 → 17)** — alongside the eight build-defining transforms, there are now nine stackable augments you can pick repeatedly: Overpower, Frenzy, Vitality, Fleet Foot, Evasion, Bulwark, Life Drain, Overclock, and Regeneration. Maxed one-time augments stop appearing so drafts stay fresh. Fully localized in all 5 languages.

## v2.23.0 — Endless Survival: stamina economy

Tuned to keep skills flowing in the arena chaos:
- **Skills cost far less SP in Endless Survival** — stamina drain is cut to ~35% of normal, so you can keep firing abilities instead of waiting on the bar.
- **New item: Infinite Stamina Potion** — grants unlimited SP for 10 seconds (spam every skill freely). It drops randomly from kills in Endless Survival, and you can carry up to **5** at a time. Fully localized in all 5 languages.

## v2.22.1 — Endless Survival: gentler early waves

- **No bosses in the opening waves** — Endless Survival was pulling full boss-tier enemies (Dark Knight, Lich) into the spawn pool from wave 1, which made the start brutal. Bosses now only start appearing from wave 6 onward; the first waves are ordinary mobs so you can find your footing.

## v2.22.0 — Endless Survival: Augments

Inspired by the "pick a game-changing power" feel of arena augment modes, Endless Survival now opens every run with a build-defining **Augment** draft:
- **Choose 1 of 3 at the start** — before the first wave, the arena pauses and you pick one powerful, gimmicky augment that reshapes the whole run (not just flat +stats).
- **Eight augments, distinct playstyles:**
  - **Titan** — grow huge; massive HP & attack, but sluggish.
  - **Glass Cannon** — colossal damage, paper-thin health.
  - **Speedster** — shrink down; blazing move & attack speed, high evasion.
  - **Vampire** — permanently lifesteal a chunk of all damage dealt.
  - **Berserker's Pact** — slashed cooldowns and cranked attack speed, at the cost of all defense.
  - **Bullet Storm** — every skill cast sprays bonus projectiles in all 8 directions, with shorter cooldowns.
  - **Detonator** — each kill triggers an explosion that shreds nearby enemies.
  - **Frost Aura** — enemies around you are permanently slowed.
- Your chosen augment shows on the HUD, and stacks with the mid-run upgrade drafts for wild snowball builds. Restarting rolls a fresh augment choice. Fully localized in all 5 languages.

## v2.21.0 — Endless Survival goes official

Endless Survival graduates from a hidden hotkey to a first-class mode:
- **Dedicated menu button** — a proper "Endless Survival" entry now sits on the main menu (no more secret **V** shortcut), selectable by mouse or keyboard.
- **Level 10 baseline** — runs now start your hero at **Level 10** instead of level 1, so you drop in already durable and the early game is fun rather than punishing. (The old level-1 start was too fragile.)
- **Restart or leave on death** — the results screen now lets you **restart instantly** with the same class (**R**) or head back to the menu (**ESC**), instead of always kicking you out.

## v2.20.0 — New mode: Endless Survival

A brand-new standalone mode built for the "just one more run" itch:
- **Endless Survival** — drop into a single arena and hold out against never-ending, escalating waves of monsters. The longer you last, the faster and tougher they come.
- **Upgrade drafts** — every so often you pick 1 of 3 permanent run upgrades (Iron Vigor / Sharpen / Frenzy / Swiftness / Evasion / Toughness / First Aid), stacking them into a build that snowballs.
- **Score & personal best** — earn score from kills, waves cleared, and time survived; beating your record pops a NEW BEST banner. Death drops you on a results screen.
- **Arcade rules** — you drop in at level 1 with a *fully unlocked, max-level skillset* and a cranked attack speed, so it's about the upgrade drafts and reflexes, not grinding. Runs are self-contained and never touch your story saves.
- Launch it straight from the main menu (press **V**) with any unlocked class. Fully localized in all 5 languages.

## v2.19.0 — Axeman 2nd advancement: Berserker & Stormaxe

The Axeman finally gets its two class advancements (unlocking at Lv40 like every other class) — every one of the four classes now has a full advancement path.
- **Berserker** — a reckless, HP-fueled bruiser. Its signature skill **Blood Rage** replaces Berserk: the more HP you've lost, the harder your attack and lifesteal spike — near death it more than doubles your attack bonus. Big HP and attack, no defense boost: high risk, high reward.
- **Stormaxe** — a mobile swarm-clearer. Its signature **Cyclone** replaces Steel Whirl: a wider spinning AoE that *also* hurls axes in all 8 directions, shredding crowds. Raises attack speed, move speed, and evasion.

Both advancements (and their new skills) are fully localized in all 5 languages.

## v2.18.4 — Tutorial tips extended to town & life content

- The tutorial-tip system from the last update was dungeon-only; it now also covers **town and life content**: your first time near a farm plot, ranch pen, or riverbank, and your first visit to the merchant, blacksmith, or storage chest, each show a one-time tip card explaining what to do.
- Under the hood, the tutorial engine is now designed so any *future* content (new life-sim activities, new modes) can hook in a tip with a single line of code plus two translated strings — no engine changes needed.

## v2.18.3 — New-player onboarding: contextual tutorial tips

- **Contextual tutorial tips** for new players: instead of dumping a wall of hint text into the message log on floor 1 (which most players never read), the game now shows a clear tip card at the bottom of the screen *the first time each situation comes up* — your first move, your first enemy, your first usable skill, your first time low on HP, spotting the exit door, and picking up your first item. Each tip appears only once, ever.
- Tips can be toggled off anytime in the pause menu (**Tutorial Tips: ON/OFF**). With tips off, the old one-line hint summary shows on floor 1 instead. Fully localized in all 5 languages.

## v2.18.2 — Dynamic combat music, all dungeon themes + boss fights

- **Dynamic combat music now covers every dungeon theme (all 20) and boss fights**, not just the one prototype theme — each has its own calm/combat layer pair that live-crossfades based on nearby enemy count (or, during a boss fight, how low the boss's HP is — the music gets more frantic as the boss nears death).
- **First launch after this update will take a bit longer** (music is synthesized in code, no audio files shipped) — after that one-time cost, it's cached and loads instantly on every future launch.

## v2.18.1 — New menu/town music + dynamic combat music (prototype)

- **Main menu theme replaced**: a darker, more subdued "Ominous Throne" composition (deep sub-bass drone, Phrygian half-step tension) instead of the previous bright/heroic theme.
- **Town theme replaced**: a livelier "Wandering Market" — bouncier low end and a busier melody for a more bustling home-base feel.
- **Dynamic combat music (prototype, floor theme 0 only)**: the dungeon soundtrack now layers a calm ambient track and a tense combat track simultaneously, live-crossfading between them based on how many enemies are nearby — music organically intensifies as a fight builds and settles back down once it's over, instead of jumping between fixed tracks. More themes will get this treatment in a follow-up.

## v2.18.0 — Escalating dungeon door gates (50/100/200/500/700/900)

Six new door-gate types layer on top of the floor-20 Bounty Marker, each introduced once and then recurring on every non-boss floor past that point:
- **Floor 50 — Execution Chamber**: defeat 70% of the floor's monsters.
- **Floor 100 — Sealed Choice**: pick 1 of 3 sealed sigils (blind) for a random blessing — or a risky curse that trades HP for a big attack buff.
- **Floor 200 — Double Bounty**: two bounty targets marked at once, both must fall.
- **Floor 500 — Room of Survival**: hold out for 45 seconds while monsters spawn faster.
- **Floor 700 — Arena Gate**: land 5 Drive Cancels in combat.
- **Floor 900 — Trial of the Abyss**: the finale — 2 bounty kills AND 80% of the floor cleared, simultaneously.

Each gate now shows a live progress readout at the top of the screen, and bumping a locked door opens a detailed, town-dialog-style explanation specific to that gate.

## v2.17.17 — Bounty door explains itself

- Bumping into a sealed bounty door now opens a proper town-style dialog box (the "Sealed Door" itself) instead of a one-line toast — it explains the rule and describes exactly what the bounty target looks like (pulsing red ring + diamond mark overhead), fully localized.

## v2.17.16 — Bounty Marker (floor 20+)

- New **Bounty Marker** system: starting floor 20, every non-boss floor spawns one enemy wrapped in a pulsing red aura with a marker overhead — the dungeon door to the next floor stays sealed until it's defeated. The bounty target is tougher (+60% HP) but pays out (3x gold) when it falls. A one-time in-game explainer appears the first time you hit floor 20.

## v2.17.15 — Farming & Ranching get the fishing treatment

- **Crops and livestock now have size/quality too**: every harvest or collection rolls a weight (crops in kg, livestock produce in g/kg/L) biased toward normal-sized with a chance of a big one, grants a **quality-based gold bonus** (Normal/Good/Excellent/Legendary), and tracks your **personal best** per crop/animal — beating your record pops a 🏆 NEW RECORD banner just like fishing.
- The **Fish Codex is now the Life Codex** — press **C** from the angler, farm plot, or ranch pen menus to open it, with three switchable tabs (Fish / Crops / Ranch), each showing discovery progress, catch counts, and personal-best records.

## v2.17.14 — Town Guide menu, categorized

- The **Town Guide** is now a proper categorized menu instead of a random-feeling one-line-at-a-time chat: pick a numbered major category (1–5: Controls, Combat, Dungeon & Growth, Life, Town), then a numbered topic within it (e.g. "3-2. Shop & Enhance"), with the full tip shown right there. Fully localized in all 5 languages.

## v2.17.13 — Town Guide NPC

- New **Town Guide** NPC now stands right next to the portal in town — talk to them (E) for beginner tips. Each conversation cycles to the next tip (movement/combat, dungeon basics, shops & enchanting, advancement, farming/fishing/ranching, quests, storage), looping back to the start once you've heard them all.

## v2.17.12 — Fishing: size records & Fish Codex

- Every fish you catch now has a **random length/weight** (biased toward smaller, with a chance of a big one), shown right on the catch screen.
- Landing your **biggest-ever catch** of a species now flags a **🏆 NEW RECORD** banner.
- New **Fish Codex** (press **C** at the old angler's trade menu): shows every species — undiscovered ones are hidden as **???** — with catch count and personal-best length/weight once discovered, plus overall completion progress.

## v2.17.11 — Magic Vortex follows you, keys swapped

- **Magic Vortex** now follows the mage instead of staying fixed where it was cast, and pressing its key again while it's active detonates it early (same payoff, just on demand instead of waiting out the full 30s).
- **Mage ultimate keys swapped**: **R is now Magic Vortex** (unlocks earlier), **Ctrl+R is now Inferno** (the bigger, later-unlocked ultimate).

## v2.17.10 — Speed Mage blink restored, Mage gets Magic Vortex

- **Speed Mage — W** is back to a true blink (walls ignored, instant teleport) instead of the Flash Dash dash added in an earlier patch; SP cost stays almost free.
- **Mage — Ctrl+R: Magic Vortex** (new): summons a black hole for 30s that drags in every nearby enemy — anything pulled to the center is instantly absorbed and dies. When the vortex collapses, it detonates, dealing damage to everything still in range scaled by how many enemies it absorbed.

## v2.17.9 — Crossbow Master: always-homing shots

- **Crossbow Master** — basic attack (Space) now **always** auto-locks onto the nearest enemy, not just right after Evasive Load (W). The guaranteed-crit+stun bonus still only applies during the primed window.
- **Crossbow Master — Power Shot (D)** now auto-aims at the nearest enemy too (including diagonals — it precisely tracks the real angle instead of snapping to a wrong cardinal direction) and fires ice arrows that slow.

## v2.17.8 — Evasive Load now deals damage

- **Crossbow Master — Evasive Load (W)** now slashes anything it rolls into or lands next to, dealing immediate damage on activation (previously it was a pure repositioning skill with no direct damage, unlike the other advanced classes' W skills). The guaranteed-crit follow-up shot is untouched.

## v2.17.7 — Crossbow Master fix & Annihilator nerf

- **Crossbow Master** — the guaranteed-hit shot after *Evasive Load* (W) no longer requires line of sight to lock on; it was frequently finding no valid target (and silently falling back to a normal shot) once the roll put a wall between you and the enemy. Deadeye (Archer R) still requires line of sight, unchanged.
- **Warrior — Annihilator (R)** nerfed: SP cost during the 15s window is now drastically reduced instead of fully free — you can still run out of stamina if you spam without care.

## v2.17.6 — Arrow Windmill duration

- **Arrow Windmill** (Archer Ctrl+R) is now a **30-second channel**: arrows spin outward every ~0.6s, continuously striking every visible enemy, instead of a single instant burst.

## v2.17.5 — Archer ultimates rework

- **Crossbow Master** — fixed the homing shot actually flying in a straight line instead of tracking its target (the target search and the arrow's flight direction weren't fully wired together); it now genuinely locks on and turns to face whatever it hits.
- **Archer** gets two new signature ultimates:
  - **R — Deadeye**: for 14s, every basic shot auto-homes onto a random nearby enemy (no need to face them), and the basic-attack SP cost drops to almost nothing.
  - **Ctrl+R — Arrow Windmill**: fires a spinning burst of arrows in every direction, striking every visible enemy at once.
  - **Crossbow Master / Twin Bow** fire **ice arrows** for both ultimates — enemies hit get slowed.
- **Speed Mage** — *Flash Dash* SP cost cut even further again.

## v2.17.4 — Homing shot & SP tuning

- **Crossbow Master** — the post-*Evasive Load* homing shot now correctly **locks onto and flies toward the actual nearest target** (including diagonals), turns the character to face it, and won't lock onto enemies hidden behind walls.
- **Speed Mage** — *Flash Dash* SP cost cut even further — practically free.

## v2.17.3 — Skill fixes

- **Fixed:** the new advanced-class skills were accidentally overwriting the **base Warrior's default W/D skills** — Warrior's *Flash Dash* and *Judgment* are back where they belong. (Dual Blade's W and Magic Swordsman's W are now clearly different skills.)
- **Dual Blade** — *Flash Dash* landing now shows a **twin-blade cross flurry** (steel-blue slashes) instead of a magical burst, so it reads distinct from Magic Swordsman.
- **Speed Mage** — *Flash Dash* now costs **almost no SP**, so you can dash around freely.
- **Crossbow Master** — after *Evasive Load* (W), your next shot **homes onto the nearest enemy** (any direction) for a guaranteed critical + stun.

## v2.17.2 — Advanced class skills, reworked

Each second-tier class now has a **signature skill** that plays to its identity:
- **Dual Blade** — *Flash Dash* now **pierces through every enemy** in the path and unleashes an **area finisher** on landing (much wider damage).
- **Magic Swordsman** — new W skill **Elemental Burst**: sets off multiple **random elemental blasts** (lightning / fire / water / wind) around you, each with its own effect.
- **Speed Mage** — skills reworked to feel *fast*: **Flash Dash** (W) replaces the slow blink, and new **Arcane Barrage** (D) rapid-fires a volley of magic bolts.
- **Crossbow Master** — the **roll is now on W** (*Evasive Load*): roll to dodge, then your next attack is a **guaranteed critical** that stuns.

## v2.17.1 — Advanced class fixes & new skill

- **Dual Blade** now shows **both swords when moving left** (the off-hand blade no longer vanishes).
- **Magic Swordsman** now unleashes a **random elemental wave on every attack** — lightning (stagger), fire (burn), or ice/water (slow) — each with its own color.
- **Twin Archer** now visibly fires **two arrows** (a second arrow flies alongside the first).
- **Crossbow Master** gains a new skill **Evasive Load** (D): quickly roll to dodge, then your **next attack is a guaranteed critical that stuns** the target.

## v2.17.0 — Advanced classes fight differently (Phase 2)

Each second-tier class now has a **signature basic attack** — you feel the advancement every swing:
- **Dual Blade** — melee strikes **twice** (main hit + off-hand).
- **Magic Swordsman** — the finishing blow launches a **mid-range mana wave**.
- **Crossbow Master** — bolts **pierce** through every enemy in a line.
- **Twin Archer** — fires **two arrows** for double damage.
- **Battle Mage** — casts a **close-range magic burst** hitting everything within 2 tiles (+ burn).
- **Speed Mage** — the fastest caster alive (move, cast, and SP efficiency).

## v2.16.2 — Advanced weapon silhouettes

- Each advanced class now wields a **distinct weapon**: Dual Blade fights with **two swords**, Magic Swordsman glows with a **purple mana blade**, Crossbow Master carries a **golden crossbow**, Twin Archer draws a **double bow**, Battle Mage adds a **blade to the staff**, and Speed Mage channels a **blue orb**.

## v2.16.1 — Advanced classes look the part

- Advanced classes now **look different**: each subclass has its own **outfit colors**, a pulsing **aura** in its signature color, and **colored basic-attack effects** (Dual Blade & Twin Archer even strike twice). Now it actually feels like an advancement!

## v2.16.0 — Class Advancement (Phase 1)

- **Second-tier classes!** At **level 40**, complete the advancement quest (slay 300 monsters + 3 bosses after Lv40), then visit the new **Class Master** in town to choose your path. **The choice is permanent.**
  - **Warrior** → Dual Blade / Magic Swordsman
  - **Archer** → Crossbow Master / Twin Archer
  - **Mage** → Battle Mage / Speed Mage
  - *(Axeman advancement coming soon)*
- Each advancement grants permanent stat gains suited to its style (HP / ATK / DEF / speed / evasion / SP efficiency) and changes your displayed class.
- *(Phase 2 will add each subclass's unique skills & ultimate.)*

## v2.15.1 — Ultimate timing & readout

- **Cooldown now starts *after* the effect ends** — the ultimate's cooldown timer only begins once its duration (15s / 60s) runs out, so total downtime is duration + cooldown.
- **Active-ultimate label** — while an ultimate is running, a banner at the top shows its name and a live remaining-time countdown with a shrinking bar. Re-activating is blocked until it ends.

## v2.15.0 — Warrior ultimates reforged

- **R — Annihilator** — for **15 seconds, SP is unlimited**. Spam every skill nonstop, like an endless engine of destruction.
- **Ctrl+R — Superhuman** — for **60 seconds**: unlimited SP, **double damage**, and **maxed-out move & attack speed** — plus an instant hit dealing **50% of max HP to every enemy on the floor**.

## v2.14.0 — Gear, vision & UI polish

- **Vision helmets** — new head gear grants extended sight (Scout Helm, +4), and the rare **Helm of True Sight** reveals the entire floor.
- **No more fixed slow/curse traps or pressure plates** — those predictable, always-avoided hazards are gone. In their place, more **Mystery Runes** (random buff/debuff gambles).
- **No forced deposit** — returning to town no longer dumps your inventory into storage. Use storage manually when you want.
- **Item tooltips & comparison** — in the inventory, hover or select an item to see its full stats, and equipment shows a **green/red comparison** vs what you have equipped.
- **Detailed equipment screen** — the gear screen now lays out your full character stats (HP · ATK · DEF · EVA · Move · Attack Speed · Sight).

## v2.13.0 — Quality of life & dopamine

- **Soft death** — dying no longer ends your run. Press **R** to revive in town, then dive back to the floor you reached and try again.
- **Potion quick slots** — the quick bar (1–5) now holds **consumables only**, and identical potions **stack with a count** (no more wasted slots). Equip gear from the inventory (I).
- **Start with 5 Town Portals** — new characters carry 5 return scrolls (one stacked slot) to hop between town and dungeon.
- **Mystery Runes** — new gamble tiles scattered around: step on one for a **random** buff or debuff (speed↑ / attack↑ / slow / attack↓). Risk it?
- **Easier early bosses** — floor-5 boss dialed down to ~55% (ramping back to full by floor 25).

## v2.12.3 — Steam integration (achievements & leaderboards actually connect)

- **Bundled the missing Steam native libraries** (`steam_api64.dll`, `libsteam_api.dylib`, and a freshly-built universal `SteamworksPy.dylib` for macOS). Previously the builds shipped *without* these, so Steam never connected — achievements stayed local-only and leaderboards were always "offline".
- **Auto-writes `steam_appid.txt`** at startup (required by the Steam binding) and installs SteamworksPy on the macOS build.
- With this, Steam achievements should pop and global leaderboards should populate on a Steam-launched build.

## v2.12.2 — Ranking polish & Steam fix

- **Ranking arrows** now draw as real ◀▶ / ▲▼ icons (previously showed as boxes in the pixel font). ◀▶ changes the leaderboard, ▲▼ toggles Global/Friends.
- **Steam leaderboards** now reuse the achievements' Steam connection instead of initializing a second time (which likely caused the "offline" state), and Steam callbacks are pumped each frame so global results can arrive.

## v2.12.1 — Fix

- **Fixed** the Hall of Fame monument rendering as a long stretched pillar down the screen (a draw-height bug). It's now a compact marble stand.

## v2.12.0 — Global rankings (Hall of Fame)

Compare your runs with the whole world.

### Hall of Fame 🏆 (in town)
- A new **Hall of Fame** monument in town — press **E** to open the global rankings.
- **Leaderboards**: Deepest Floor (overall), Deepest Floor per class (Warrior / Archer / Mage), and Highest Level. Switch with **◀▶**, toggle **Global / Friends** with **▲▼**.
- Your best run is submitted automatically as you descend; your row is highlighted in the list.
- Powered by **Steam Leaderboards** — works offline too (shows your own record).

### Quality of life
- **Version shown on the title screen** (bottom-right) so you always know which build you're on.
- **Save in town, resume in town** — quitting from the village now brings you back to the village, not the dungeon.
- **A dedicated, peaceful town theme** now plays in the village instead of dungeon music.

## v2.11.0 — More achievements & full localization

Lots more to chase, in every language.

### 14 new achievements 🏆
- **Level milestones** — Seasoned (40), Elite (60), Champion (80), Pinnacle (max 99).
- **Deep descent** — Centurion Depth (100), Deep Delver (250), Halfway Down (500), The Bottom (999).
- **Village life** — First Harvest, Green Thumb (100 crops), First Catch, Master Angler (50 fish), Ranch Hand, and Homesteader (farm + fish + ranch).
- Brings the total to **38 achievements**, each with a hand-drawn icon (unlocked + locked).

### Localized 🌏
- All achievement names & descriptions localized to **Korean, Japanese, Simplified Chinese, and Russian** (via Steam localization tokens).

## v2.10.0 — Co-op content & Achievements

Playing together now has stakes, goals, and bragging rights.

### Never leave a friend behind 🩹
- **Downed & revive.** In co-op, dropping to 0 HP no longer ends your run — you're **downed** with a 45-second timer. A partner just has to **stand next to you** and a revive meter fills; you're back on your feet at 40% HP.
- **Second chances.** If the timer runs out you become a **spectator** instead of dying outright — and you **revive automatically when the party descends** to the next floor.
- **Party wipe only when everyone's down.** The run ends only if the whole party is downed/out at once.

### Mercenary Guild Board 📜 (multiplayer only)
- A new **board in town** hands out **co-op-only contracts** — active only while you're in a party:
  - **Party Bounty** — slay 50 monsters together → gold + enhancement stones
  - **Bond of Brothers** — revive fallen allies 3 times → accessory
  - **Descent Together** — reach floor 5 as a party → big reward
- Contracts unlock in a chain and their progress rides along in your save.

### Steam Achievements 🏆
- **8 new achievements**, most of them co-op:
  - *Hundred Together* (100 co-op kills), *Brother in Arms* (first revive), *Leave No One Behind* (10 revives)
  - *An Hour Together / Steadfast Duo / Party Forever* (1h / 3h / 5h of co-op)
  - *Guild's Trust* (first board contract), *Giant Slayers* (kill a boss in co-op)

> Achievements unlock locally and sync to Steam automatically. New API names must be registered on the Steamworks partner site: `ACH_COOP_KILLS_100`, `ACH_REVIVE`, `ACH_REVIVE_10`, `ACH_COOP_1H`, `ACH_COOP_3H`, `ACH_COOP_5H`, `ACH_COOP_QUEST`, `ACH_COOP_BOSS`.

## v2.9.5 — Multiplayer (beta): See your ally fight

- **Party combat effects are now shared** — when your co-op partner swings, shoots, or casts, you see their attack pose and the swing/bolt effect, not just a standing avatar. Makes fighting side by side feel alive.

## v2.9.4 — Multiplayer (beta): Recent codes & help

- **Remembers your recent invite codes** — they're saved between sessions, pre-filled on the multiplayer screen, and one click re-enters one.
- **How-to-play window** — tap the ⓘ on the multiplayer screen for a quick guide to hosting, joining, and playing together.

## v2.9.3 — Multiplayer (beta): Friendlier join

- **Character-select popup** after hosting or joining — pick your hero from a focused window. No characters yet? It tells you to create one first (and lets you).
- **Invite codes auto-uppercase** as you type, so they're easier to enter.

## v2.9.2 — Multiplayer (beta): Co-op join fix

- **Fixed** co-op joining via **Continue** (an existing character): the town and dungeon could render on top of each other and players couldn't see one another. Continuing a save now resets the scene cleanly before entering the shared town.

## v2.9.1 — Multiplayer (beta): Invite Codes & Easy Join

Joining a friend just got a lot friendlier.

### Invite codes 🎟️
- **Share a 13-character code instead of an IP.** Host a game and your invite code appears on screen — hand it to a friend, they paste it in, done.
- **Auto internet access (UPnP).** When you host, the game asks your router to open the door automatically. If it works, your code is reachable **over the internet**; if not, you'll see it's same-network only. No manual port forwarding.

### Join anytime 🚪
- **Join from inside the town** — no need to be on the title screen. Open the pause menu (**ESC**) → **Join a friend** → paste the code, and you're pulled straight into co-op.
- **Copy your code from the pause menu** — hosts can grab their invite code again mid-game with one click.

> Still LAN / direct-connect under the hood; UPnP extends it to the internet on supported routers. True everywhere-play (CGNAT, no port-forward) arrives with Steam networking.

## v2.9.0 — Multiplayer (beta): Dungeon Co-op

Take the fight downstairs together. The dungeon is now a two-player hunt.

### Descend as a party ⚔️
- From the shared town, the **host steps through the portal** and the whole party drops into the dungeon — at the **lowest floor** anyone in the party has reached, so no one is left behind.
- **Host leads the descent** — step through the door and everyone travels to the next floor together, on the exact same map.
- **Shared vision** — the fog of war lifts around every party member, on the map and the minimap.

### Hunt together 🩸
- **Enemies are in sync** — you both see the same monsters in the same place, and you both chip them down. Whoever lands the blow, the kill counts for the party.
- **Enemies fight back on both fronts** — monsters chase the nearest hero, so split up at your own risk.
- **Tougher by design** — dungeon monsters hit harder and take more punishment in co-op, and **bosses are extra beefy**.

### Share the spoils 💰
- **Loot drops for everyone to see** — walk over an item to grab it; no double-picks, first one there keeps it.
- **Gold and XP are shared** — every kill pays out to the whole party, so you both level up together.
- **Destructible cracked walls stay in sync** — bomb one open and the passage appears for both of you.

> Dungeon co-op is beta and runs over LAN / direct connect (`mp-host` / `mp-join`). Steam friend-invites are still on the way.

## v2.8.0 — Multiplayer (beta): Town Co-op

Bring a friend into town. The homestead is better with two.

### Play together 🤝
- **Multiplayer (beta)** button on the main menu — **Host a game** or **Join a friend** by IP, then pick your save character and drop into a shared town.
- **LAN / direct connect** — no dedicated server needed. Host and join over the same network (TCP), with your friend appearing right beside you, nameplate and all.
- Also launchable from the terminal: `mp-host` / `mp-join <ip>`.

### Shared homestead 🌱🐄
- **One farm, tended together** — plant, water, and harvest the same plots. Whoever harvests keeps the crop; the field stays in sync for both of you.
- **Shared ranch** — buy, feed, and sell livestock together; pens update live for everyone.
- The host owns the world state, so crops and animals never desync.

### Town chat 💬
- Press **T** to chat — messages pop as **speech bubbles** over each hero's head and scroll in a feed at the bottom.

> Multiplayer is an early beta focused on the town. Dungeon co-op and Steam friend-invites are on the way.

## v2.7.0 — Homestead: Farm, Fish & Ranch

The town becomes a life of its own — grow crops, cast a line, and raise a barnyard of your own.

### Interactive Farm 🌱
- **Tend your plots** from a popup menu: sow, water, harvest, or uproot. Watered crops grow each time you return to town.
- **Harvest into food** — wheat/tomato/pumpkin/carrot become healing dishes (bread, soup, pie, stew), plus gold and a farming milestone bonus every few harvests.
- **Seeds** drop from harvests — use a seed on an empty plot to plant that exact crop.
- **Rare plants** occasionally sprout at harvest (higher-value crops = better odds).
- **Ancient Altar** — offer rare plants for **permanent ATK / DEF / EVA boosts** that survive death and carry across runs, or exchange a stockpile for a tier of **ancient weapons**.

### Fishing 🎣
- **Riverbank fishing** — a two-beat minigame: hook on the bite, then **reel by landing the cursor in the green band**. Rarer fish reel faster and narrower.
- **6 species across 4 grades** (common → legendary Ancient Fish), with weighted rarity and grade payouts.
- **Grilled fish** joins your harvest stash as a healing food.
- **Old Angler** by the river trades your catch (by grade) for **ancient relic accessories**.

### Ranch & Chicken Farm 🐄🐔
- **A fenced ranch** on the east side — buy livestock (chicken, sheep, pig, cow), feed them, and **collect eggs, milk, mutton, and pork belly**. Animals stay for renewable production.
- **A lively chicken farm** next door with a wandering flock.
- Pen animals now **mill about** their pens instead of standing still — and none of them escape the fence anymore.

### Inventory Categories 📦
- **Category tabs** — All / Gear / Items / Harvest, with count badges and per-item accents. Switch by mouse, Tab, or the arrow keys.
- **Real item icons** — fish, seeds, bread, pie, egg, milk, and meat no longer all look like potions.

## v2.6.0 — The Axeman & a Living Town

A brand-new class, and a town that finally feels like a real place to call home.

### New Class: Axeman 🪓
- **Axeman** — a fourth class wielding a two-handed axe: massive damage but a slow, weighty swing. Unlock him by reaching **Level 30** and clearing **floor 40**.
  - **W · Axe Throw**: hurl your axe in a line; it sticks in the ground. Walk over it to **recall it (+SP) and throw again instantly** — or throw a fresh one and eat a 10s cooldown.
  - **S · Berserk**: surge your attack speed + lifesteal to offset the slow swing.
  - **D · Leap Smash**: leap in and smash the landing zone.
  - **R · Ragnarok**: a few seconds of **full invincibility** — boosted move speed, a burning aura that damages everything you touch, and mid-range sweeping swings.
  - Physical enhanced skills replacing the mage combos: **Axe Storm**, **Earthbreaker**, **Berserker's Charge**.
  - Heavy dedicated axe-swing animation with dust and shockwaves.
- **Pet summon key (V)** — summon or dismiss your pet on demand.

### A Living Town 🏘️
- **Massively expanded town** (roughly 4× bigger) with districts, streets, a **river crossed by bridges**, a central fountain and hero **statue**, and crowds of wandering townsfolk.
- **Farm** with crop fields and animals — chickens, cows, sheep, and pigs roaming about.
- **Varied houses**: triangular roofs, doors, and big windows — some L-shaped, each with a unique interior. Walk through the door and the roof lifts to reveal the room inside.
- **Themed interiors**: the inn, smithy (forge & anvil), the market stocked like a grocery, and the warehouse loaded with crates — each looks the part. **Shop signs** mark every store.

### Your Home 🏡
- **My Home** — your own house by the farm. Interact with the planning board to **redecorate** (5 interior styles: cozy, noble, rustic, study, garden), saved permanently.
- **Home storage** — stash up to **100 items** right from home.
- **Boss trophies** — clear boss floors and watch a shelf of trophies fill your home, one gem-topped cup per boss floor conquered.

### Quality of life
- **Storage stacking** — identical items now stack with a count (×N) on both the carried and stored sides.
- **Minimap** auto-scales for the big town and shows NPC markers.

## v2.5.0 — The Ever-Changing Depths

No two floors alike anymore — the dungeon now reshapes its very skeleton, hides gambles and vaults, and can collapse under your feet.

### A dungeon that's never the same twice
- **Alternate layout archetypes**: every floor is built from one of four skeletons — scattered **rooms**, organic **caverns**, a central **arena** with satellite rooms, or a grand **hall** gallery. Themes lean toward fitting shapes (nature → caves, fortresses → halls, tombs → arenas).
- **Loop connections**: extra corridors weave cycles into the map, so there's always a way to circle around, kite, and escape — no more dead-end trees.
- **Biome terrain**: swamps and sunken cities grow **water lakes**, forests scatter **trees and ponds**, and castles raise **pillared halls** — all guaranteed traversable.
- **Prefab set-pieces**: hand-built special rooms drop in occasionally — a rounded **arena**, a **pillar cross-hall** of cover, or a **moat treasure room** (island loot across a water moat with a bridge).

### Risk, reward, and ruin
- **Mystery Box (collapse altar)**: touch it and gamble — **jackpot** (a gold windfall or a rare weapon) or **collapse**, where the floor caves in from the far edges and you sprint for the stairs. Escape to claim gold, stones, and gear; an exit arrow and a fully revealed map keep you oriented.
- **Keys & locked vaults**: find a **Vault Key** on the floor to open a sealed treasure room packed with premium gear. Optional, and never in your way to the exit.
- **Bombs & cracked walls**: throw bombs to blast open **cracked walls**, revealing hidden treasure rooms and secret shortcuts — and your finishers and ultimates shatter them too.

### Quality of life
- **Small name labels** (localized) on interactive objects — Mystery Boxes, locked vaults, shops, and nearby items — so you always know what you're looking at.

## v2.4.0 — The Mage & the Living Dungeon

A whole new class, dungeons that fight back, and a reason to descend forever.

### New Class: Mage 🧙
- **Mage** — a fragile, high-ceiling ranged caster built around **damage-over-time and summons**.
  - **Arcane bolts**: free elemental attacks that ignite enemies (burn DoT).
  - **W · Arcane Blink**: teleport *through walls* up to range — at a high SP cost.
  - **A · Flame Pool**: lay a burning zone on the ground; enemies inside keep taking damage.
  - **D · Summon Familiar**: conjure spirits that auto-attack nearby foes for a while.
  - **R · Inferno**: blanket the whole screen in flame zones, ignite every enemy, and call in extra familiars.
  - Robe-and-staff look on the creation screen and in the dungeon.
- **New systems** powering it: enemy **burn** status, ground **DoT zones**, and temporary **summons**.

### Class Unlocks
- **Archer and Mage are now earned**: start as the Warrior, reach **Level 20** and **clear floor 20**, and both advanced classes unlock permanently — with a celebratory banner.
- The character creation screen shows locked classes with their unlock requirement.

### The Living Dungeon (dynamic hazards)
- **Shifting walls**: real-time gates in corridors open and close on a rhythm — read the pattern and dash through. Get caught and you're crushed (and shoved aside).
- **Cyclic spike traps** in narrow passages: they rise and retract — time your run or take the hit.
- **Web** (slow) and **curse** (attack-down) traps in open rooms.
- **Pressure plates**: step on one for a gold + power reward that also flings every shifting wall open for a few seconds.
- **Conveyor belts** are faster and stronger — and can shove you straight into a trap.

### Dungeon Journal, reimagined
- The conquest journal (**J**) is now a **visual gallery**: each region is a palette-driven mini dungeon-door scene, with clear counts, region colors, and locked regions shown behind a padlock.

### Descend deeper, grow stronger
- **Dungeon Tokens**: every floor cleared grants a token (Attack / Haste / Guard) that passively boosts your stats while held (with sensible caps).
- **Class supply**: every 10 floors drops a piece of class-appropriate gear, scaled to your depth.

### Fixes & polish
- Fixed a **purple rectangle artifact** behind the COMBO label (and the quest-clear banner) on some systems.
- Refreshed all **Steam store art** with 2D pixel key art of the real hero and enemy roster.

## v2.1.0 — Quests & the Living Town

The town comes alive, and the villagers have stories to tell.

### Quests
- **Quest chains**: villagers now offer follow-up quests as you complete their first — Little Hans and Farmer Bram each have a two-part chain.
- **Villagers arrive as you descend**: new townsfolk appear as you reach deeper floors — Garo the Hunter (floor 5, elite bounties) and Scholar Isolde (floor 8, reach floor 20).
- **New objective type**: elite-variant bounties (`kill_elite`).
- **Classified Quest Log** (Q): grouped into In Progress / Available / Locked (with `???` teasers showing unlock conditions) / Completed.
- **Flashy quest clear**: reporting a finished quest triggers a full-screen QUEST CLEAR celebration — golden radial burst, reward banner, gold flash, slow motion, particle fountain, and fanfare.

### A Living Town
- **5× bigger town** (66×49): multiple shops and houses, a central fountain, a park, lamps, flower beds, market stalls, benches, and barrels. The camera pans as you explore.
- **NPCs wander naturally** around their homes, pausing to look your way when you come close.
- **Small talk**: chat with villagers even when they have no quest — each has their own personality, fully localized in all 5 languages.
- **Fixed**: the return portal and an NPC could occupy the same tile.

## v2.0.0 — The Town & Action Overhaul

The biggest update yet: real action combat, a living town hub, quests, durability, and a full loot-dopamine layer. The game loop is transformed.

### Action Combat 2.0
- **3-hit combo chains**: rapid Space attacks flow slash → reverse slash → **finisher** (160% + knockback + impact frame). Bump attacks join the chain.
- **Command actions**: forward+Space = **Lunge Thrust** (dash-in, 2-tile pierce), back+Space = **Backstep Slash** (hit & retreat with afterimages).
- **Drive Cancel**: 3-pip gauge — cancel attack recovery into any skill for +15% damage. "CANCEL!" callout, afterimages, spark.
- **Stamina (SP) system**: every attack/skill costs SP shown next to HP; regen is delayed 0.9s (spam = exhaustion). **Kills refund SP** (15% / elite 30% / boss 100%) — skilled aggression sustains itself. W/A/S/D skills now cost SP instead of cooldowns; Efficiency enchant reduces SP costs; SP cost reduction also scales with level and light gear.
- Procedural action poses + sword smear frames + screen-wide impact flash — no sprite sheets needed.

### Town Hub & Quests
- **Town**: buildings, well, lamps, trees — Inn (rest + max-HP meal buff), Smithy (gold enhance + repair), General Store (cheap consumables), and a **Personal Stash** (permanent storage that survives death, expandable 30→90 slots).
- **Portals**: Return Scrolls or boss kills open a town portal; your dungeon (enemies, map, position) is preserved exactly and resumes on re-entry. Loot auto-banks on arrival.
- **Quests**: villagers offer story quests via a dialogue box (accept/decline, typewriter text) — monster culling, centipede menace, rescue the girl on floor 10. Press **Q** for the quest log; objectives track in real time on screen.

### Durability
- Armor wears when you get hit (dodges don't), weapons wear when you land hits. Broken gear stays but stops working until repaired (smith gold repair / field Repair Kits). Durability bars everywhere: equipment screen, side panel, smithy, inventory, stash.

### Dopamine Layer
- Loot explosions with **coin magnetism** and rolling gold counter; item drops reveal with **rarity ceremonies** (common→epic light pillars, chimes, colored name pops) and magnet pickup.
- **Treasure Goblins** (catch before they flee = JACKPOT), breakable pots/crates, **OVERKILL!** callouts, boss/last-kill **slow motion**, soft radial glow particles.

### Balance & Misc
- Arcane SP gauge removed (superseded by Stamina); arcane chain now costs 50 SP.
- Equipment overlay visuals removed per feedback — replaced by equip burst effects.
- New sounds (14), new items (Return Scroll, Repair Kit), 374 UI strings × 5 languages.

## v1.6.0 — Full Localization: 5 Languages

The game now ships in **English, 한국어, 日本語, 简体中文, and Русский** — and English is the new default.

### Localization
- **Default language is now English** (first launch). Cycle languages anytime in Settings — the UI, fonts, and all in-game text switch instantly, mid-run included.
- **Everything is translated**: all 319 UI strings, 10 equippable skills (names, descriptions, per-level stats), 4 combo skills, 2 ultimates, 4 enchants, 20 floor themes, 31 items, and 52 monsters.
- **Fixed**: skill names/descriptions and item names previously showed Korean even in English mode.
- **Per-language fonts**: Korean/English/Russian keep the bundled pixel font (it covers Cyrillic!); Japanese and Chinese fall back to system CJK fonts (Hiragino/PingFang on macOS, Yu Gothic/YaHei on Windows — preinstalled on both).

## v1.5.0 — The Dopamine Update (Game Feel 2.0)

Every kill, crit, and level-up now *feels* like a reward. No balance changes — pure feedback juice.

### Kill Combos, Amplified
- **Rising-pitch kill chimes**: every kill in a combo chain plays a pentatonic note one step higher than the last (8-step ladder) — chaining kills literally sounds like a melody building up.
- **Combo tiers with callouts**: reaching x5 / x10 / x15 / x20 triggers **RAMPAGE! → DOMINATING! → UNSTOPPABLE! → GODLIKE!!** — a full-width banner punches in, a tier-colored particle burst erupts from the player, a fanfare plays, and the screen kicks.
- **Living combo counter**: the COMBO counter now grows with your streak, takes on the tier color, pulses with a glow halo, and pops on every kill.

### Impact & Reward Feedback
- **Punch zoom**: critical hits, boss kills, and tier-ups snap the camera in for a split second — hits land with real weight.
- **Level-up celebration**: golden screen flash, a fountain of gold particles from the player, a "LEVEL UP!" banner, a richer fanfare, and a brief hit-stop. You will not miss a level-up again.
- **Gold popups**: enemies now pop a floating "+N G" on death, right after the damage number.
- **Crit shake**: critical hits add a short screen shake on top of the existing hit-stop.

### Tension
- **Heartbeat vignette**: below 25% HP the screen edge pulses red like a heartbeat — clutch escapes feel like clutch escapes.

## v1.3.0 — Elite Variants, Kill Combos & Achievements

### New Content
- **Elite monster variants**: from floor 4, monsters have a 5–15% chance (scaling with depth) to spawn as elites with a colored aura and a name prefix:
  - **Swift** — moves 35% faster, attacks 20% faster
  - **Ironhide** — double defense, 1.6× HP
  - **Berserk** — 1.5× attack
  - **Vampiric** — heals for 50% of damage dealt
  - **Volatile** — explodes on death (1-tile radius) — melee kills are risky!
  - Elites grant 2.5× XP, 3× gold, and a 70% item drop chance (vs 28%)
- **Kill combo**: chaining kills within 4 seconds builds a combo that grants bonus Arcane SP (up to +8 per kill) with an on-screen COMBO counter — aggressive play now feeds your ultimate faster.
- **Achievements** (16): floor milestones, boss hunts, elite hunts, kill combos, enhancement mastery, and more. Tracked locally; Steam sync activates automatically once Steam libraries ship with the build.

### Localization
- All 52 monsters now have proper English names (previously shown in Korean).

## v1.2.0 — Combat Rebalance & Game Feel Update

### Balance
- **Reworked XP curve** with a soft cap (was ×1.6 exponential; now ×1.33, easing to ×1.15 after Lv20). Leveling no longer stalls in the mid-teens — reaching Lv20 now takes ~29k cumulative XP instead of ~280k.
- **New damage formula** with 18% minimum armor penetration and ±10–15% variance, applied consistently to basic attacks, all skills, enemies, and bosses. Eliminates both one-shot-everything early floors and the "1 damage wall" on deep floors.
- **Potions scale**: healing potions now restore a percentage of max HP (small 25% / large 50%) when that exceeds the flat amount.
- **Level-up HP gain scales** with level (+8 + level/3).
- **Enemy defense scaling softened** (0.55× rate) so deep-floor enemies stay killable while HP/attack keep scaling.
- **Fixed**: enemy gold drops now actually scale with floor depth (field-name bug).
- Rooms from floor 3 onward always contain at least one enemy.
- **Shop prices**: stepped tier pricing (every 50 floors) replaced with a smooth curve that rises slower than gold income — the deeper you go, the relatively cheaper shopping gets.

### Game Feel & Animation
- **Enemies slide between tiles** instead of teleporting.
- **Attack telegraphs**: enemies wind up for 280 ms (ranged 400 ms) with a "!" marker and shake before striking — step away to dodge.
- **Boss danger zones**: Charge / Whirlwind / Death Nova now channel for 750 ms while the affected tiles pulse red. Charge locks onto your position at wind-up, so you can sidestep it.
- **Hit reactions**: white damage flash, knockback nudge, brief stagger, and hit-stop (30 ms normal / 60–70 ms on crits and kills).
- **Death animation**: enemies collapse and fade with color-matched debris particles instead of vanishing instantly.
- **Player damage feedback**: red screen vignette plus screen shake scaled to damage taken.
- **Crit numbers** pop larger in yellow; damage numbers jitter horizontally so rapid hits don't overlap.
- Snappier movement interpolation for the player.

### Localization
- All enemy and boss combat messages are now fully localized (KO/EN) — previously hardcoded in Korean.
