# Facciones: propuesta para aprobar

Propuesta del 22 de diciembre de 2026, basada en https://slotbound.net/factions. **Nada de esto está programado todavía.**

## Reglas
- Se quita el Sponsor. No se elige nada al empezar.
- Una tropa entra a una facción cuando evoluciona a 2★. La facción depende de la evolución que elijas, no de la calidad.
- Las dos evoluciones que te ofrece una tropa son siempre de facciones distintas.
- Cuentan las evoluciones distintas. Dos Rifleman cuentan como una, y Rifleman y su 3★ (Sharpshooter) también.
- El conteo se hace al empezar la batalla.
- Todas abiertas desde el inicio.

## Las 10 facciones

| Facción | En Slotbound | Tropas distintas | Bono | Evoluciones |
| --- | --- | --- | --- | --- |
| **Iron Bastion** | Empire | 2 / 4 / 6 | Sus tropas empiezan con un escudo de 10 / 20 / 35% de su vida | 10 |
| **Scrapper Gang** | Outlaw | 2 / 4 / 6 | +15 / 35 / 60% de daño a enemigos con 40% de vida o menos | 9 |
| **Signal Corps** | Tribe | 2 / 4 / 6 | Atacan 8 / 16 / 30% más rápido; la mitad cuando cae una de ellas | 9 |
| **Reserve Guard (nueva)** | Forest | 2 / 4 / 6 | Una vez por batalla, al bajar a 50% de vida, se curan 10 / 18 / 30% | 8 |
| **Arc Institute (nueva)** | Arcane | 2 / 3 / 4 | Sus habilidades (quemaduras, rebotes, explosiones, firmas de 3★) hacen +12 / 22 / 40% de daño | 7 |
| **Blacklist (nueva)** | Abyss | 2 / 3 / 4 | Quien ataca a una de ellas recibe +20 / 30 / 40% de daño de esta facción por 5 s | 6 |
| **Reclaimers** | Undead | 2 / 3 / 4 | +3 / 4 / 5% de daño cada vez que cae alguien, hasta 10 veces | 5 |
| **Relief Corps (nueva)** | Holy | 2 / 3 | Todo tu ejército recibe +20 / 35% de curación | 6 |
| **Foundry** | Engineer | 2 / 3 | Todo tu ejército: los objetos de combate valen un nivel más / todos los objetos | 5 |
| **Black Box** | Celestial | 2 / 3 | Una vez por batalla, cuando queda una sola tropa, todas las caídas vuelven con 20 / 40% de vida | 5 |

## Qué evolución va en cada una

Se escribe 2★ → 3★ (tropa).

### Iron Bastion
- **Common:** Grenadier → Demolisher (Grunt), Bulwark → Iron Wall (Lancer), Overseer → Architect (Deployer), Bomber → Payload (Wasp), Warlord → Warmaster (Commander)
- **Rare:** Siege Gunner → Howitzer (Longshot), Zeppelin → Leviathan (Wasp)
- **Epic:** Steamhammer → Anvil (Lancer)
- **Legendary:** Dreadnought → Omega Titan (Grunt)
- **Prismatic:** Monolith → Zenith (Grunt)

### Scrapper Gang
- **Common:** Rifleman → Sharpshooter (Grunt), Breaker → Wrecker (Lancer), Ghost → Phantom (Longshot), Lancehead → Drillhead (Outrider), Duelist → Champion (Commander)
- **Rare:** Headhunter → Collector (Longshot), Jackal → Ripper (Outrider)
- **Epic:** Bloodhound → Ironjaw (Grunt), Hookblade → Butcher (Lancer)

### Signal Corps
- **Common:** Marksman → Railmaster (Longshot), Raider → Reaver (Outrider), Swarmer → Hivemind (Deployer), Hornet → Stinger (Wasp)
- **Legendary:** Cyclone → Tempest (Outrider), Conductor → Maestro (Deployer), Interceptor → Thunderbolt (Wasp), Regent → Emperor (Commander)
- **Prismatic:** Shardblade → Seraph (Lancer)

### Reserve Guard (nueva)
- **Rare:** Stalker → Apex Hunter (Grunt), Magpie → Condor (Wasp), Steamknight → Colossus (Commander)
- **Epic:** Beekeeper → Broodmother (Deployer), Mosquito → Lamprey (Wasp), Crusher → Earthshaker (Commander)
- **Prismatic:** Flicker → Mirage (Outrider), Dragonfly → Starburst (Wasp)

### Arc Institute (nueva)
- **Rare:** Plasma Gunner → Obliterator (Grunt), Kettle → Cauldron (Deployer)
- **Epic:** Firebrand → Meteor (Outrider), Cinderfly → Phoenix (Wasp)
- **Legendary:** Arc Rifle → Stormcaller (Longshot)
- **Prismatic:** Refractor → Spectrum (Grunt), Orrery → Constellation (Deployer)

### Blacklist (nueva)
- **Epic:** Harpooner → Whaler (Longshot)
- **Legendary:** Spec-Ops → Phantom Prime (Grunt), Impaler → Godspear (Lancer), Oracle → Panopticon (Wasp)
- **Prismatic:** Glint → Eclipse (Longshot), Facet → Comet (Outrider)

### Reclaimers
- **Rare:** Reaper → Grim Harvester (Lancer)
- **Epic:** Vulture → Carrion (Outrider), Gravekeeper → Ferryman (Commander)
- **Legendary:** Specter → Nightfall (Longshot), Swordsaint → Bladestorm (Commander)

### Relief Corps (nueva)
- **Rare:** Tinker → Patchwork (Deployer), Chieftain → Scrap Baron (Commander)
- **Legendary:** Aegis → Sentinel Prime (Lancer)
- **Prismatic:** Shardwarden → Halo Sovereign (Lancer), Lumen → Aurora (Longshot), Diadem → Solaris (Commander)

### Foundry
- **Rare:** Pile Driver → Siege Ram (Lancer), Steamrunner → Locomotive (Outrider)
- **Epic:** Stoker → Crucible (Grunt), Bombard → Kiln (Longshot), Rivet → Foreman (Deployer)

### Black Box
- **Legendary:** Valkyrie → Skyfall (Outrider), Cipher → Enigma (Deployer)
- **Prismatic:** Glimmer → Beacon (Deployer), Medusa → Nebula (Wasp), Gemini → Kaleidoscope (Commander)

## Al programarlo
- El conteo de hoy distingue tropa y rama, no calidad (`clanCounts`): hay que contar por evolución, porque ahora una facción mezcla calidades.
- Los bonos cambian la fuerza del ejército, así que la dificultad se vuelve a medir después.
