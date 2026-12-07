#include "app/mlr_cw.h"
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { RATE = 16000, FRAME = 160, DIT = 10 };
static size_t emit(uint16_t* out, size_t pos, size_t samples, int tone, float* phase) {
  for (size_t i=0;i<samples;++i) {
    out[pos+i] = (uint16_t)(2048 + (tone ? 900.0f*sinf(*phase) : 0.0f));
    if (tone) { *phase += 6.28318530718f*700.0f/RATE; if (*phase > 6.28318530718f) *phase -= 6.28318530718f; }
  }
  return pos+samples;
}
static size_t mark(uint16_t* b,size_t p,unsigned units,float* phase) { return emit(b,p,units*DIT*FRAME,1,phase); }
static size_t gap(uint16_t* b,size_t p,unsigned units,float* phase) { return emit(b,p,units*DIT*FRAME,0,phase); }
int main(void) {
  uint16_t samples[16000]; float phase=0; size_t n=0;
  /* SOS: ... --- ... with standard intra-element, letter and trailing gaps. */
  for (int i=0;i<3;++i) { n=mark(samples,n,1,&phase); n=gap(samples,n,1,&phase); }
  n=gap(samples,n,2,&phase);
  for (int i=0;i<3;++i) { n=mark(samples,n,3,&phase); n=gap(samples,n,1,&phase); }
  n=gap(samples,n,2,&phase);
  for (int i=0;i<3;++i) { n=mark(samples,n,1,&phase); n=gap(samples,n,1,&phase); }
  n=gap(samples,n,8,&phase);
  mlr_cw_t decoder; mlr_cw_init(&decoder);
  char output[16]={0}; size_t used=0;
  for (size_t i=0;i<n;i+=256) {
    size_t count=n-i<256?n-i:256;
    used+=mlr_cw_process(&decoder,samples+i,count,output+used,sizeof output-used);
  }
  assert(used>=3);
  assert(memcmp(output,"SOS",3)==0);
  puts("CW 700-Hz Morse SOS decode test passed");
  return 0;
}
