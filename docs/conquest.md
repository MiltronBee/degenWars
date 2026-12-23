# Conquest (multiplayer mode, prototype)

Asked by the owner on 2026-12-04: a mode next to the story (wave) runs, built like Risk plus LoL's Demacia Rising
on top of the War Table ([map.md](map.md)). Phase 1, built here: a 1v1 match against a bot on this device.
Phase 2: the same match between two people through a small server (the rules are already in a pure module for that).

## Owner decisions (2026-12-04)
- Keep the War Table's 3 factions (Rust Bears, Verdigris Bulls, Slate Crabs) and add the new ideas.
- 1v1 first, more players later.
- Asynchronous but short: a match lasts the same hour(s), never days. Picked at setup: 30, 60 or 90 minutes.
- One army for the whole match.
- Winner: most territory points when the clock runs out (still under review).
- Losing an attack costs one unit, picked at random, "so the player feels it and has to spin again".
  Switched off the same day ("si no se hace imposible, no hemos revisado el balance ahí"): `CQ_LOSS_UNIT=false` in
  game.src.html until Conquest balance is reviewed.
- Sponsors and base upgrades don't count; everyone starts equal.

## How a match plays
- **Getting in:** Base's DEPLOY asks which game: Campaign (the level, depth and Sponsor picked on Base, with base upgrades)
  or Multiplayer (Conquest: Start a match, or Resume / New match when one is in progress). Owner's request, 2026-12-04.
- **Board:** the War Table generator (radius 6, 127 hexes) grouped into ~40 territories joined by roads. Each player
  starts on their faction's HQ near the centre. In 1v1 the third faction's HQ is neutral ground (elite wave 15, 2 pts).
  The Exchange in the centre is a boss-20 territory worth 3 points. Lairs (boss 20) and landmarks (elite 5 or 15) are
  worth 2. Ordinary land and passes are worth 1.
- **Difficulty:** a neutral territory plays a story wave of its biome's enemy (Rotlands → Zombie Horde, Crash Site →
  Alien Swarm, Foundry → Rogue Machines). Its wave grows with its hex distance from the HQs: about 2 next to them, 11–16
  far out. Lairs sit in the corners. The centre itself is the Exchange (boss 20), so "harder toward the centre" holds
  only for that one territory. The rest gets harder going out from the bases.
- **Reach:** you can only attack a territory that shares a road with one you hold. Player HQs can't be attacked.
- **Camp:** the usual game screen (Summoner, absorb, items, formation). From the map you pick a target, then "Prepare in
  camp" or "Attack!". The camp's rail has a Map button and the clock.
- **Win an attack:** the territory is yours and a copy of your army as it stood guards it (its garrison: units, stars,
  items, cores, formation). Credits as for that wave; neutral elite and boss territories also drop their cache.
- **Lose an attack:** only the turn is lost; your army falls back whole (with `CQ_LOSS_UNIT` on, one random unit falls).
- **Rival ground:** you fight its garrison, mirrored onto the enemy side (it walks in from the right in the formation it
  was given, with its own items, cores, clan bonuses, Black Box and Blitz).
- **Turns:** each attack is one turn (energy, shop restock, grade and shop odds advance as in a run). Holding ground adds
  +1 energy a turn per territory beyond the HQ (max +15) and +1 army allowance per 4 (max +4).
- **End:** when the clock runs out, most points wins; equal points is a draw. Pays chips: 3 + territories held, +10 for a win.
  You can leave the match from the menu; the clock and the rival keep going, and Base shows **Resume conquest**.

## The bot (Phase 1 rival)
It plays its own run of the same machine with the balance sim's player (`simManage`). On its turn it scouts the
likeliest targets with trial fights on a copy of its purse, attacks the best bet, and follows the same rules
(garrison on a win, the same `CQ_LOSS_UNIT` rule on a defeat).
- **Rookie:** a turn every 140 s; scouts 2 targets once each; 30% of turns it attacks a random reachable target blind.
- **Veteran:** a turn every 100 s; scouts 4 targets twice each.

In a 60-minute match with nobody contesting, the Rookie takes about 24 territories (3 failed attacks) and the Veteran about 34.
At 95 s and 70 s with full scouting both cleared the board without a loss, which is why they were slowed down.
A bot turn costs 15–40 ms of the main thread (9 headless battles at most).

## Files
- `conquest/match.js`: the rules, pure and ready for a server. `board(seed)` groups hexes into territories, roads, waves,
  points, names. `newMatch`, `targets`, `canAttack`, `resolve`, `income`, `score`, `winner`, `timeLeft`. Tuning in `CQ`.
- `conquest/board.js`: the painted map renderer (pan, pinch, wheel, tap): owner washes, only the roads that matter (gold and moving
  toward your targets, dashed for the tapped territory's; the rest hidden, roads between your own territories too, owner
  2026-12-04: "too many lines"), pulsing targets, pieces with garrison size, and a name tag on every territory with an icon for its
  kind (castle HQ, swords lair, star landmark, $ Exchange, peak pass, house land) in its owner's colour, placed so tags never
  cover each other, a piece or a wave tag. Owner 2026-12-04, after Demacia Rising's map: its readability, not its style.
  The board fits beside the territory card (`inset`).
- `conquest/map-core.js`, `conquest/art/`: the War Table generator and textures (moved from `lab/`; `lab/map.html` still uses them).
- `conquest/conquest.css`: map view, territory card, news feed, setup modal, the camp strip.
- `game.src.html`: the CONQUEST block before `render()` (state, map view, camp hooks, PvP setup `cqArm`, end of an attack
  `cqEnd`, the bot `cqBotTurn`, clock `cqTick`, save/resume under `degenWars.cq.v1`). The battle code is side-symmetric
  for this: per-side team state `F.ts`, `enemy` marks story enemies, `u` marks units (so garrison units keep their stars, traits and procs).
- Tests: `?cq=<faction 0-2>&bot=rookie|veteran&min=60` starts a match at once; `window.dwCq` exposes its state and hooks.

## Not built yet / open
- Faction passives (the War Table's faction rules) are not in yet: the 3 factions only differ in colour and start spot.
- Phase 2 server: real 1v1 between two people (matchmaking, accounts or match codes, the server running `match.js`).
- Balance: the story game is currently easy (see the balance pass), so garrisons and high waves fall fast.
- The owner's reference screenshot (Screenshot 2026-12-04 084808.png) hasn't arrived yet.

# The Front (persistent map, step 1)

Owner, 2026-12-22: the multiplayer becomes a persistent map with players on it. You prepare your own army beforehand and attack a
territory straight with it; base upgrades don't count; the faction isn't chosen. This is step 1 of the plan: it runs on one device,
with bots in the other seats (always marked BOT), to find out whether attacking saved armies is fun before building the server.
Base → DEPLOY → The Front. Conquest 1v1 stays as the quick match.

## Rules (tuning in `FRONT`, conquest/match.js)
- 3 factions, 4 commanders each. You get a random one (on the server: the one with the fewest people).
- Every 8 h: one attack (stock of 6, 3 to start) and one camp supply (a turn's energy, spins, nudges, shop). Equal for everyone.
  Supplies are taken with the rail's SUPPLY button and pile up, so a newcomer also gets those of the days already played.
- An attack is one fight with the army as it stands, next to ground your faction holds. It is spent as the fight starts.
- Win: a copy of your army guards it under your flag; you keep yours, plus the wave's credits (and the cache on enemy elite or boss
  ground). Lose: only the attack.
- 8 h of protection after a capture. A garrison fights at 100% for 2 days, fades to 40% and leaves on day 6.
- A faction over 40% of the map is stretched thin: its garrisons age faster, in step with its share.
- The enemy always keeps at least 20% of the map: below that it overruns the oldest garrisons (never one under a day old).
- A season is 14 days. Most points wins. No chips or prizes yet.

My proposals, for the owner to confirm: the supply rule, keeping your army on a win or a loss, the newcomer's supplies, and the
last two map rules. Those two came from simulated seasons: without them the enemy was gone by day 8 and one faction reached 33 of
35 territories; with them, 4 seasons of bots ended between 11 and 17 points per faction, with 4 to 6 territories still the enemy's.

## Trial tools
The map's ☰ menu skips 8 hours or 1 day, or starts a new map. `?front=1` enters at once, `?front=new` starts over. Saved under
`degenWars.front.v1`. All of it is `ft*` in game.src.html, on Conquest's map, camp and fights.

## Repeatable fights (step 2, built 2026-12-23)
The same fight always ends the same way: on any browser, at any frame rate or game speed, and in Node, where the server will run.
- **Card:** `fightCard(seed)` holds everything a fight depends on as plain data: both armies (or the wave), items, cores, garrison
  strength and a seed. `playCard(card)` fights it with no screen and returns `{won, t, sum}`; `sum` is a fingerprint of every fighter's
  final HP and place. Both are on `window.dwFight`; `dwFight.last` is the last fight played on screen.
- **What had to change:** the fight draws its chance from the seed (effects and sounds keep `Math.random`); it moves in fixed steps of 40 ms,
  and the screen glides between steps; its sine, cosine, powers and distances are the game's own, because browsers round theirs differently;
  a unit's traits are rolled before the card is taken, not inside the fight.
- **In Node:** `tools/fight-engine.mjs` loads index.html's own script, so the server runs exactly the code the players run.
- **Test:** `node tools/fight-test.mjs` (Node, Chrome, Firefox, and real fights on screen at 1x, 2x and 3x). Run it after touching a fight
  rule, and bump `FIGHT_V`. Safari is not covered: it doesn't run on this machine.
- **Log:** F1's battle log now keeps the card of the last 40 fights, so a fight in a log can be played again blow by blow.
- **Difficulty:** the fixed step changes nothing measurable (level 1, novice without items: 22% at 16.7, 33, 40 and 50 ms).

## Next (not built)
The server, with 5 to 10 invited people.
