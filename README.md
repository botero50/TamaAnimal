# 🦁 Tamanimals

[![Install in browser](https://img.shields.io/badge/install-in%20browser-FF6B00?logo=googlechrome&logoColor=white)](https://botero50.github.io/TamaAnimal/web/)
![Board](https://img.shields.io/badge/board-ESP32--S3%20round%20AMOLED-E7352C?logo=espressif&logoColor=white)
![Firmware](https://img.shields.io/badge/firmware-v1.14.3-8A2BE2)
![Animals](https://img.shields.io/badge/animals-325%20%2B%2060%20legends%20%2B%2027%20terror-58B868)
![Languages](https://img.shields.io/badge/languages-8-FFCB05)
![Code](https://img.shields.io/badge/code-MIT-blue)
[![Stars](https://img.shields.io/github/stars/botero50/TamaAnimal?style=flat&logo=github&color=yellow)](https://github.com/botero50/TamaAnimal/stargazers)

A virtual pet that lives on a small round touchscreen. Hatch and raise real animals from Africa,
Asia and the Americas, and the creatures of myth and legend, watch them grow up, take care of them,
play minigames, visit places, walk with them, and challenge the park rangers of each region.

**[▶ Install it from your browser](https://botero50.github.io/TamaAnimal/web/)** — Chrome or Edge on
a computer, no Arduino or drivers needed.

<table>
<tr>
<td align="center" width="50%"><img src="docs/tour-play.gif" width="300" alt="Playing: the main screen, the field guide, the rangers, battles, the map, the shop and a minigame"></td>
<td align="center" width="50%"><img src="docs/tour-growth.gif" width="300" alt="Growing up: a lion cub, its card, then the juvenile and the adult"></td>
</tr>
<tr>
<td align="center"><b>Play</b>: care, explore, battle and collect</td>
<td align="center"><b>Grow</b>: from cub to adult</td>
</tr>
</table>

Every picture of the game on this page is captured from the real firmware by
[`tools/gen/make_docs.py`](tools/gen/make_docs.py). The animals come in two looks, and you choose
which one goes on your card: **SD**, drawn entirely by code, or **HD**, painted
([more below](#sd-or-hd-animals)).

<p align="center"><img src="docs/hd-animals.gif" width="640" alt="Eight HD animals going through their painted poses: hello, walk, happy, eat, sad, tired, sick and sleep"></p>

## What you need

| | |
|---|---|
| **Board** | [Waveshare ESP32-S3-Touch-AMOLED-1.75](https://www.waveshare.com/esp32-s3-touch-amoled-1.75.htm) |
| *Or, experimental:* | [Waveshare ESP32-S3-Touch-AMOLED-2.06](https://www.waveshare.com/wiki/ESP32-S3-Touch-AMOLED-2.06), the watch (410×502). Pick "Watch (2.06")" in the installer. Not yet tried with Tamanimals on a real watch: see [the notes](docs/BOARD-2.06.md) |
| **microSD card** | Any size, for the animal sprites |
| **USB-C cable** | One that carries data, not just charge |

## Installing

1. Open the **[installer](https://botero50.github.io/TamaAnimal/web/)**. Updating a board that has a
   pet? Press **Save my pet** first.
2. Press **Install now** and pick the board's port. A brand-new board needs download mode first:
   hold BOOT, tap RESET, let go of BOOT.
3. Put in a microSD card, press **Connect board**, and send the animals: for each region, either the
   **SD** pack or the **HD** packs, as you like ([which one?](#sd-or-hd-animals)). Eggs and wild animals
   come from every region on the card, mixed.

Updating later? Leave **Erase device** unchecked and your animal, field guide and stamps are kept.

Coming from a version before 1.5.0? Send the animals again once (step 3) to get the current art:
twice the pixels, shading, and the mood faces. Until you do, the game still runs with the old sprites.

## SD or HD animals

<p align="center"><img src="docs/sd-vs-hd.png" alt="Six animals in both looks: the SD art drawn by code on top, the painted HD art below"></p>

Every animal comes in two looks. **You only need one of them**: pick SD or HD for each region. You
don't have to send the SD packs first, and you can mix, for example HD Africa with SD Asia.

| | **SD** (drawn) | **HD** (painted) |
|---|---|---|
| **Look** | 56 px, drawn by code from shapes, with light, shadow and coloured outlines | 112 px, twice the detail, painted |
| **Poses** | 18 animations, all drawn | Painted walk, happy, eat, sleep, sad, sick and tired poses, plus the 18 animations made from them |
| **In the installer** | One pack per region: Africa, Asia, Americas, Legends, Terror | Packs of about 30 animals: Africa 1–5, Asia 1–2, Americas 1–4, Legends 1–2, Terror |
| **On the card** | 10–67 MB per region, 216 MB for all of them | About 55 MB per pack, 810 MB for all of them |
| **Download** | The same as on the card | About 4 MB per pack, 59 MB for all of them (the installer unzips them) |

- **For HD, send all the packs of a region.** A region's eggs and wild animals turn on once its
  first, middle and last animals are on the card. Africa, for example, needs HD Africa 1 to 5.
- **To switch a region back,** send its other look: the SD pack replaces the HD art and the other way round.
- **Terror has HD too** (1.9.0), in one pack.
- **Both looks carry the voices** (1.9.1) **and the habitats** (1.10.0): the same calls and painted
  places come with the SD and the HD packs.
- Both looks run on the same firmware, at the same size on the screen.

## The animals

<p align="center"><img src="docs/animals.gif" alt="Twelve of the 325 animals walking"></p>

**325 animals** in three regions, plus **60 legends** in a fourth, each with its own stats, traits,
moves and call. They fall into **14 types** (Strength, Speed, Agility, Smarts, Flight, Swim, Dig,
Stealth, Venom, Armor, Size, Sound, Pack and Spirit), with a matchup chart written for this game.

## Legends

<p align="center"><img src="docs/legends.gif" alt="El Silbon, La Candileja, the Hombre Caiman, La Madremonte, El Sombreron, Kukulkan, Bigfoot, the Loch Ness Monster, the Kraken, Pegasus, the Hydra and the Phoenix"></p>

A fourth region of **60 myths and legends**, with Colombia at its heart: El Silbón, La Llorona,
La Madremonte, La Patasola, El Mohán, La Candileja, El Sombrerón, the Hombre Caimán, the Mula Herrada,
the Muisca serpent of Bachué, the Wayuu weaving spider and the Barranquilla Carnival's Marimonda and
Torito. With them come the Maya, Aztec, Andean and Amazonian legends, and the best-known creatures
of world myth, from Bigfoot and the Loch Ness Monster to Pegasus, the Phoenix and the Kraken.

In 1.14.0 forty-four of them were **drawn again as the characters the stories tell of**, not as animals: La Madremonte
is a spirit made of leaves and moss, La Patasola hops on her one leg, El Sombrerón is a man in black under a huge
hat, and the three-legged horse has three legs. They grow from cub to adult like everyone else.

Its ghosts and spirits bring a 14th type, **Spirit**: strong against Smarts and Sound, weak against
a Pack and Armor, and hard to hurt with brute Strength or Speed. The region has its own rangers, from
Tayrona to the Head Ranger, and its own sprite pack in the installer.

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/guide_legends.png" width="240"> | <img src="docs/screens/ranger_legends.png" width="240"> | <img src="docs/screens/battle_legend.png" width="240"> |
| The Legends field guide | The Legends rangers | A wild eagle of San Agustín |

## Terror

<p align="center"><img src="docs/terror.png" alt="The Terror characters painted in HD"></p>

A fifth region (1.9.0) of **27 horror characters**, with knives, axes, hooks and cartoon blood: the
classic monsters of old novels and folk tales (a vampire count, the patchwork monster, the mummy, the
werewolf, the headless horseman, the witch, the banshee, a grey ghost nun of legend, the ghost in the
well, the faceless one), and creepy characters of our own (the broken porcelain doll, the circus clown,
a cursed ventriloquist dummy, a masked man in a yellow raincoat, the nightmare man, a puppet on a
tricycle, the girl who crawls out of the television). They are our own designs with our own names,
not characters from any film. The region has its own rangers, from the cemetery to the Head Ranger,
its own stamps, and both an SD and an HD pack in the installer; its art, SD included, is painted with
ComfyUI.

<p align="center"><img src="docs/sceneries.png" alt="The ten painted horror sceneries"></p>

The Terror pack also brings **10 painted sceneries** for the shop: a haunted house, cursed woods, the
dream world, an asylum, a dark circus, a castle, a lake camp, a swamp, a ruined abbey and a ghost
town. Their windows and lamps flicker, lightning flashes across the sky and mist drifts along the
ground.

## Growing up

<p align="center"><img src="docs/growing-up.gif" alt="Cub, juvenile and adult of a lion, an elephant, a giraffe, a flamingo, a crocodile and a panda"></p>

Every animal hatches as a **cub**, becomes a **juvenile** at level 16 and an **adult** at level 36, if
it is well looked after: all its needs must be at 40 or more. Care mistakes, and retiring the
previous pet early, make it grow up later. Since 1.10.0 there is no button and no question: when its
time comes it simply grows up, on the main screen, so you see the change. In One a day it grows by the
clock.

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/main_cub.png" width="240"> | <img src="docs/screens/main_juvenile.png" width="240"> | <img src="docs/screens/main_adult.png" width="240"> |
| A cub at level 10 | A juvenile at level 16 | An adult at level 36 |
| <img src="docs/screens/card_growth.png" width="240"> | | |
| The card says when it grows up | | |

## Moods

<p align="center"><img src="docs/moods.gif" alt="A lion cub, a panda and a toucan looking sad, sick, tired, hungry, dirty and happy"></p>

Every animal has its own face for each need: tears when it is sad, a woozy look and a sweat drop
when it is sick, heavy eyes when it is tired, drool when it is hungry, mud when it needs a bath and
a happy little bounce when everything is fine. The most urgent need shows first.

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/mood_happy.png" width="240"> | <img src="docs/screens/mood_hungry.png" width="240"> | <img src="docs/screens/mood_dirty.png" width="240"> |
| Happy: sparkles | Hungry | Dirty: flies and a whiff |
| <img src="docs/screens/mood_tired.png" width="240"> | <img src="docs/screens/mood_sad.png" width="240"> | <img src="docs/screens/mood_sick.png" width="240"> |
| Tired | Sad | Sick |

In battle, a status shows on the fighter itself: burned animals glow and give off embers, poisoned
ones turn purple and bubble, frozen ones go icy and stop moving, sleeping ones lie down, and confused
ones sway under circling stars.

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/battle_burn_poison.png" width="240"> | <img src="docs/screens/battle_freeze_confuse.png" width="240"> | <img src="docs/screens/battle_sleep_para.png" width="240"> |
| Burned and poisoned | Frozen and confused | Asleep |

## Collect and battle

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/guide_regions.png" width="240"> | <img src="docs/screens/guide_africa.png" width="240"> | <img src="docs/screens/card_moves.png" width="240"> |
| The field guide, region by region | Animals you have not met yet are silhouettes | Each animal's moves |
| <img src="docs/screens/battle_wild.png" width="240"> | <img src="docs/screens/battle_ranger.png" width="240"> | <img src="docs/screens/ranger_ladder.png" width="240"> |
| Meet animals in the wild | Battle the rangers | 8 reserve wardens, the Grand 4 and a Head Ranger per region |

## Care and play

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/map.png" width="240"> | <img src="docs/screens/shop.png" width="240"> | <img src="docs/screens/card_stats.png" width="240"> |
| Places to visit | The shop | Stats |
| <img src="docs/screens/game_whois.png" width="240"> | <img src="docs/screens/game_highlow.png" width="240"> | <img src="docs/screens/game_berrydrop.png" width="240"> |
| Who is it? | High or low | Berry drop |

Also: feeding, sleep, baths, chores, furniture, hats, missions, a step counter, the weather, a
12 h or 24 h clock, and a "tap to wake" switch so a pocket cannot wake the screen.

## On a desk or in a classroom (1.14.0)

Settings has a new **Desk** page:

- **Turn screen:** 0, 90, 180 or 270 degrees, for a stand that needs the cable on another side. The touch and
  the tilt games turn with it. The 2.06 watch is not square, so it turns only upside down.
- **Desk mode:** for a Tamanimals that stays plugged in on a table. It is on from the factory (1.14.2); if you
  switched it off, it stays off.
  - After 90 seconds untouched the standby clock shows, as always (1.14.1). To see the animal instead, switch
    *Standby clock* off in Settings: from 6:00 to 20:00 it stays in view with no buttons, on a gentler screen
    that moves a few pixels every minute so nothing burns in. A touch brings the buttons back.
  - Nobody has to walk: a game counts as 500 steps, a meal or brushed teeth as 150 and a bath as 300, up to
    10,000 a day. They move the gyms, the routes and the step missions on, like real steps.
  - Nothing pops up by itself, so it does not distract a class (1.14.1). The animal's book opens with its button.

**The date by hand (1.14.3):** in Settings, on the time page, the pill with the date opens day, month and year, each
with its own - and +. OK applies it; the time alone leaves the date as it was. For a board that never sees Wi-Fi.

**Quiet when idle (1.14.3, on by default):** nothing beeps by itself, day or night, unless somebody touched it in the
last minute. A game or a battle in use still sounds, and so do the alarm and the bedtime reminder. Switch it off in
Settings > Volume to get the daytime warnings back; between 21:00 and 07:00 it stays quiet either way.

And a **Class mode** page, for a device that children share:

- It keeps the Terror region out of eggs, visits, games, gyms and the field guide, and the horror sceneries
  out of the shop. An animal you already have from there stays.
- No sound at all, not even the alarm, which still shows on the screen.
- Settings are locked, and so is letting an animal go. You choose four digits to turn it on, and the same four
  turn it off. The code is never part of a backup. Forgot it? The installer has an **Unlock class mode** button
  (or type `CLASS OFF` on the serial console).

**An animal quiz.** The first game under Brain: ten questions made from the encyclopedia. Which animal is this, where
does it live, what does it eat, which one is the heaviest, which one is in danger of extinction. After a miss it
shows the right answer. The questions are in the 8 languages.

| The encyclopedia | Its real size | Its young | The animal quiz | Class mode |
|---|---|---|---|---|
| <img src="docs/screens/encyclopedia.png" width="160"> | <img src="docs/screens/encyclopedia_size.png" width="160"> | <img src="docs/screens/encyclopedia_young.png" width="160"> | <img src="docs/screens/animal_quiz.png" width="160"> | <img src="docs/screens/class_page.png" width="160"> |

**One button for every game.** The joy button, the one with the ring, opens all the games by category. The
dumbbell beside it led to the same place and is gone, so the buttons are a little further apart. Every game now
fills the joy ring: a silver or a bronze in the Stadium and a school quiz with few right answers used to
add nothing, and the punching bag and the reaction test always added the same little.

**An encyclopedia.** The book under the gym's dial opens six pages about your animal as it is in real life:
a short "Did you know?"; where it lives, its habitat and food; its size, weight, life and conservation status;
the animal to scale beside a child or a child's hand; how its young are born and raised, with the cub; and its
family, with its relatives in the game. That is for the 325 real animals. The legends and Terror characters
have six pages too: their story, what they are like, what they do, where they come from, what is real behind
the tale and a question to think about.
The field guide has the same book for every animal you have met. The sheet is in the 8 languages, the text in
Spanish and English (other languages show it in English). Sizes, status and texts were compared with Wikipedia
where its article gives them; not every figure could be, so treat them as approximate. The sources are in
`tools/gen/facts`.

**The legends as they are.** See [Legends](#legends). Send both Legends packs again to see them, SD or HD, and the
Americas pack (the second one in HD) for the new fer-de-lance.

**No more memes.** The Memes region is gone, with its rangers and its packs. If you were raising one, it is now the
Marimonda and keeps its level, age, bond and records. Everything of the other regions stays: stamps, eggs, the field
guide and your choices in Settings > Regions.

**Restoring a pet (1.14.2).** *Restore my pet* no longer answers "save area is full" on a board that already has a
save on it, for example after installing again. And each of the eight player avatars has its own little jingle: tap
the avatar on your player card.

## A clear home screen (1.13.0)

- **Rings instead of bars.** The wall and the four bars at the bottom are gone, so the place your animal
  lives in fills the whole screen. The buttons are round, and the ring around each one is its gauge: food,
  sleep, bath and the new **joy** button, which opens the Fun games. Green is fine, yellow is getting low,
  red needs you. Training and the map have no ring.
- **It walks all over the place:** from side to side across the screen and into the distance, where it looks
  smaller, or up close. Stroke it wherever it is.
- **Seven painted landscapes:** the meadow, beach, forest, volcano, mountain, snow and graveyard of the shop
  are paintings now, with petals, leaves, embers, snow or fireflies moving over them, and darker at night. The
  egg waits in the meadow. They come in the **Backgrounds** pack: send it again. Without it you keep the drawn
  ones, whose ground now runs to the bottom edge too.
- **Lights off** darkens the whole picture, and so do the menus.
- **Stroking is quieter:** its voice sounds at most every six seconds, with no chime on each tap in between.
- **Charge current (2.06 watch only):** a new last page in Settings steps from 100 to 500 mA.
  Until you choose it charges at 200 mA, set at every start: the charger chip used to keep an old value even after
  a full erase. After a crash or a power dip a choice above 200 mA is dropped (1.14.2). Never choose more mA
  than your battery's mAh, and expect faster charging to warm it.

## Sceneries (1.12.0)

**Sceneries:**

- Selecting a scenery that is already up keeps it up. Buying one puts it up, so tapping it again used
  to take it down and show the animal's own place instead, whichever scenery it was. To go back, pick
  *Default background*.
- The ten painted Terror sceneries (asylum, ghost town, castle...) look like themselves on every board.
  Without the Terror pack, or without a card, they all drew the same graveyard; the firmware now carries
  a small copy of each, and the pack brings the full pictures.
- **Two Christmas sceneries:** *Christmas Eve*, with rockets bursting over the lit roofs and
  firecrackers going off on the cobbles, and *Christmas home*, a living room with a tree whose lights
  twinkle, a fireplace and snow outside the window.
- The installer has a new **Backgrounds** pack: all the painted backgrounds on their own (55 since 1.13.0). The Christmas
  pictures come in it; without it the sceneries show the firmware's small copies.

**Card transfers:** a command repeated by a slow transfer can no longer end up inside a file (it once wiped
the party's and the field guide's small pictures), and the installer now gives up on a silent board.

**Party and box:** long names (CORAL SNAKE, AFRICAN CIVET) go on two lines in wider cells instead
of running out of them, and the box's pictures no longer cover the text.

## Nine more games (1.11.0)

Ideas seen in other TamaPoke forks, each one redesigned and written from scratch for the round
screen (our own rules, drawing and code). The game lists now hold six games each.

| Game | Where | How it plays | Harder as you go |
|---|---|---|---|
| **Sled run** | Speed | Tilt, or drag, to steer the sled past rocks and pines | Faster slope, more obstacles, logs from 12 points |
| **Waterfall** | Defence | Hold to raise the focus, let go to drop it; stay in the green band | The band wanders faster and narrows. Leaves the pet cleaner |
| **Runner** | Strength | Run round a little planet and tap to jump | The planet turns faster; tall cacti from 8 points |
| **Peekaboo** | Fun | Tap the side of the tree the pet peeks from | Shorter peeks, over-the-top from 10 points, strangers you must not tap from 4 |
| **Rhythm** | Defence (since 1.14.0) | Listen to the pet's beat, then tap it back | Longer beats, a tighter timing window, and by ear (no spacing shown) from 20 points |
| **Keepy-up** | Strength | Tap the ball before it lands; it bounces off the round edge | Stronger gravity and a smaller ball |
| **Clean up** | Fun | Rub the mud off the pet before time runs out | More spots each round, sticky mud later. Leaves the pet cleaner |
| **Shield** | Defence | Turn the shield round the pet with a finger to block acorns | Faster acorns, more of them, quick ones, a narrower shield |
| **Gear shift** | Arcade | Shift up when the needle is in the green and beat the rival kart | The rival gets faster every race you win |

The weekly records keep the old games' scores when the save is from before 1.11.

## Games that get harder as you go (1.10.4)

- **Hide and seek** swaps faster every round (520 ms a swap down to 160 ms) and more times; a
  **4th bush** joins at 6 points and a **5th** at 14.
- **Balance** was rebuilt: the physics no longer depend on the frame rate (the berry used to cross the
  whole board in one frame), the wind starts as a breeze, grows with the score and is always weaker
  than a full tilt (an arrow shows it), and the tilt is measured from how the board sat when the game
  began, so a board on its stand stays level. **Catch** and the **tilt maze** use the same calibration.
- **Memory** deals 16 cards after the first board, with a shorter look; the **maze** starts at 5x5
  and grows by one for every maze solved, up to 9x9; **Flappy flight**'s gap narrows from 118 to 86 px;
  the **slide puzzle** is shuffled more each time; **bubbles** add a fifth colour after a clear board;
  **balloons** and **catch** bring more bombs and dangers; the **race** rival speeds up to a pace that
  can still be beaten.
- The terror sceneries flicker only their real lamps (the haunted house's windows, the asylum's door,
  the circus bulbs): elsewhere the bright spots were the moon, stairs and puddles, which flickered like
  interference.

## Every animal in its own place, regions to choose, and growing up by itself (1.10.0 to 1.10.3)

<p align="center"><img src="docs/habitats.png" alt="Animals on their own painted habitats: the savanna, the Amazon, a river bed, the polar ice, a bamboo forest, the paramo, a Scottish loch, a volcano, a Colombian street, a Mayan temple, a ghostly abbey, and the Regions page"></p>

- **A painted place for every creature.** 36 habitats painted with ComfyUI: the savanna, a rocky kopje,
  the Sahara, a red canyon, the jungle, the Amazon, a temperate forest, bamboo, high mountains, the
  Colombian paramo with its frailejones, the arctic snow, the polar ice, the open ocean, the deep sea,
  under a river, an African river, a lake, a wetland, the rocky coast, the sky among the clouds, the
  grassland, the Mongolian steppe, a cave, the ice age, a prehistoric land, a Mayan temple, a Greek
  temple, Egypt, a Norse fjord, a Japanese shrine, a volcano, the Colombian countryside, a Scottish loch,
  a Colombian city street, the Barranquilla carnival and the underworld. Each of the 412 creatures has
  its own (`tools/gen/habitats.py`): the lion lives in the savanna, the river dolphin under the river,
  the penguin on the ice. The Terror characters live in its ten painted sceneries.
- **Alive** (1.10.1, cleaned up in 1.10.2): seeds on the wind, birds, bubbles, snow, falling leaves,
  cherry petals, fireflies at night, embers, blowing sand, motes of light and carnival confetti drift
  over the still picture. (1.10.1 also shifted rows of the picture for wind and water; on the glass
  that tore the pixel art, so 1.10.2 keeps only the particles.) The terror sceneries' mist is now a
  soft translucent haze where it can be seen, and a dark place (terror, the deep sea, a cave) writes
  the time, the name and the mood in the light ink (only those: the lower panel and the white plates keep their dark ink, fixed in 1.10.3). The firmware draws them (`habfx.h`), so nothing more is
  read from the card; they stop when the battery saver turns the power down.

<p align="center"><img src="docs/habitats-alive.gif" alt="Six habitats moving: the savanna, under the river, the snow, a volcano, a Japanese shrine and the carnival"></p>

- **Default background:** the first row of the shop's and the bag's Scenery, free and chosen from the
  start. With it, every new animal arrives in its own place. Pick any other scenery to keep that one
  for every animal; pick Default background again to go back. At night the picture dims to the dark.
- **Regions** (Settings): switch each region on or off. Eggs, trips and visitors only come from the
  regions that are on, so you can play only with Africa, or only Legends and Terror. Switching all of
  them off is ignored. A region whose pack is not on the card shows dim.
- **No evolve button:** animals just grow up when their time comes.
- **The round screen's top row** (1.10.1) sits a little lower, inside the circle, so the time, the
  battery and its percentage all show; the **day streak** moved under the team button on the left,
  on a pill, where the corner used to hide it.
- **One a day, a new animal every day,** is now the game mode of a new game (Settings, Game mode).
  An existing save keeps the mode it had.
- **More voices:** Terror characters and legends that had kept the synthesised call now have
  their own.

## Real voices (1.9.1)

Pet an animal and it answers with **its own call**: the lion roars, the elephant trumpets, the hyena
giggles, the tree frog croaks, the macaw squawks, the Llorona sobs and the clown laughs.

- **186 are real recordings**, from Wikimedia Commons and iNaturalist, all under a free licence (public
  domain, CC0, CC BY or CC BY-SA); the extinct animals and the legends use a living relative's call,
  pitched deeper for a bigger beast. Who recorded each one is in [docs/voices-credits.md](docs/voices-credits.md).
- **177 were made with Stable Audio Open** in ComfyUI on our own computer, from a description of the sound:
  the spirits, Terror, and the animals with no free recording whose made call CLAP (a model
  that compares a sound with words) was sure about. Never anyone's real voice.
- **56 keep their synthesised call**, where neither a recording nor a made call sounded right, and the
  16 that make no sound (the giraffes, the scorpion, the fish, the chameleon, the pangolins and some
  lizards) answer with the heart chime.

The voices travel with the sprites, in both the SD and the HD packs (about 9 MB in all). A card
without them, or an older firmware, plays the synthesised calls as before.

## Battery percentage and One a day every 1, 2 or 3 days (1.9.0)

| | |
|:---:|:---:|
| <img src="docs/screens/hab_savanna.png" width="240"> | <img src="docs/screens/mode_page.png" width="240"> |
| The charge next to the battery icon | Settings, Game mode |

- **The battery as a number:** the home screen shows the charge next to the battery icon (for example
  87%), so you no longer open Settings to see it. When the row is tight it drops the % sign first, then
  the temperature's C, and last the number. On the watch the time stays centred and the battery sits to
  its right.
- **A steadier battery reading:** the percentage no longer comes from the power chip's own gauge, which
  jumped (100 to 26 on the charger). It is worked out from the battery voltage, cleaned of spikes and
  load dips, and moves slowly: at most a point every 15 seconds, and it only starts to fall after the
  voltage has stayed lower for a minute. While charging it never falls and shows 99 at most until the
  charge is done. It is kept across restarts. The serial command `BATLOG` prints a row a minute for the
  last 12 hours, and `python tools/battery_log.py file.txt` sums it up.
- **One a day every 1, 2 or 3 days:** Settings, Game mode now has one row, *Changes every*: Never
  (Classic), 1 day, 2 days or 3 days (tap to step through them). With 2 or 3 days the animal stays that
  long and levels up more slowly (so it ends
  at the same level). Since 1.12.1, with 2 days it grows up at 20:00 on day one and 12:00 on day two;
  with 3 days at 8:00 on days two and three, so it stays a cub the whole day it is born. It goes to the box at the 8:00 after its last day. Changing it starts a fresh
  cycle for the one at home; it never sends it away on the spot. The choice is part of **Save my pet**.
- **Terror, a new region**: see [Terror](#terror).
- **10 painted sceneries** with flickering lights, lightning and mist, in the shop once the Terror pack
  is on the card. The graveyard gets lightning at night too.
- **Eating with a bowl:** an animal painted in HD eats from its own bowl, which now stays put for the
  whole meal instead of blinking in and out, and the bitten berry is no longer drawn on top of it.
- **A restore that cannot be stored now says so:** on a board that ran other firmware first, that
  firmware's old settings can fill the save area. Restoring a save used to answer OK, store nothing and
  start a fresh egg. Now the board checks for room first and answers `IMPORT NOSPACE`, and the installer
  explains what to do (install with "Erase device" ticked, then restore again).
- The HD buttons in the installer are shorter (Africa 1, Africa 2...) so they sit side by side.

## One a day, a box for 1008 and a dedication (1.8.0 and 1.8.1)

| | |
|:---:|:---:|
| <img src="docs/screens/box.png" width="240"> | <img src="docs/screens/splash_dedication.png" width="240"> |
| The box: 168 pages | A dedication (1.8.1) |

- **One a day** (Settings, Game mode): a new animal hatches by itself every morning at 8:00. It grows
  up at 14:00 and again at 20:00 (tap it as usual; anything not tapped happens before it leaves) and
  levels up as the day goes. The next morning it goes to the box and the new one takes its place. Your
  team of six is not touched, nobody runs away, and if the board was off only one new animal comes. It
  needs the clock to be set. **Classic** is the game as before. The morning egg waits 10 minutes before
  it hatches by itself, so you can see it (three taps still open it at once).
- **A dedication for a gift (1.8.1):** step 5 of the installer sends a name and a message of up to three
  lines to the board. They show around the title for three seconds at every start, stay through updates
  and are part of **Save my pet**. Plain letters, numbers and punctuation only.
- **The box holds 1008**: `<` and `>` turn a page, `<<` and `>>` jump ten. It lives in the board's own
  flash, which an update does not erase, and **Save my pet** backs all of it up. A backup made on 1.8.0
  restores only on 1.8.0 or newer; older backups still restore, and an old box of 18 moves over by itself.

## The 2.06 watch and a screen timeout (1.7.0)

| | | |
|:---:|:---:|:---:|
| <img src="docs/watch/main_adult.png" width="200"> | <img src="docs/watch/care_page.png" width="200"> | <img src="docs/watch/region.png" width="200"> |
| The watch's main screen | Screen off after, standby clock | Four rows per page |

- **The 2.06 watch (experimental):** Tamanimals also builds for Waveshare's 410×502 watch board. The
  main screen spreads into the taller glass and the other screens keep their round layout. Pick
  "Watch (2.06")" in the installer. It comes from the TamaPoke fork's watch work and has not been run
  with Tamanimals on a real watch yet: see [the notes](docs/BOARD-2.06.md).
- **Screen off after:** 10 s to 2 min, or Never, on the Care page. The round board keeps its old timing
  unless you change it.
- **Standby clock** can be switched off, so the screen goes fully dark when plugged in.
- **Longer battery on the watch:** with the screen off the panel powers down and touch is read more slowly.

## The Stadium, the mine and an easier life (1.6.0)

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/stadium_race.png" width="240"> | <img src="docs/screens/mine.png" width="240"> | <img src="docs/screens/standby.png" width="240"> |
| The Stadium: 11 events | The mine: amber and fossils | Plugged in: a standby clock |
| <img src="docs/screens/care_page.png" width="240"> | <img src="docs/screens/stadium.png" width="240"> | <img src="docs/screens/map_more.png" width="240"> |
| Care pace and battery savers | Your best mark in each event | Where to find them |

- **The Stadium:** eleven events, from the 100 m to diving, decided by stats, training, talents and growth.
- **The mine:** tap the rock. Ten pieces of amber hold a fossil, and it hatches a prehistoric animal.
- **Swap** your companion with any team member; each keeps its age and growth stage.
- **Care pace:** Normal, Relaxed (the default) or Slow.
- **Longer battery:** a deeper sleep with the screen off that still counts steps, a battery saver, a truer
  percentage and a safe power-off.
- **Training fruits** from the garden, lighter steps counted, and one touch on the moon wakes your pet.

Updating an animal raised before 1.6.0: its needs now fall at the Relaxed pace; change it on the Care page.

## Eight languages

English, Spanish, French, German, Italian, Portuguese, Chinese and Korean.

| | | |
|:---:|:---:|:---:|
| <img src="docs/screens/card_growth.png" width="240"> | <img src="docs/screens/card_growth_zh.png" width="240"> | <img src="docs/screens/card_growth_ko.png" width="240"> |
| English | 中文 | 한국어 |

## Project status

- ✅ Runs on the board, installed from the web installer.
- ✅ The firmware compiles for the ESP32-S3 with the Arduino esp32 core.
- ✅ The headless test suite runs against the real firmware sources: see [tests](#tests).
- 🚧 [`future/`](future/README.md) holds planned features that are not part of the build yet.

## Building it yourself

You need [arduino-cli](https://arduino.github.io/arduino-cli/) with the `esp32:esp32` core and the
**GFX Library for Arduino**, **SensorLib** and **XPowersLib** libraries.

```bash
python tools/build_web.py
python tools/build_web.py --libs206 DIR   # DIR holds Waveshare's Arduino_DriveBus, for the watch
```

That compiles the firmware for the round board into `web/firmware/` and, when Arduino_DriveBus is
found, the 2.06 watch into `web/firmware/206/` (see [the watch notes](docs/BOARD-2.06.md)), writes the manifests and checks that the installer
cannot erase a save. To serve the installer locally, run `python -m http.server` in `web/` and open
`http://localhost:8000`.

## Regenerating the content

Every animal, sprite, stamp, avatar, background, tune and call is generated by code in
[`tools/gen/`](tools/gen), using only the Python standard library.

| Command | Makes |
|---|---|
| `python tools/gen/gen_dex.py` | `dex.h`, `moves.h`, `trainers.h` from `tools/gen/animals.json` and `tools/gen/legends.json` |
| `python tools/gen/gen_art.py` | `badges.h`, `avatars.h`, `backs.h`, `logo.h` and the starter art in `species.h` |
| `python tools/gen/gen_audio.py` | `music.h`, `cries.h` |
| `python tools/gen/gen_sprites.py` | `web/sprites-*.pak` for the microSD: cub, juvenile and adult art for every animal |
| `python tools/gen/gen_cjk.py` | `cjkfont.h`, the Chinese and Korean glyphs the text uses (downloads the font once) |
| `python tools/gen/make_docs.py` | The screens and GIFs on this page, captured from the real firmware (needs `g++`) |
| `python tools/gen/watch_shots.py` | Every screen in the 2.06 watch layout, as the full 410×502 glass, in `build/watch-shots/` |
| `python tools/gen/hd_poses.py` | The painted HD poses, with ComfyUI (needs the Fauna Pals paintings and a GPU) |
| `python tools/gen/hd_fauna.py` | `web/hd/sprites-hd-*.pak.gz`, the HD packs, from the paintings and poses |
| `python tools/gen/habitats.py` | `habitats.h` (where each creature lives) and the 36 painted habitats in `build/habitats/`, with ComfyUI |
| `python tools/gen/sound_prompts.py` | `tools/gen/sounds.json`, the words that describe each creature's call (null: silent) |
| `fetch_voices.py`, `gen_voices.py`, `rate_voices.py`, `merge_voices.py`, `fix_voices.py` | The voices in `build/voices/`: free recordings from Commons and iNaturalist, calls made with Stable Audio Open, all checked by CLAP; run with ComfyUI's Python, then `gen_voices.py --pack` |
| `python tools/gen/make_hd_docs.py` | `docs/sd-vs-hd.png` and `docs/hd-animals.gif` |
| `python tools/gen/preview.py sheet.png` | A contact sheet of the animals, to check the art by eye |

To add or change an animal, edit `animals.json` (or `legends.json`, where each legend also carries its
own look: colours, wings, extra heads, hats, flames and so on) and rerun these.

## Tests

The suites compile the real firmware against hardware stubs, so they need only `g++`:

```bash
python tools/emu/tests/run_headless.py
python tools/check_ip.py
```

`check_ip.py` fails if any term from another franchise appears in the code, in any language, or inside
the built firmware.

## Credits and license

Code is under the [MIT license](LICENSE). The HD paintings (`web/hd`, and `docs/hd-animals.gif`
and `docs/sd-vs-hd.png`) are not: they were made with AI image models, for personal, non-commercial
play only (see [web/hd/README.md](web/hd/README.md)). The engine grew out of open-source work by other people,
listed with everything else in [CREDITS.md](CREDITS.md).

Tamanimals is an independent project, not affiliated with or endorsed by any game company.
