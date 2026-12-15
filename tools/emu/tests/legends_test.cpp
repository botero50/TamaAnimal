// The Legends region (1.3.0): 60 myths and legends, the Spirit type, and a save written
// before the region existed, whose WORLD index now belongs to LEGENDS.
#include "Arduino.h"
#include "Preferences.h"
#include "pet.h"
#include "noart.h"
#include "party.h"
#include "moves.h"
#include "types.h"
#include "cries.h"
#include "badges.h"
#include <cstdio>
#include <cstring>
uint32_t g_seed = 29; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX = 0, g_touchY = 0; volatile bool g_touchDown = false; bool wasPressed = false;
static uint32_t g_ms = 0;
uint32_t millis() { return g_ms; } void FakeESP::restart() { exit(0); }
int FakeSerial::available() { return 0; } String FakeSerial::readStringUntil(char) { return String(""); }
void sfxPlay(uint8_t) {}
static int bad = 0;
static void ck(bool ok, const char *w) { printf("%s  %s\n", ok ? "PASS" : "FAIL", w); if (!ok) bad++; }

int main() {
  // the region itself
  const uint8_t LG = 3;
  ck(DEX_COUNT == 435 && DEX_LIVE == 423, "the field guide holds the 325 animals, the 60 legends, the 11 memes and the 27 of Terror");
  ck(!strcmp(REGIONS[LG].name, "LEGENDS") && REGIONS[LG].lo == 326 && REGIONS[LG].hi == 385, "region 3 is LEGENDS, 326-385");
  ck(REGION_ALL == REGION_COUNT - 1 && !strcmp(REGIONS[REGION_ALL].name, "WORLD") && REGIONS[REGION_ALL].hi == DEX_COUNT,
     "WORLD is still the last region and spans everything");
  ck(!strcmp(TRAINER_SETS[LG].region, "LEGENDS"), "the Legends rangers have their ladder");
  // and the Memes region after it (1.4.0)
  ck(!strcmp(REGIONS[4].name, "MEMES") && REGIONS[4].lo == 386 && REGIONS[4].hi == 396 && GYM_REGIONS == 6 &&
     !strcmp(TRAINER_SETS[4].region, "MEMES"), "region 4 is MEMES, 386-396, with its own rangers");
  bool memesOk = true;
  for (int d = 386; d <= 396; d++) if (learnCount(d) < 4 || CRY_MON[d - 1].base >= CRY_BASES) memesOk = false;
  ck(memesOk, "every meme has moves and a call");
  // 397-408 were retired in 1.12.0: they hold their numbers and nothing else
  {
    bool quiet = true, teams = true;
    for (int d = 1; d <= DEX_COUNT; d++) {
      const bool gone = d >= 397 && d <= 408;
      if (dexRetired(d) != gone || speciesHasArt(d) == gone || regionAvailable(regionOfDex(d)) == gone) quiet = false;
      if (dexRetired(dexFix(d)) || (!gone && dexFix(d) != d)) quiet = false;
    }
    ck(quiet, "the retired numbers are out of every pool, and each becomes one that exists");
    for (int t = 0; t < TRAINER_COUNT; t++)
      for (int m = 0; m < TRAINER_SETS[4].list[t].count; m++) {
        const int d = TRAINER_SETS[4].list[t].team[m].dex;
        if (d < 386 || d > 396) teams = false;
      }
    ck(teams, "no ranger fields one");
    Pet p; p.begin(); p.dbgHatchAs(1, false);
    bool eggs = true;
    for (int i = 0; i < 3000; i++) if (dexRetired(p.eggRoll(REGION_ALL, (uint8_t)(1 + i % 3)))) eggs = false;
    ck(eggs, "and no egg holds one");
  }
  // a save from 1.11: the field guide forgets who used to hold the numbers, once
  {
    Pet p; p.begin(); p.dbgHatchAs(1, false); p.renameTrainer("ANA");
    for (int d : { 389, 390, 392, 396, 402, 405, 429 }) p.dexReg[(d - 1) >> 3] |= 1 << ((d - 1) & 7);
    p.renameTrainer("EVA");
    Preferences raw; raw.begin("tamanimals", false);
    raw.remove("mem2"); raw.putShort("dexn", 405); raw.end();
    Pet q; q.begin();
    ck(q.speciesId == 390 && q.growth == p.growth && q.ageMinutes == p.ageMinutes && q.bond == p.bond, "a retired singer being raised becomes Ingles Pop and keeps its life");
    ck(q.isRegistered(390) && q.registeredCount() == 5, "and the field guide has met it");
    ck(q.isRegistered(1) && q.isRegistered(389) && q.isRegistered(396) && q.isRegistered(429) &&
       !q.isRegistered(392) && !q.isRegistered(402) && !q.isRegistered(405), "the field guide keeps the rest and forgets the old memes");
    q.dexReg[(392 - 1) >> 3] |= 1 << ((392 - 1) & 7);
    q.renameTrainer("ANA");
    Pet r; r.begin();
    ck(r.isRegistered(392), "and it only does it once: a new meme raised later stays");
    { Preferences w; w.begin("tamanimals", false); w.putShort("dexn", 402); w.end(); Pet s; s.begin(); ck(s.speciesId == 396, "La del Eh Eh Eh follows her new number"); }
    p.factoryReset();
  }
  // and Terror after them (1.9.0)
  ck(!strcmp(REGIONS[5].name, "TERROR") && REGIONS[5].lo == 409 && REGIONS[5].hi == 435 &&
     !strcmp(TRAINER_SETS[5].region, "TERROR") && BADGE_REGIONS == GYM_REGIONS, "region 5 is TERROR, 409-435, with its rangers and stamps");
  bool terrorOk = true;
  for (int d = 409; d <= 435; d++) if (learnCount(d) < 4 || CRY_MON[d - 1].base >= CRY_BASES) terrorOk = false;
  ck(terrorOk, "every Terror character has moves and a call");
  bool startersIn = true;
  for (int i = 0; i < REGIONS[LG].starterCount; i++)
    if (REGIONS[LG].starters[i] < 326 || REGIONS[LG].starters[i] > 385 || DEX_TBL[REGIONS[LG].starters[i]].rarity != R_COMUN) startersIn = false;
  ck(startersIn, "its starters are common legends of the region");
  bool teamsIn = true;
  for (int t = 0; t < TRAINER_COUNT; t++)
    for (int m = 0; m < TRAINER_SETS[LG].list[t].count; m++)
      if (TRAINER_SETS[LG].list[t].team[m].dex < 326) teamsIn = false;
  ck(teamsIn, "every Legends ranger fields legends only");

  // the Spirit type
  ck(!strcmp(typeName(PT_SPIRIT), "SPIRIT") && TYPE_COUNT == 14, "SPIRIT is the 14th type, with a name");
  ck(typeEffPct(PT_PACK, PT_SPIRIT, T_NONE) == 200 && typeEffPct(PT_INTELLIGENCE, PT_SPIRIT, T_NONE) == 200,
     "a pack and a clever mind beat a spirit");
  ck(typeEffPct(PT_STRENGTH, PT_SPIRIT, T_NONE) == 50 && typeEffPct(PT_SPEED, PT_SPIRIT, T_NONE) == 50,
     "brute force and speed pass through it");
  ck(typeEffPct(PT_SPIRIT, PT_SOUND, T_NONE) == 200 && typeEffPct(PT_SPIRIT, PT_ARMOR, T_NONE) == 50,
     "a spirit beats Sound and is resisted by Armor");
  int spirits = 0;
  bool learnsOwn = true, movesOk = true, calls = true;
  for (int d = 326; d <= 385; d++) {
    if (DEX_TBL[d].type1 == PT_SPIRIT || DEX_TBL[d].type2 == PT_SPIRIT) {
      spirits++;
      bool has = false;
      for (int i = 0; i < learnCount(d); i++) if (MOVE_TBL[learnMove(d, i)].type == PT_SPIRIT) has = true;
      if (!has) learnsOwn = false;
    }
    if (learnCount(d) < 4) movesOk = false;
    for (int i = 0; i < learnCount(d); i++) if (learnMove(d, i) >= MOVE_COUNT || learnMove(d, i) == MV_NONE) movesOk = false;
    if (CRY_MON[d - 1].base >= CRY_BASES) calls = false;
  }
  ck(spirits >= 12, "the ghosts and spirits of the legends are Spirit type");
  ck(learnsOwn, "and every one of them learns a Spirit move");
  ck(movesOk, "every legend learns at least four real moves");
  ck(calls, "every legend has a call");
  int leg = 0, rare = 0, com = 0;
  for (int d = 326; d <= 385; d++) { uint8_t r = DEX_TBL[d].rarity; if (r == R_LEGENDARIO) leg++; else if (r == R_RARO) rare++; else com++; }
  ck(com >= 25 && leg <= 15, "the region is mostly common legends, like the others");

  // eggs from the region, once its pack is on the card
  {
    Pet p; p.begin(); p.dbgHatchAs(1, false);
    bool inRegion = true;
    for (int i = 0; i < 300; i++) { int16_t e = p.eggRoll(LG, R_COMUN); if (e < 326 || e > 385) inRegion = false; }
    ck(inRegion, "a Legends egg holds a legend");
  }

  // a save from before the region: WORLD was index 3, which is LEGENDS now
  {
    Pet p; p.begin(); p.dbgHatchAs(1, false); p.setRegion(1); p.renameTrainer("ANA");   // save() runs
    Preferences raw; raw.begin("tamanimals", false);
    ck(raw.getUChar("rlay", 0) == REGION_ALL, "a new save records where WORLD sits");
    raw.putUChar("reg", 3);                       // the old build's WORLD
    raw.remove("rlay");
    int16_t old[4] = { 0, 0, 0, 201 };            // and the egg it remembered for WORLD
    raw.putBytes("eggR", old, sizeof(old));
    raw.end();
    Pet q; q.begin();
    ck(q.region == REGION_ALL, "an old save's WORLD loads as WORLD, not as LEGENDS");
    ck(q.eggByRegion[REGION_ALL] == 201 && q.eggByRegion[LG] == 0, "and its remembered egg moves with it");
  }
  // a save from 1.3.x: WORLD was index 4, which is MEMES now
  {
    Pet p; p.begin(); p.dbgHatchAs(1, false); p.setRegion(1); p.renameTrainer("ANA");
    Preferences raw; raw.begin("tamanimals", false);
    raw.putUChar("reg", 4);
    raw.putUChar("rlay", 4);
    int16_t old[5] = { 0, 0, 0, 0, 202 };
    raw.putBytes("eggR", old, sizeof(old));
    raw.end();
    Pet q; q.begin();
    ck(q.region == REGION_ALL && q.eggByRegion[REGION_ALL] == 202 && q.eggByRegion[4] == 0,
       "a 1.3 save's WORLD loads as WORLD, not as MEMES, its egg with it");
  }
  // a save from 1.4 to 1.8: WORLD was index 5, which is TERROR now
  {
    Pet p; p.begin(); p.dbgHatchAs(1, false); p.setRegion(1); p.renameTrainer("ANA");
    Preferences raw; raw.begin("tamanimals", false);
    raw.putUChar("reg", 5);
    raw.putUChar("rlay", 5);
    int16_t old[6] = { 0, 0, 0, 0, 390, 203 };
    raw.putBytes("eggR", old, sizeof(old));
    raw.end();
    Pet q; q.begin();
    ck(q.region == REGION_ALL && q.eggByRegion[REGION_ALL] == 203 && q.eggByRegion[5] == 0 && q.eggByRegion[4] == 390,
       "a 1.8 save's WORLD loads as WORLD, not as TERROR, and its Memes egg stays");
  }
  {
    Pet p; p.begin(); p.dbgHatchAs(1, false); p.setRegion(LG); p.renameTrainer("ANA");
    Pet q; q.begin();
    ck(q.region == LG, "a new save that chose LEGENDS keeps LEGENDS");
  }
  {
    Pet p; p.begin(); p.dbgHatchAs(1, false); p.setRegion(1); p.renameTrainer("ANA");
    Preferences raw; raw.begin("tamanimals", false);
    raw.remove("rlay"); raw.end();
    Pet q; q.begin();
    ck(q.region == 1, "an old save in a real region keeps its region");
  }

  if (bad) { printf("FAILURES: %d\n", bad); return 1; }
  printf("legends test passed\n");
  return 0;
}
