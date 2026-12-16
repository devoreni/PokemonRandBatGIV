"""
Export a pokemon_ddl.PokemonIndiv as a Gen 4 *.pk4 file (the decrypted party format PKHeX saves).

Layout and rules follow PKHeX (PKHeX.Core/PKM/PK4.cs, G4PKM.cs, PokeCrypto.cs).
Only the standard library is used, so this module has no dependency on the rest of the app.
Use savePokemonAsPk4(pokemon) from the GUI.
"""
import datetime
import os
import random
import re
import struct
import sys
import unicodedata
from typing import Tuple

# Lookup data, generated from PKHeX's resource files (ids = list positions)
_PK4_SPECIES = (
    '|Bulbasaur|Ivysaur|Venusaur|Charmander|Charmeleon|Charizard|Squirtle|Wartortle|Blastoise|'
    'Caterpie|Metapod|Butterfree|Weedle|Kakuna|Beedrill|Pidgey|Pidgeotto|Pidgeot|Rattata|Raticate|'
    'Spearow|Fearow|Ekans|Arbok|Pikachu|Raichu|Sandshrew|Sandslash|Nidoran♀|Nidorina|Nidoqueen|'
    'Nidoran♂|Nidorino|Nidoking|Clefairy|Clefable|Vulpix|Ninetales|Jigglypuff|Wigglytuff|Zubat|'
    'Golbat|Oddish|Gloom|Vileplume|Paras|Parasect|Venonat|Venomoth|Diglett|Dugtrio|Meowth|Persian|'
    'Psyduck|Golduck|Mankey|Primeape|Growlithe|Arcanine|Poliwag|Poliwhirl|Poliwrath|Abra|Kadabra|'
    'Alakazam|Machop|Machoke|Machamp|Bellsprout|Weepinbell|Victreebel|Tentacool|Tentacruel|Geodude|'
    'Graveler|Golem|Ponyta|Rapidash|Slowpoke|Slowbro|Magnemite|Magneton|Farfetch’d|Doduo|Dodrio|Seel|'
    'Dewgong|Grimer|Muk|Shellder|Cloyster|Gastly|Haunter|Gengar|Onix|Drowzee|Hypno|Krabby|Kingler|'
    'Voltorb|Electrode|Exeggcute|Exeggutor|Cubone|Marowak|Hitmonlee|Hitmonchan|Lickitung|Koffing|'
    'Weezing|Rhyhorn|Rhydon|Chansey|Tangela|Kangaskhan|Horsea|Seadra|Goldeen|Seaking|Staryu|Starmie|'
    'Mr. Mime|Scyther|Jynx|Electabuzz|Magmar|Pinsir|Tauros|Magikarp|Gyarados|Lapras|Ditto|Eevee|'
    'Vaporeon|Jolteon|Flareon|Porygon|Omanyte|Omastar|Kabuto|Kabutops|Aerodactyl|Snorlax|Articuno|'
    'Zapdos|Moltres|Dratini|Dragonair|Dragonite|Mewtwo|Mew|Chikorita|Bayleef|Meganium|Cyndaquil|'
    'Quilava|Typhlosion|Totodile|Croconaw|Feraligatr|Sentret|Furret|Hoothoot|Noctowl|Ledyba|Ledian|'
    'Spinarak|Ariados|Crobat|Chinchou|Lanturn|Pichu|Cleffa|Igglybuff|Togepi|Togetic|Natu|Xatu|Mareep|'
    'Flaaffy|Ampharos|Bellossom|Marill|Azumarill|Sudowoodo|Politoed|Hoppip|Skiploom|Jumpluff|Aipom|'
    'Sunkern|Sunflora|Yanma|Wooper|Quagsire|Espeon|Umbreon|Murkrow|Slowking|Misdreavus|Unown|'
    'Wobbuffet|Girafarig|Pineco|Forretress|Dunsparce|Gligar|Steelix|Snubbull|Granbull|Qwilfish|'
    'Scizor|Shuckle|Heracross|Sneasel|Teddiursa|Ursaring|Slugma|Magcargo|Swinub|Piloswine|Corsola|'
    'Remoraid|Octillery|Delibird|Mantine|Skarmory|Houndour|Houndoom|Kingdra|Phanpy|Donphan|Porygon2|'
    'Stantler|Smeargle|Tyrogue|Hitmontop|Smoochum|Elekid|Magby|Miltank|Blissey|Raikou|Entei|Suicune|'
    'Larvitar|Pupitar|Tyranitar|Lugia|Ho-Oh|Celebi|Treecko|Grovyle|Sceptile|Torchic|Combusken|'
    'Blaziken|Mudkip|Marshtomp|Swampert|Poochyena|Mightyena|Zigzagoon|Linoone|Wurmple|Silcoon|'
    'Beautifly|Cascoon|Dustox|Lotad|Lombre|Ludicolo|Seedot|Nuzleaf|Shiftry|Taillow|Swellow|Wingull|'
    'Pelipper|Ralts|Kirlia|Gardevoir|Surskit|Masquerain|Shroomish|Breloom|Slakoth|Vigoroth|Slaking|'
    'Nincada|Ninjask|Shedinja|Whismur|Loudred|Exploud|Makuhita|Hariyama|Azurill|Nosepass|Skitty|'
    'Delcatty|Sableye|Mawile|Aron|Lairon|Aggron|Meditite|Medicham|Electrike|Manectric|Plusle|Minun|'
    'Volbeat|Illumise|Roselia|Gulpin|Swalot|Carvanha|Sharpedo|Wailmer|Wailord|Numel|Camerupt|Torkoal|'
    'Spoink|Grumpig|Spinda|Trapinch|Vibrava|Flygon|Cacnea|Cacturne|Swablu|Altaria|Zangoose|Seviper|'
    'Lunatone|Solrock|Barboach|Whiscash|Corphish|Crawdaunt|Baltoy|Claydol|Lileep|Cradily|Anorith|'
    'Armaldo|Feebas|Milotic|Castform|Kecleon|Shuppet|Banette|Duskull|Dusclops|Tropius|Chimecho|Absol|'
    'Wynaut|Snorunt|Glalie|Spheal|Sealeo|Walrein|Clamperl|Huntail|Gorebyss|Relicanth|Luvdisc|Bagon|'
    'Shelgon|Salamence|Beldum|Metang|Metagross|Regirock|Regice|Registeel|Latias|Latios|Kyogre|'
    'Groudon|Rayquaza|Jirachi|Deoxys|Turtwig|Grotle|Torterra|Chimchar|Monferno|Infernape|Piplup|'
    'Prinplup|Empoleon|Starly|Staravia|Staraptor|Bidoof|Bibarel|Kricketot|Kricketune|Shinx|Luxio|'
    'Luxray|Budew|Roserade|Cranidos|Rampardos|Shieldon|Bastiodon|Burmy|Wormadam|Mothim|Combee|'
    'Vespiquen|Pachirisu|Buizel|Floatzel|Cherubi|Cherrim|Shellos|Gastrodon|Ambipom|Drifloon|Drifblim|'
    'Buneary|Lopunny|Mismagius|Honchkrow|Glameow|Purugly|Chingling|Stunky|Skuntank|Bronzor|Bronzong|'
    'Bonsly|Mime Jr.|Happiny|Chatot|Spiritomb|Gible|Gabite|Garchomp|Munchlax|Riolu|Lucario|'
    'Hippopotas|Hippowdon|Skorupi|Drapion|Croagunk|Toxicroak|Carnivine|Finneon|Lumineon|Mantyke|'
    'Snover|Abomasnow|Weavile|Magnezone|Lickilicky|Rhyperior|Tangrowth|Electivire|Magmortar|Togekiss|'
    'Yanmega|Leafeon|Glaceon|Gliscor|Mamoswine|Porygon-Z|Gallade|Probopass|Dusknoir|Froslass|Rotom|'
    'Uxie|Mesprit|Azelf|Dialga|Palkia|Heatran|Regigigas|Giratina|Cresselia|Phione|Manaphy|Darkrai|'
    'Shaymin|Arceus'
).split('|')

_PK4_MOVES = (
    '|Pound|Karate Chop|Double Slap|Comet Punch|Mega Punch|Pay Day|Fire Punch|Ice Punch|'
    'Thunder Punch|Scratch|Vise Grip|Guillotine|Razor Wind|Swords Dance|Cut|Gust|Wing Attack|'
    'Whirlwind|Fly|Bind|Slam|Vine Whip|Stomp|Double Kick|Mega Kick|Jump Kick|Rolling Kick|'
    'Sand Attack|Headbutt|Horn Attack|Fury Attack|Horn Drill|Tackle|Body Slam|Wrap|Take Down|Thrash|'
    'Double-Edge|Tail Whip|Poison Sting|Twineedle|Pin Missile|Leer|Bite|Growl|Roar|Sing|Supersonic|'
    'Sonic Boom|Disable|Acid|Ember|Flamethrower|Mist|Water Gun|Hydro Pump|Surf|Ice Beam|Blizzard|'
    'Psybeam|Bubble Beam|Aurora Beam|Hyper Beam|Peck|Drill Peck|Submission|Low Kick|Counter|'
    'Seismic Toss|Strength|Absorb|Mega Drain|Leech Seed|Growth|Razor Leaf|Solar Beam|Poison Powder|'
    'Stun Spore|Sleep Powder|Petal Dance|String Shot|Dragon Rage|Fire Spin|Thunder Shock|Thunderbolt|'
    'Thunder Wave|Thunder|Rock Throw|Earthquake|Fissure|Dig|Toxic|Confusion|Psychic|Hypnosis|'
    'Meditate|Agility|Quick Attack|Rage|Teleport|Night Shade|Mimic|Screech|Double Team|Recover|'
    'Harden|Minimize|Smokescreen|Confuse Ray|Withdraw|Defense Curl|Barrier|Light Screen|Haze|Reflect|'
    'Focus Energy|Bide|Metronome|Mirror Move|Self-Destruct|Egg Bomb|Lick|Smog|Sludge|Bone Club|'
    'Fire Blast|Waterfall|Clamp|Swift|Skull Bash|Spike Cannon|Constrict|Amnesia|Kinesis|Soft-Boiled|'
    'High Jump Kick|Glare|Dream Eater|Poison Gas|Barrage|Leech Life|Lovely Kiss|Sky Attack|Transform|'
    'Bubble|Dizzy Punch|Spore|Flash|Psywave|Splash|Acid Armor|Crabhammer|Explosion|Fury Swipes|'
    'Bonemerang|Rest|Rock Slide|Hyper Fang|Sharpen|Conversion|Tri Attack|Super Fang|Slash|Substitute|'
    'Struggle|Sketch|Triple Kick|Thief|Spider Web|Mind Reader|Nightmare|Flame Wheel|Snore|Curse|'
    'Flail|Conversion 2|Aeroblast|Cotton Spore|Reversal|Spite|Powder Snow|Protect|Mach Punch|'
    'Scary Face|Feint Attack|Sweet Kiss|Belly Drum|Sludge Bomb|Mud-Slap|Octazooka|Spikes|Zap Cannon|'
    'Foresight|Destiny Bond|Perish Song|Icy Wind|Detect|Bone Rush|Lock-On|Outrage|Sandstorm|'
    'Giga Drain|Endure|Charm|Rollout|False Swipe|Swagger|Milk Drink|Spark|Fury Cutter|Steel Wing|'
    'Mean Look|Attract|Sleep Talk|Heal Bell|Return|Present|Frustration|Safeguard|Pain Split|'
    'Sacred Fire|Magnitude|Dynamic Punch|Megahorn|Dragon Breath|Baton Pass|Encore|Pursuit|Rapid Spin|'
    'Sweet Scent|Iron Tail|Metal Claw|Vital Throw|Morning Sun|Synthesis|Moonlight|Hidden Power|'
    'Cross Chop|Twister|Rain Dance|Sunny Day|Crunch|Mirror Coat|Psych Up|Extreme Speed|Ancient Power|'
    'Shadow Ball|Future Sight|Rock Smash|Whirlpool|Beat Up|Fake Out|Uproar|Stockpile|Spit Up|Swallow|'
    'Heat Wave|Hail|Torment|Flatter|Will-O-Wisp|Memento|Facade|Focus Punch|Smelling Salts|Follow Me|'
    'Nature Power|Charge|Taunt|Helping Hand|Trick|Role Play|Wish|Assist|Ingrain|Superpower|'
    'Magic Coat|Recycle|Revenge|Brick Break|Yawn|Knock Off|Endeavor|Eruption|Skill Swap|Imprison|'
    'Refresh|Grudge|Snatch|Secret Power|Dive|Arm Thrust|Camouflage|Tail Glow|Luster Purge|Mist Ball|'
    'Feather Dance|Teeter Dance|Blaze Kick|Mud Sport|Ice Ball|Needle Arm|Slack Off|Hyper Voice|'
    'Poison Fang|Crush Claw|Blast Burn|Hydro Cannon|Meteor Mash|Astonish|Weather Ball|Aromatherapy|'
    'Fake Tears|Air Cutter|Overheat|Odor Sleuth|Rock Tomb|Silver Wind|Metal Sound|Grass Whistle|'
    'Tickle|Cosmic Power|Water Spout|Signal Beam|Shadow Punch|Extrasensory|Sky Uppercut|Sand Tomb|'
    'Sheer Cold|Muddy Water|Bullet Seed|Aerial Ace|Icicle Spear|Iron Defense|Block|Howl|Dragon Claw|'
    'Frenzy Plant|Bulk Up|Bounce|Mud Shot|Poison Tail|Covet|Volt Tackle|Magical Leaf|Water Sport|'
    'Calm Mind|Leaf Blade|Dragon Dance|Rock Blast|Shock Wave|Water Pulse|Doom Desire|Psycho Boost|'
    'Roost|Gravity|Miracle Eye|Wake-Up Slap|Hammer Arm|Gyro Ball|Healing Wish|Brine|Natural Gift|'
    'Feint|Pluck|Tailwind|Acupressure|Metal Burst|U-turn|Close Combat|Payback|Assurance|Embargo|'
    'Fling|Psycho Shift|Trump Card|Heal Block|Wring Out|Power Trick|Gastro Acid|Lucky Chant|Me First|'
    'Copycat|Power Swap|Guard Swap|Punishment|Last Resort|Worry Seed|Sucker Punch|Toxic Spikes|'
    'Heart Swap|Aqua Ring|Magnet Rise|Flare Blitz|Force Palm|Aura Sphere|Rock Polish|Poison Jab|'
    'Dark Pulse|Night Slash|Aqua Tail|Seed Bomb|Air Slash|X-Scissor|Bug Buzz|Dragon Pulse|'
    'Dragon Rush|Power Gem|Drain Punch|Vacuum Wave|Focus Blast|Energy Ball|Brave Bird|Earth Power|'
    'Switcheroo|Giga Impact|Nasty Plot|Bullet Punch|Avalanche|Ice Shard|Shadow Claw|Thunder Fang|'
    'Ice Fang|Fire Fang|Shadow Sneak|Mud Bomb|Psycho Cut|Zen Headbutt|Mirror Shot|Flash Cannon|'
    'Rock Climb|Defog|Trick Room|Draco Meteor|Discharge|Lava Plume|Leaf Storm|Power Whip|'
    'Rock Wrecker|Cross Poison|Gunk Shot|Iron Head|Magnet Bomb|Stone Edge|Captivate|Stealth Rock|'
    'Grass Knot|Chatter|Judgment|Bug Bite|Charge Beam|Wood Hammer|Aqua Jet|Attack Order|Defend Order|'
    'Heal Order|Head Smash|Double Hit|Roar of Time|Spacial Rend|Lunar Dance|Crush Grip|Magma Storm|'
    'Dark Void|Seed Flare|Ominous Wind|Shadow Force'
).split('|')

_PK4_ABILITIES = (
    '|Stench|Drizzle|Speed Boost|Battle Armor|Sturdy|Damp|Limber|Sand Veil|Static|Volt Absorb|'
    'Water Absorb|Oblivious|Cloud Nine|Compound Eyes|Insomnia|Color Change|Immunity|Flash Fire|'
    'Shield Dust|Own Tempo|Suction Cups|Intimidate|Shadow Tag|Rough Skin|Wonder Guard|Levitate|'
    'Effect Spore|Synchronize|Clear Body|Natural Cure|Lightning Rod|Serene Grace|Swift Swim|'
    'Chlorophyll|Illuminate|Trace|Huge Power|Poison Point|Inner Focus|Magma Armor|Water Veil|'
    'Magnet Pull|Soundproof|Rain Dish|Sand Stream|Pressure|Thick Fat|Early Bird|Flame Body|Run Away|'
    'Keen Eye|Hyper Cutter|Pickup|Truant|Hustle|Cute Charm|Plus|Minus|Forecast|Sticky Hold|Shed Skin|'
    'Guts|Marvel Scale|Liquid Ooze|Overgrow|Blaze|Torrent|Swarm|Rock Head|Drought|Arena Trap|'
    'Vital Spirit|White Smoke|Pure Power|Shell Armor|Air Lock|Tangled Feet|Motor Drive|Rivalry|'
    'Steadfast|Snow Cloak|Gluttony|Anger Point|Unburden|Heatproof|Simple|Dry Skin|Download|Iron Fist|'
    'Poison Heal|Adaptability|Skill Link|Hydration|Solar Power|Quick Feet|Normalize|Sniper|'
    'Magic Guard|No Guard|Stall|Technician|Leaf Guard|Klutz|Mold Breaker|Super Luck|Aftermath|'
    'Anticipation|Forewarn|Unaware|Tinted Lens|Filter|Slow Start|Scrappy|Storm Drain|Ice Body|'
    'Solid Rock|Snow Warning|Honey Gather|Frisk|Reckless|Multitype|Flower Gift|Bad Dreams'
).split('|')

_PK4_ITEMS = (
    '|Master Ball|Ultra Ball|Great Ball|Poké Ball|Safari Ball|Net Ball|Dive Ball|Nest Ball|'
    'Repeat Ball|Timer Ball|Luxury Ball|Premier Ball|Dusk Ball|Heal Ball|Quick Ball|Cherish Ball|'
    'Potion|Antidote|Burn Heal|Ice Heal|Awakening|Paralyze Heal|Full Restore|Max Potion|Hyper Potion|'
    'Super Potion|Full Heal|Revive|Max Revive|Fresh Water|Soda Pop|Lemonade|Moomoo Milk|'
    'Energy Powder|Energy Root|Heal Powder|Revival Herb|Ether|Max Ether|Elixir|Max Elixir|'
    'Lava Cookie|Berry Juice|Sacred Ash|HP Up|Protein|Iron|Carbos|Calcium|Rare Candy|PP Up|Zinc|'
    'PP Max|Old Gateau|Guard Spec.|Dire Hit|X Attack|X Defense|X Speed|X Accuracy|X Sp. Atk|'
    'X Sp. Def|Poké Doll|Fluffy Tail|Blue Flute|Yellow Flute|Red Flute|Black Flute|White Flute|'
    'Shoal Salt|Shoal Shell|Red Shard|Blue Shard|Yellow Shard|Green Shard|Super Repel|Max Repel|'
    'Escape Rope|Repel|Sun Stone|Moon Stone|Fire Stone|Thunder Stone|Water Stone|Leaf Stone|'
    'Tiny Mushroom|Big Mushroom|Pearl|Big Pearl|Stardust|Star Piece|Nugget|Heart Scale|Honey|'
    'Growth Mulch|Damp Mulch|Stable Mulch|Gooey Mulch|Root Fossil|Claw Fossil|Helix Fossil|'
    'Dome Fossil|Old Amber|Armor Fossil|Skull Fossil|Rare Bone|Shiny Stone|Dusk Stone|Dawn Stone|'
    'Oval Stone|Odd Keystone|Griseous Orb|Tea|???|Autograph|Douse Drive|Shock Drive|Burn Drive|'
    'Chill Drive|???|Pokémon Box Link|Medicine Pocket|TM Case|Candy Jar|Power-Up Pocket|'
    'Clothing Trunk|Catching Pocket|Battle Pocket|???|???|???|???|???|Sweet Heart|Adamant Orb|'
    'Lustrous Orb|Greet Mail|Favored Mail|RSVP Mail|Thanks Mail|Inquiry Mail|Like Mail|Reply Mail|'
    'Bridge Mail S|Bridge Mail D|Bridge Mail T|Bridge Mail V|Bridge Mail M|Cheri Berry|Chesto Berry|'
    'Pecha Berry|Rawst Berry|Aspear Berry|Leppa Berry|Oran Berry|Persim Berry|Lum Berry|Sitrus Berry|'
    'Figy Berry|Wiki Berry|Mago Berry|Aguav Berry|Iapapa Berry|Razz Berry|Bluk Berry|Nanab Berry|'
    'Wepear Berry|Pinap Berry|Pomeg Berry|Kelpsy Berry|Qualot Berry|Hondew Berry|Grepa Berry|'
    'Tamato Berry|Cornn Berry|Magost Berry|Rabuta Berry|Nomel Berry|Spelon Berry|Pamtre Berry|'
    'Watmel Berry|Durin Berry|Belue Berry|Occa Berry|Passho Berry|Wacan Berry|Rindo Berry|'
    'Yache Berry|Chople Berry|Kebia Berry|Shuca Berry|Coba Berry|Payapa Berry|Tanga Berry|'
    'Charti Berry|Kasib Berry|Haban Berry|Colbur Berry|Babiri Berry|Chilan Berry|Liechi Berry|'
    'Ganlon Berry|Salac Berry|Petaya Berry|Apicot Berry|Lansat Berry|Starf Berry|Enigma Berry|'
    'Micle Berry|Custap Berry|Jaboca Berry|Rowap Berry|Bright Powder|White Herb|Macho Brace|'
    'Exp. Share|Quick Claw|Soothe Bell|Mental Herb|Choice Band|King’s Rock|Silver Powder|Amulet Coin|'
    'Cleanse Tag|Soul Dew|Deep Sea Tooth|Deep Sea Scale|Smoke Ball|Everstone|Focus Band|Lucky Egg|'
    'Scope Lens|Metal Coat|Leftovers|Dragon Scale|Light Ball|Soft Sand|Hard Stone|Miracle Seed|'
    'Black Glasses|Black Belt|Magnet|Mystic Water|Sharp Beak|Poison Barb|Never-Melt Ice|Spell Tag|'
    'Twisted Spoon|Charcoal|Dragon Fang|Silk Scarf|Upgrade|Shell Bell|Sea Incense|Lax Incense|'
    'Lucky Punch|Metal Powder|Thick Club|Leek|Red Scarf|Blue Scarf|Pink Scarf|Green Scarf|'
    'Yellow Scarf|Wide Lens|Muscle Band|Wise Glasses|Expert Belt|Light Clay|Life Orb|Power Herb|'
    'Toxic Orb|Flame Orb|Quick Powder|Focus Sash|Zoom Lens|Metronome|Iron Ball|Lagging Tail|'
    'Destiny Knot|Black Sludge|Icy Rock|Smooth Rock|Heat Rock|Damp Rock|Grip Claw|Choice Scarf|'
    'Sticky Barb|Power Bracer|Power Belt|Power Lens|Power Band|Power Anklet|Power Weight|Shed Shell|'
    'Big Root|Choice Specs|Flame Plate|Splash Plate|Zap Plate|Meadow Plate|Icicle Plate|Fist Plate|'
    'Toxic Plate|Earth Plate|Sky Plate|Mind Plate|Insect Plate|Stone Plate|Spooky Plate|Draco Plate|'
    'Dread Plate|Iron Plate|Odd Incense|Rock Incense|Full Incense|Wave Incense|Rose Incense|'
    'Luck Incense|Pure Incense|Protector|Electirizer|Magmarizer|Dubious Disc|Reaper Cloth|Razor Claw|'
    'Razor Fang|TM01|TM02|TM03|TM04|TM05|TM06|TM07|TM08|TM09|TM10|TM11|TM12|TM13|TM14|TM15|TM16|TM17|'
    'TM18|TM19|TM20|TM21|TM22|TM23|TM24|TM25|TM26|TM27|TM28|TM29|TM30|TM31|TM32|TM33|TM34|TM35|TM36|'
    'TM37|TM38|TM39|TM40|TM41|TM42|TM43|TM44|TM45|TM46|TM47|TM48|TM49|TM50|TM51|TM52|TM53|TM54|TM55|'
    'TM56|TM57|TM58|TM59|TM60|TM61|TM62|TM63|TM64|TM65|TM66|TM67|TM68|TM69|TM70|TM71|TM72|TM73|TM74|'
    'TM75|TM76|TM77|TM78|TM79|TM80|TM81|TM82|TM83|TM84|TM85|TM86|TM87|TM88|TM89|TM90|TM91|TM92|HM01|'
    'HM02|HM03|HM04|HM05|HM06|???|???|Explorer Kit|Loot Sack|Rule Book|Poké Radar|Point Card|'
    'Guidebook|Sticker Case|Fashion Case|Sticker Bag|Pal Pad|Works Key|Old Charm|Galactic Key|'
    'Red Chain|Town Map|Vs. Seeker|Coin Case|Old Rod|Good Rod|Super Rod|Sprayduck|Poffin Case|Bike|'
    'Suite Key|Oak’s Letter|Lunar Feather|Member Card|Azure Flute|S.S. Ticket|Contest Pass|'
    'Magma Stone|Parcel|Coupon 1|Coupon 2|Coupon 3|Storage Key|Secret Medicine|Vs. Recorder|Gracidea|'
    'Secret Key|Apricorn Box|Unown Report|Berry Pots|Dowsing Machine|Blue Card|Slowpoke Tail|'
    'Clear Bell|Card Key|Basement Key|Squirt Bottle|Red Scale|Lost Item|Pass|Machine Part|'
    'Silver Feather|Rainbow Feather|Mystery Egg|Red Apricorn|Blue Apricorn|Yellow Apricorn|'
    'Green Apricorn|Pink Apricorn|White Apricorn|Black Apricorn|Fast Ball|Level Ball|Lure Ball|'
    'Heavy Ball|Love Ball|Friend Ball|Moon Ball|Sport Ball|Park Ball|Photo Album|GB Sounds|'
    'Tidal Bell|Rage Candy Bar|Data Card 01|Data Card 02|Data Card 03|Data Card 04|Data Card 05|'
    'Data Card 06|Data Card 07|Data Card 08|Data Card 09|Data Card 10|Data Card 11|Data Card 12|'
    'Data Card 13|Data Card 14|Data Card 15|Data Card 16|Data Card 17|Data Card 18|Data Card 19|'
    'Data Card 20|Data Card 21|Data Card 22|Data Card 23|Data Card 24|Data Card 25|Data Card 26|'
    'Data Card 27|Jade Orb|Lock Capsule|Red Orb|Blue Orb|Enigma Stone'
).split('|')

_PK4_NATURES = (
    'Hardy|Lonely|Brave|Adamant|Naughty|Bold|Docile|Relaxed|Impish|Lax|Timid|Hasty|Serious|Jolly|'
    'Naive|Modest|Mild|Quiet|Bashful|Rash|Calm|Gentle|Sassy|Careful|Quirky'
).split('|')

# Per species (national dex id, 4 bytes each): gender ratio, exp growth group, ability 1, ability 2
_PK4_PERSONAL = bytes.fromhex(
    '000000001f0341411f0341411f0341411f0342421f0342421f0342421f0343431f0343431f0343437f0013137f003d3d'
    '7f000e0e7f0013137f003d3d7f0044447f03334d7f03334d7f03334d7f00323e7f00323e7f0033337f0033337f00163d'
    '7f00163d7f0009097f0009097f0008087f000808fe03264ffe03264ffe03264f0003264f0003264f0003264fbf043862'
    'bf043862bf001212bf001212bf043838bf0438387f0027277f0027277f0322227f0322227f0322227f001b577f001b57'
    '7f000e6e7f00136e7f0008477f0008477f0035657f0007657f00060d7f00060d7f0048537f0048533f0516123f051612'
    '7f030b067f030b067f030b063f031c273f031c273f031c273f033e633f033e633f033e637f0322227f0322227f032222'
    '7f051d407f051d407f0345057f0345057f0345057f0032127f0032127f000c147f000c14ff002a05ff002a057f003327'
    '7f0032307f0032307f002f5d7f002f5d7f00013c7f00013c7f054b5c7f054b5c7f031a1a7f031a1a7f031a1a7f004505'
    '7f000f6c7f000f6c7f00344b7f00344bff002b09ff002b097f0522227f0522227f00451f7f00451f0000077800003359'
    '7f00140c7f001a1a7f001a1a7f051f457f051f45fe041e207f002266fe0030717f0021617f0026617f0021297f002129'
    'ff05231eff05231e7f002b6f7f004465fe000c6c3f0009093f0031317f053468000516537f0521217f0516167f050b4b'
    'ff0007071f00325b1f000b0b1f000a0a1f001212ff0024581f00214b1f00214b1f0021041f0021041f05452e1f05112f'
    'ff052e2eff052e2eff052e2e7f053d3d7f053d3d7f052727ff052e2eff031c1c1f0341411f0341411f0341411f034242'
    '1f0342421f0342421f0343431f0343431f0343437f0032337f0032337f000f337f000f337f0444307f0444307f04440f'
    '7f04440f7f0027277f050a237f050a237f000909bf043862bf0438381f0437201f0437207f001c307f001c307f030909'
    '7f0309097f0309097f0322227f042f257f042f257f0005457f030b067f0322667f0322667f0322667f0432357f03225e'
    '7f03225e7f00030e7f00060b7f00060b1f001c1c1f001c1c7f030f697f000c147f041a1aff001a1a7f0017177f002730'
    '7f0005057f0005057f0020327f0334087f004505bf041632bf04165f7f0026217f0044657f0305527f05443e7f032733'
    '7f00355f7f003e5f7f0028317f0028317f050c517f050c51bf04371e7f0037617f0015617f0448377f05210b7f053305'
    '7f0530127f0530127f0021617f0035357f000505ff0024587f0516777f04146500003e5000001665fe000c6c3f000909'
    '3f003131fe052f71fe041e20ff052e2eff052e2eff052e2e7f053e3e7f053d3d7f052d2dff052e2eff052e2eff031e1e'
    '1f0341411f0341411f0341411f0342421f0342421f0342421f0343431f0343431f0343437f00325f7f00165f7f003552'
    '7f0035527f0013137f003d3d7f0044447f003d3d7f0013137f03212c7f03212c7f03212c7f0322307f0322307f032230'
    '7f033e3e7f033e3e7f0033337f0033337f051c247f051c247f051c247f0021217f0016167f021b5a7f021b5a7f053636'
    '7f0548487f0536367f010e0e7f010303ff0119197f032b2b7f032b2b7f032b2b3f022f3e3f022f3ebf042f257f00052a'
    'bf043860bf0438607f0333647f0434167f0505457f0505457f0505457f004a4a7f004a4a7f05091f7f05091f7f003939'
    '7f003a3a00012344fe020c6e7f031e267f02403c7f02403c7f0518187f0518187f02290c7f02290c7f000c567f002874'
    '7f0049497f042f147f042f147f04144d7f0334477f031a1a7f031a1a7f0308087f0308087f011e1e7f011e1e7f011111'
    '7f023d3dff041a1aff041a1a7f000c6b7f000c6b7f02344b7f02344bff001a1aff001a1a1f0115151f0115151f010404'
    '1f0104047f0121217f013f3f7f003b3b7f0310107f040f777f040f777f041a1a7f042e2e7f05225e7f041a1a7f032e69'
    '7f0017177f0027737f0027737f032f737f032f737f032f737f014b4b7f0121217f0121211f052145bf0421217f054545'
    '7f0545457f051616ff051d1dff051d1dff051d1dff051d1dff051d1dff051d1dfe051a1a00051a1aff050202ff054646'
    'ff054c4cff052020ff052e2e1f0341411f0341411f0341411f0342421f0342421f0342421f0343431f0343431f034343'
    '7f0333337f0316167f0316167f00566d7f00566d7f033d3d7f0344447f034f167f034f167f034f167f031e267f031e26'
    '1f0168681f0168681f0105051f0105057f003d3dfe006b6b000044441f037676fe032e2e7f0032357f0021217f002121'
    '7f0022227f007a7a7f003c727f003c727f0465357f026a547f026a547f0032677f0038677f041a1a7f030f69bf040714'
    'bf042f147f041a1a7f00016a7f00016aff001a55ff001a557f0005457f002b6ffe041e207f03334d7f002e2e7f050808'
    '7f0508087f0508081f05352f1f0350271f0350277f052d2d7f052d2d7f0504617f0504617f006b577f006b577f051a1a'
    '7f0121727f0121727f05210b7f0575757f0575757f032e2eff002a057f00140c7f051f747f0022663f004e4e3f003131'
    '1f0437207f00036e1f0066661f0051517f0334087f050c51ff005b58000550507f00052a7f042e2efe005151ff001a1a'
    'ff051a1aff051a1aff051a1aff052e2eff052e2e7f051212ff057070ff052e2efe051a1aff055d5dff055d5dff057b7b'
    'ff031e1eff057979'
)

# Base PP of every Gen 4 move, indexed by move id
_PK4_BASE_PP = bytes.fromhex(
    '0023190a0f14140f0f0f231e050a1e1e2323140f14140f141e05190f0f0f191405230f1414140f1e2314141e1928140f'
    '1414141e190f1e19050f0a05141414052314191414140f190f0a28190a231e0f14280a0f1e0f140a0f0a050a0a190a14'
    '281e1e14140f0a280f0a1e14140a28281e1e1e141e0a0a14050a1e141414050f0a140f0f23140f0a141e0f28140f0a05'
    '0a1e0a0f140f28280a050f0a0a0a0f1e1e0a0a140a01010a0a0a050f190f0a0f1e05280f0a190a1e0a140a0a0a0a0a14'
    '052805050f050a050f0a0a0a1414280f0a141419050f0a05140f141914051e050a1428051428140f230a0505050f0514'
    '05050f140a05050f0f0f0f0a0a0a140a0a0a0a0f0f0f0a14140a14141414140a0a0a1414050f0a0a0f0a1405050a0a14'
    '050a140a14141405050f140a0f140f0a0a0f0a05050a0f0a05141905280a05280f1414050f141e0f0f050a1e141e0f05'
    '280f0514050f19280f140f140f140a141405050a05280a0a050a0a0f0a141e1e0a14050a0a0f0a0a050f050a0a1e1414'
    '0a0a05050a05140a140a0f0a1414140f0f0a0f140f0a0a0a14051e050a0f0a0a05141e0a1e0f0f0f0f1e0a140f0a0a14'
    '0f05050f0f050a0514050f1405141414140a140a0f140f0a0a050a05050a05050a050505'
)



# ======================================================================================================================
# .pk4 export
#
# Layout and rules follow PKHeX (PKHeX.Core/PKM/PK4.cs, G4PKM.cs, PokeCrypto.cs). PKHeX's own "Save .pk4" writes the
# *decrypted* party format: 236 bytes = 136 stored bytes (header + blocks A-D in plain order, checksum refreshed)
# followed by 100 bytes of party stats. That is exactly what createPk4Bytes() builds.
# ======================================================================================================================

# Trainer info written into the file (PokemonIndiv has no trainer data).
PK4_OT_NAME = 'Trainer'  # max 7 characters
PK4_TID = 12345
PK4_SID = 54321
PK4_LANGUAGE = 2  # 2 = English
PK4_VERSION = 7  # 7 = HeartGold (HG/SS balls need an HG/SS origin game)

_PK4_STAT_INDEX = {'HP': 0, 'Atk': 1, 'Def': 2, 'Spe': 3, 'SpA': 4, 'SpD': 5}  # order inside the file

# 'pokeballs' file name in this app -> Gen 4 ball id
_PK4_BALLS = {
    'master': 1, 'ultra': 2, 'great': 3, 'poke': 4, 'safari': 5, 'net': 6, 'dive': 7, 'nest': 8, 'repeat': 9,
    'timer': 10, 'luxury': 11, 'premier': 12, 'dusk': 13, 'heal': 14, 'quick': 15, 'cherish': 16,
    'fast': 17, 'level': 18, 'lure': 19, 'heavy': 20, 'love': 21, 'friend': 22, 'moon': 23, 'sport': 24,
}  # 'park' is not a Gen 4 ball id; like PKHeX does for unknown balls it falls back to Poke Ball (4)

_PK4_TYPE_FORM = {'normal': 0, 'fighting': 1, 'flying': 2, 'poison': 3, 'ground': 4, 'rock': 5, 'bug': 6, 'ghost': 7,
                  'steel': 8, 'fire': 10, 'water': 11, 'grass': 12, 'electric': 13, 'psychic': 14, 'ice': 15,
                  'dragon': 16, 'dark': 17}
_PK4_PLATE_TYPE = {'fist': 'fighting', 'sky': 'flying', 'toxic': 'poison', 'earth': 'ground', 'stone': 'rock',
                   'insect': 'bug', 'spooky': 'ghost', 'iron': 'steel', 'flame': 'fire', 'splash': 'water',
                   'meadow': 'grass', 'zap': 'electric', 'mind': 'psychic', 'icicle': 'ice', 'draco': 'dragon',
                   'dread': 'dark'}
_PK4_SPECIES_FORMS = {
    'deoxys': {'attack': 1, 'defense': 2, 'speed': 3},
    'rotom': {'heat': 1, 'wash': 2, 'frost': 3, 'fan': 4, 'mow': 5},
    'giratina': {'origin': 1},
    'shaymin': {'sky': 1},
    'wormadam': {'sandy': 1, 'trash': 2},
    'burmy': {'sandy': 1, 'trash': 2},
    'shellos': {'east': 1},
    'gastrodon': {'east': 1},
}
# app spelling (after normalising) -> PKHeX spelling, for names that differ (PKHeX uses current official names)
_PK4_MOVE_ALIASES = {'vicegrip': 'visegrip', 'judgement': 'judgment'}
_PK4_ITEM_ALIASES = {'stick': 'leek', 'leichiberry': 'liechiberry'}


def _pk4_norm(text: str) -> str:
    """lower-case letters/digits only, so 'Mr. Mime', 'Farfetch'd', 'Soft-Boiled', 'Poké Ball' etc. compare equal"""
    text = text.replace('♀', 'f').replace('♂', 'm')
    text = unicodedata.normalize('NFKD', text)
    return re.sub(r'[^a-z0-9]', '', text.lower())


def _pk4_index(names) -> dict:
    index = {}
    for i, n in enumerate(names):
        key = _pk4_norm(n)
        if key and key not in index:
            index[key] = i
    return index


_PK4_SPECIES_IDX = _pk4_index(_PK4_SPECIES)
_PK4_MOVE_IDX = _pk4_index(_PK4_MOVES)
_PK4_ABILITY_IDX = _pk4_index(_PK4_ABILITIES)
_PK4_ITEM_IDX = _pk4_index(_PK4_ITEMS)
_PK4_NATURE_IDX = _pk4_index(_PK4_NATURES)


def _pk4_lookup(index: dict, name: str, what: str, aliases: dict = None) -> int:
    key = _pk4_norm(name)
    key = (aliases or {}).get(key, key)
    if key not in index:
        raise ValueError(f"Unknown {what} '{name}' for .pk4 export")
    return index[key]


def _pk4_species_and_form(name: str, item: str) -> Tuple[int, int]:
    """'Rotom-Wash' -> (479, 2). Arceus' form comes from its '-Type' suffix or, failing that, its plate."""
    key = _pk4_norm(name)
    if key in _PK4_SPECIES_IDX:
        species, form = _PK4_SPECIES_IDX[key], 0
    else:
        base, _, suffix = name.rpartition('-')
        base_key = _pk4_norm(base)
        if not base or base_key not in _PK4_SPECIES_IDX:
            raise ValueError(f"Unknown species '{name}' for .pk4 export")
        species, suffix = _PK4_SPECIES_IDX[base_key], suffix.strip().lower()
        if base_key == 'arceus' and suffix in _PK4_TYPE_FORM:
            form = _PK4_TYPE_FORM[suffix]
        elif base_key == 'unown' and len(suffix) == 1 and suffix.isalpha():
            form = ord(suffix) - ord('a')
        elif suffix in _PK4_SPECIES_FORMS.get(base_key, {}):
            form = _PK4_SPECIES_FORMS[base_key][suffix]
        else:
            raise ValueError(f"Unknown form '{name}' for .pk4 export")
    if species == 493 and form == 0 and item and item.lower().endswith(' plate'):
        form = _PK4_TYPE_FORM[_PK4_PLATE_TYPE.get(item.lower().split()[0], 'normal')]
    return species, form


def _pk4_char(c: str) -> int:
    """Unicode character -> Gen 4 character code (the half-width table PKHeX uses for non Japanese/Korean text)"""
    if '0' <= c <= '9':
        return 0x121 + ord(c) - ord('0')
    if 'A' <= c <= 'Z':
        return 0x12B + ord(c) - ord('A')
    if 'a' <= c <= 'z':
        return 0x145 + ord(c) - ord('a')
    return {' ': 0x1DE, '.': 0x1AE, ',': 0x1AD, '!': 0x1AB, '?': 0x1AC, "'": 0x1B3, '’': 0x1B3, '-': 0x1BE,
            '♂': 0x1BB, '♀': 0x1BC, '/': 0x1B1, '&': 0x1C2, '+': 0x1BD, '*': 0x1BF, '#': 0x1C0, '=': 0x1C1,
            ':': 0x1C4, ';': 0x1C5, '@': 0x1D0, '%': 0x1D2, '_': 0x1E9}.get(c, 0x1AC)


def _pk4_string(text: str, max_chars: int, total_bytes: int) -> bytes:
    """Gen 4 string field: character codes, 0xFFFF terminator, rest of the field filled with 0xFFFF like the game does"""
    codes = [_pk4_char(c) for c in text[:max_chars]] + [0xFFFF]
    codes += [0xFFFF] * (total_bytes // 2 - len(codes))
    return struct.pack(f'<{len(codes)}H', *codes)


def _pk4_exp_for_level(level: int, growth: int) -> int:
    """Minimum experience for a level (same values as PKHeX's Experience tables)"""
    n = level
    if n <= 1:
        return 0
    if growth == 0:  # Medium Fast
        return n ** 3
    if growth == 1:  # Erratic
        if n < 50:
            return n ** 3 * (100 - n) // 50
        if n < 68:
            return n ** 3 * (150 - n) // 100
        if n < 98:
            return n ** 3 * ((1911 - 10 * n) // 3) // 500
        return n ** 3 * (160 - n) // 100
    if growth == 2:  # Fluctuating
        if n < 15:
            return n ** 3 * ((n + 1) // 3 + 24) // 50
        if n < 36:
            return n ** 3 * (n + 14) // 50
        return n ** 3 * (n // 2 + 32) // 50
    if growth == 3:  # Medium Slow
        return 6 * n ** 3 // 5 - 15 * n ** 2 + 100 * n - 140
    if growth == 4:  # Fast
        return 4 * n ** 3 // 5
    return 5 * n ** 3 // 4  # Slow


def _pk4_make_pid(nature: int, gender: int, ratio: int, ability_slot: int, shiny: bool, tid: int, sid: int) -> int:
    """
    Builds a personality value that agrees with everything Gen 4 derives from it:
    nature = PID % 25, ability slot = PID & 1, gender = (PID & 0xFF) compared to the species' gender ratio,
    shiny = (TID ^ SID ^ PID high ^ PID low) < 8
    """
    def gender_ok(low_byte: int) -> bool:
        if ratio in (0, 254, 255):  # fixed male / fixed female / genderless
            return True
        return (low_byte < ratio) == (gender == 1)

    low_bytes = [b for b in range(256) if gender_ok(b) and (b & 1) == ability_slot] \
        or [b for b in range(256) if gender_ok(b)]
    while True:
        low = (random.getrandbits(8) << 8) | random.choice(low_bytes)
        if shiny:
            high = low ^ tid ^ sid ^ random.randrange(8)
        else:
            high = random.getrandbits(16)
            if (tid ^ sid ^ high ^ low) < 8:
                continue
        pid = (high << 16) | low
        if pid % 25 == nature:
            return pid


def createPk4Bytes(pokemon) -> bytes:
    """
    Turns a pokemon_ddl.PokemonIndiv into the bytes of a decrypted Gen 4 party Pokémon (what PKHeX calls a .pk4 file).
    Raises ValueError if a species / move / item / ability / nature name can't be found.
    """
    species, form = _pk4_species_and_form(pokemon.name, pokemon.item)
    ratio, growth, ability1, ability2 = _PK4_PERSONAL[species * 4: species * 4 + 4]

    try:
        item = _pk4_lookup(_PK4_ITEM_IDX, pokemon.item, 'item', _PK4_ITEM_ALIASES) if pokemon.item else 0
    except ValueError as e:  # e.g. Gen 5+ items such as Binding Band don't exist in Gen 4
        print(f'Warning: {e}; saving {pokemon.name} without a held item')
        item = 0
    try:
        ability = _pk4_lookup(_PK4_ABILITY_IDX, pokemon.ability, 'ability')
    except ValueError as e:  # e.g. Gen 5+ abilities such as Competitive
        print(f"Warning: {e}; saving {pokemon.name} with its first Gen 4 ability instead")
        ability = ability1
    nature = _pk4_lookup(_PK4_NATURE_IDX, pokemon.nature, 'nature')
    # 'Hidden Power [Fire]' -> 'Hidden Power' (the type lives in the IVs)
    moves = [_pk4_lookup(_PK4_MOVE_IDX, re.sub(r'\s*\[.*?\]', '', m), 'move', _PK4_MOVE_ALIASES) for m in pokemon.moves[:4]]
    moves += [0] * (4 - len(moves))

    # gender: 0 male, 1 female, 2 genderless (the species decides when it only has one)
    if ratio == 255:
        gender = 2
    elif ratio == 254:
        gender = 1
    elif ratio == 0:
        gender = 0
    else:
        gender = 1 if pokemon.gender == '(F)' else 0

    ability_slot = 1 if (ability == ability2 and ability != ability1) else 0
    shiny = pokemon.shiny == 'Yes'
    pid = _pk4_make_pid(nature, gender, ratio, ability_slot, shiny, PK4_TID, PK4_SID)

    evs = [0] * 6
    for amount, stat in re.findall(r'(\d+)\s*(HP|Atk|Def|SpA|SpD|Spe)', pokemon.EVs or ''):
        evs[_PK4_STAT_INDEX[stat]] = min(255, int(amount))
    ivs = [pokemon.hpIV, pokemon.atkIV, pokemon.defIV, pokemon.speIV, pokemon.spaIV, pokemon.spdIV]
    iv32 = sum((min(31, max(0, iv)) & 0x1F) << (5 * i) for i, iv in enumerate(ivs))
    stats = [pokemon.hpStat, pokemon.atkStat, pokemon.defStat, pokemon.speStat, pokemon.spaStat, pokemon.spdStat]

    # ball: same rule as PKHeX's G4PKM.Ball setter (separate D/P/Pt and HG/SS fields; unknown balls become a Poke Ball)
    ball = _PK4_BALLS.get(os.path.splitext(str(pokemon.pokeball))[0].lower(), 4)
    ball_dppt = ball if ball <= 16 else 4
    ball_hgss = ball if ball <= 24 else 4

    level = max(1, min(100, int(pokemon.level)))
    today = datetime.date.today()
    has_frustration = 'Frustration' in pokemon.moves
    base_pp = [_PK4_BASE_PP[m] for m in moves]

    d = bytearray(236)
    struct.pack_into('<I', d, 0x00, pid)
    struct.pack_into('<HH', d, 0x08, species, item)
    struct.pack_into('<HH', d, 0x0C, PK4_TID, PK4_SID)
    struct.pack_into('<I', d, 0x10, _pk4_exp_for_level(level, growth))
    d[0x14] = 0 if has_frustration else 255  # friendship (Return / Frustration)
    d[0x15] = ability
    d[0x17] = PK4_LANGUAGE
    d[0x18:0x1E] = bytes(evs)
    struct.pack_into('<4H', d, 0x28, *moves)
    d[0x30:0x34] = bytes(base_pp)  # current PP (no PP Ups)
    struct.pack_into('<I', d, 0x38, iv32)  # bit 30 (egg) and bit 31 (nicknamed) stay 0
    d[0x40] = (gender << 1) | (form << 3)
    d[0x48:0x48 + 22] = _pk4_string(_PK4_SPECIES[species].upper(), 10, 22)  # default (non-nicknamed) name
    d[0x5F] = PK4_VERSION
    d[0x68:0x68 + 16] = _pk4_string(PK4_OT_NAME, 7, 16)
    d[0x7B:0x7E] = bytes([today.year - 2000, today.month, today.day])  # met date
    d[0x83] = ball_dppt
    d[0x84] = level  # met level (OT gender bit 7 = 0)
    d[0x86] = ball_hgss
    struct.pack_into('<I', d, 0x88, 0)  # status
    d[0x8C] = level
    struct.pack_into('<HHHHHHH', d, 0x8E, stats[0], *stats)  # current HP, max HP, Atk, Def, Spe, SpA, SpD

    struct.pack_into('<H', d, 0x06, sum(struct.unpack_from('<64H', d, 8)) & 0xFFFF)  # checksum of bytes 0x08-0x87
    return bytes(d)


def getDownloadsFolder() -> str:
    """The user's default downloads folder (the one a browser saves to)"""
    home = os.path.expanduser('~')
    try:
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [('Data1', wintypes.DWORD), ('Data2', wintypes.WORD), ('Data3', wintypes.WORD),
                            ('Data4', ctypes.c_ubyte * 8)]

            downloads_id = GUID(0x374DE290, 0x123F, 0x4565, (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7D))
            buffer = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(downloads_id), 0, None, ctypes.byref(buffer)) == 0:
                path = buffer.value
                ctypes.windll.ole32.CoTaskMemFree(buffer)
                if path:
                    return path
        elif sys.platform.startswith('linux'):
            with open(os.path.join(home, '.config', 'user-dirs.dirs'), encoding='utf-8') as f:
                for line in f:
                    if line.startswith('XDG_DOWNLOAD_DIR='):
                        return line.split('=', 1)[1].strip().strip('"').replace('$HOME', home)
    except Exception:
        pass
    return os.path.join(home, 'Downloads')


def savePokemonAsPk4(pokemon, folder: str = None) -> str:
    """
    Saves a PokemonIndiv as '<name>.pk4' in the downloads folder without asking anything. If the name is taken it
    uses the first free 'name (1).pk4', 'name (2).pk4', ... exactly like Chrome / Edge do.
    :param folder: only for testing / overriding, defaults to the user's downloads folder
    :return: the full path of the file that was written
    """
    data = createPk4Bytes(pokemon)
    folder = folder or getDownloadsFolder()
    os.makedirs(folder, exist_ok=True)
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', pokemon.name).strip() or 'pokemon'
    counter = 0
    while True:
        file_name = f'{stem}.pk4' if counter == 0 else f'{stem} ({counter}).pk4'
        path = os.path.join(folder, file_name)
        try:
            with open(path, 'xb') as f:  # 'x' = fail if it exists, so two quick saves can never overwrite each other
                f.write(data)
            return path
        except FileExistsError:
            counter += 1
