# degenWars — Game Design Document

Updated 15 Dec 2026 · first version 3 Dec 2026

*This file is the GDD's source since 15 Dec. The first version was a Claude Doc (3–4 Dec); later changes are written here and sent as a PDF.*

## What changed since 4 December

| Date | Change | Section |
| --- | --- | --- |
| 4 Dec | Tapping a unit only selects it; swapping and absorbing are drags only | 2 |
| 4 Dec | The last spin you can afford no longer pays a sure line. The hidden sure spin now lands on the 3rd, 4th or 5th dry spin in a row, at random | 2 |
| 4 Dec | Mother Rot keeps fighting after her 3 Rotlings burst out at half HP | 9 |
| 4 Dec | Difficulty v7: fewer, sturdier enemies that hit softer (10 at most, was 18); a fight still going after 90 s is lost | 9 |
| 4 Dec | Battle log: F1 records every fight and downloads it as JSON, so balance is tuned on the owner's real fights | 9, 10 |
| 4 Dec | Conquest: a lost attack costs nothing but the turn; the map shows only the roads that matter | 13 |
| 8 Dec | Readability pass: each imprint shows the troop it came from; grade emblems by the health bar; 3 flat traits retired (25 → 22); tactical pause and a battle panel for any fighter | 3, 5, 6, 7 |
| 8 Dec | Walking battlefield: on a PC the army marches a quarter screen between waves over a painted strip 30 waves long | 10 |
| 10 Dec | Difficulty v8: wave-20 and wave-30 bosses get their own phase; elite waves ×1.15 and boss waves ×1.2; the Pin (hold one reel cell through the next spin) from the first turn | 2, 8, 9 |
| 10 Dec | Phone camera: your side while deploying, the whole fight on BATTLE!, drag to pan (phones only since 11 Dec) | 10 |
| 10 Dec | Notices off the field, one at a time; nameplates show only stars, Lv and HP | 3, 10 |
| 11 Dec | Each grade has its own 3D model for all 7 troops, with new Legendary and Prismatic weapons; 3D star kits at 2★ and 3★ | 5, 10 |
| 11 Dec | Imprint slots by grade, not stars: Common 1, Rare 2, Epic 3, Legendary 4, Prismatic 5 | 5, 7 |
| 14 Dec | Spins as in Slotbound: up to 6 a turn at 10, 15, 20, 25, 30, 35 energy (was 3 at 10, 15, 23) | 2, 8 |
| 14 Dec | Difficulty v9: a smooth wave total and gentler waves 2 to 10, fitted on the owner's logged fights | 9 |
| 15 Dec | Evolution trees by grade, the Grunt first: a Rare/Epic Grunt becomes a Stalker or a Plasma Gunner, a Legendary/Prismatic one a Spec-Ops or a Dreadnought, each with its own 3★ form; every form will have its own sprite sheet (no kits); the 2★ card, the unit panel and the Codex show the tree | 4, 5, 10 |
| 15 Dec | The top grade is renamed Prismatic (was Prototype), as Slotbound's Prism; its evolution forms are new machines of their own (crystal and prism), not repainted Legendaries | 5 |
| 15 Dec | The Grunt gets one tree per grade (owner: as in Slotbound): own 1★ names (Grunt, Trooper, Ironclad, Vanguard, Paragon) with no ability, and new Epic (Bloodhound → Ironjaw, Stoker → Crucible) and Prismatic (Refractor → Spectrum, Monolith → Zenith) classes; sim-fitted | 5 |
| 15 Dec | The Grunt's 20 forms baked as full sprites from the approved concepts; the Lancer gets its tree by grade (own names, no 1★ shield wall, 10 classes) | 5 |
| 15 Dec | The Longshot gets its tree by grade (own names, no 1★ "Picks the weak", 10 classes); the unit panel shows a TREES troop's class ability, not the old base one | 5 |
| 15 Dec | The Outrider gets its tree by grade (own names, no 1★ drill charge, 10 classes) | 5 |
| 15 Dec | The Commander gets its tree by grade (own names, the aura stays as its trait, 10 classes); the Longshot's forms get their stilts back | 5 |
| 15 Dec | The Wasp gets its tree by grade (Flight stays as its trait, 10 classes) | 5 |
| 15 Dec | The Commander's aura set to +50% (text and code; it gave +100%). The Deployer gets its tree by grade (orbs stay, 10 classes) | 5 |

## 1. Overview

degenWars is a slot-machine auto battler: you spin a 3×3 slot machine to summon a small army of bots, grow them by absorbing each other, and hold the line against waves of enemies.

| Item | Detail |
| --- | --- |
| Genre | Slot-machine auto battler, single player, run-based, with a first multiplayer mode (section 13) |
| Main reference | Slotbound (absorb, imprints, traits, grades, the shop and now the spin rules follow its rules, with a robot theme) |
| Fantasy | A squad of combat bots against zombies, aliens and rogue machines |
| Modes | Campaign: incursions of 10, 20 or 30 waves. Conquest: a 30, 60 or 90-minute 1v1 match against a bot on a territory map |
| Platform | Browser (desktop and phone), mouse, touch and gamepad (ROG Ally, Xbox, Steam Deck, DualSense) |
| Playable build | [sol-pkmn.fun/degenwars](https://sol-pkmn.fun/degenwars/) |
| State | Playable prototype, 102 commits between 26 Nov and 14 Dec 2026 |

This document describes what is built and live today. A larger vision (world map, factions, market layer, meta base, AI agents) exists as a design only and is listed in section 12 so it is not confused with the playable game.

## 2. Core loop

One turn is one wave: spin the machine to summon units, grow and place the army, then watch it fight. The slot machine is the only way to get units, so the tools that bend it (pin, nudges, blasts, cores) are where the skill sits.

[[LOOP_DIAGRAM]]

Read left to right, then follow the lower arrow back: the win's energy and credits pay for the next turn's spins and purchases.

### One turn

1. **Income.** +25 energy each turn (a run starts with 48, the bank holds 150).
2. **Spin.** Up to 6 spins a turn. The first costs 10 energy and each one after it 5 more (10, 15, 20, 25, 30, 35: 135 for all six). The price resets every turn and unused spins are lost. The 3×3 grid has 8 lines (3 rows, 3 columns, 2 diagonals). Every line of 3 matching symbols summons that unit.
3. **Pin, nudge and blast.** 1 pin per turn: tap a cell and it holds through the next spin. 1 nudge per turn shifts one reel a step. 1 blast per turn clears every cell of one symbol and lets new symbols drop in. Nudges and blasts pay only lines that pass through the cells they moved.
4. **Manage.** Absorb units into each other, pick a class at 2★, scrap a unit for 2 credits, buy in the Black Market, socket cores. A tap on a unit only selects it; moving and absorbing are drags.
5. **Deploy.** Drag units around your half of the field. The enemy wave is hidden unless you own a Deployer, whose scout orb reveals it.
6. **Battle.** A real-time auto battle with speed and pause buttons. Every unit comes back at full HP next turn, including the ones that fell. A fight still going after 90 seconds counts as lost.
7. **Reward.** Credits for the win, a core cache after elite and boss waves, then the next wave. On a PC the army marches forward over the battlefield before the next turn.

### One run

| Rule | Value |
| --- | --- |
| Depth | 10, 20 or 30 waves, picked at the start |
| Level | Sets the enemy theme: 1 Zombie Horde, 2 Alien Swarm, 3 Rogue Machines, then the cycle repeats. Each level is 8% stronger. Winning a run unlocks the next level |
| Sponsor | One of the three core clans, picked at the start: it counts as one class of that clan and tilts two reel symbols (section 4) |
| Elite waves | 5, 15, 25 |
| Boss waves | 10, 20, 30 |
| Hearts | 3. A lost normal wave costs 1 heart and the run moves on. A lost elite or boss wave ends the run |
| Army allowance | 5 units (up to 8 with base upgrades, +1 with a Legendary item) |

On Base, DEPLOY asks Campaign or Multiplayer; Multiplayer opens Conquest (section 13).

### Over the allowance

A spin is never refused while the army fits the allowance, even if its lines push the army over. The extra units join and fight. While over the allowance, paid spins, nudges and blasts lock until the player absorbs or scraps back down. This makes absorbing the pressure valve of the late game. Fighting over the allowance stays, as in Slotbound (owner, 4 Dec).

### Hidden safety nets

None of these are shown to the player.

- Bad-luck protection: from the 3rd dry spin in a row each spin gets a second roll, and a sure line lands on the 3rd, 4th or 5th dry spin in a row, picked at random again after every paying line. On the first spins of a run, spin 3 pays while nothing has paid yet. The rescue prefers the unit type the army has fewest of.
- The last spin you can afford is a normal spin since 4 Dec (it used to pay a sure line and say so on the button).
- Machine Bailout: with no army and nothing left to try, the machine drafts one free Grunt.
- Hidden assist: on level 1, waves 1 to 5, a weak army meets a softer wave (enemy stats down to 50% at most). From wave 6 the player feels the army's real strength.

### Tutorial

Since 3 December a new player is met by General Kessel, the army's old general (a squat machine with a starred helmet, a half cape and a cane made from a gun barrel), who talks them through the game in a dialogue box. He stands at the left or right corner of the box, on the side of whatever he is talking about, and the rest of the screen goes dark so only that thing stays lit (the idea comes from El Jefe in Inca Gold Inc.). Some lines stop the game until the player taps; others point a gold ring at a control and wait until the player uses it. Every such step can be skipped, and so can the whole tutorial.

| Part | What it covers |
| --- | --- |
| Turn 1, scripted | A first spin that is sure to pay, energy and spin prices, a near miss that one nudge completes, moving a unit, starting the battle, what a won wave pays, hearts, elite and boss waves |
| Lessons, once each, when the moment first comes up | Absorb (the player does one), full imprint slots, class and clan at 2★, the unit file, grades, the Pin (wave 2), the Black Market, Blast, going over the allowance, a lost heart, the first elite and boss wave, core caches |

A save from before the tutorial counts as having seen it. A switch on the home screen and in Settings turns it back on from the start. Players past the tutorial hear of the Pin once, in a notice.

## 3. Battle system

Battles are fully automatic: the player's only inputs are who is in the army and where each unit stands when the fight starts.

- **Field.** A 2.5D ground plane painted in perspective. The player deploys on the left 45% of it; enemies come from the right.
- **Movement and range.** Each unit walks until its target is in range, then attacks on its own cooldown. Ranges run from 7 (Outrider) to 75 (Longshot) on a field 100 wide.
- **Placement matters** through four rules: allies right behind a Lancer take 40% less ranged damage; the Commander's aura only reaches allies near it; Wasps cannot be reached by melee enemies while a ground unit stands; fragile shooters need a front line.
- **Loss and win.** The wave is won when every enemy is down and lost when the whole army falls, or when the fight runs past 90 seconds. Deaths only matter inside the fight.
- **Clans, imprints, traits and items** all resolve here as stat changes or procs (stun, poison, chain hits, shields, revive and so on).
- **Tactical pause** (since 8 Dec). Pause sits beside Speed during a fight (Space or P, X on a pad). Tapping any fighter, yours or the enemy's, paused or not, opens a battle panel with its live HP, its states and the time left on each, its target, and for your units their imprints and traits. On a phone the panel floats over the foot of the field. In Conquest the match clock keeps running while paused.

### Feedback built so far

| Moment | What the player gets |
| --- | --- |
| Summon | Each unit beams in on a light column with its own voice |
| Shots | Per-weapon muzzle flashes, tracers, beams and firing sounds |
| Hits and kills | Hit flash and knock; killed enemies fly off and blow up, dropping energy that flies to the counter |
| Multi-kills | Double kill, Triple kill, Multi kill, Rampage, Liquidation callouts with a rising bell |
| Boss phases | A callout and a field effect for each wave-20 and wave-30 phase: a green toxic haze, a blue EMP cast, an amber arc on the shield wall |
| Final kill | Slow motion, letterbox bars and a camera push-in on the last enemy |
| Lost wave | A large heart cracks and falls apart over the field |
| Notices | One at a time and off the field: a strip under the field on a phone, the field's bottom-right corner on a PC |
| Nameplates | Only stars, Lv (the unit's total Absorb LV) and HP, with a grade emblem by the health bar |
| Music | Separate prep, battle and boss playlists that resume where they left off |

## 4. Units and roster

The army is 7 bot types, all summoned by the slot, each with one built-in ability and two class paths. Since 15 Dec the Grunt's two paths depend on its grade (Evolution trees by grade, below); the other six troops will follow one at a time.

### The 7 units at 1★

A line needs 3 matching cells, so a unit's share of lines follows the cube of its reel weight. That is why half of all lines are Grunts.

| Unit | Reel weight | Share of lines | HP | Damage | Attack every | Built-in ability |
| --- | --- | --- | --- | --- | --- | --- |
| Grunt | 24 | 50% | 40 | 7 | 1.0 s | None: cheap, numerous, steady ranged infantry |
| Lancer | 16 | 15% | 115 | 9 | 1.4 s | Shield wall: allies right behind it take 40% less ranged damage |
| Longshot | 15 | 12% | 24 | 19 | 1.8 s | Sniper: shoots the weakest enemy in range, from the back |
| Outrider | 14 | 10% | 58 | 10 | 0.95 s | Drill charge: first blow hits double, every 4th blow ×1.6 |
| Wasp | 12 | 6% | 30 | 7 | 0.9 s | Flight: melee enemies cannot reach it while a ground unit stands |
| Deployer | 11 | 5% | 26 | 3 | 1.5 s | Orbs: scout and mark at 1★, patch (heal) at 2★, jam (slow) at 3★ |
| Commander | 8 | 2% | 95 | 20 | 1.3 s | Aura: nearby allies hit 50% harder, every 4th blow ×1.6 |

### Stars

Stars come only from absorbing (section 7): 2★ at Absorb LV 2, 3★ at Absorb LV 5. Since 11 Dec stars no longer open imprint slots; the grade does (section 5).

| Star | Base HP and damage | Also |
| --- | --- | --- |
| 1★ | ×1.0 | 1 trait |
| 2★ | ×1.7 | Pick 1 of 2 classes (this is also the clan pick), +1 trait, +10 energy, the class's 2★ kit on the model |
| 3★ | ×2.8 | Fixed upgrade of the class: +25% HP, +20% damage, new name, +1 trait, +20 energy, a bigger 3★ kit |

### Classes and clans

A unit joins a clan when it picks its class at 2★. Clans follow Slotbound's factions: a bonus switches on with enough **different classes** of one clan in the army (two units of the same class count once). Since 3 December the unit's **grade** decides which clan a class leads to: a Common unit joins the class's core clan, a Rare or Epic unit its advanced clan, and a Legendary or Prismatic unit the Black Box, whatever its class. The class-pick card shows the exact clan before the choice is made.

| Unit | Class → 3★ form | Class effect | Core clan | Advanced clan | 3★ signature |
| --- | --- | --- | --- | --- | --- |
| Grunt | Rifleman → Sharpshooter | +40% damage | Scrapper Gang | Reclaimers | Every 3rd shot fires twice |
| Grunt | Grenadier → Demolisher | Shots splash | Iron Bastion | Foundry | Its blasts mark enemies: they take 15% more damage for 2 s |
| Lancer | Bulwark → Iron Wall | +50% HP, draws enemy fire | Iron Bastion | Foundry | Returns 15% of the melee damage it takes |
| Lancer | Breaker → Wrecker | +60% damage | Scrapper Gang | Reclaimers | +30% damage to elites and bosses |
| Longshot | Marksman → Railmaster | +50% damage | Signal Corps | Foundry | Its shot pierces: the enemy behind takes 60% of it |
| Longshot | Ghost → Phantom | Dodges 35% of hits | Scrapper Gang | Reclaimers | After a dodge, its next shot is a sure crit |
| Outrider | Lancehead → Drillhead | Charge hits triple | Scrapper Gang | Reclaimers | A kill recharges its drill charge |
| Outrider | Raider → Reaver | Attacks 35% faster | Signal Corps | Foundry | Enemies it hits attack 15% slower for 2 s |
| Wasp | Hornet → Stinger | +50% damage | Signal Corps | Reclaimers | Shoots 2 enemies at once, the second at half damage |
| Wasp | Bomber → Payload | Shots splash | Iron Bastion | Foundry | When it falls it drops a bomb: 3× its damage in an area |
| Deployer | Swarmer → Hivemind | One extra orb | Signal Corps | Reclaimers | Its patch orbs heal twice as much |
| Deployer | Overseer → Architect | Orbs twice as strong | Iron Bastion | Foundry | Shields the 2 nearest allies for 15% of their HP when a battle starts |
| Commander | Warlord → Warmaster | Aura grows to +35% | Iron Bastion | Foundry | Its aura also cuts the damage allies take by 10% |
| Commander | Duelist → Champion | +50% HP and damage | Scrapper Gang | Reclaimers | A kill heals it for 10% of its max HP |

| Clan | Who joins at 2★ | Different classes needed | Bonus by tier |
| --- | --- | --- | --- |
| Iron Bastion | Common units of its 5 classes | 2 / 3 / 4 | Its units start each battle with a shield of 10 / 20 / 35% of max HP |
| Scrapper Gang | Common units of its 5 classes | 2 / 3 / 4 | Its units deal +15 / 25 / 40% damage to enemies at 40% HP or less |
| Signal Corps | Common units of its 4 classes | 2 / 3 / 4 | Its units attack 8 / 14 / 20% faster; half of that once a Signal Corps unit has fallen |
| Reclaimers | Rare and Epic units of 7 classes | 2 / 3 / 4 | Its units gain +3 / 4 / 5% damage each time any unit falls, friend or foe, up to 10 times a battle |
| Foundry | Rare and Epic units of the other 7 classes | 2 / 3 | Whole army: the 7 combat items work one level higher / every item does |
| Black Box | Legendary and Prismatic units of any class | 2 / 3 | Whole army: once a battle, with one unit left standing, every fallen unit reboots with 20 / 40% HP |

The first three clans are the originals with Slotbound-style bonuses. The three new ones take their mechanics from Slotbound's Undead, Engineer and Celestial factions. All 14 3★ signatures act in battle since 3 December. The table above is what the six troops other than the Grunt still use at every grade; the Grunt's rows hold for a Common Grunt only.

### Evolution trees by grade (since 15 Dec, the Grunt first)

As on Slotbound's unit pages, every grade of a troop is its own family. The owner set the rules on 15 Dec:
- Each grade's 1★ base has its own name and no ability; abilities start at 2★.
- Each grade has its own two 2★ classes, each with its own name, effect and 3★ form.
- Each grade gives its own imprint when absorbed, one per troop and grade, as Slotbound does.

The Grunt's bases are Grunt (Common), Trooper (Rare), Ironclad (Epic), Vanguard (Legendary) and Paragon (Prismatic). Classes keep the clan of their grade: Common splits between Scrapper Gang and Iron Bastion, Rare and Epic between Reclaimers and Foundry, and Legendary and Prismatic go to the Black Box. Clan bonuses are therefore unchanged. A 3★ form gets +25% HP and +20% damage over its 2★, plus its signature.

The numbers were fitted in the simulator: 4 Grunts and 2 Lancers, 300 fights at waves 14 and 18. Each Epic and Prismatic class was compared with the Rare or Legendary class that grade used before.
- Epic classes: 3★ win rates at wave 18 within 5 points of the old ones.
- Prismatic classes: a little stronger, as the top grade.
- Full runs, n=200: expert clears 65% → 61%, novice 6.5% → 7.5%. Both changes are within noise.

| Grade (imprint) | 2★ class (clan) | 2★ effect | 3★ form | 3★ signature |
| --- | --- | --- | --- | --- |
| Common (Grit) | Rifleman (Scrapper Gang) | +40% damage | Sharpshooter | Every 3rd shot fires twice |
| Common | Grenadier (Iron Bastion) | Shots splash | Demolisher | Its blasts mark enemies: they take 15% more damage for 2 s |
| Rare (Double Tap) | Stalker (Reclaimers) | 30% crit chance (double damage), attacks 15% faster | Apex Hunter | Its hits finish off any non-boss enemy left at 20% HP or less |
| Rare | Plasma Gunner (Foundry) | +50% damage, attacks 20% slower; its hits burn for 20% more over 2 s | Obliterator | Every 4th shot is a plasma blast: 75% of its damage to every enemy within 10 m of the target |
| Epic (Scuttle Charge) | Bloodhound (Reclaimers) | +45% damage; heals for 15% of the damage it deals | Ironjaw | Each kill: +10% damage for the rest of the battle (up to 5) |
| Epic | Stoker (Foundry) | +40% damage; every 3rd shot stuns its target 0.6 s (not bosses) | Crucible | Heat aura: it and allies within 12 m attack 12% faster |
| Legendary (Barrage) | Spec-Ops (Black Box) | +30% damage, dodges 25% of hits | Phantom Prime | Every 5th shot, a shadow strike hits the weakest enemy on the field for 200% damage |
| Legendary | Dreadnought (Black Box) | +50% HP, +35% damage, takes 15% less damage | Omega Titan | Suppressing fire: enemies within 15 m of it deal 15% less damage |
| Prismatic (Suppression) | Refractor (Black Box) | +10% damage; its shots refract: the enemy behind the target takes 50% | Spectrum | Every 5th shot, 3 prism rays: the target and the 2 enemies nearest it take 100% each |
| Prismatic | Monolith (Black Box) | +70% HP, +25% damage; draws enemy fire, returns 30% of melee damage | Zenith | Every 8 s its next shot bursts into a prism nova: 75% damage to every enemy within 12 m |

**The Lancer, the same way (owner, 15 Dec).** Its bases are Lancer, Halberdier, Rampart, Paladin and Prismarch. Its 1★ no longer has its shield wall: Slotbound's 1★ have no ability, and the simulator did not move without it (full runs: expert 62.5% → 65.5%, novice 6% → 7.5%, n=200). Each class was fitted against the Bulwark or Breaker it replaces at that grade.

| Grade (imprint) | 2★ class (clan) | 2★ effect | 3★ form | 3★ signature |
| --- | --- | --- | --- | --- |
| Common (Plating) | Bulwark (Iron Bastion) | +50% HP, draws enemy fire | Iron Wall | Returns 15% of the melee damage it takes |
| Common | Breaker (Scrapper Gang) | +60% damage | Wrecker | +30% damage to elites and bosses |
| Rare (Shield Bash) | Reaper (Reclaimers) | +10% damage, heals 10% of the damage it deals | Grim Harvester | Each kill heals it 15% of its max HP |
| Rare | Pile Driver (Foundry) | +30% damage, 20% slower; every 3rd blow stuns 0.8 s | Siege Ram | Every 4th blow, a shockwave: 60% within 8 m, stunned 0.5 s |
| Epic (Reactive Armor) | Hookblade (Reclaimers) | +15% damage; its hooks mark the target (+15% damage taken, 2 s) | Butcher | Its blows cleave: 35% within 6 m of the target |
| Epic | Steamhammer (Foundry) | +40% damage, 15% slower; every 4th blow is heavy (×1.8) | Anvil | Takes 15% less damage; a melee attacker has a 20% chance to be stunned 0.5 s |
| Legendary (Unbreakable) | Aegis (Black Box) | +50% HP; allies within 10 m take 10% less damage | Sentinel Prime | Once a battle, below 40% HP, untouchable 3 s |
| Legendary | Impaler (Black Box) | +20% damage; its blow goes through: 50% to the enemy behind | Godspear | Every 4th blow impales: 200% and a 1 s pin |
| Prismatic (Aegis Protocol) | Shardwarden (Black Box) | +15% HP; every 10 s, a 12% crystal shield on the ally with the least HP | Halo Sovereign | At the start and every 30 s, a 8% shield on it and every ally within 12 m |
| Prismatic | Shardblade (Black Box) | +10% damage, attacks 45% faster | Seraph | Every 5th blow, a crystal wave: 120% within 6 m of the target |

**The Longshot, the same way (owner, 15 Dec).** Its bases are Longshot, Spotter, Gunwright, Marshal and Opal. Its 1★ no longer has "Picks the weak" and shoots the nearest enemy. That cost nothing at 1★ in the simulator, but it weakened the old 2★ classes, so the Common classes got a little more damage. Full runs did not move (expert 64% → 67%, novice 6.5% → 6%, n=200).

| Grade (imprint) | 2★ class (clan) | 2★ effect | 3★ form | 3★ signature |
| --- | --- | --- | --- | --- |
| Common (Deadeye) | Marksman (Signal Corps) | +65% damage | Railmaster | Its shot pierces: 60% to the enemy behind |
| Common | Ghost (Scrapper Gang) | +20% damage, dodges 35% | Phantom | After a dodge, its next shot is a sure crit |
| Rare (Piercing Round) | Headhunter (Reclaimers) | +30% damage; a kill reloads it at once | Collector | A sure crit on any enemy under half HP |
| Rare | Siege Gunner (Foundry) | +40% damage; splash 40% within 5 m | Howitzer | Every 3rd shot stuns enemies within 6 m for 0.6 s |
| Epic (Executioner) | Harpooner (Reclaimers) | +30% damage; its harpoon pins the target 1 s (+20% damage taken) | Whaler | Every 3rd shot reels its target to your front line |
| Epic | Bombard (Foundry) | Shells: 50% within 6 m, and they burn (+20% over 2 s) | Kiln | Every 4th shot, molten metal: 100% within 8 m, and a burn |
| Legendary (Stasis Round) | Specter (Black Box) | +55% damage; untouchable 2 s after each kill | Nightfall | Its first shot, and each out of a vanish, deals triple |
| Legendary | Arc Rifle (Black Box) | Its shot arcs on to 2 more enemies (40%) | Stormcaller | Every 4th shot, lightning: 60% within 10 m |
| Prismatic (Weak Point Scan) | Glint (Black Box) | +50% damage; blinds: the target misses 30% for 2 s | Eclipse | Every 5th shot, a beam down the whole line: 150% |
| Prismatic | Lumen (Black Box) | Its beam splits: 30% to the 2 enemies nearest the target | Aurora | Every 4th shot heals it and allies within 10 m by 10% |

**The Outrider, the same way (owner, 15 Dec).** Its bases are Outrider, Courser, Charger, Cavalier and Iris. Its 1★ no longer has the drill charge or the heavy 4th blow. Full runs did not move (expert 62% → 62%, novice 8.5% → 8.5%, n=200).

| Grade (imprint) | 2★ class (clan) | 2★ effect | 3★ form | 3★ signature |
| --- | --- | --- | --- | --- |
| Common (Overdrive) | Lancehead (Scrapper Gang) | First blow: a drill charge for triple damage | Drillhead | A kill recharges its drill charge |
| Common | Raider (Signal Corps) | Attacks 35% faster | Reaver | Enemies it hits attack 15% slower for 2 s |
| Rare (Relentless) | Jackal (Reclaimers) | +20% damage, +40% more under half HP | Ripper | Its blows rend: 30% more over 3 s |
| Rare | Steamrunner (Foundry) | +40% damage; its first blow stuns 1 s | Locomotive | Every 4th blow: 150% to the target, 60% to those behind |
| Epic (Frenzy) | Vulture (Reclaimers) | +20% damage; heals 10% when an enemy falls within 10 m | Carrion | Each kill: +25% attack speed for 4 s (up to 3) |
| Epic | Firebrand (Foundry) | +30% damage; burns 25% more over 2 s | Meteor | First blow: 200% to every enemy within 8 m |
| Legendary (Drill Storm) | Valkyrie (Black Box) | +50% HP, +40% damage; leaps to the rearmost enemy, lands untouchable 1.5 s, first blow double | Skyfall | Every 5th blow it leaps again: 120% within 8 m |
| Legendary | Cyclone (Black Box) | +15% damage, attacks 40% faster | Tempest | Every 5th blow, a whirlwind: 100% within 8 m |
| Prismatic (Blitz Protocol) | Facet (Black Box) | +15% damage; every 6 s a flash: double damage through armour | Comet | Its run in leaves a crystal trail: 60% to every enemy on the way |
| Prismatic | Flicker (Black Box) | +25% damage, dodges 25%; a dodge ripostes for 50% | Mirage | At the start, 2 reflections draw fire and take a blow each |

**The Commander, the same way (owner, 15 Dec).** Its bases are Commander, Captain, Colonel, Brigadier and Archon. Its Command aura stays at every star, 1★ included: the owner calls it the troop's trait, as the Wasp's flight and the Deployer's orbs. Its 1★ loses only the heavy 4th blow. Each class was fitted in fights against the classes it had before (Warlord and Duelist) at the same grade, within 6 points. Full expert runs: 61% → 64%, within noise (n=300).

| Grade (imprint) | 2★ class (clan) | 2★ effect | 3★ form | 3★ signature |
| --- | --- | --- | --- | --- |
| Common (Valor) | Warlord (Iron Bastion) | War cry: at the start and every 10 s, allies in its aura attack 60% faster for 6 s | Warmaster | Its aura also cuts the damage allies take by 10% |
| Common | Duelist (Scrapper Gang) | +60% HP and damage | Champion | A kill heals it for 10% |
| Rare (Cleave) | Chieftain (Reclaimers) | +20% HP; any unit falling heals allies within 10 m for 3% | Scrap Baron | Each enemy that falls: +3% damage to every ally (up to 10) |
| Rare | Steamknight (Foundry) | +35% damage; every 4th blow, steam: 80% within 6 m, blinded 1 s | Colossus | +40% HP; 20% less damage with an ally within 10 m |
| Epic (Inspire) | Gravekeeper (Reclaimers) | +25% HP; the first ally to fall stands up with 30% | Ferryman | Each ally fallen: +10% damage to allies within 10 m (up to 3) |
| Epic | Crusher (Foundry) | +25% HP, +35% damage; every 4th blow ×2.5 and stuns 0.8 s | Earthshaker | Every 5th blow, a quake: 100% within 8 m, slowed 30% for 2 s |
| Legendary (Dread Presence) | Regent (Black Box) | +30% HP; allies within 12 m attack 25% faster | Emperor | Once, under half HP: heals every ally 20% |
| Legendary | Swordsaint (Black Box) | +40% damage; every 3rd blow crits | Bladestorm | Every 4th blow, three slashes at the nearest (80% each) |
| Prismatic (Supreme Command) | Diadem (Black Box) | +30% HP; allies within 10 m take 15% less damage | Solaris | Every 10 s, a beam: 150% to the enemy with the most HP, every ally heals 5% |
| Prismatic | Gemini (Black Box) | +25% damage; a crystal reflection takes blows for 50% of its HP and strikes with it for 50% | Kaleidoscope | Its reflection splits in two once: a new 50% reflection |

The Gemini's reflection is, for now, a crystal shield plus an echo strike, not a second figure on the field.

Found while fitting: the aura code gives allies +100% damage (`mul*=1+au` with `aura:1`), not the +20% its text says, and has since the first commit; the old Warlord's `aura:1.75` gave +175%. The owner set it to +50%, text and code (15 Dec): `aura:.5`.

**The Wasp, the same way (owner, 15 Dec).** Its bases are Wasp, Kestrel, Buzzard, Falcon and Prismwing. Flight stays at every star (its troop trait). Each class was fitted in fights against the old Hornet and Bomber at the same grade, within 5 points. Full runs with the Commander's and the Wasp's trees: expert 61% → 60% (n=300); novice 8% → 11% over two samples of 300, within noise. Its 20 models are made; its sprites still need their hover bake, so for now each form flies as its grade model.

| Grade (imprint) | 2★ class (clan) | 2★ effect | 3★ form | 3★ signature |
| --- | --- | --- | --- | --- |
| Common (Evasion) | Hornet (Signal Corps) | +50% damage | Stinger | Shoots a second target at half damage |
| Common | Bomber (Iron Bastion) | Shots splash nearby enemies | Payload | Falling, it drops a bomb: 3× its damage in an area |
| Rare (Toxin) | Magpie (Reclaimers) | +60% damage; its target deals 20% less for 3 s | Condor | Every 3rd shot stuns 1 s |
| Rare | Zeppelin (Foundry) | +50% HP, +15% damage; burns 25% over 2 s | Leviathan | Every 4th shot, a bomb rain: 60% within 8 m |
| Epic (Chain Spark) | Mosquito (Reclaimers) | Heals 25% of its damage | Lamprey | Heals 40%; the rest heals the most wounded ally |
| Epic | Cinderfly (Foundry) | +30% damage; slag burns enemies within 4 m of its target 30% over 2 s | Phoenix | Once, reborn with 40% HP and a 100% blast within 8 m |
| Legendary (Static Field) | Oracle (Black Box) | +35% damage; its target takes 20% more from everyone for 3 s | Panopticon | Its mark lands on 3 enemies |
| Legendary | Interceptor (Black Box) | Attacks 40% faster | Thunderbolt | Every 5th shot, 6 missiles at random enemies (60% each) |
| Prismatic (Corrosive Swarm) | Dragonfly (Black Box) | +10% damage; its shot bounces to a second enemy for 60% | Starburst | Every 4th shot, rays at the 4 nearest (70% each) |
| Prismatic | Medusa (Black Box) | +40% damage; 25% to paralyse its target 0.6 s | Nebula | Enemies within 12 m of it attack 15% slower |

**The Deployer, the same way (owner, 15 Dec).** Its bases are Deployer, Rigger, Dynamo, Savant and Quartz. Its orbs stay at every star (its troop trait: it fights through them). Several classes also got stronger orbs (`orbPow`), to match the old Swarmer and Overseer. Each class came within 4 points of them in fights at the same grade. Full runs (with the aura at +50%): expert 54% → 55%, novice 5–8% → 7% (n=300). Micro-drones, sentry turrets and the crystal orb are orb fighters. For now they are drawn with the orb sheets: drones at 60% size, turrets at 130%. Its Meshy run waits for credits, so all its forms show the grade models.

| Grade (imprint) | 2★ class (clan) | 2★ effect | 3★ form | 3★ signature |
| --- | --- | --- | --- | --- |
| Common (Nanites) | Swarmer (Signal Corps) | One more orb | Hivemind | Its patch orbs heal twice as much |
| Common | Overseer (Iron Bastion) | Orbs twice as strong | Architect | At the start, shields the 2 nearest allies with 15% of their HP |
| Rare (Jam Rounds) | Tinker (Reclaimers) | Orbs +60%; every 6 s repairs 5% to the most wounded ally | Patchwork | At the start and every 15 s, a pulse heals 10% within 10 m |
| Rare | Kettle (Foundry) | Orbs +60%; they burn 50% of an orb hit over 2 s | Cauldron | Every 3rd orb hit boils over: 80% within 6 m |
| Epic (Regrowth) | Beekeeper (Reclaimers) | 3 micro-drones that sting every second | Broodmother | Each enemy fallen lets 2 more out (up to 8) |
| Epic | Rivet (Foundry) | Orbs +30%; a sentry turret (half its HP) set down in front | Foreman | 2 turrets, repaired 10% every 15 s |
| Legendary (Shield Dome) | Conductor (Black Box) | Orbs +50%; allies within 12 m take 15% less ranged damage | Maestro | Every 10 s, every ally attacks 20% faster for 3 s |
| Legendary | Cipher (Black Box) | Orbs ×2; its jam orb confuses: the target attacks its allies 1 s | Enigma | Every 15 s hacks the strongest non-boss enemy for 4 s |
| Prismatic (Backup Core) | Glimmer (Black Box) | Orbs +60%; its mark orb blinds: 30% misses for 2 s | Beacon | At the start and every 12 s, shields allies within 12 m with 8% of their HP |
| Prismatic | Orrery (Black Box) | Orbs +55%; a crystal orb whose shot bounces to 2 more enemies (40%) | Constellation | Its orbs close in and link with beams: 30% of its damage a second to enemies between them |

The 2★ card shows each choice as its 2★ form and the 3★ form it leads to, with portraits, clan, numbers, effect and signature. The unit panel shows the unit's tree with its own path lit. The Grunt's Codex dossier shows its five trees, one tab per grade. A saved Epic Grunt keeps its pick: the first class is now a Bloodhound, the second a Stoker, and the same holds for a Prismatic one. The other troops keep the older trees (two classes per troop, a clan by band) until their turn comes.

### Sponsor

Before a run starts the player picks a Sponsor among the three core clans, next to level and depth. This is our own addition: Slotbound has no run-start faction pick. A Sponsor does two things for the whole run: it counts as one class of its clan, so the first tier needs one class fewer, and it makes two troop types land more often on the reels.

| Sponsor | Reel tilt | Counts as |
| --- | --- | --- |
| Iron Bastion | Lancer and Commander get 30% more reel weight | 1 Iron Bastion class |
| Scrapper Gang | Outrider and Longshot get 30% more reel weight | 1 Scrapper Gang class |
| Signal Corps | Wasp and Deployer get 30% more reel weight | 1 Signal Corps class |

## 5. Grades

Every summoned unit rolls one of 5 grades that never changes. A higher grade is a different model of the same troop, with more HP and damage, more imprint slots, a different imprint to give when absorbed, and a different clan when it picks its class.

| Grade | HP and damage | Imprint slots | Absorb LV per converted imprint level | Clan it joins at 2★ | Emblem by the health bar |
| --- | --- | --- | --- | --- | --- |
| Common | ×1.00 | 1 | 1 | The class's core clan | None |
| Rare | ×1.10 | 2 | 2 | The class's advanced clan | One chevron |
| Epic | ×1.20 | 3 | 3 | The class's advanced clan | Two chevrons |
| Legendary | ×1.35 | 4 | 5 | Black Box | A star |
| Prismatic | ×1.50 | 5 | 8 | Black Box | A prism gem |

Imprint slots follow the grade since 11 Dec, as in Slotbound (they used to open with stars: 1 / 2 / 3).

Higher grades appear later in a run:

| Waves | Common | Rare | Epic | Legendary | Prismatic |
| --- | --- | --- | --- | --- | --- |
| 1 to 4 | 100% | | | | |
| 5 to 10 | 90% | 10% | | | |
| 11 to 14 | 80% | 16% | 4% | | |
| 15 to 20 | 71.9% | 20% | 7% | 1% | 0.1% |
| 21 and later | 61.7% | 26% | 10% | 2% | 0.3% |

### Grade art

Since 11 Dec every grade of every troop has its own 3D model, baked to the same animated sprite sheets as the Commons. The colour code is shared by all 7 troops, and each troop keeps its silhouette and weapon:

| Grade | Look |
| --- | --- |
| Rare | Steel blue with cyan optics (the Wasp, already blue, is deep navy) |
| Epic | Foundry oxide armour with violet arc lamps |
| Legendary | Ivory and brass, about 13% bigger, with a new weapon |
| Prismatic | Heat-tinted iridescent steel on the Legendary silhouette, with its own new weapon; it also stands on a rainbow ring |

For six troops, stars do not change the model; they add a class kit. At 2★ a unit wears its class's kit, striped in its clan's colour (Scrapper Gang red, Iron Bastion mustard, Signal Corps blue); at 3★ the kit grows and adds a red lamp. The kits are 3D pieces fixed to the model's bones, so they move with it.

Since 15 Dec the Grunt drops the kits: each of its 2★ and 3★ forms at each grade gets a full model and sprite sheet of its own (20 sheets: 4 Common, 8 Rare/Epic, 8 Legendary/Prismatic; `tools/forms-manifest.py --check` lists them). Until a form is baked the game shows the nearest sheet that exists: the same form at another grade tinted to this grade, then (at 3★) its 2★ form, then the grade's own model. The four Common forms (Rifleman, Sharpshooter, Grenadier, Demolisher) are baked since 15 Dec: each is the approved kit concept rebuilt as one armoured machine, the 3★ forms about 10% taller. The 16 Rare-to-Prismatic forms are next; until then those Grunts show their grade's 1★ model.

### Prismatic

Prismatic is the top grade, modelled on Slotbound's Prism units. The slot is the main way to get one: a full board (all 8 lines at once) turns the last unit it pays into a Prismatic. Late waves also roll one very rarely. A Prismatic has 5 imprint slots, joins the Black Box, and when absorbed gives an imprint that works for the whole army (the last 7 rows of the imprint table in section 7).

## 6. Traits

Traits are what a unit is born with: 1 at summon and 1 more at 2★ and at 3★, never a repeat, from a pool of 22. They stay with the unit and are lost when it is absorbed.

| When | Common | Rare | Legendary |
| --- | --- | --- | --- |
| At summon | 70% | 25% | 5% |
| Reaching 2★ | 60% | 38% | 2% |
| Reaching 3★ | 40% | 50% | 10% |

Traits with a number also roll its value on 5 steps (40 / 25 / 18 / 12 / 5%, lowest first). The ranges below are lowest to highest roll.

| Tier | Trait | Effect |
| --- | --- | --- |
| Common | Opening Salvo | First attack each battle deals +60 to 120% damage |
| Common | Cleanup Protocol | +12 to 24% damage to the last enemy standing |
| Common | Failsafe | The first time it falls, it holds at 1 HP for 1 s |
| Common | Spare Parts | When absorbed, gives +1 to 5 extra Absorb LV (Common and Rare units only) |
| Common | Combat Log | +1% damage per 10 enemies it kills this run |
| Common | Opportunist | +15 to 35% damage to stunned, slowed, poisoned or marked enemies |
| Common | Bounty Chip | 10 to 30% chance of 1 credit per kill |
| Rare | Kill Haste | After a kill, attacks 15 to 35% faster for 5 s |
| Rare | Overclocked | +18 to 32% damage, but takes 10 to 18% more damage |
| Rare | Damage Control | More damage as HP runs low, up to +25 to 45% |
| Rare | Warm-Up | +3 to 7% damage for every 2 s of battle, up to 5 times |
| Rare | Avenger | +4 to 8% damage for each fallen ally |
| Rare | Field Repair | A kill repairs 4 to 8% of max HP, 3 times per battle |
| Rare | Lucky Chip | +1% damage per 2 nudges or blasts that pay a line since it arrived |
| Rare | Lone Unit | With no other unit of its type: +8 to 16% damage, takes 3 to 7% less |
| Rare | Hunter-Killer | Attacks the enemy in range with the least HP (not for Longshots) |
| Rare | Rapid Fire | Attacks 40% faster, deals 30% less damage |
| Rare | Siege Mode | Never moves; +40% range and +15% damage (ranged units only) |
| Legendary | Adaptive Armor | Above 50% HP: +20% damage. At 50% or less: takes 20% less damage |
| Legendary | Elite Hunter | +30 to 50% damage in elite waves |
| Legendary | Boss Killer | +30 to 50% damage in boss waves |
| Legendary | Versatile | Gets both the melee item bonus and the ranged one |

Retired on 8 Dec: Targeting Firmware (+6 to 10% damage), Reinforced Frame (+8 to 12% HP) and Servo Tuning (attacks 4 to 8% faster). They were flat boosts with no decision in them. A saved unit that still holds one rolls that slot again once. The simulator found the game no weaker without them.

The system is accepted as it stands for now; the list itself has not been reviewed trait by trait.

## 7. Imprints and Absorb

Absorbing is the game's single growth mechanic: any unit can consume any other, and the receiver gains Absorb LV plus the donor's imprint. There is no separate merge.

### What an absorb does

In Absorb mode the player drags one unit onto another. The donor is gone for good.

| The receiver gets | Rule |
| --- | --- |
| Absorb LV | 1 / 2 / 4 for a 1★ / 2★ / 3★ donor, plus everything the donor had absorbed, +1 if the donor is a Commander or Deployer |
| Stars | 2★ at Absorb LV 2, 3★ at Absorb LV 5 |
| Raw power | +5% HP and damage for each Absorb LV past the current star, with no cap |
| An imprint | Fixed by the donor's type and grade, at level I / II / III by the donor's stars |
| Credits | 1 per donor (scrapping pays 2) |

### Absorption slots

A unit holds 1 to 5 imprints by its grade: Common 1, Rare 2, Epic 3, Legendary 4, Prismatic 5 (since 11 Dec; stars used to open the slots). Absorbing the same imprint again levels it up, to a maximum of V. With the slots full, the player either replaces an imprint or converts the new one. A replaced or converted imprint turns into Absorb LV at 1 / 2 / 3 / 5 / 8 per level by its grade, so nothing absorbed is wasted.

Helpers: Lock protects a unit from being absorbed or scrapped; Hold to absorb feeds unlocked units in one by one; absorbing a 2★ or 3★ donor asks first; dragging shows a preview of the result.

### The 35 imprints

Effects are shown at level I and at level V.

| Donor | Grade | Imprint | Effect (I → V) |
| --- | --- | --- | --- |
| Grunt | Common | Grit | +5% → +25% HP |
| Grunt | Rare | Double Tap | Every 3rd attack fires again for 40% → 100% damage |
| Grunt | Epic | Scuttle Charge | Blows up when it falls: 60% → 140% of its max HP to enemies within 8 m |
| Grunt | Legendary | Barrage | 12% per attack: a salvo hits the target and up to 3 near it for 150% → 300% damage |
| Lancer | Common | Plating | Takes 3% → 12% less damage |
| Lancer | Rare | Shield Bash | 18% per hit: stuns the target for 0.6 → 1.4 s |
| Lancer | Epic | Reactive Armor | Returns 15% → 45% of the melee damage it takes |
| Lancer | Legendary | Unbreakable | Once per battle, reboots with 40% → 80% HP when it falls |
| Longshot | Common | Deadeye | 5% → 25% crit chance (double damage) |
| Longshot | Rare | Piercing Round | Shots go through to 1 → 3 enemies behind for 30% → 60% damage |
| Longshot | Epic | Executioner | Finishes off a non-boss enemy left at 8% → 20% HP or less |
| Longshot | Legendary | Stasis Round | 15% per hit: freezes the target and enemies within 8 m for 1.2 → 2.8 s |
| Outrider | Common | Overdrive | Attacks 3% → 17% faster |
| Outrider | Rare | Relentless | +4% → 8% attack speed per hit in a row on one target (up to 5) |
| Outrider | Epic | Frenzy | After a kill, attacks 30% → 70% faster for 4 s |
| Outrider | Legendary | Drill Storm | 12% per attack: hits every enemy within 10 m for 120% → 250% damage |
| Wasp | Common | Evasion | Dodges 2.5% → 12.5% of hits |
| Wasp | Rare | Toxin | 25% per hit: poison for 3 s, 30% → 80% of its damage each second |
| Wasp | Epic | Chain Spark | Each hit arcs to 1 → 3 more enemies for 50% → 70% damage |
| Wasp | Legendary | Static Field | While it stands, every enemy takes 15% → 35% of its damage each second |
| Deployer | Common | Nanites | Heals 1.5% → 7.5% of the damage it deals |
| Deployer | Rare | Jam Rounds | 25% per hit: target attacks and moves 20% → 45% slower for 3 s |
| Deployer | Epic | Regrowth | Every 5 s, repairs the most damaged ally for 6% → 15% of its max HP |
| Deployer | Legendary | Shield Dome | At the start and every 12 s, shields all allies for 8% → 18% of max HP |
| Commander | Common | Valor | +3.5% → +17.5% HP and damage |
| Commander | Rare | Cleave | Attacks also hit enemies next to the target for 30% → 70% damage |
| Commander | Epic | Inspire | A kill gives all allies +10% → 25% damage for 4 s |
| Commander | Legendary | Dread Presence | While it stands, all enemies deal 6% → 16% less damage |
| Grunt | Prismatic | Suppression | While it stands, every enemy attacks 8% → 20% slower |
| Lancer | Prismatic | Aegis Protocol | While it stands, the first time each ally would fall it holds at 1 HP, untouchable for 0.8 s → 2.0 s |
| Longshot | Prismatic | Weak Point Scan | Every enemy enters the battle with 8% → 20% less HP |
| Outrider | Prismatic | Blitz Protocol | For the first 8 s of a battle the whole army attacks 15% → 35% faster |
| Wasp | Prismatic | Corrosive Swarm | While it stands, every allied hit also burns 0.5% → 1.5% of the target's max HP (a quarter on bosses) |
| Deployer | Prismatic | Backup Core | While it stands, the first unit to fall each battle reboots with 30% → 70% HP |
| Commander | Prismatic | Supreme Command | The whole army starts each battle with +8% → 20% HP and damage |

Selecting a unit swaps the slot machine column for an inspection panel with its stats, Absorb LV bar, slots, traits, base ability and class. Since 8 Dec each imprint in it carries a tag with the troop it came from (Grunt, Lancer...), also in the "slots full" choice, and opens to its five levels I to V with the current one lit.

## 8. Economy and shop

Three currencies each feed one thing: energy buys spins, credits buy items and cores, chips buy permanent base upgrades.

| Currency | Lives | Comes from | Spent on |
| --- | --- | --- | --- |
| Energy | Inside a run, bank of 150 | 48 at the start, +25 per turn, enemy kills (2 regular, 6 elite, 15 boss), +10 / +20 for a new 2★ / 3★ | Spins: up to 6 a turn at 10, 15, 20, 25, 30, 35 |
| Credits | Inside a run | 5 at the start; a won wave pays 5 + 3 per wave number (up to +30), +5 elite, +10 boss; scrap 2; absorb 1; scrapping a core 5 / 10 / 20 / 40 | Black Market items, cores, rerolls |
| Chips | Permanent | Every run, win or lose: 3 + 4 per wave cleared; a win adds 6 + 2 per level + the run's depth | Base upgrades |

### Spins (since 14 Dec)

Modelled on Slotbound's machine (6 spins a wave, 100 coins then +50 each, unused spins lost). Before 14 Dec a turn had 3 spins at 10, 15 and 23, so energy saved one turn could not be spent the next.

| Rule | Value |
| --- | --- |
| Spins a turn | Up to 6; after the sixth the spin button says no spins left |
| Price | 10, then +5 for each further spin that turn (+50% of the first spin): 10, 15, 20, 25, 30, 35 |
| Lever Arm (base) and Fusion Reactor (item) | Extra spins at 10 before the price starts to climb |
| Unused spins | Lost at the end of the turn; the price resets |

### The Pin (since 10 Dec)

Every run has a Pin from the first turn: tap a reel cell (mouse, touch, keyboard or A on a pad) and it holds through the turn's next spin. One pin a turn. A nudge, blast or cascade that moves a pinned cell lets go of it without spending it. A pinned common symbol in the centre raises that spin's expected lines by about 40%; a rare one lowers them but picks the unit. The Sticky Center core makes the Pin hold 2 cells.

### Black Market

- 3 item offers, new stock every 2 waves. A reroll costs 2 credits, +1 for each further reroll until the next stock.
- A free padlock keeps an offer through rerolls and into the next stock.
- Buying an item you own levels it up (to Lv3, each level a third dearer). Items sell for half of what was paid. Prices rise by 1 every 10 waves.
- 2 item slots (up to 5 with base upgrades). Instant items use no slot.
- Each offer has a 5% chance to bring a core as a 4th card, at 25 / 40 / 60 credits for Common / Rare / Epic.

| Waves | Common | Rare | Epic | Legendary |
| --- | --- | --- | --- | --- |
| 1 to 4 | 85% | 15% | | |
| 5 to 10 | 70% | 25% | 5% | |
| 11 to 14 | 62% | 28% | 10% | |
| 15 to 20 | 52% | 32% | 15% | 1% |
| 21 and later | 45% | 35% | 18% | 2% |

### The 20 items

| Rarity | Item | Price (credits) | Effect (Lv1 / Lv2 / Lv3) |
| --- | --- | --- | --- |
| Common | Power Cell | 6 | +8 / 13 / 18 energy every turn |
| Common | Kevlar Weave | 7 | +25 / 40 / 55% HP for the whole army |
| Common | Reverse Gear | 5 | Nudge reels up as well as down |
| Common | Salvage Claw | 5 | +2 / 4 / 6 credits per won wave |
| Common | Targeting Optics | 6 | Ranged units deal +14 / 25 / 38% damage |
| Common | Servo Actuators | 6 | Melee units attack 12 / 20 / 30% faster |
| Common | Battery Pack | 4 | Instant: +20 energy |
| Common | Blast Charge | 4 | Instant: +1 blast this turn |
| Rare | Nudge Coil | 8 | +1 / 2 / 3 nudges every turn |
| Rare | Overclock | 8 | +20 / 35 / 50% damage for the whole army |
| Rare | Flak Plating | 8 | Army takes 6 / 11 / 16% less damage |
| Rare | Gyro Stabilisers | 8 | Army dodges 4 / 7 / 10% of hits |
| Rare | Insider Ticker | 7 | 1 / 2 / 3 free rerolls per stock |
| Rare | Recruit Papers | 7 | Instant: summon a random unit |
| Epic | Cost Dampener | 11 | The spin price climbs by 35 / 27 / 20% of the first spin each time, instead of 50% |
| Epic | Nanite Swarm | 10 | Units heal 3 / 5 / 7% of the damage they deal |
| Epic | Fusion Catalyst | 10 | Each absorb gives +1 / 2 / 3 extra Absorb LV |
| Legendary | Fusion Reactor | 20 | 2 more spins every turn at the starting price, before it climbs |
| Legendary | Command Uplink | 20 | +1 army allowance |
| Legendary | Spare Heart | 16 | Instant: restore 1 heart |

### Slot cores

Cores are socketed on the cabinet and change how the machine behaves. 22 are built. A run has 1 socket (up to 3 with base upgrades) and a bag of 3 inactive cores. A won elite or boss wave opens a cache with a choice of 1 of 3; later caches roll higher rarities.

| Rarity | Core | Effect |
| --- | --- | --- |
| Common | Penny Slot | First spin of each turn costs 5 instead of 10 |
| Common | Dead Cat Bounce | After a turn with zero summons, the next first spin is free |
| Common | Nudge Motor | +1 nudge per turn |
| Common | Loose Change | +1 credit for every spin that pays no line |
| Common | Oil Can | Each unused nudge refunds 4 energy at the end of the turn |
| Common | Spare Fuse | +1 blast every third turn |
| Common | Bank Vault | Energy bank 150 to 190 |
| Rare | Whale Magnet | Commander and Deployer get +50% reel weight |
| Rare | Airdrop Core | Every 6th spin of the run is guaranteed a line; the button says sure win (the only sure spin the player can see coming) |
| Rare | Magnet Reel | Once per turn, a line showing 2 of 3 has a 25% chance to complete |
| Rare | Recycler | Each cell cleared by a blast refunds 2 energy |
| Rare | Hot Streak | Each paying spin makes later spins that turn 20% cheaper |
| Rare | Rally Banner | Units summoned by a combo (2+ lines at once) get +10% HP and damage |
| Rare | Sticky Center | Your Pin holds 2 cells instead of 1: pin two of a line and the spin only needs the third (since 10 Dec; it used to hold the centre cell) |
| Rare | Mercenary Terminal | Pay 6 credits to hire 1 of 3 units; limited contracts |
| Rare | Flywheel Clutch | The turn's first paying action gives a free spin that does not use up a spin or raise the price |
| Epic | Chain Reactor | A blast that causes a line gives a free blast, once per turn |
| Epic | Hold Lever | Hold one whole reel through the next spin, once per turn |
| Epic | Orderbook | See the next symbol on each reel; nudges stop being blind |
| Legendary | Full Board Core | Blast refills use the board's most common symbol 25% of the time |
| Legendary | Gilded Mint | Once per run, 8 of 9 matching cells complete into a full board of Gilded units (+25% HP and damage) |
| Legendary | Gravity Hopper | Paying lines clear and refill; new lines pay again, up to 2 cascades |

### Base upgrades (permanent)

| Upgrade | Effect per level | Chip cost by level |
| --- | --- | --- |
| Barracks | +1 army allowance | 10, 22, 40 |
| Reactor | +5 energy per turn | 8, 15, 24, 36, 50 |
| Lever Arm | +1 spin per turn at the starting price, before it climbs | 15, 32, 55 |
| Item Rack | +1 item slot | 12, 26, 44 |
| Reel Motor | +1 nudge per turn | 20, 42 |
| Supply Drop | +10 starting energy | 10, 20, 35 |
| Core Socket | +1 core socket | 300, 800 |

Every base upgrade bought also raises enemy strength a little (+1.7% per upgrade level, more in deep waves), so a maxed base still meets a challenge. With 9 levels bought, enemies are about 28% stronger at wave 10 and 55% at wave 30.

The cabinet tape shows the live SOL price, and each spin's random seed is taken from it. This is flavour today; the market does not change odds or rewards.

## 9. Waves, enemies and difficulty

Waves grow by bringing more enemies and new enemy types, and since v7 (4 Dec) by making each enemy sturdier rather than more numerous: 2 enemies on wave 1, 6 on wave 10, and 10 at most from wave 18 (it was up to 18). As waves grow, an enemy's power moves from its attack to its HP, so late enemies take more hits and one blow no longer drops a 1★ troop.

### Wave types

| Wave | What comes | If lost |
| --- | --- | --- |
| Normal | The theme's roster by weight; special enemies join from wave 6 and wave 8 | −1 heart, run goes on |
| Elite (5, 15, 25) | 1, 2 or 3 elites (HP ×1.8, damage ×1.3) among the regulars; since v8 every enemy of the wave also has ×1.15 HP and damage; pays a core cache | Run ends |
| Boss (10, 20, 30) | The theme's boss (HP ×3 of a regular) with fewer escorts; since v8 every enemy of the wave has ×1.2 HP and damage; pays a core cache | Run ends |

A fight still going after 90 seconds is lost (it was 60 s before the sturdier enemies of v7).

### Enemy rosters

| Theme (level) | Regulars | Specials (from wave 6 / 8) | Boss and its mechanic | Art |
| --- | --- | --- | --- | --- |
| Zombie Horde (1) | Walker (slow melee), Runner (fast melee) | Spitter (ranged acid), Bloater (bursts when it dies) | Mother Rot: births Walkers during the fight; at half HP 3 Rotlings burst out of her and she keeps fighting | Painted, animated sprites |
| Alien Swarm (2) | Saucer (ranged), Grey (melee) | Lurker (warps beside your rearmost unit), Spore Pod (stands still, hatches Greys) | Overlord: splash attacks; at half HP 3 guards orbit it and take its hits | Vector placeholders |
| Rogue Machines (3) | Scrapbot (melee), Gunner (ranged) | Saw Drone (fast, ignores taunt), Repair Bot (heals allies) | Juggernaut: 30% armour until 40% HP, then sheds it and speeds up | Vector placeholders |

Wave 10 on the Zombie Horde is fixed: Mother Rot and 3 Rotlings, nothing else.

### Boss phases on waves 20 and 30 (since 10 Dec)

Waves 20 and 30 used to scale the wave-10 boss's numbers only. Now, from the wave-20 boss on, each boss fires its own phase once at 50% HP, and the wave-30 boss adds a second one at 25%.

| Boss | At 50% HP (waves 20 and 30) | At 25% HP (wave 30 only) |
| --- | --- | --- |
| Mother Rot | A toxic cloud over the front half of the field for 8 s: 3% of max HP a second to each of your units in it | Calls one Elite Walker and one Elite Runner |
| Overlord | An EMP: your army attacks 20% slower for 8 s | Calls one Elite Grey and one Elite Saucer |
| Juggernaut | A shield wall: ranged hits from the front do half damage until it wears through 20% of its max HP; melee wears it twice as fast | Calls one Elite Scrapbot and one Elite Gunner |

### How difficulty is set

Every enemy's HP and damage are multiplied by one number per wave, built from five parts: a curve over the wave number, a spike on elite and boss waves (plus the v8 bonus of ×1.15 / ×1.2), +8% per level, a learning ramp that starts the curve lower, and since v11 (21 Dec) a shape per wave: boss and elite waves are peaks and the wave after each is a breather. Base upgrades no longer strengthen the enemy (v11). Each level opens gently and reaches its full level step at wave 10.

Balance is measured two ways. A headless simulator plays whole runs with the live rules, using four scripted players: an expert, a novice, a rookie who rarely absorbs, and since 4 Dec an "owner" profile copied from the owner's own logged habits. And since 4 Dec F1 keeps a battle log of every real fight (hits to kill both ways, hit sizes as a share of HP, troops lost, seconds, the army and the foes), which the owner downloads and sends; the simulator replays those logged armies, and its replays match what happened in the owner's games.

| Version | Date | Change |
| --- | --- | --- |
| v9 | 14 Dec | The wave total climbs smoothly (waves 2, 4, 6 and 8 had been spikes of up to ×1.5: 4 of the owner's 6 losses that day were on even waves); the learning ramp eased (enemy HP −15% at wave 5, −12% at wave 9, as before at 30); the wave-10 boss spike lowered. Fitted on the owner's 17 logged fights of that day |
| v8 | 10 Dec | Boss phases on waves 20 and 30; elite waves ×1.15 and boss waves ×1.2; the Pin; Sticky Center reworked; the simulator plays the three newest cores |
| v7 | 4 Dec | Fewer, sturdier enemies that hit softer (10 at most, was 18); a 90 s fight limit; the battle log and the owner profile; then "raise the enemies a little" on waves 5 to 9 |
| v6 | 1 Dec | Waves 4 to 9 eased; specials arrive later; dev panel added |
| v5 | 1 Dec | More enemies, each weaker; curve 30% lower |
| v4 | 27 Nov | Hidden assist for weak armies on waves 1 to 5; bosses hit softer with more HP |
| v3 | 26 Nov | Bad-luck protection, more varied reel weights, hearts, energy drops |
| v2 | 25 Nov | Curve fitted to a simulated army so no level is a free win or a wall |

What the owner asked for (4 Dec): balance by hits. Enemies should neither one-shot your troops nor deal 1 damage a hit, and your troops should need a few hits to drop an enemy. The working targets are 4 to 6 hits to kill a regular, an enemy hit worth 8 to 15% of a troop's HP, and fights of 15 to 25 seconds. The owner's later ask (14 Dec): "not too easy, not too hard" across all 30 waves.

Latest simulator reading (14 Dec, v9 with 6 spins, 1,000 runs, level 1, 30 waves): the owner profile reaches wave 10 in 84% of runs and wins it 96% of the time; it reaches wave 20 in 42% and wins it 7%, so wave 20 is now the wall for that style. The novice script clears all 30 waves in 13% / 21% / 23% of runs on levels 1 / 2 / 3, the expert in 82% / 77% / 87%. The rookie wins wave 10 in 81% (20% before).

The main finding behind the wave-20 wall is the shop: the owner's logged runs (4 to 14 Dec) never bought an item, with up to 393 credits unspent. The same owner profile buying items at random wins waves 1 to 24 at 96 to 100% and wave 30 at 5%; without the shop it collapses after wave 20. This is an open question for the owner (section 12).

### Dev panel

F1 opens a panel to stage test fights, spawn and kill units, edit unit, enemy and balance numbers live (including the v8 elite and boss bonuses, each boss's phases and the number of spins a turn), and read or download the battle log (Log tab). Changes are saved in that browser and can be exported as JSON to bake into the game.

## 10. Art, UI and tech

The game is one hand-written web page with no engine or framework, which keeps iteration fast and the build playable from a link.

| Area | State |
| --- | --- |
| Player units | All 7 units and the Deployer's orbs are 3D models baked to animated sprite sheets (idle, walk, attack, hit, death, win) |
| Grades and stars | Since 11 Dec: 28 grade models (4 grades above Common for each of the 7 troops), with new Legendary and Prismatic weapons, and 140 star-kit sheets (each troop's 2★ and 3★ class kits on all 5 grade models). Grade sheets load in the background on a PC; kit sheets load only when a unit wears one. Since 15 Dec the Grunt uses a full sheet per form and grade instead of kits (`assets/units/grunt_<grade>_<form>/`), listed in `assets/units/forms.json` by the build; the 4 Common forms baked, 16 to go |
| Enemies | Zombie Horde fully painted and animated (6 enemies). Alien Swarm and Rogue Machines are still vector placeholders |
| Art pipeline | Concept images, the owner picks and edits one, 3D model (Meshy), rig and animation (Blender), baked sprite sheet. Star kits are built in code from a piece list and fixed to the bones during the bake |
| Battlefield | Since 8 Dec, on a PC: a painted strip 30 waves long (8 tiles extended from the original field painting), and the army marches a quarter screen forward between waves, with landmarks at the boss waves. A second scene, industrial docks, exists as a preview only. Phones show the original field |
| Camera | Since 10 Dec, phones only (a PC stays still, as the owner asked on 11 Dec): it starts on your side while deploying, pulls out on BATTLE! to frame every fighter, and can be dragged to pan; the field band is centred with the painting continued above and below |
| Other art | Painted slot symbols, cabinet, backgrounds and the first 19 cores. Newer cores and items show letter monograms. General Kessel's portrait for the tutorial |
| Screen layout | Slot cabinet on the left, battlefield on the right; a stacked layout on phones |
| Main screens | Slot machine, unit inspection panel, battle panel, Black Market stall, core cache reveal, Kit, Codex (enemy and lore entries unlocked by play), Settings, Conquest map |
| Slot feel | Lever pull, reel clicks, near-miss tease, win tiers, stamps on the reels, the teal Pin outline and tag |
| Audio | Recorded and synthesized effects with per-category volume; prep, battle and boss music playlists |
| Input | Mouse, touch and full gamepad play with on-screen button glyphs |
| Code | About 5,200 lines of plain JavaScript in the game source, plus the dev panel, Codex, gamepad, ground and Conquest modules (about 7,600 in all), built into the page by a script; a small Node server serves it and the market feed |
| Saves | Chips, base upgrades, settings, the battle log and a Conquest match in progress are kept in the browser. There are no accounts and no server-side state |
| Tools | Balance simulator (with the owner profile and replays of logged fights), the battle log, the dev panel, test benches for the roster, battle, slot feel and ground calibration, a turnaround tool for 3D models, the battlefield painter |
| Performance | Fighters move on the GPU (2 Dec); v7's cap of 10 enemies (was 18) also cuts the load; new effects are static or opacity-only so they never repaint the field |

## 11. Progress so far

The playable game went from a first prototype to a full campaign, a first multiplayer mode and graded 3D art in about three weeks.

| Date (2026) | What landed |
| --- | --- |
| 15 Dec | Evolution trees by grade for the Grunt (6 new classes and 3★ forms), full sprites per form with a fallback chain, the tree in the 2★ card, the unit panel and the Codex |
| 14 Dec | Spins as in Slotbound (up to 6 a turn, +5 a spin); Difficulty v9 fitted on the owner's logged fights |
| 11 Dec | Grade models for all 7 troops; new Legendary and Prismatic weapons; 3D star kits for every class; imprint slots by grade; the camera kept to phones |
| 10 Dec | Difficulty v8 (boss phases, harder elite and boss waves, the Pin); the phone camera; notices off the field and slimmer nameplates; the phone fight centred |
| 8 Dec | Readability pass (imprint origins, grade emblems, 22 traits, tactical pause and battle panel); the walking battlefield; the docks scene preview |
| 4 Dec | Battle log; Conquest 1v1 against a bot; Difficulty v7 (fewer, sturdier enemies); taps only select; no sure last spin; random hidden sure spin; Mother Rot fights on |
| 3 Dec | Clans v2: six clans decided by class and grade, with Slotbound-style bonuses; the Prismatic grade from full boards, with 7 army-wide imprints; the Sponsor pick before a run; all 14 3★ signatures working in battle; General Kessel's tutorial for new players |
| 2 Dec | Unit grades with 21 new graded imprints; 25 traits; two passes of battle-lag fixes |
| 1 Dec | Difficulty v5 and v6; dev panel; the whole Zombie Horde painted and animated; per-weapon shot effects and sounds; imprints v2 with absorption slots and the unit inspection panel |
| 30 Nov | Enemy variety: 6 special enemies and a mechanic for each boss |
| 29 Nov | Black Market rebuilt with rarities and item levels; merging replaced by absorbing; clans; 3 new cores; units beam in; new reel sounds |
| 27 Nov | Overcapacity and absorption; the allowance lock; softer bosses; final-kill slow motion and multi-kill callouts; hidden assist limited to waves 1 to 5 |
| 26 Nov | First commit of the playable game; hit feedback and sound; music; Difficulty v3; hearts and energy drops; public build; gamepad support |
| 24 to 25 Nov | Prismatic before version control: the 7-unit roster, screen layout, first cores and shop, 2.5D ground, Difficulty v2 |

## 12. Open questions, gaps and what is not built

Feedback is most useful on the questions below; each maps to a system that can be changed on its own.

### Questions for reviewers

1. **Difficulty.** After v9, waves 1 to 10 should feel fair and wave 20 is the wall for a player who never buys items. Should the game be balanced assuming the player uses the shop (and teach it), or stay beatable without it?
2. **The shop.** The owner's logged runs never bought an item, with hundreds of credits unspent. Is the Black Market easy to miss, not worth it, or too slow (new stock every 2 waves, 2 item slots)?
3. **Slot decisions.** With up to 6 spins, 1 pin, 1 nudge and 1 blast a turn, does the turn feel like choices or like pulling and hoping? Is +5 energy a spin the right step?
4. **Too many layers?** A unit has stars, a class, a clan (set by class and grade), a grade, traits and imprints. Which of these do you understand without help, and which feel like noise?
5. **Absorb clarity.** Is it clear that stars only come from absorbing, that slots come from the grade, and what you gain or lose when you feed one unit to another?
6. **Grades and kits.** Each grade now has its own model and emblem, and each class adds a kit at 2★ and 3★. Can you tell grades and classes apart at play size, on a PC and on a phone?
7. **Traits.** Which of the 22 traits are exciting, which are dull, and which are too strong?
8. **Placement.** Does where you put units feel like it changes the fight?
9. **Onboarding.** General Kessel's tutorial (section 2) teaches the first turn and then one mechanic at a time. Is it too much talking, too little, or right? Does a new player absorb and shop on their own afterwards?
10. **Battle readability.** With the tactical pause, the battle panel, slimmer nameplates and notices off the field, can you follow a fight? On a phone the camera frames every fighter, so troops are small (about 38 px); would bigger troops with a recalibrated tall field be better?

### Known gaps in the build

- The owner's logged runs so far ended between waves 8 and 15, so waves 15 to 30, the v8 boss phases, Clans v2, the Prismatic grade and the 3★ signatures have been checked in the simulator and in test fights far more than by a person.
- Wave 5 is an elite wave, so the v8 elite bonus (×1.15) reaches new players inside the early waves.
- Most of the expert script's losses at wave 30 are the 90-second fight limit, not a wiped army.
- In the simulator the Pin adds choice more than power: holding one cell does not raise the expert's results; Sticky Center's two cells do.
- Alien Swarm and Rogue Machines enemies are placeholder art; newer cores and items have no painted art; units have no grade portraits yet.
- Level 1 is the only level with painted enemies, so levels 2 and 3 look unfinished next to it.
- The walking battlefield is PC only and not in Conquest; the docks scene is a preview and nothing picks it in a run yet.
- Melee attacks have no swing sound.

### Designed but not built

These exist only as a written design and are not part of the playable game.

| Idea | One line |
| --- | --- |
| War Table | A shared hex world map with borders, terrain, resources and 4-week seasons. Its map and 3 factions now host Conquest (section 13); borders, resources and seasons are not built |
| Factions | Faction identity, tech trees and anti-snowball rules |
| Market layer | Live market "weather" that changes a run, and a Call the Candle prediction mechanic |
| Forward Base | A deeper permanent base with buildings and research, replacing the 7 simple upgrades |
| Evolution trees for the other six troops | The Grunt's system (section 4) applied to the Lancer, Longshot, Outrider, Wasp, Deployer and Commander, one at a time |
| Bigger roster | 29 units including 16 mechs, with chassis and hardpoints |
| Affixes and item combining | Random stat rolls on units and recipes that fuse items |
| Extra modes | A daily fixed-seed challenge, a draft mode, a benchmark mode |
| Multiplayer | A first version is built (section 13: 1v1 against a bot). Still to come: real 1v1 between two people, more players, AI agents as players |
| Monetization | Options and risk flags are written down; nothing is decided or built |

## 13. Conquest (multiplayer, first version)

Since 4 Dec, Base has a Conquest mode: a 1v1 match on the War Table map against a bot. You take territories one road at a time, and a rival's territory is defended by the army that took it. The rules live in their own module so a server can later run real 1v1 between two people; that part isn't built yet.

### Owner decisions (4 Dec)

- Keep the War Table's 3 factions: Rust Bears, Verdigris Bulls, Slate Crabs.
- 1v1 first, more players later.
- A match lasts 30, 60 or 90 minutes, never days.
- One army for the whole match.
- Most points when the clock runs out wins (still under review).
- Losing an attack costs nothing but the turn. A random lost unit was tried first and switched off the same day, until Conquest balance is reviewed.
- Sponsors and base upgrades don't count: everyone starts equal.

### A match

1. Setup: on Base, DEPLOY asks Campaign or Multiplayer. Multiplayer opens the setup: pick a faction, a rival (Bot Rookie or Bot Veteran) and the length. A match in progress shows Resume and New match there.
2. Map: about 40 territories joined by roads. You can attack only a territory that shares a road with one you hold. Player HQs can't be attacked. The map draws only the roads that matter: gold roads to the territories you can attack, and the tapped territory's roads dashed.
3. Camp: the usual game screen (machine, absorb, items, formation). The HUD shows the target; the rail has a Map button and the clock.
4. Fight: a neutral territory plays a story wave of its biome's enemy (Rotlands: Zombie Horde, Crash Site: Alien Swarm, Foundry: Rogue Machines). A rival's territory sends its garrison, which walks in from the right in the formation it was given, with its items and cores.
5. Win: the territory is yours and a copy of your army guards it. Credits as for that wave; elite and boss territories also drop their cache.
6. Lose: the territory holds and your army falls back whole; try again next turn.
7. Each attack is one turn. Every territory beyond your HQ adds +1 energy a turn (max +15); every 4 add +1 army allowance (max +4).
8. Time's up: most points wins. Pays 3 chips + 1 per territory held, +10 for a win.

You can leave a match from its menu. The clock and the rival keep going, and Base shows Resume conquest.

### Territories

| Territory | What holds it | Points |
| --- | --- | --- |
| The Exchange (centre) | Boss wave 20 | 3 |
| Lair (the corners) | Boss wave 20 | 2 |
| Third faction's HQ (neutral in 1v1) | Elite wave 15 | 2 |
| Landmark | Elite wave 5 or 15 | 2 |
| Ordinary land and passes | Story wave 2 next to the HQs, up to 16 far out | 1 |
| Your HQ | Can't be attacked | 1 |

The HQs sit next to the centre, so apart from the Exchange the map gets harder going out from the bases, not in toward the centre.

### The bot

| Bot | Turn every | Before it attacks | Territories in 60 min, nobody contesting |
| --- | --- | --- | --- |
| Rookie | 140 s | Tries 2 targets once each; 30% of its turns it attacks blind | About 24 (3 failed attacks) |
| Veteran | 100 s | Tries 4 targets twice each | About 34 |

The bot plays its own run of the same machine with the balance sim's player and follows the same rules. At 95 s and 70 s a turn both bots took the whole map in an hour without losing, so they were slowed down.

### Open

- Faction passives aren't in: the 3 factions differ only in colour and start spot.
- Real 1v1 between two people needs a server (match codes or matchmaking).
- Conquest balance has not been reviewed since the v7 to v9 difficulty changes and the 6 spins; the bot's pace was set before them.
- Feedback wanted: is the bot's pace right, should a lost attack cost something once balance is reviewed, and should the winner be decided by points or by territory count?
