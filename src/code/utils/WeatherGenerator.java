package code.utils;

import code.AI.Player;
import code.Math.FastMath;
import code.Rendering.DirectX7;
import java.util.Random;
import javax.microedition.lcdui.Graphics;

public class WeatherGenerator {
    
  public byte generate; 
/*
 * 0 - Nothing 
 * 1 - Rain
 * (2 - Snow: вырезан)
 */
  public int[] coords; // X,Y в Q8
  public int[] info; //Type,Depth
  public int screenWidth;
  public int screenHeight;
  public int rainColorNear;
  public int rainColorFar;
  public boolean lighting=false;
  public boolean lightingTwice=false;
  public long lastLighting;
  public long nextLighting;
  public int[] lightingTimes;
  public int rainSize;
  public int centerX;
  public int centerY;
  public int rainSpeed;
  public boolean isZoom=false;
  public boolean lastUnderRoof;
  private final Random rand = new Random();
  
  public final int horizonLine = -5;
  public final int horizonSize = 90;
  
  private static final int[] INV_DEPTH = new int[66];
  static {
      for(int d = 1; d < 66; d++) INV_DEPTH[d] = (int) (((1L << 24) + d - 1) / d);
  }

  // precompute для дождя: цвет и размер по глубине 0..100
  private int[] rainColorTable = new int[101];
  private int[] rainSizeTable = new int[101];

  public WeatherGenerator(int scrwidth,int scrheight,int quality,
          int rcn,int rcf,
          boolean light, int[] lightingTimes,
          int rs,
          int cenx,int ceny,
          int rspeed) {
      
      screenWidth=scrwidth;
      screenHeight=scrheight;
      coords=new int[quality*scrwidth/240*scrheight/320*2];
      info=new int[quality*scrwidth/240*scrheight/320*2];
      clearBuffers();
      lighting=light;
      lastLighting = System.currentTimeMillis();
      this.lightingTimes = lightingTimes;
      if(lightingTimes!=null) genNewLighting(null);
      rainColorNear=rcn;
      rainColorFar=rcf;
      rainSize=rs*scrheight/320;
      if(rainSize<rs) rainSize=rs;
      centerX=cenx;
      centerY=ceny;
      rainSpeed=rspeed*scrheight/320;
      generate=0;
      // таблицы цвета/размера — 1 раз вместо mixColor на каждую частицу каждый кадр
      for(int d=0; d<=100; d++) {
          rainColorTable[d] = mixColor(rcn, rcf, d);
          int sz = (rainSize*(100-d)+d)/100;
          if(sz < 1) sz = 1;
          rainSizeTable[d] = sz;
      }
  }
  
  public void clearBuffers() {
      for(int i=0;i<coords.length;i++) {coords[i]=0;}
      for(int i=0;i<info.length;i++) {info[i]=0;}
  }
  
  public void createParticles() {
      Random r = this.rand;
      for(int i=0;i<coords.length/2;i++) { 
          if(info[i*2]==0) {
              coords[i*2+1]=r.nextInt(screenHeight)<<8;
              coords[i*2]=r.nextInt(screenWidth)<<8;
              info[i*2]=generate;
              info[i*2+1]=r.nextInt(100);
          }
      }
  }
  
    public void moveX(int x,int frameTime) {
        int xx=FastMath.div50(x*3*frameTime*256);
      for(int i=0;i<coords.length/2;i++) { 
              int depth=info[i*2+1]/22;
              if(depth<=0) depth=1;
              if(depth>65) depth=65;
          if(info[i*2]!=0) { 
              coords[i*2]+=(int)(((long)xx*INV_DEPTH[depth])>>24);
          }
      }
  }
    
        public void moveX2(int x,int frameTime) {
int xx=FastMath.div50(x*4*frameTime*256);
      for(int i=0;i<coords.length/2;i++) { 
          if(info[i*2]!=0) { 
              coords[i*2]+=xx;
          }
      }
  }
    
    public void moveY(int y,int frameTime) {
int yy=(int)((y*6656L*frameTime)/250);
      for(int i=0;i<coords.length/2;i++) { 
          if(info[i*2]!=0) { 
              coords[i*2+1]+=yy;
          }
      }
  }
        public void moveY2(int y,int frameTime) {
int yy=(int)((y*624L*frameTime)/2500);
      for(int i=0;i<coords.length/2;i++) { 
              int depth=info[i*2+1]/25;
              if(depth<=0) depth=1;
              if(depth>65) depth=65;
          if(info[i*2]!=0) { 
              coords[i*2+1]+=(int)(((long)yy*INV_DEPTH[depth])>>24);
          }
      }
  }
    
    public void move(int z,int frameTime,int diry) {
      int zz4=(int)((z*11L*frameTime)/700);
      isZoom=true;
      int mz=65536+(int)((z*frameTime*8192L)/625);
      Random r = this.rand;
      int centerY2=centerY*(90+diry*7/5)/90;
      int cx8=centerX<<8, cy8=centerY2<<8;
      for(int i=0;i<coords.length/2;i++) { 
          if(info[i*2]!=0) { 
              int x=coords[i*2]=cx8+(int)(((long)(coords[i*2]-cx8)*mz)>>16);
              int y=coords[i*2+1]=cy8+(int)(((long)(coords[i*2+1]-cy8)*mz)>>16);
              info[i*2+1]-=zz4;
          if(x>(screenWidth<<8) || x<0 || y>(screenHeight<<8) || y<0) {
              coords[i*2]=r.nextInt(screenWidth)<<8;
              coords[i*2+1]=r.nextInt(screenHeight)<<8;
              info[i*2+1]=100;
          }
          }
          else if(info[i*2]==0) {             
              coords[i*2]=r.nextInt(screenWidth)<<8;
              coords[i*2+1]=r.nextInt(screenHeight)<<8;
              info[i*2+1]=100;
              info[i*2]=generate;
          }
      }
  }
    
    public void moveB(int z,int frameTime,int diry) {
      int zz4=(int)((z*11L*frameTime)/800);
      int mz=65536-(int)((z*frameTime*8192L)/625);
      Random r = this.rand;
      int centerY2=centerY*(90+diry*7/5)/90;
      int cx8=centerX<<8, cy8=centerY2<<8;
      for(int i=0;i<coords.length/2;i++) { 
          if(info[i*2]!=0) { 
              int x=coords[i*2]=cx8+(int)(((long)(coords[i*2]-cx8)*mz)>>16);
              int y=coords[i*2+1]=cy8+(int)(((long)(coords[i*2+1]-cy8)*mz)>>16);
              info[i*2+1]+=zz4;
          if(info[i*2+1]>100) {
              if(r.nextInt(2)==0) {
              coords[i*2]=(r.nextInt(2)*screenWidth)<<8;
              coords[i*2+1]=r.nextInt(screenHeight)<<8; 
          }
              else{
              coords[i*2]=r.nextInt(screenWidth)<<8;
              coords[i*2+1]=(r.nextInt(2)*screenHeight)<<8; 
          }
              info[i*2+1]=0;
          }
          }
      }
  }
  
  public void update(int frameTime,int diry, boolean underRoof) {
      Random r = this.rand;
      for(int i=0;i<coords.length/2;i++) {
          if(coords[i*2+1]<-512) coords[i*2+1]+=screenHeight*256-256;
          if(coords[i*2]>screenWidth*256) coords[i*2]=coords[i*2]-screenWidth*256;
          if(coords[i*2]<-512) coords[i*2]=coords[i*2]+screenWidth*256+512;
          if(isZoom==false) {
          if(coords[i*2+1]>screenHeight*256) info[i*2]=0;
          if(coords[i*2+1]>((screenHeight*(diry+90)/180)+screenHeight/5)*256 && info[i*2+1]>40)  { info[i*2]=0; }
          if(coords[i*2]>(screenWidth+10)*256) info[i*2]=0;
          if(coords[i*2]<-12*256) info[i*2]=0;
          if(info[i*2]==0 && !underRoof) {
              if(!lastUnderRoof) {
                  coords[i*2+1] = 0;
                  coords[i*2] = r.nextInt(screenWidth)<<8;
                  info[i*2] = generate;
                  info[i*2+1] = r.nextInt(100);
              } else {
                  coords[i*2+1] = r.nextInt(screenHeight)<<8;
                  coords[i*2] = r.nextInt(screenWidth)<<8;
                  info[i*2] = generate;
                  info[i*2+1] = 100;
              }
          }
          }
          if(info[i*2]==1) {
              int depth=info[i*2+1];
              if(depth<=0) depth=1;
              if(depth>100) depth=100;
              depth=100-depth;
              if(info[i*2+1]>100) info[i*2+1]=100;
              if(info[i*2+1]<0) info[i*2+1]=0;
              int speed8=(rainSpeed*(depth/40+2))<<7;
              int add8=FastMath.div50(speed8*frameTime);
              coords[i*2]-=add8>>2;
              coords[i*2+1]+=add8;
          }
      }
      if( lighting && System.currentTimeMillis()>=nextLighting ) {
          lastLighting = System.currentTimeMillis();
          genNewLighting(r);
      }
      isZoom=false;
      lastUnderRoof = underRoof;
  }
  
  public void genNewLighting(Random r) {
      if(r==null) r = this.rand;
      nextLighting = lastLighting + r.nextInt(lightingTimes[1]-lightingTimes[0])+lightingTimes[0];
      boolean oldLightingTwice = lightingTwice;
      lightingTwice = (r.nextInt(lightingTwice?5:2)==0);
      if(lightingTwice) nextLighting = lastLighting + 200+r.nextInt(175)-(oldLightingTwice?75:0);
  }
  
  public void paint(Graphics g,int xx) {
      boolean light = lighting && System.currentTimeMillis()-lastLighting<135;
      // дождь: цвет/размер из таблиц вместо mixColor+div на каждую частицу
      for(int i=0;i<coords.length/2;i++) {
          if(info[i*2]==1) {
              int depth=info[i*2+1];
              if(depth<0) depth=0; if(depth>100) depth=100;
              int size = rainSizeTable[depth];
              int col = light ? 0xffffff : rainColorTable[depth];
              g.setColor(col);
              int x=coords[i*2]>>8;
              int y=coords[i*2+1]>>8;
              g.drawLine(x, y+xx, x-size/4,y+xx+size);
          }
      }
      g.setColor(0xffffff);
  }

    public int mixColor(int col1, int col2, int mix) {
        int cr = ((col1>>16)&0xff) * (100-mix) + ((col2>>16)&0xff) * mix;
        int cg = ((col1>>8)&0xff) * (100-mix) + ((col2>>8)&0xff) * mix;
        int cb = (col1&0xff) * (100-mix) + (col2&0xff) * mix;
        cr=FastMath.div100(cr);
        cg=FastMath.div100(cg);
        cb=FastMath.div100(cb);
        return ((cr<<16) | (cg<<8) | cb);
    }

    public final void lightingEffect(DirectX7 g3d, float rotateX) {
        // удешевлено: шаг 2 по Y и X (в 4 раза меньше пикселей), без потери вспышки
        int horizonY = (int) (g3d.height/2 - horizonLine*g3d.height/g3d.fovY + rotateX*g3d.height/g3d.fovY );
        horizonY = (horizonY-g3d.centreY) *g3d.distY/(11 + g3d.distY) + g3d.centreY;
        int ySize = horizonSize*g3d.height/g3d.fovY;
        if(horizonY>=g3d.height) return;
        int y = horizonY;
        if(y<0) y = 0;
        int[] scr = g3d.getDisplay();
        int w = g3d.width, h = g3d.height;
        for(;y<h;y+=2) {
            int x1 = y*w;
            int x2 = x1 + w;
            int col = ((y-horizonY)*255/ySize);
            if(col>100) col = 100;
            col = (col&0xfe)*0x010101;
            // 4-пикс развёртка + шаг 2 по X
            int x = x1;
            while(x2 - x >= 8) {
                int scrcol;
                scr[x]=(scrcol=(scr[x]&0xFEFEFE)+col)|(((scrcol>>>8)&0x010101)*0xFF);
                scr[x+2]=(scrcol=(scr[x+2]&0xFEFEFE)+col)|(((scrcol>>>8)&0x010101)*0xFF);
                scr[x+4]=(scrcol=(scr[x+4]&0xFEFEFE)+col)|(((scrcol>>>8)&0x010101)*0xFF);
                scr[x+6]=(scrcol=(scr[x+6]&0xFEFEFE)+col)|(((scrcol>>>8)&0x010101)*0xFF);
                x+=8;
            }
            while(x < x2) {
                int scrcol;
                scr[x]=(scrcol=(scr[x]&0xFEFEFE)+col)|(((scrcol>>>8)&0x010101)*0xFF);
                x+=2;
            }
            // чётную строку дублируем на нечётную простым копированием
            if(y+1 < h) {
                System.arraycopy(scr, x1, scr, x1+w, w);
            }
        }
    }
}
