// For a classroom: the animal quiz has one right answer, and class mode
// hides TERROR, is silent, and keeps the settings and "let go" behind the teacher's code.
#include "Arduino.h"
#include "Arduino_GFX_Library.h"
#include "Preferences.h"
#include "pet.h"
#include "i18n.h"
#include "dex.h"
#include "desk.h"
#include "animalquiz.h"
#include <cstdio>
#include <cstring>
#include <set>
uint32_t g_seed=4; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX=0,g_touchY=0; volatile bool g_touchDown=false;
void FakeESP::restart(){exit(0);}
int FakeSerial::available(){return 0;}
String FakeSerial::readStringUntil(char){return String("");}
void setup(); void render(); void onTap(int16_t,int16_t); void onSwipe(int); void openClock(); void classSet(uint16_t);
void startFunPackGame(uint8_t); uint8_t rpickRegions(uint8_t); bool scenerySafe(uint8_t); int encLines(const char*,int);
extern Pet pet; extern uint8_t settingsPage, classPad, fpGame, aqN; extern int8_t aqPicked; extern uint32_t aqNextAt; extern AqQuestion aqNow;
extern bool clockOpen, fpOpen; extern uint16_t gClassCode, fpScore; extern uint32_t confirmUntil;
static int bad=0;
static void ck(bool ok,const char*m){ if(!ok){printf("  FAIL %s\n",m);bad++;} else printf("  ok   %s\n",m); }
static void key(char c){ const char *K="123456789<0"; int k=(int)(strchr(K,c)-K); onTap(233-128+(k%3)*88+40,136+(k/3)*52+23); }
static void type4(const char*s){ for(;*s;s++) key(*s); }
#define OKBTN onTap(233,382)
#define ROW onTap(233,150)
int main(){
  // the questions
  auto rnd=[](int n){return (int)(random(n));}; auto all=[](int16_t){return true;};
  int made[AQ_KINDS]={0}, wrong=0; std::set<int> who; int rights[3]={0};
  for(int k=0;k<AQ_KINDS;k++) for(int i=0;i<4000;i++){ AqQuestion q; if(!aqMake((uint8_t)k,all,rnd,q)) continue; made[k]++; who.insert(q.animal); rights[q.right]++;
    const FactSheet&f=*factSheet(q.animal); if(q.opt[0]==q.opt[1]||q.opt[1]==q.opt[2]||q.opt[0]==q.opt[2]) wrong++;
    for(int o=0;o<3;o++){ const bool r=o==q.right; const int v=q.opt[o];
      if(k==AQ_NAME && (v==q.animal)!=r) wrong++;
      if(k==AQ_PLACE && (bool)(f.place>>v&1)!=r) wrong++;
      if(k==AQ_FOOD){ bool eats=false; for(int j=0;j<5;j++) if(f.food[j]==v) eats=true; if(eats!=r) wrong++; }
      if(k==AQ_HEAVY && !r && factSheet(v)->gHi*2>=f.gLo) wrong++;
      if(k==AQ_DANGER && (factSheet(v)->status==3||factSheet(v)->status==4)!=r) wrong++; } }
  printf("  made %d %d %d %d %d, %d animals\n",made[0],made[1],made[2],made[3],made[4],(int)who.size());
  bool every=true; for(int k=0;k<AQ_KINDS;k++) if(made[k]<3990) every=false;
  ck(every,"every kind of question can be made"); ck(!wrong,"each has exactly one right answer"); ck(who.size()>320,"about nearly every animal");
  ck(rights[0]>5000&&rights[1]>5000&&rights[2]>5000,"the right one is not always in the same place");
  { AqQuestion q; ck(!aqMake(AQ_NAME,[](int16_t c){return c<3;},rnd,q),"with two animals there is no question"); }
  int n[7]={0}; for(int m=0;m<600;m++) n[deskFact(m)]++; ck(n[0]==480&&n[1]==20&&n[6]==20,"on the desk: one minute in five, the six pages in turn");

  setup(); pet.setGameMode(0); pet.chooseStarter(1); pet.dbgHatchAs(1,false); pet.ceremony=0; while(pet.hasLearnOffer()) pet.declineLearn(); render();
  int tall=0; for(int l=0;l<LANG_COUNT;l++){ setLang((Lang)l); for(int s=S_AQ_NAME;s<=S_AQ_DANGER;s++) if(encLines(T((StrId)s),356)>(s<S_AQ_HEAVY?1:2)){tall++;printf("lang %d: %s\n",l,T((StrId)s));} } ck(!tall,"the questions fit in the 8 languages"); setLang(LANG_ES);
  // a whole round, all right
  gRegionArt=0xFFFF; startFunPackGame(MINI_ANIMAL); ck(fpOpen&&fpGame==MINI_ANIMAL,"the quiz opens"); pet.joy=40;
  for(int i=0;i<AQ_QUESTIONS;i++){ render(); const int r=aqNow.right; const bool cards=aqNow.kind==AQ_HEAVY||aqNow.kind==AQ_DANGER;
    if(cards) onTap(233-176+r*120+56,260); else onTap(233,246+r*48+20); if(aqPicked!=r) printf("  no hit %d\n",i); aqNextAt=millis(); render(); }
  ck(pet.miniHi[MINI_ANIMAL]==10,"ten right answers, a record of ten"); ck(pet.joy>40,"and the joy ring goes up"); fpOpen=false;
  // class mode
  openClock(); settingsPage=10; render(); ROW; ck(classPad==1,"the switch asks for a new code"); render(); type4("48"); OKBTN; ck(!gClassMode&&!classPad,"two digits are no code");
  ROW; type4("4823"); key('<'); key('1'); render(); OKBTN; ck(gClassMode&&gClassCode==4822,"four digits lock it");
  gRegionArt=0xFFFF; ck(regionAvailable(0)&&regionAvailable(3)&&!regionAvailable(REGION_TERROR),"no horror"); ck(!strcmp(REGIONS[REGION_TERROR].name,"TERROR"),"that is the region");
  { int odd=0; for(int i=0;i<300;i++){ Pet e; e.dbgHatchAs(1,false); int d=e.eggRoll(REGION_ALL,(uint8_t)(1+i%3)); if(d>=386) odd++; } ck(!odd,"no egg brings one"); }
  ck(rpickRegions(0)==4&&rpickRegions(1)==4&&rpickRegions(2)==4,"the guide and the gyms list four regions");
  { Pet g; g.region=REGION_TERROR; ck(g.gymChallengeRegion()==0,"and no ranger of Terror waits"); for(int r=0;r<4;r++) for(int i=0;i<13;i++) g.winBadge(r,i,false); ck(g.gymChallengeRegion()==0xFF,"not even after all the others"); gClassMode=false; ck(g.gymChallengeRegion()==REGION_TERROR,"they come back outside class"); gClassMode=true; } ck(!scenerySafe(8)&&!scenerySafe(17)&&!scenerySafe(6)&&scenerySafe(18)&&scenerySafe(19)&&scenerySafe(0)&&scenerySafe(255),"Christmas stays in the shop, the haunted house does not");
  clockOpen=false; openClock(); ck(settingsPage==10,"the settings open on the class page"); onSwipe(-1); ck(settingsPage==10,"and no swipe leaves it"); render();
  ROW; ck(classPad==2,"to leave it asks"); type4("1111"); OKBTN; ck(gClassMode,"a wrong code does nothing"); render(); type4("4821"); OKBTN; ck(!gClassMode&&regionAvailable(REGION_TERROR),"the right one opens it"); onSwipe(-1); ck(settingsPage==11,"and the pages turn again"); clockOpen=false;
  { classSet(1); Preferences p; p.begin("tamanimals",true); ck(p.getUShort("cls",0)==1,"0000 is a code too, and it is saved"); p.end(); classSet(0); }
  gRegionArt=(1u<<REGION_TERROR)|(1u<<REGION_ALL); gClassMode=true; ck(regionAvailable(REGION_TERROR),"a card with only that pack still plays"); gClassMode=false;
  printf(bad?"%d FAILED\n":"ALL PASSED\n",bad); return bad?1:0;
}
