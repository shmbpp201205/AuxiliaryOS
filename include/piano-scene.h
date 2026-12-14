/* SPDX-License-Identifier: LGPL-3.0-or-later */
#ifndef PIANO_SCENE_H
#define PIANO_SCENE_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#include "piano-stage.h"

/* Coordinates are in sixteenths of a design pixel. No floating point or
 * font parser is needed while the kernel is still using its early heap. */
typedef struct {uint16_t x1,y1,x2,y2;int8_t direction;} piano_edge;
typedef struct {const piano_edge*edges;unsigned count,left,right,top,bottom;} piano_path;
#include "piano-vectors.inc"

typedef struct {int width,height,scale;} piano_view;
static inline piano_view piano_viewport(int width,int height){
	int fit=height*3200/2136;
	return (piano_view){width,height,width<fit?width:fit};
}

typedef enum {PIANO_WHITE,PIANO_INK,PIANO_SILVER,PIANO_WING,PIANO_STRIPES,PIANO_BLUE} piano_paint;

static inline void piano_span(uint32_t*row,piano_view v,int a,int b,int y,piano_paint paint){
	/* Four subrows, 16 horizontal coverage units each. */
	if(a<0)a=0;
	if(b>v.width*16)b=v.width*16;
	for(int x=a/16;x*16<b;x++){
		int start=x*16>a?x*16:a,end=(x+1)*16<b?(x+1)*16:b;
		int gray=255;
		if(paint==PIANO_WING||paint==PIANO_STRIPES){
			int dx=1600+(2*x+1-v.width)*1600/v.scale;
			if(paint==PIANO_STRIPES){
				int line=(dx+y)%22;
				gray=line<2?20:line==2?10:0;
			}else if(dx<515)gray=dx<240?0:(dx-240)*171/275;
			else{
				int dy=y<1068?1068-y:y-1068;
				gray=dy>355?255:171+dy*84/355;
			}
		}else if(paint==PIANO_SILVER)gray=204;
		int delta=(gray*(end-start)+32)/64;
		int value=(int)(row[x]&255)+(paint==PIANO_INK||paint==PIANO_STRIPES?-delta:delta);
		if(value>255)value=255;
		if(value<0)value=0;
		uint32_t rgb=paint==PIANO_BLUE?(uint32_t)value*0x99/255*256+value:(uint32_t)value*0x010101;
		row[x]=0xff000000U|rgb;
		if(paint==PIANO_WING)row[v.width-1-x]=row[x];
	}
}

static inline int piano_x(piano_view v,int x16){
	return v.width*8+(x16-1600*16)*v.scale/3200;
}

static inline void piano_scan_shift(uint32_t*row,piano_view v,const piano_path*path,int y16,piano_paint paint,int shift16){
	if(y16<(int)path->top||y16>=(int)path->bottom)return;
	int hits[192];
	int8_t signs[192];
	unsigned n=0;
	for(unsigned i=0;i<path->count;i++){
		const piano_edge*e=path->edges+i;
		if(e->y1>y16)break;
		if(y16>=e->y2)continue;
		int crossing=e->x1+((int)e->x2-e->x1)*(y16-e->y1)/(e->y2-e->y1);
		if(n==sizeof(hits)/sizeof(hits[0]))return;
		unsigned j=n++;
		while(j&&hits[j-1]>crossing){hits[j]=hits[j-1];signs[j]=signs[j-1];j--;}
		hits[j]=crossing;
		signs[j]=e->direction;
	}
	/* Fonts can overlap strokes inside one glyph. Cut-outs in the badge
	 * and the progress bar instead have even/odd fill. */
	bool evenOdd=path==&path_hatch||path==&path_outline||path==&path_wordmark;
	int winding=0,left=0;
	for(unsigned i=0;i<n;i++){
		if(!winding)left=hits[i];
		winding=evenOdd?!winding:winding+signs[i];
		if(!winding)piano_span(row,v,piano_x(v,left+shift16),piano_x(v,hits[i]+shift16),y16/16,paint);
	}
}

static inline void piano_scan(uint32_t*row,piano_view v,const piano_path*path,int y16,piano_paint paint){
	piano_scan_shift(row,v,path,y16,paint,0);
}

static inline void piano_progress_row(uint32_t*row,piano_view v,int sy,unsigned progress){
	int dist=sy-1670*16-8;
	int bevel=(dist<0?-dist:dist)*10/17;
	int left=1170*16+8+bevel;
	int end=2029*16+8-bevel;
	int right=left+(end-left)*(int)progress/1000;
	piano_span(row,v,piano_x(v,left),piano_x(v,right),sy/16,PIANO_WHITE);
}

static inline void piano_frame_row(uint32_t*row,piano_view v,int y,piano_stage stage,unsigned progress){
	for(int x=0;x<v.width;x++)row[x]=0xff000000U;
	if(v.scale<=0||v.width>16384||v.height>16384)return;
	/* Draw complete layers in order so glyph holes on the white badge stay white. */
	int sample[4];
	for(int i=0;i<4;i++)sample[i]=1068*16+(y*8+2*i+1-v.height*4)*6400/v.scale;
	if(sample[3]>=708*16&&sample[0]<=1428*16){
		for(int i=0;i<4;i++){
			piano_scan(row,v,&path_wing,sample[i],PIANO_WING);
			piano_scan(row,v,&path_wordmark,sample[i],PIANO_WHITE);
			piano_scan(row,v,&path_badge,sample[i],PIANO_WHITE);
		}
		for(int i=0;i<4;i++){
			piano_scan(row,v,&path_hatch,sample[i],PIANO_STRIPES);
			piano_scan(row,v,&path_model,sample[i],PIANO_INK);
		}
	}
	if(stage>=PIANO_WINDOWS||sample[3]<1598*16||sample[0]>1801*16)return;
	int footer_shift=1600*16-((int)path_credits.left+(int)path_credits.right)/2;
	for(int i=0;i<4;i++){
		int sy=sample[i];
		piano_scan(row,v,&path_prefix,sy,PIANO_WHITE);
		piano_scan(row,v,piano_steps[stage].label,sy,PIANO_SILVER);
		piano_scan_shift(row,v,&path_credits,sy,PIANO_WHITE,footer_shift);
		piano_scan_shift(row,v,&path_accent,sy,PIANO_BLUE,footer_shift);
		piano_scan(row,v,&path_outline,sy,PIANO_WHITE);
		if(sy>=1656*16&&sy<1685*16)piano_progress_row(row,v,sy,progress);
	}
}

static inline void piano_row(uint32_t*row,piano_view v,int y,piano_stage stage){
	unsigned progress=stage<PIANO_WINDOWS?piano_steps[stage].percent*10U:0;
	piano_frame_row(row,v,y,stage,progress);
}
#endif
