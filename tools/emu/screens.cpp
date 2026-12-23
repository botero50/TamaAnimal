#include <cstdlib>
// Drives the real firmware through its main screens and writes each frame as raw RGB565
// (466x466), for the README. Built and run by tools/gen/make_docs.py; not part of the tests.
#include "Arduino.h"
#include "habitats.h"
#include "Arduino_GFX_Library.h"
#include "Preferences.h"
#include "pet.h"
#include "audio.h"
#include "party.h"
#include "save.h"
#include "i18n.h"
#include "pin_config.h"
#include "battle.h"
#include "animalquiz.h"
#include <cstdio>
#include <cstring>
#include <string>

uint32_t g_seed = 0x7A3A;
FakeSerial Serial;
FakeESP ESP;
FakeWire Wire;
volatile int g_touchX = 0, g_touchY = 0;
volatile bool g_touchDown = false;
void FakeESP::restart() { exit(0); }
int FakeSerial::available() { return 0; }
String FakeSerial::readStringUntil(char) { return String(""); }

void setup(); void render(); void ensureMon(); void emuSetMillis(uint32_t); void drawSplash(); void onTap(int16_t, int16_t);
void startTrainerBattle(uint8_t, bool); void startBattle(int16_t, uint8_t); void startFunPackGame(uint8_t);
extern Pet pet; extern Party party; extern TpCanvas *gfx;
extern bool battleOpen, mapOpen, galleryOpen, galleryPick, gymOpen, gymPick, partyOpen, menuOpen, shopOpen, cardOpen, fpOpen;
extern uint8_t rpickPage, cardPage, choiceKind, galleryRegion, gymRegion;
extern int16_t galleryDetail;
extern uint32_t choiceUntil;
extern bool galleryDirty;
extern Combatant btlYou, btlFoe;
extern int16_t monFor;
extern bool gStandbyOn, tourOpen, clockOpen; extern uint8_t mapPage, placeScene, settingsPage;
void openStadium(); void tourTap(int16_t, int16_t); void tourLeave();
static void tourPhaseReset() { tourLeave(); }
void emuSetSpriteDir(const char *);

static const char *gOut = ".";
static void shot(const char *name) {
  char p[512]; snprintf(p, sizeof p, "%s/%s.raw", gOut, name);
  FILE *f = fopen(p, "wb");
  if (!f) { printf("cannot write %s\n", p); return; }
#ifdef TP_LAYOUT_206
  // the watch: the whole 410x502 glass, bands included, as the firmware's flush sends it
  const uint16_t *g = gfx->glass();
  for (int y = 0; y < 502; y++) fwrite(g + (size_t)y * LCD_WIDTH + (LCD_WIDTH - 410) / 2, 2, 410, f);
#else
  fwrite(gfx->buffer(), 2, LCD_WIDTH * LCD_HEIGHT, f);
#endif
  fclose(f);
  printf("shot %s\n", name);
}
static void closeAll() {
  battleOpen = mapOpen = galleryOpen = galleryPick = gymOpen = gymPick = partyOpen = menuOpen = shopOpen = cardOpen = fpOpen = false;
  choiceKind = 0;
}
static void pump(int n) {
  // ensureMon() is what loop() runs each pass to load the pet sprite for its species and stage
  for (int i = 0; i < n; i++) { while (pet.hasLearnOffer()) pet.declineLearn(); ensureMon(); delay(60); render(); }
}
// the emulator clock follows real time and delay() does nothing, so jump it past an animation
static void skip(uint32_t ms) { emuSetMillis(millis() + ms); }
static void careFor(int level) {
  pet.ageMinutes = (uint32_t)(level - 1) * MINUTES_PER_LEVEL;
  pet.fullness = pet.joy = pet.energy = pet.hygiene = 70;
  pet.careMistakes = 0; pet.poops = 0; pet.sleeping = false;
  pet.medals = 0xFFFF;                    // nothing left to celebrate, so no banner over the pet
}

int main(int argc, char **argv) {
  if (argc > 1) gOut = argv[1];
  setup();
  pet.setGameMode(0);   // the tour shows the Classic rules (One a day is the default now)
  drawSplash(); shot("splash");
  { void dedSet(const char *, const char *); dedSet("MARIA", "Happy birthday!|Love, Dad"); drawSplash(); shot("splash_dedication"); dedSet("", ""); }
  pump(3); shot("region");
  onTap(233, 108 + 30);                   // Africa
  pump(3); shot("starter");
  pet.chooseStarter(1);
  pump(2);

  pet.dbgHatchAs(1, false);               // a lion cub
  careFor(10);
  pet.coins = 480;
  pet.wildBalls[0] = 3; pet.wildBalls[1] = 2; pet.wildBalls[2] = 1;
  pump(80); shot("main_cub");
  cardOpen = true; cardPage = 3; pump(2); shot("card_growth");
  closeAll();
  careFor(16); pump(3);
  pet.evolve(); pump(2); skip(EVOLVE_ANIM_MS + 500); pump(4); shot("main_juvenile");
  careFor(36); pet.evolve(); pump(2); skip(EVOLVE_ANIM_MS + 500); pump(4); shot("main_adult");
  cardOpen = true; cardPage = 0; pump(2); shot("card_profile");
  cardPage = 1; pump(2); shot("card_stats");
  cardPage = 2; pump(2); shot("card_moves");
  closeAll();

  // the moods: one need low at a time, and the face it wears
  struct { const char *name; uint8_t *need; } MOOD[] = {
    { "mood_hungry", &pet.fullness }, { "mood_dirty", &pet.hygiene }, { "mood_tired", &pet.energy }, { "mood_sad", &pet.joy },
  };
  for (auto &m : MOOD) { careFor(36); *m.need = 10; pump(6); shot(m.name); }
  careFor(36); pet.sickness = SICK_COLD; pump(6); shot("mood_sick");
  pet.sickness = SICK_NONE;
  careFor(36); pet.joy = 95; pet.fullness = pet.energy = pet.hygiene = 90; pump(6); shot("mood_happy");
  careFor(36);

  // the same moods on a board without a card (the art built into the firmware)
  emuSetSpriteDir("no_card_here"); monFor = -2;
  for (auto &m : MOOD) { careFor(36); *m.need = 10; pump(6); shot((std::string("nocard_") + (m.name + 5)).c_str()); }
  careFor(36); pet.sickness = SICK_COLD; pump(6); shot("nocard_sick");
  pet.sickness = SICK_NONE;
  careFor(36); pet.joy = 95; pet.fullness = pet.energy = pet.hygiene = 90; pump(6); shot("nocard_happy");
  emuSetSpriteDir(SPRITE_DIR); monFor = -2;
  careFor(36);

  memset(pet.dexReg, 0x6D, sizeof(pet.dexReg));   // a well-filled field guide
  galleryOpen = true; galleryPick = true; rpickPage = 0; pump(2); shot("guide_regions");
  galleryPick = false; galleryRegion = 0; galleryDirty = true; pump(4); shot("guide_africa");
  galleryRegion = 3; galleryDirty = true; pump(4); shot("guide_legends");
  galleryDetail = 329; galleryDirty = true; pump(4); shot("guide_legend_detail");
  galleryDetail = 0;
  closeAll();
  gymOpen = true; gymPick = true; rpickPage = 0; pump(2); shot("ranger_regions");
  gymPick = false; pump(2); shot("ranger_ladder");
  gymRegion = 3; pump(2); shot("ranger_legends");
  gymRegion = 0;
  closeAll();
  startTrainerBattle(0, false); pump(5); shot("battle_ranger");
  closeAll();
  startBattle(146, 30); pump(5); shot("battle_wild");
  // ailments show on the fighters
  btlYou.ailment = AIL_BURN; btlFoe.ailment = AIL_POISON; pump(3); shot("battle_burn_poison");
  btlYou.ailment = AIL_FREEZE; btlFoe.ailment = AIL_CONFUSE; pump(3); shot("battle_freeze_confuse");
  btlYou.ailment = AIL_SLEEP; btlFoe.ailment = AIL_PARA; pump(3); shot("battle_sleep_para");
  btlYou.ailment = btlFoe.ailment = AIL_NONE;
  closeAll();
  startBattle(342, 34); pump(5); shot("battle_legend");      // a wild eagle of San Agustin: the longest name
  closeAll();
  mapOpen = true; pump(2); shot("map");
  closeAll();
  shopOpen = true; pump(2); shot("shop");
  closeAll();
  menuOpen = true; pump(2); shot("menu");
  closeAll();
  static const char *GAME[4] = { "game_lookway", "game_highlow", "game_whois", "game_berrydrop" };
  for (uint8_t g = 0; g < 4; g++) { closeAll(); startFunPackGame(g); pump(6); shot(GAME[g]); }
  closeAll(); fpOpen = false;
  pump(4);
  // 1.6.0: the standby clock, the Stadium, the mine and the care page
  careFor(36); ensureMon();
  mapOpen = true; mapPage = 2; pump(2); shot("map_more"); closeAll();
  gStandbyOn = true; pump(2); shot("standby"); gStandbyOn = false;
  openStadium(); pump(2); shot("stadium");
  tourTap(233, 132); skip(4500); pump(2); shot("stadium_race"); tourOpen = false; tourPhaseReset();
  placeScene = 20; pump(2); shot("mine"); placeScene = 0;
  clockOpen = true; settingsPage = 6; pump(2); shot("care_page");
  setLang(LANG_ES); pump(2); shot("care_page_es"); setLang(LANG_EN);
  settingsPage = 7; pet.setGameMode(1); pet.setDailyCycle(2); pump(2); shot("mode_page"); pet.setDailyCycle(1); pet.setGameMode(0); clockOpen = false; settingsPage = 0;   // SET_MODE
  {   // the box: 1008 slots, a page row to turn one or ten pages
    extern bool boxOpen; extern uint8_t boxPage;
    for (int i = 0; i < 6; i++) { PartyMon m; m.dex = 1 + i * 7; m.level = 12 + i; party.box[60 + i] = m; }
    partyOpen = true; boxOpen = true; boxPage = 10; pump(2); shot("box");
    boxOpen = false; partyOpen = false; boxPage = 0;
    for (int i = 0; i < 6; i++) party.box[60 + i] = PartyMon();
  }
  setLang(LANG_ZH); cardOpen = true; cardPage = 3; pump(2); shot("card_growth_zh");
  setLang(LANG_KO); pump(2); shot("card_growth_ko");
  setLang(LANG_EN); closeAll();
  // 1.10.0: Settings > Regions and the Default background, each creature in its own place
  {
    extern AqQuestion aqNow; extern int16_t encDex; void animalQuizStart(); void encOpenFor(int16_t);
    clockOpen = true; settingsPage = 10; pump(2); shot("class_page"); clockOpen = false; settingsPage = 0;
    encOpenFor(pet.speciesId); pump(2); shot("encyclopedia"); extern uint8_t encPage;
    encPage = 3; pump(1); shot("encyclopedia_size"); encPage = 4; pump(1); shot("encyclopedia_young"); encDex = 0;
    startFunPackGame(MINI_ANIMAL); for (int t = 0; t < 200 && aqNow.kind != AQ_HEAVY; t++) animalQuizStart();
    pump(2); shot("animal_quiz"); fpOpen = false;
  }
  clockOpen = true; settingsPage = 8; setRegionOn(4, false); pump(2); shot("regions_page");
  setLang(LANG_ES); pump(2); shot("regions_page_es"); setLang(LANG_EN); setRegionOn(4, true); clockOpen = false; settingsPage = 0;
  {
    static const int16_t HAB[] = { 1, 236, 202, 323, 147, 208, 367, 376, 332, 342, 207, 410 };
    static const char *const NAME[] = { "hab_savanna", "hab_freshwater", "hab_amazon", "hab_polar", "hab_bamboo", "hab_paramo",
                                         "hab_loch", "hab_volcano", "hab_city", "hab_temple", "hab_amazon2", "hab_terror" };
    pet.sceneryPick = -1; pet.streak = 26;   // the streak badge sits under the team button
    for (int i = 0; i < 12; i++) {
      pet.dbgHatchAs(HAB[i], false); pet.growth = GROW_ADULT; careFor(36); ensureMon(); pump(8);
      skip(12000); pump(2); pet.newMedal = 0; pet.lastSeenEpoch = (pet.lastSeenEpoch / 86400) * 86400 + 13 * 3600; pump(2); shot(NAME[i]);   // by day, no banner
    }
    // 1.10.1: the habitats move. Eight frames each, a fifth of a second apart, for docs/habitats-alive.gif
    static const int16_t FXD[] = { 1, 236, 368, 376, 382, 344 };
    static const char *const FXN[] = { "savanna", "river", "snow", "volcano", "japan", "carnival" };
    char nm[32];
    for (int i = 0; i < 6; i++) {
      pet.dbgHatchAs(FXD[i], false); pet.growth = GROW_ADULT; careFor(36); ensureMon(); pump(8);
      skip(12000); pump(2); pet.newMedal = 0; pet.lastSeenEpoch = (pet.lastSeenEpoch / 86400) * 86400 + 13 * 3600;
      emuSetMillis((millis() / 15000 + 1) * 15000 + 2500);   // the birds are crossing
      for (int f = 0; f < 8; f++) { pump(1); snprintf(nm, sizeof(nm), "fx_%s_%d", FXN[i], f); shot(nm); skip(200); }
    }
    // GAMES=1: the minigames at their harder levels, for a review by eye
    if (getenv("GAMES")) {
      extern uint16_t fpScore; extern uint8_t fpPhase, fpBushN, memRows, mzN, bbColours; extern bool fpGood; extern uint32_t fpPhaseUntil;
      extern uint8_t memState[]; void memDeal(); void mzBuild(); void bbFill();
      for (int lvl = 0; lvl < 3; lvl++) {          // hide and seek: 3, 4 and 5 bushes, mid-shuffle and showing
        closeAll(); startFunPackGame(MINI_HIDE); pump(2);
        fpScore = lvl == 0 ? 0 : lvl == 1 ? 7 : 15; fpPhase = 2; fpGood = true; fpPhaseUntil = millis(); pump(2);
        snprintf(nm, sizeof(nm), "gm_hide_%d_show", lvl); shot(nm);
        skip(1200); pump(1); skip(90); pump(1); snprintf(nm, sizeof(nm), "gm_hide_%d_swap", lvl); shot(nm);
      }
      closeAll(); startFunPackGame(MINI_MEMORY); pump(2); memRows = 4; memDeal(); memState[0] = memState[5] = 1; pump(2); shot("gm_memory16");
      closeAll(); startFunPackGame(MINI_MAZE); pump(2); mzN = 9; mzBuild(); pump(2); shot("gm_maze9");
      closeAll(); startFunPackGame(MINI_BUBBLES); pump(2); bbColours = 5; bbFill(); pump(2); shot("gm_bubbles5");
      closeAll(); startFunPackGame(MINI_FLAPPY); pump(2); fpScore = 16; skip(6000); pump(2); shot("gm_flappy16");
      closeAll(); startFunPackGame(MINI_BALANCE); pump(2); fpScore = 40;
      for (int f = 0; f < 4; f++) { skip(1500); pump(1); snprintf(nm, sizeof(nm), "gm_balance_%d", f); shot(nm); }
      // 1.11.0: the nine new games, early and late
      static const uint8_t NEWG[9] = { MINI_SLED, MINI_FALLS, MINI_RUNNER, MINI_PEEK, MINI_SONG, MINI_KEEPY, MINI_CLEAN, MINI_SHIELD, MINI_GEARS };
      static const char *const NEWN[9] = { "sled", "falls", "runner", "peek", "song", "keepy", "clean", "shield", "gears" };
      for (int i = 0; i < 9; i++) for (int lvl = 0; lvl < 2; lvl++) {
        closeAll(); startFunPackGame(NEWG[i]); pump(2);
        fpScore = lvl ? 24 : 0;
        for (int f = 0; f < 3; f++) { skip(700); pump(1); snprintf(nm, sizeof(nm), "gm_%s_%d_%d", NEWN[i], lvl, f); shot(nm); }
      }
      closeAll(); fpOpen = false; pump(2);
    }
    // FXALL=1: every habitat and every painted terror scenery, by day and by night, for a review by eye
    if (getenv("FXALL")) {
      for (int k = 0; k < HABITAT_FIRST + HABITAT_COUNT; k++) {
        int16_t who = 0;
        for (int d = 1; d <= DEX_COUNT && !who; d++) if (HABITAT_OF[d] == k) who = d;
        if (!who) continue;
        for (int night = 0; night < 2; night++) {
          pet.dbgHatchAs(who, false); pet.growth = GROW_ADULT; careFor(36); ensureMon(); pump(8);
          skip(12000); pump(2); pet.newMedal = 0;
          pet.lastSeenEpoch = (pet.lastSeenEpoch / 86400) * 86400 + (night ? 23 : 13) * 3600; pump(2);
          emuSetMillis((millis() / 15000 + 1) * 15000 + 2500);
          for (int f = 0; f < 6; f++) { pump(1); snprintf(nm, sizeof(nm), "all_%02d_%d_%d", k, night, f); shot(nm); skip(300); }
        }
      }
    }
  }
  return 0;
}
