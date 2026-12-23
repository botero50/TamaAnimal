// The encyclopedia: every creature has its page, every text fits its screen, and the book opens and closes.
#include "Arduino.h"
#include "Arduino_GFX_Library.h"
#include "Preferences.h"
#include "pet.h"
#include "i18n.h"
#include "dex.h"
#include "facts.h"
#include <cstdio>
#include <cstring>
uint32_t g_seed=4; FakeSerial Serial; FakeESP ESP; FakeWire Wire;
volatile int g_touchX=0,g_touchY=0; volatile bool g_touchDown=false;
void FakeESP::restart(){exit(0);}
int FakeSerial::available(){return 0;}
String FakeSerial::readStringUntil(char){return String("");}
void setup(); void render(); void onTap(int16_t,int16_t); void onSwipe(int); void onSwipeV(int);
extern Pet pet; extern int16_t encDex; extern uint8_t encPage; extern bool galleryOpen, stepsOpen; extern int16_t galleryDetail; void encOpenFor(int16_t);
void encList(char*,size_t,int,const uint8_t*,int); void encSize(int,char*,size_t); void encWeight(int,char*,size_t);
int encLines(const char *s, int maxW); void encFamily(int,char*,size_t); void encRelatives(int,char*,size_t);
static int bad=0;
static void ck(bool ok,const char*m){ if(!ok){printf("  FAIL %s\n",m);bad++;} else printf("  ok   %s\n",m); }
int main(){
  int miss=0, tall=0, odd=0, sheets=0, longest=0; char b[FACT_TEXT_MAX];
  setup();
  for(int id=1; id<=DEX_COUNT; id++){
    if(dexRetired(id)){ if(factText(id,FACT_EN,b,sizeof(b))) odd++; continue; }
    for(uint8_t p=0;p<(factSheet(id)?6:14);p++){
      size_t n=factText(id,p,b,sizeof(b)); if(n<3){ miss++; printf("no text %d/%d\n",id,p); }
      for(size_t i=0;i<n;i++) if((uint8_t)b[i]>=127 || (b[i]<32 && (b[i]<1||b[i]>8))) odd++;
      if(p>=2){ int l=encLines(b,322); if(l>longest) longest=l; if(l>8){ tall++; printf("%d lines: %d %s\n",l,id,b);} }
    }
    if(factSheet(id)) sheets++;
  }
  factText(1,FACT_FROM_EN,b,sizeof(b)); ck(!strcmp(b,"Panthera leo"),"the lion is Panthera leo");
  printf("  longest text: %d lines\n",longest);
  ck(!miss,"every creature has the texts of its six pages"); ck(!odd,"only letters the font has, and nothing for the retired numbers"); ck(!tall,"every text fits its page"); ck(sheets==325,"325 real animals have a sheet");
  setLang(LANG_EN); { char h[99]; encList(h,sizeof(h),S_ENC_HAB_1,factSheet(29)->hab,3); ck(!strcmp(h,"Desert"),"the fennec lives in the desert"); encList(h,sizeof(h),S_ENC_HAB_1,factSheet(207)->hab,3); ck(!strcmp(h,"Rainforest"),"the harpy in the rainforest"); encList(h,sizeof(h),S_ENC_HAB_1,factSheet(143)->hab,3); ck(!strcmp(h,"Caves, rocks, cold plains"),"the last ones of the list are in step too");
    encList(h,sizeof(h),S_ENC_FOOD_1,factSheet(147)->food,5); ck(!strcmp(h,"Leaves, bamboo"),"the panda eats bamboo"); }
  // the sheet, in every language: at most this many lines on a page
  int over=0;
  for(int l=0;l<LANG_COUNT;l++){ setLang((Lang)l);
    for(int id=1;id<=325;id++){ const FactSheet&f=*factSheet(id); uint8_t pl[9]; int k=0; for(int i=0;i<9;i++) if(f.place>>i&1) pl[k++]=i+1;
      char s[361]; int n=0; encList(s,sizeof(s),S_ENC_PL_0,pl,k); n+=encLines(s,350); encList(s,sizeof(s),S_ENC_HAB_1,f.hab,3); n+=encLines(s,360); encList(s,sizeof(s),S_ENC_FOOD_1,f.food,5); n+=encLines(s,350);
      if(136+3*35+n*24>424){ over++; printf("lang %d animal %d: %d lines\n",l,id,n); }
      if(!k||!f.hab[0]||!f.food[0]||!f.gHi||!f.mmHi){ over++; printf("empty %d\n",id);} } }
  ck(!over,"every sheet fits in the 8 languages");
  int fam=0; for(int l=0;l<LANG_COUNT;l++){ setLang((Lang)l);
    for(int i=S_ENC_YOUNG;i<=S_ENC_THINK;i++) if(encLines(T((StrId)i),350)!=1){ fam++; printf("lang %d heading %d\n",l,i);} 
    for(int id=1;id<=325;id++){ char s[361]; int n=1; encFamily(id,s,sizeof(s)); n+=encLines(s,350); encRelatives(id,s,sizeof(s)); n+=encLines(s,350); if(n>7){ fam++; printf("family %d lang %d: %d lines\n",id,l,n);} } }
  ck(!fam,"the family page fits too");
  { bool rel=true, sci=true; for(int id=1;id<=325;id++) for(int i=0;i<3;i++){ int o=factSheet(id)->rel[i]; if(!o) continue; if(o==id||o>325) rel=false; char x[99],y[99]; factText(id,0,x,99); factText(o,0,y,99); if(!strcmp(x,y)) sci=false; } ck(rel&&sci,"relatives are other animals, never the same species twice"); }
  setLang(LANG_EN); encFamily(1,b,sizeof(b)); ck(!strcmp(b,"Felidae (cats)"),b); ck(factSheet(8)->egg&&!factSheet(1)->egg&&!factSheet(68)->egg,"crocodiles hatch, lions and puff adders are born");
  setLang(LANG_ES); encSize(1,b,sizeof(b)); ck(!strcmp(b,"1,6 - 2,1 m"),b); encWeight(286,b,sizeof(b)); ck(!strcmp(b,"2 - 24 g"),b);
  setLang(LANG_EN); encWeight(5,b,sizeof(b)); ck(!strcmp(b,"2.7 - 6.9 t"),b);

  pet.setGameMode(0); pet.chooseStarter(1); pet.dbgHatchAs(1,false); pet.ceremony=0; while(pet.hasLearnOffer()) pet.declineLearn();
  render(); onTap(411,297); ck(encDex==1&&!stepsOpen,"the book opens on your own animal"); render();
  onSwipe(-1); ck(encPage==1,"a swipe turns the page"); render(); for(int i=2;i<6;i++){ onTap(400,240); render(); ck(encPage==i&&encDex==1,"a tap on the right: the next of your own animal"); } onTap(400,240); render(); ck(encPage==0,"six pages and round to the first"); onTap(60,240); ck(encPage==5,"a tap on the left goes back"); render();
  onTap(233,22); ck(!encDex,"the X closes it");
  onTap(424,226); ck(stepsOpen||!encDex,"the dial above is still its own button"); stepsOpen=false;
  galleryOpen=true; galleryDetail=1; onTap(372,336); ck(encDex==1&&galleryOpen,"the guide has the book too"); onSwipeV(1); ck(!encDex&&galleryOpen&&galleryDetail==1,"and closing it returns to the guide");
  galleryDetail=0; galleryOpen=false; encOpenFor(348); for(int i=0;i<6;i++){ render(); onTap(400,240);} ck(encPage==0&&encDex==348,"a legend has six pages too"); encDex=0; galleryOpen=true;
  galleryDetail=2; onTap(372,336); ck(!encDex,"an animal you have not met keeps its secret");
  printf(bad?"%d FAILED\n":"ALL PASSED\n",bad); return bad?1:0;
}
