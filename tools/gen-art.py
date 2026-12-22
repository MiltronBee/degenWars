#!/usr/bin/env python3
"""
degenWars painted art.   python3 tools/gen-art.py [--force name[,name]] [--only name[,name]] [--rekey]
Raw model output -> tools/.src/<name>.png ; game assets -> art/<name>.webp
Image model key is read at runtime from ~/solSoccer/.env (ALT=...). Never printed, never stored here.
"""
import base64, pathlib, sys, time, requests
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = ROOT / 'art'; ART.mkdir(exist_ok=True)
SRC = ROOT / 'tools' / '.src'; SRC.mkdir(parents=True, exist_ok=True)
MODEL = 'gemini-3.1-flash-image'

def env(path, key):
    for line in pathlib.Path(path).expanduser().read_text().splitlines():
        if line.startswith(key + '='): return line.split('=', 1)[1].strip().strip('"\'')

STYLE = ('Expressive, gestural oil painting. Retrofuturistic military, analog science fiction, dystopian war illustration. '
         'Muted earth tones, oxidized metals, heavy painterly texture, visible loaded brushstrokes, calligraphic marks, '
         'selective detail, cinematic chiaroscuro, figurative neo-expressionism, tactile, melancholic. ')
NOTXT = ' No text, no letters, no numbers, no logos, no watermark, no signature, no frame, no border.'

def chroma(key):
    col = 'pure chroma-key green (#00FF00)' if key == 'g' else 'pure chroma-key magenta (#FF00FF)'
    return (f' The background must be a perfectly flat, uniform, solid {col} colour filling the whole canvas edge to edge: '
            'no texture, no brushstrokes, no gradient, no ground, no cast shadow, no scenery in the background. '
            'The subject is isolated, centred, fully inside the frame with margin on all sides, with a crisp clear outer silhouette. '
            f'Do not use that {"green" if key == "g" else "magenta"} colour anywhere on the subject.')

SPR = ('Single full-body game character sprite, 3/4 side view, facing RIGHT, standing on nothing, '
       'bold readable silhouette with strong light/dark value contrast so it reads at 60 pixels tall, chunky simple shapes, '
       'not too much fine detail, warm rim light from the upper left. ')

def unit(desc, key='g'):
    return dict(prompt=STYLE + SPR + desc + chroma(key) + NOTXT, ar='1:1', kind='sprite', key=key, max=320)

def sym(desc, key='g'):
    return dict(prompt=STYLE + 'A bold painted emblem icon for a slot machine reel symbol, centred, front view, '
                'one simple iconic shape that is instantly recognisable when tiny (70 pixels), thick shapes, strong dark outline brushwork, '
                + desc + chroma(key) + NOTXT, ar='1:1', kind='sprite', key=key, max=256)

def item(desc, key='m'):
    return dict(prompt=STYLE + 'A small painted game item icon, centred, simple bold iconic object readable at 40 pixels, thick shapes, strong dark outline brushwork, '
                + desc + chroma(key) + NOTXT, ar='1:1', kind='sprite', key=key, max=128)

def core(desc, glow, key='g'):
    return dict(prompt=STYLE + 'A small painted game icon of a slot-machine CORE CARTRIDGE, centred, front three-quarter view: a squat round tarnished brass '
                'canister with riveted bands and a domed thick glass window on the front, ' + glow + ' light glowing from inside the dome; inside the glass, '
                + desc + ' Bold simple shapes readable at 48 pixels, strong dark outline brushwork, heavy painterly texture.' + chroma(key) + NOTXT,
                ar='1:1', kind='sprite', key=key, max=256)

def emblem(desc, key='g'):
    return dict(prompt=STYLE + 'A painted military faction insignia, centred, seen straight on: one heavy cast-metal badge with a simple distinctive outer silhouette, '
                'one single bold symbol in thick raised relief filling most of it, flat enamel colour fields, readable at 24 pixels, very strong light-dark value contrast, '
                'thick dark outline brushwork, chipped enamel and worn metal edges, warm light from the upper left. Same style as a matching set of army insignia. '
                + desc + chroma(key) + NOTXT, ar='1:1', kind='sprite', key=key, max=192)

def imp(desc, col, key='g'):
    return dict(prompt=STYLE + 'A small painted ability icon for a robot army game, centred, exactly one single bold object or symbol with a chunky simple silhouette that fills the frame, '
                'instantly readable at 20 pixels, very thick shapes, no thin lines, no small details, very strong light-dark value contrast, bright against a dark panel, '
                f'thick dark outline brushwork, warm light from the upper left, dominant colour {col}. No badge, no plate, no circle behind it. Same style as a matching set of icons. '
                + desc + chroma(key) + NOTXT, ar='1:1', kind='sprite', key=key, max=112)
RARE, EPIC, LEG, PRIS = 'pale teal-cyan (#8fd0c8) with steel', 'soft violet-orchid (#d2a6d6) with dark iron', 'bright gold (#f6d987) with ivory', 'hot pink (#ff7ad9) crystal with pale iridescent facets'

# ---- UI art (buttons, menus, icons): see docs/style.md "Art" ----
TEX = ('A flat, straight-on, evenly lit surface texture filling the entire frame edge to edge, abstract, no objects, no perspective, no vignette, '
       'no central focal point: the middle of the frame is calm, quiet and low in contrast so text can sit on top of it; '
       'any wear, scratches and stains are small, soft and spread evenly. Suitable as a tileable background texture behind game UI. ')
PLATE = ('A flat, straight-on, evenly lit close-up of a single surface filling the entire frame edge to edge, like the face of a heavy industrial push-button plate, '
         'abstract, no objects, no bolts or rivets in the middle, no perspective, no vignette, no frame; the middle is smooth and even in tone so a word can be printed on it, '
         'with fine painterly brush texture, light scuffs and slight edge wear only near the borders. ')
def tex(desc, ar='1:1', w=640):
    return dict(kind='bg', ar=ar, w=w, prompt=STYLE + TEX + desc + NOTXT)
def plate(desc):
    return dict(kind='bg', ar='21:9', w=560, prompt=STYLE + PLATE + desc + NOTXT)
def uic(desc, key='m'):
    return dict(prompt=STYLE + 'A small painted game UI icon, centred, one single bold iconic object seen front-on, a chunky simple silhouette that is instantly '
                'readable at 24 pixels, very thick shapes, strong dark umber outline brushwork, strong light-dark value contrast, limited palette of aged ivory, '
                'tarnished brass ochre and gunmetal steel with at most one small accent colour, warm light from the upper left. Same style as a matching set of icons. '
                + desc + chroma(key) + NOTXT, ar='1:1', kind='sprite', key=key, max=128)

JOBS = {

 # ---- UI: panel and menu textures ----
 'ui-steel': tex('A nearly uniform dark gunmetal steel plate, very dark charcoal (#26282a) with subtle cold steel-blue grey, smooth horizontal dry-brushed paint strokes of almost the same value, '
   'only faint fine scratches; no rust patches, no large blotches, no bright spots anywhere; very low contrast, quiet and even like a calm painted wall of steel.', '4:3', 800),
 'ui-paper': tex('Aged manila / ivory military field document paper (#D4C9AD and dirty khaki #B6AD94), faint fibres, soft coffee-brown foxing spots and stains spread thinly, '
   'very slight crease lines, light and calm, low contrast, no writing, no printed lines.', '4:3', 640),
 'ui-crate': tex('Painted olive drab military ammunition crate wood (#62644C), horizontal planks with thin dark gaps between them, chipped olive paint showing raw umber wood, '
   'scuffs and grime, even and calm, muted, low contrast.', '4:3', 640),
 'ui-canvas': tex('Heavy weathered olive-khaki military canvas tarpaulin, coarse woven fabric grain, soft dirt stains and faded water marks, slightly sagging soft folds, '
   'dark muted tones, low contrast.', '16:9', 800),
 # ---- UI: button plates ----
 'ui-btn-red': plate('Glossy chipped cadmium-red enamel paint (#B3261E) on steel, deep saturated red with slightly darker red at the bottom, a few tiny chips showing dark metal at the very edges.'),
 'ui-btn-oxide': plate('Oxide-red rust-coloured painted war plate (#864F3B to deep brown-red #5e2216), pitted rusty iron, dry-brushed orange-brown rust, darker towards the bottom.'),
 'ui-btn-steel': plate('Cold brushed gunmetal steel (#56605f to #353c3d), mid-grey steel-blue, dry-brushed horizontal strokes, light scuffs, slightly darker towards the bottom.'),
 'ui-btn-brass': plate('Worn polished brass plate, warm mustard gold (#C9A23A to darker #8a6a2c), brushed metal strokes, light tarnish at the edges, slightly darker towards the bottom.'),
 # ---- UI: icons (rail / action bar) ----
 'ui-i-codex': uic('A thick closed military field dossier book bound in aged ivory card with a dark leather spine and a small red stamp mark on the cover.'),
 'ui-i-shop': uic('A small heavy black-market canvas coin sack tied at the neck with rope, bulging, with a single brass coin leaning against it.'),
 'ui-i-kit': uic('A chunky steel toolbox with a brass handle on top, lid slightly open, a large cog gear and a wrench sticking out.'),
 'ui-i-speed': uic('A round brass pressure gauge dial with an ivory face, a bold dark needle pointing to the upper right, tick marks only, no numbers.'),
 'ui-i-battle': uic('Two heavy machine-made broad blades crossed in an X, gunmetal steel with brass hilts and a small cadmium-red tassel.'),
 # ---- UI: icons (resource strip) ----
 'ui-i-energy': uic('A squat cylindrical power cell battery with brass end caps and a bold ivory lightning bolt painted on its dark side.'),
 'ui-i-credit': uic('A single thick stamped brass coin chit seen front-on, with a square hole punched through its centre and a notched rim.'),
 'ui-i-chip': uic('A single poker chip seen front-on, steel-blue grey (#7d9294) with ivory edge stripes, and three small round amber lenses arranged in a triangle in the middle.', 'g'),
 'ui-i-units': uic('An olive-green steel army helmet seen from the front-side, dented, with a small ivory stencil stripe.'),
 'ui-i-wave': uic('A tattered triangular war pennant flag on a short pole, oxide-red cloth, flying to the right.', 'g'),
 # ---- battlefield ----
 'field': dict(kind='bg', ar='16:9', w=1600, prompt=STYLE +
   'Wide ground-level view across a ruined no-man\'s-land battlefield, seen from a low side-on angle like a side-scrolling game backdrop. '
   'A broad flat expanse of churned mud, ash and dead grass occupies the lower two thirds: keep that middle and lower band calm, '
   'low-detail and open (atmospheric negative space) so small figures can stand on it. Distant horizon in the top quarter: '
   'silhouettes of broken industrial towers, a toppled radio mast, the rusted hulk of a giant derelict war walker, smoke columns. '
   'Scattered sparse debris only at the far edges: a coil of barbed wire, a few crater rims, a half-buried helmet. '
   'Left side warmer: ochre, umber, dusty sepia haze with a low sun. Right side darker and colder: oxidized teal-grey fog, '
   'sickly green-grey murk, deep shadow. Overcast smoky sky.' + NOTXT),
 'field-tall': dict(kind='bg', ar='4:5', w=1000, prompt=STYLE +
   'Ground-level view across a ruined no-man\'s-land battlefield, a broad flat expanse of churned mud, ash and dead grass filling most of the frame '
   '(calm, low-detail, open negative space so small figures read on it). Thin distant horizon at the very top with broken industrial towers, '
   'a derelict giant war walker silhouette and smoke. Left side warmer ochre and umber haze, right side colder oxidized teal-grey fog and deep shadow.' + NOTXT),
 # ---- slot symbols: battle roster v1 (old six kept under 'old-s-*' names; their raws are in tools/.src) ----
 's-soldier': sym('a small battered robot head with three small round glowing amber lenses arranged in a triangle (the signature face of the army), wearing an olive-green steel army helmet, with a stubby forearm cannon crossed behind it, olive green dominant colour.', 'm'),
 's-lancer': sym('a tall riveted mustard-ochre tower shield with one oxide-red horizontal band, a long drill-tipped pike crossed diagonally behind it, yellow-ochre dominant colour.'),
 's-sniper': sym('a round oxidized-teal sniper scope crosshair reticle laid over a long rail-rifle barrel with cooling fins, teal dominant colour, cold and bright.', 'm'),
 's-outrider': sym('a fat spiral steel drill-ram cone pointing to the right with a burnt-orange armoured collar and speed streaks behind it, burnt orange dominant colour.'),
 's-drone': sym('a wasp-shaped flying war drone seen from above, two spinning rotor rings, a segmented abdomen with hazard yellow and black stripes, three glowing amber lenses on the nose, pale hazard-yellow dominant colour.', 'm'),
 's-hacker': sym('a small battered robot head with three small round glowing amber lenses arranged in a triangle (the signature face of the army) on a small round rose-red body, with three small glowing orbs orbiting it on a thin dashed orbit ring (one steel-blue orb, one red orb, one amber orb), rose-red dominant colour.'),
 's-commander': sym('a heavy machine-made broadsword pointing up in front of a tattered faded violet-plum war banner, with a brass three-lens crest at the cross-guard, violet-plum dominant colour.'),
 # ---- slot cores (battle roster v1 core set, docs/design.md 6.1) ----
 'c-penny': core('a single worn copper penny coin standing on edge.', 'soft warm ivory-white'),
 'c-deadcat': core('a tiny skeletal cat silhouette bouncing off a downward red chart line.', 'soft warm ivory-white'),
 'c-nudgemotor': core('a small electric motor with a spinning gear and a downward arrow.', 'soft warm ivory-white'),
 'c-loose': core('a little pile of scattered brass coins and bolts.', 'soft warm ivory-white'),
 'c-oilcan': core('a small dented oil can dripping a single drop of oil.', 'soft warm ivory-white'),
 'c-fuse': core('a coiled spare fuse with a tiny spark at its tip.', 'soft warm ivory-white'),
 'c-vault': core('a miniature round bank vault door with a spoked wheel handle.', 'soft warm ivory-white'),
 'c-whale': core('a small iron whale shape with a horseshoe magnet above it.', 'oxidised teal-green'),
 'c-airdrop': core('a supply crate hanging under a small parachute.', 'oxidised teal-green'),
 'c-magnet': core('a red horseshoe magnet pulling three small slot reel cells into a row.', 'oxidised teal-green'),
 'c-recycler': core('three bent arrows in a loop around a spinning cog.', 'oxidised teal-green'),
 'c-hotstreak': core('a row of three small flames rising in height.', 'oxidised teal-green'),
 'c-rally': core('a tattered war banner on a pole with a three-lens crest.', 'oxidised teal-green'),
 'c-sticky': core('a single slot reel cell pinned in place by a big brass clamp.', 'oxidised teal-green'),
 'c-chain': core('a chain of three linked small explosions.', 'deep violet-plum'),
 'c-holdlever': core('a slot machine lever locked with a heavy padlock.', 'deep violet-plum'),
 'c-orderbook': core('an open ledger book with an all-seeing eye glowing above it.', 'deep violet-plum'),
 'c-fullboard': core('a 3 by 3 grid of nine identical glowing symbols.', 'rich molten gold'),
 'c-gilded': core('a stamping press minting a gleaming gold coin.', 'rich molten gold'),
 'c-merc': core('a small armoured robot soldier helmet above a signed paper contract.', 'oxidised teal-green'),
 'c-flywheel': core('a heavy spoked iron flywheel with a curved motion arrow around it.', 'oxidised teal-green'),
 'c-hopper': core('three thick square blocks falling down through a wide funnel.', 'rich molten gold'),
 # ---- item cartridges (plugged into the cabinet sockets) ----
 'i-cell': item('a glowing cylindrical power cell battery with brass end caps and a sickly green-yellow glowing core.'),
 'i-gear': item('a heavy iron cog gear with a curved reverse arrow painted on it, gunmetal and brass.'),
 'i-coil': item('a copper electromagnetic coil wound around an iron core, small blue spark, copper dominant.', 'g'),
 'i-damp': item('a brass pressure regulator valve with a round gauge dial and red needle, brass dominant.'),
 'i-kevlar': item('a folded square of woven drab olive armour fabric with a stitched shield badge, olive dominant.', 'm'),
 'i-over': item('a red-hot glowing vacuum tube valve with an orange filament, red-orange dominant.'),
 'i-charge': item('a bundle of three red dynamite sticks with a lit fuse, red dominant.'),
 'i-recruit': item('a rolled paper conscription scroll tied with a red ribbon and a wax seal, aged ivory paper dominant.'),
 'i-battery': item('a chunky military field battery pack with two brass terminals and a lightning bolt stencil, teal-grey dominant.', 'm'),
 'i-salvage': item('a three-fingered steel crane claw gripping one brass coin, rusty orange-painted hydraulic arm, rust orange dominant.'),
 'i-optics': item('a stubby brass and black telescopic gun sight with one big glowing cyan glass lens facing the viewer, cyan lens dominant.', 'm'),
 'i-servo': item('a bent mechanical robot elbow joint with a thick chrome piston and a mustard-yellow painted housing, mustard yellow dominant.'),
 'i-flak': item('three overlapping thick riveted steel armour plates like fish scales, dented by shrapnel, cold steel-blue dominant.', 'm'),
 'i-gyro': item('a brass gyroscope with two crossed rings around a spinning steel disc, polished brass and ivory dominant.'),
 'i-ticker': item('an old brass stock ticker machine under a glass dome with a long curl of blank ivory paper tape coming out, ivory and brass dominant.'),
 'i-nanites': item('a corked glass vial full of glowing rose-red fluid with a few tiny round metal beetle robots crawling on it, rose-red dominant.', 'g'),
 'i-fusion': item('two half-spheres of dark metal pressed together by a brass clamp with a blazing violet energy seam between them, violet dominant.', 'g'),
 'i-reactor': item('a small ring-shaped reactor of dark iron and gold with a blazing golden sun-like core in the middle, gold dominant.', 'm'),
 'i-uplink': item('a military field radio backpack with a round dish antenna and a tall whip aerial, one red lamp, olive and gold dominant.', 'm'),
 'i-heart': item('a mechanical heart-shaped engine of red enamelled metal with brass pipes and rivets, a warm glow in a round window, cadmium red dominant.', 'g'),
 # ---- base upgrades (UPS in game.src.html) ----
 'b-cap': item('a squat half-round corrugated steel army barracks hut with a sandbag front and a warm lit doorway, olive green dominant.', 'm'),
 'b-energy': item('a tall round power reactor tower with thick pipes and a glowing sickly yellow-green round window, yellow-green and iron dominant.'),
 'b-spins': item('a heavy polished steel slot-machine lever arm with a big glossy red ball knob on a round brass hub, red and steel dominant.', 'g'),
 'b-slots': item('a wooden and steel equipment shelf rack with three thick shelves holding a shell, a gas mask and a tool box, ochre brown dominant.'),
 'b-nudge': item('a chunky electric motor with copper windings driving one large slot reel drum with blank ivory cells, copper and ivory dominant.'),
 'b-start': item('a wooden supply crate with rope straps hanging under a full ivory and red striped parachute, ivory dominant.'),
 'b-cores': item('a round brass socket mount bolted to a steel plate, empty glowing teal ring inside, heavy bayonet clamps, brass and teal dominant.', 'm'),
 # ---- imprints (IMPRINT in game.src.html), in their colour there: Common each its own, then one per grade ----
 'm-grit': imp('A thick riveted armoured robot heart, solid and heavy.', 'fresh leaf green (#8fd14f)', 'm'),
 'm-plating': imp('A broad heavy steel shield with one thick horizontal band.', 'warm amber yellow (#ffc23d)'),
 'm-overdrive': imp('One fat jagged lightning bolt.', 'bright orange (#ff9d3c)'),
 'm-deadeye': imp('A thick round crosshair ring with four short bars and a solid dot in the centre.', 'sky blue (#53d1ff)', 'm'),
 'm-evasion': imp('A robot boot with two thick swept-back metal wings.', 'aqua mint (#5fe0c8)', 'm'),
 'm-nanites': imp('One big glossy drop of liquid with a thick plus cross inside.', 'rose pink (#ff6bc4)'),
 'm-valor': imp('Two thick military chevrons stacked, pointing up.', 'violet (#b78cff)'),
 'm-doubletap': imp('Two fat bullets side by side flying to the right.', RARE, 'm'),
 'm-shieldbash': imp('A heavy shield tilted forward with a big star-shaped impact burst at its front edge.', RARE, 'm'),
 'm-piercing': imp('One long pointed armour-piercing shell punching through a thick broken steel plate.', RARE, 'm'),
 'm-relentless': imp('Three fat arrowheads in a row pointing right, each bigger than the last.', RARE, 'm'),
 'm-toxin': imp('A round glass flask with a bubbling poison liquid and a simple skull shape on it.', RARE, 'm'),
 'm-jamrounds': imp('A heavy cog wheel jammed by a thick bent bullet stuck between its teeth.', RARE, 'm'),
 'm-cleave': imp('A broad curved blade with a wide crescent slash arc behind it.', RARE, 'm'),
 'm-scuttle': imp('A round naval mine bomb with a few thick spikes and a glowing crack.', EPIC),
 'm-reactive': imp('A steel shield covered in thick outward-pointing spikes.', EPIC),
 'm-executioner': imp('A heavy single-bladed executioner axe, diagonal.', EPIC),
 'm-frenzy': imp('A robot hand with three long thick curved claws, cut out with nothing behind it.', EPIC),
 'm-chainspark': imp('Three fat glowing balls joined in a zigzag by thick lightning.', EPIC),
 'm-regrowth': imp('A thick metal wrench with two broad leaves sprouting from it.', EPIC),
 'm-inspire': imp('A wide tattered war banner on a thick pole.', EPIC),
 'm-barrage': imp('A cluster of three fat rockets with fins bundled together, noses pointing down, cut out with nothing behind them, the gaps around them show the plain background.', LEG),
 'm-unbreakable': imp('A robot fist rising up, wrapped by one thick circular arrow.', LEG),
 'm-stasis': imp('A big thick six-armed ice snowflake with a bullet at its centre.', LEG),
 'm-drillstorm': imp('A fat spiral drill cone pointing down with a thick whirlwind swirl around it.', LEG),
 'm-staticfield': imp('A short thick tesla coil with a big ball top throwing four fat lightning arcs.', LEG),
 'm-shielddome': imp('A thick glassy half-dome energy shield covering a small robot helmet.', LEG),
 'm-dread': imp('A menacing horned robot skull with glowing eyes.', LEG),
 'm-suppress': imp('A thick crystal hand held up in a stop gesture.', PRIS),
 'm-aegis': imp('A tall faceted crystal shield with thick crystal wings on both sides.', PRIS),
 'm-scan': imp('A big faceted crystal eye with a slit pupil between two thick corner brackets.', PRIS),
 'm-blitz': imp('A fat crystal lightning bolt with two thick arrowheads beside it pointing right.', PRIS),
 'm-corrode': imp('A fat crystal beetle seen from above with a droplet of acid.', PRIS),
 'm-backup': imp('A cube-shaped crystal core with a thick plus cross on its front.', PRIS),
 'm-command': imp('A heavy crystal crown with three thick points.', PRIS),
 # ---- faction insignia (CLANS in game.src.html; the enamel is each faction's colour there) ----
 'f-bastion': emblem('Shape: a broad fortress shield. Symbol: a crenellated castle tower. Mustard-gold enamel (#e0b04a) and dark iron.'),
 'f-gang': emblem('Shape: a jagged circular saw blade. Symbol: a snarling junk-metal skull with a bolt for one eye. Burnt orange-red enamel (#e8704a) and rusty iron.'),
 'f-signal': emblem('Shape: a pointed hexagon. Symbol: a radio mast with three thick lightning bolts bursting from it. Sky-blue enamel (#5cc0e8) and steel.', 'm'),
 'f-reserve': emblem('Shape: a wide rounded shield with two small wings. Symbol: a thick upward double chevron above a steel helmet. Sea-teal enamel (#3fc9a0) and ivory.', 'm'),
 'f-arc': emblem('Shape: a round porthole with four small prongs. Symbol: a glowing electric arc between two electrode balls. Pink-rose enamel (#f07ad0) and dark copper.'),
 'f-blacklist': emblem('Shape: a narrow downward-pointing dagger-like kite. Symbol: a hooded eye crossed by one diagonal slash. Crimson enamel (#e2506e) and black iron.'),
 'f-reclaim': emblem('Shape: a cog gear. Symbol: a robot hand reaching up out of the ground. Pale moss-lime enamel (#9bd36a) and dark tarnished bronze.', 'm'),
 'f-relief': emblem('Shape: a round medal with a scalloped edge. Symbol: a thick plain wrench crossed over a lit oil lamp. Aged ivory enamel (#efe6c8) and brass.'),
 'f-foundry': emblem('Shape: a squat anvil-topped square plate. Symbol: a hammer striking a glowing ingot with sparks. Pale steel blue-grey enamel (#b9c6d8), one small orange glow.', 'm'),
 'f-blackbox': emblem('Shape: a tilted cube-like hexagon. Symbol: a sealed black cube with a glowing violet power ring on its face. Violet enamel (#b78cff) and black iron.', 'g'),
 # ---- cabinet ----
 'cabinet-steel': dict(kind='bg', ar='3:4', w=800, prompt=STYLE +
   'A flat front-facing panel texture of a battered military slot machine cabinet body made of dark gunmetal and charcoal-grey steel plates: '
   'riveted seams, oxidised edges with small rust blooms, scratches, oil grime, faded stencilled serial numbers and a few chipped hazard stripes near the bottom edge, '
   'cold desaturated steel-blue grey with only small warm rust accents. Even lighting, abstract, no central object, suitable as a background texture behind UI.' + NOTXT),
 'mq-bot': dict(kind='sprite', ar='1:1', key='g', max=420, prompt=STYLE +
   'Front view of a battered retrofuturist war robot head, the mascot of a robot army, centred, filling most of the frame: a squat riveted gunmetal helmet-head '
   'with a dented visor plate and three round glass lenses arranged in a triangle (two on top, one below) glowing warm amber-orange, small antenna, worn olive and steel paint, '
   'bold readable silhouette, strong dark outline brushwork, heroic and a bit menacing.' + chroma('g') + NOTXT),
 'marquee': dict(kind='bg', cut=1, ar='21:9', w=1100, prompt=STYLE +
   'The wide, shallow arched marquee topper of an old Las Vegas casino slot machine, seen straight on, filling the whole frame edge to edge: '
   'a tarnished brass and oxidized chrome frame with a gentle low arch and small art-deco fins at both ends, a single row of round marquee light bulbs '
   'running along the arch and down both sides (a few glowing warm amber, most dim or broken), and one very large plain empty dark glass sign panel '
   '(smoky deep red-brown, completely blank) spanning about 75 percent of the width and 55 percent of the height in the middle, where a title would go. '
   'Grime, rust streaks, dents and bullet scratches. Symmetrical. Fills the whole frame, symmetrical, dark background corners.' + NOTXT),
 'cabinet': dict(kind='bg', ar='3:4', w=800, prompt=STYLE +
   'A flat front-facing panel texture of an old battered slot machine cabinet body: dark oxblood-red and umber lacquered metal, '
   'scratched, rust blooms, grime, worn brass trim fragments at the edges, smoky shadows. Abstract, even, no central objects, '
   'suitable as a background texture.' + NOTXT),
 'lever': dict(kind='sprite', ar='9:16', key='m', max=360, prompt=STYLE +
   'The side pull lever of a vintage Las Vegas slot machine, isolated, seen from the front: a long vertical oxidized chrome shaft rising from '
   'a round tarnished brass hub mount at the bottom, topped with a big glossy blood-red ball knob. Tall and thin, vertical.' + chroma('m') + NOTXT),
}

# ---- one image, many icons: a grid the script cuts into art/<name>.webp (owner 2026-12-22: one generation, not one per icon) ----
# traits t-* in their tier's colour, a-<troop> its ability, a-sig the 3-star signature. Cells in reading order.
SHEET = [
 ('t-opening', 'one big ivory artillery shell with a brass tip'), ('t-cleanup', 'an ivory push broom head sweeping'), ('t-failsafe', 'an ivory heart-shaped steel plate with a crack bolted shut'),
 ('t-spare', 'one ivory gear with a wrench across it'), ('t-combatlog', 'an ivory open notebook with bold tally marks'), ('t-opportunist', 'an ivory dagger pointing down into a crack'),
 ('t-bounty', 'one ivory and brass coin with a bullet hole'), ('t-killhaste', 'a teal skull with speed streaks behind it'), ('t-overclock', 'a teal pressure gauge with its needle in the red'),
 ('t-dmgctl', 'a teal broken shield with a flame rising from it'), ('t-warmup', 'a teal thermometer bulb with a small flame'), ('t-avenger', 'a teal broken sword planted upright in a small mound'),
 ('t-fieldrepair', 'a teal thick medical cross made of riveted steel'), ('t-lucky', 'a teal four-leaf clover made of metal'), ('t-lone', 'one single teal wolf head in profile'),
 ('t-hunter', 'a teal crosshair ring with a claw mark in it'), ('t-rapidfire', 'three teal bullets side by side'), ('t-siege', 'a teal squat mortar cannon on two braced legs'),
 ('t-adaptive', 'a gold shield split in two halves, one bright and one dark'), ('t-elitehunter', 'a gold trophy horned demon skull'), ('t-bosskiller', 'a gold crown pierced by a sword'),
 ('t-versatile', 'a gold sword crossed with a gold rifle'), ('a-soldier', 'an olive-green army helmet seen from the side'), ('a-lancer', 'a steel-blue tower shield with a lance behind it'),
 ('a-sniper', 'a dark violet rifle scope with a glowing lens'), ('a-hacker', 'a glowing cyan energy orb held in a brass claw'), ('a-drone', 'an orange mechanical wasp seen from above'),
 ('a-commander', 'a red officer cap with a brass star'), ('a-outrider', 'a rust-red spiked motorcycle wheel'), ('a-sig', 'one big bright golden five-pointed star medal'),
]
COLS, ROWS = 6, 5
SHEET_JOB = dict(ar='5:4', prompt=STYLE + f'A sheet of exactly {COLS * ROWS} separate small painted game icons in a strict even grid of {COLS} columns and {ROWS} rows, '
    'every icon the same size, centred in its own invisible cell, with a wide empty gap of background between neighbours; icons never touch or overlap and no lines are drawn between them. '
    'Each icon is one single bold object with a chunky simple silhouette, readable at 24 pixels, very thick shapes, no small details, strong light-dark contrast, bright against a dark panel, '
    'thick dark outline brushwork, warm light from the upper left, no plate or circle behind it, all in one matching style. In reading order, left to right, row by row: '
    + ' '.join(f'Row {r + 1}: ' + '; '.join(f'({c + 1}) {SHEET[r * COLS + c][1]}' for c in range(COLS)) + '.' for r in range(ROWS))
    + chroma('m').replace('The subject is isolated, centred, fully inside the frame', 'Every icon is isolated, fully inside the frame') + NOTXT)

def cut_sheet():
    # each connected shape goes to the cell its centre falls in, so an icon a little off its cell isn't clipped
    im = Image.open(SRC / 'traits-sheet.png').convert('RGB'); full = key_full(im, 'm'); a = np.asarray(full).copy()
    q, H, W = 4, *a.shape[:2]  # shapes are found on a mask 4 times smaller (plain flood fill: scipy doesn't load on this machine)
    h, w = -(-H // q), -(-W // q); pad = np.zeros((h * q, w * q), bool); pad[:H, :W] = a[..., 3] > 40
    m = pad.reshape(h, q, w, q).any((1, 3)); lab = np.zeros((h, w), int); cell = [-1]
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]: continue
        n = len(cell); lab[y0, x0] = n; pts = [(y0, x0)]
        for y, x in pts:
            for v in range(max(0, y - 1), min(h, y + 2)):
                for u in range(max(0, x - 1), min(w, x + 2)):
                    if m[v, u] and not lab[v, u]: lab[v, u] = n; pts.append((v, u))
        y, x = np.mean(pts, 0)
        cell.append(int(y * ROWS / h) * COLS + int(x * COLS / w) if len(pts) > 4 else -1)
        if len(pts) > 1.2 * w * h / COLS / ROWS: print('WARNING: icons touch near', int(x * q), int(y * q))
    lab = np.kron(lab, np.ones((q, q), int))[:H, :W]; cell = np.array(cell)
    own = cell[lab]
    for i, (name, _) in enumerate(SHEET):
        b = a.copy(); b[own != i, 3] = 0; ic = Image.fromarray(b); box = ic.getchannel('A').getbbox()
        if not box: print('EMPTY', name); continue
        ic = ic.crop(box); ic.thumbnail((112, 112), Image.LANCZOS); ic.save(ART / f'{name}.webp', quality=82, method=6)
        print('cut', name, ic.size, flush=True)

def gen(name, job, key):
    raw = SRC / f'{name}.png'
    body = {'contents': [{'role': 'user', 'parts': [{'text': job['prompt']}]}],
            'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': job['ar']}}}
    for attempt in range(4):
        try:
            r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key}', json=body, timeout=240)
            j = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
            part = next((p for p in (j.get('candidates') or [{}])[0].get('content', {}).get('parts', []) if 'inlineData' in p), None)
            if r.ok and part:
                raw.write_bytes(base64.b64decode(part['inlineData']['data'])); print('gen', name, flush=True); return True
            print('retry', name, r.status_code, str(j.get('error', {}).get('message', ''))[:120], flush=True)
        except Exception as e:
            print('retry', name, type(e).__name__, flush=True)
        time.sleep(6 * (attempt + 1))
    print('FAILED', name, flush=True); return False

def key_out(im, key): return key_full(im, key, True)
def key_full(im, key, crop=False):
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # sample actual bg colour from the border
    bd = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    if key == 'g':
        dom = g - np.maximum(r, b)
        bgd = np.median(bd[:, 1] - np.maximum(bd[:, 0], bd[:, 2]))
    else:
        dom = np.minimum(r, b) - g
        bgd = np.median(np.minimum(bd[:, 0], bd[:, 2]) - bd[:, 1])
    hi, lo = max(60.0, bgd * 0.55), max(25.0, bgd * 0.22)
    alpha = np.clip((hi - dom) / (hi - lo), 0, 1)
    # despill
    if key == 'g':
        g2 = np.minimum(g, np.maximum(r, b) + 8); a[..., 1] = np.where(dom > 0, g2, g)
    else:
        m = np.maximum(g + 8, 0)
        a[..., 0] = np.where(dom > 0, np.minimum(r, m + (r - np.minimum(r, b)) ), r)
        a[..., 2] = np.where(dom > 0, np.minimum(b, m + (b - np.minimum(r, b))), b)
    al = Image.fromarray((alpha * 255).astype(np.uint8))
    al = al.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))  # shave fringe, soften edge
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'); out.putalpha(al)
    if not crop: return out
    # drop speckle: zero alpha outside the bbox of significant mass
    A = np.asarray(al) > 40
    rows, cols = np.where(A.any(1))[0], np.where(A.any(0))[0]
    if len(rows) and len(cols):
        # trim using rows/cols with a meaningful number of opaque pixels
        rc, cc = A.sum(1), A.sum(0)
        rr = np.where(rc > 2)[0]; ccx = np.where(cc > 2)[0]
        y0, y1, x0, x1 = rr[0], rr[-1] + 1, ccx[0], ccx[-1] + 1
        pad = 4
        out = out.crop((max(0, x0 - pad), max(0, y0 - pad), min(out.width, x1 + pad), min(out.height, y1 + pad)))
    return out

def cut_dark(im, thr=33):
    # make the near-black backdrop around a framed object transparent (flood fill from the borders only)
    from PIL import ImageDraw
    lum = np.asarray(im.convert('L'))
    m = Image.fromarray(np.where(lum < thr, 255, 0).astype(np.uint8)).copy()
    W, H = m.size
    for x in range(0, W, 25):
        for y in (0, H - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    for y in range(0, H, 25):
        for x in (0, W - 1):
            if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    bg = Image.fromarray(np.where(np.asarray(m) == 128, 255, 0).astype(np.uint8))
    bg = bg.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.5))
    out = im.convert('RGBA'); out.putalpha(Image.fromarray(255 - np.asarray(bg)))
    return out

def build(name, job):
    raw = SRC / f'{name}.png'
    if not raw.exists(): return
    im = Image.open(raw)
    if job['kind'] == 'bg':
        im = im.convert('RGB'); w = job['w']
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        if job.get('cut'): im = cut_dark(im)
        im.save(ART / f'{name}.webp', quality=78 if not job.get('cut') else 84, method=6)
    else:
        im = key_out(im, job['key']); m = job['max']
        s = m / max(im.size)
        if s < 1: im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        im.save(ART / f'{name}.webp', quality=82, method=6)
    print('built', name, im.size, (ART / f'{name}.webp').stat().st_size // 1024, 'KB', flush=True)

def arg(flag):
    if flag in sys.argv: return set(sys.argv[sys.argv.index(flag) + 1].split(','))
    return set()

if __name__ == '__main__':
    if '--sheet' in sys.argv:  # python3 tools/gen-art.py --sheet : paints it only if tools/.src/traits-sheet.png is missing, then cuts
        if (SRC / 'traits-sheet.png').exists() or gen('traits-sheet', SHEET_JOB, env('~/solSoccer/.env', 'ALT')): cut_sheet()
        sys.exit()
    force, only = arg('--force'), arg('--only')
    names = [n for n in JOBS if not only or n in only]
    for n in force: (SRC / f'{n}.png').unlink(missing_ok=True)
    todo = [n for n in names if not (SRC / f'{n}.png').exists()]
    if todo:
        key = env('~/solSoccer/.env', 'ALT')
        with ThreadPoolExecutor(5) as ex: list(ex.map(lambda n: gen(n, JOBS[n], key), todo))
    for n in names:
        if '--rekey' in sys.argv or n in todo or not (ART / f'{n}.webp').exists(): build(n, JOBS[n])
