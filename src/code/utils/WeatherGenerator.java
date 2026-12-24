package code.utils;

/**
 *
 * @author Romash
 */
import code.AI.Player;
import code.Rendering.DirectX7;
import code.Rendering.ScreenLines;
import java.util.Random;
import javax.microedition.lcdui.Graphics;

public class WeatherGenerator {
    
  private ScreenLines nativeParticles;
  private static final int RAIN_LIMIT=16;
  private int rendererMode=Main.renderer;
  private int[] activeParticles;
  private int activeCount,rainSlots;
  private float[] indexedCoords;
  private int[] indexedInfo;
  private Random rainRandom;
  private boolean reverseLightning;
  private int reverseLightningInterval;
  private long reverseBoltSeed = Long.MIN_VALUE;
  private final int[] reverseBolt = new int[256*4];
  private int reverseBoltSegments;
  private final int[] reverseBoltNodesX = new int[12];
  private final int[] reverseBoltNodesY = new int[12];

  public void setRenderer(int renderer) {
      if(rendererMode!=renderer) {
          rendererMode=renderer;activeParticles=null;
      }
  }

  // Build once on entering M3G rain or replacing the public particle arrays.
  // Keep all live snow, but only 16 rain/emitter slots. Other rain is dormant.
  private int particleCount() {
      if(rendererMode!=DirectX7.M3G || generate==2) {
          activeParticles=null;return coords.length/2;
      }
      if(activeParticles!=null && indexedCoords==coords && indexedInfo==info) return activeCount;
      int total=coords.length/2,snow=0;
      for(int i=0;i<total;i++) if(info[i*2]==2) snow++;
      rainSlots=Math.min(RAIN_LIMIT,total-snow);
      activeParticles=new int[rainSlots+snow];
      int rain=0,tail=rainSlots;
      for(int i=0;i<total;i++) {
          if(info[i*2]==2) activeParticles[tail++]=i;
          else if(rain<rainSlots) activeParticles[rain++]=i;
      }
      activeCount=tail;indexedCoords=coords;indexedInfo=info;
      if(rainRandom==null) rainRandom=new Random();
      return activeCount;
  }

  private int particleIndex(int slot) {return activeParticles==null?slot:activeParticles[slot];}
  private boolean canEmit(int slot) {return activeParticles==null || slot<rainSlots;}
  private Random particleRandom() {return activeParticles==null?new Random():rainRandom;}

  private void retireSnow() {
      if(activeParticles==null) return;
      for(int slot=rainSlots;slot<activeCount;) {
          int index=activeParticles[slot];
          if(info[index*2]==2) {slot++;continue;}
          if(rainSlots<RAIN_LIMIT) {
              activeParticles[slot]=activeParticles[rainSlots];
              activeParticles[rainSlots++]=index;
              if(slot<rainSlots) slot=rainSlots;
          } else activeParticles[slot]=activeParticles[--activeCount];
      }
  }
  public byte generate; 
/*
 * 0 - Nothing 
 * 1 - Rain
 * 2 - Snow
 */
  public float[] coords; // X,Y
  public int[] info; //Type,Depth
  public int screenWidth; //Screen width
  public int screenHeight; //Screen height
  public int rainColorNear; //ARGB color of near rain
  public int rainColorFar;//ARGB color of far rain
  public int snowColorNear; //ARGB color of near snow
  public int snowColorFar;//ARGB color of far snow
  public boolean lighting=false; //Lightings
  public boolean lightingTwice=false; //Gen new lighting in second
  public long lastLighting;
  public long nextLighting;
  public int[] lightingTimes;
  public int snowSize; //Snow size
  public int rainSize; //Rain size
  public int centerX; //Screen center x
  public int centerY; //Screen center y
  public int snowSpeed; //Snow speed
  public int rainSpeed; //Rain speed
  public boolean isZoom=false;
  public boolean lastUnderRoof;
  
  public final int horizonLine = -5;
  //public int animationHorizonLine = 0;
  public final int horizonSize = 90;
  
  public WeatherGenerator(int scrwidth,int scrheight,int quality,
          int rcn,int rcf,int scn,int scf,
          boolean light, int[] lightingTimes,
          int ss,int rs,
          int cenx,int ceny,
          int sspeed,int rspeed) {
      
      screenWidth=scrwidth;
      screenHeight=scrheight;
      coords=new float[quality*scrwidth/240*scrheight/320*2];
      info=new int[quality*scrwidth/240*scrheight/320*2];
      clearBuffers();
      lighting=light;
      lastLighting = System.currentTimeMillis();
      this.lightingTimes = lightingTimes;
      if(lightingTimes!=null) genNewLighting(null);
      rainColorNear=rcn;
      rainColorFar=rcf;
      snowColorNear=scn;
      snowColorFar=scf;
      snowSize=ss*scrheight/320;
      if(snowSize<ss) snowSize=ss;
      rainSize=rs*scrheight/320;
      if(rainSize<rs) rainSize=rs;
      centerX=cenx;
      centerY=ceny;
      snowSpeed=sspeed*scrheight/320;
      rainSpeed=rspeed*scrheight/320;
      generate=0;
  }
  
  /** Enable the ground-originating, upward-branching storm bolt mode.
   * A positive interval is an exact strike period in milliseconds; zero keeps
   * the existing randomized WEATHER_LIGHTING interval. */
  public void setReverseLightning(boolean enabled,int interval) {
      reverseLightning=enabled;
      reverseLightningInterval=Math.max(0,interval);
      if(enabled) {
          lighting=true;
          lastLighting=System.currentTimeMillis();
          if(lightingTimes==null || lightingTimes.length<2)
              lightingTimes=new int[] {4500,12000};
          genNewLighting(null);
      }
  }

  public void setReverseLightning(boolean enabled) {
      setReverseLightning(enabled,0);
  }

  public void clearBuffers() {
      activeParticles=null;
      
      for(int i=0;i<coords.length;i++) {coords[i]=0F;}
      for(int i=0;i<info.length;i++) {info[i]=0;}
      
  }
  
  public void createParticles() {
      int count=particleCount();
      Random r = particleRandom();
      for(int slot=0;slot<count;slot++) {
          int i=particleIndex(slot);
          
          if(info[i*2]==0 && canEmit(slot)) { // Генерируем новые партиклы
              coords[i*2+1]=r.nextInt(screenHeight);
              coords[i*2]=r.nextInt(screenWidth);
              info[i*2]=generate;
              info[i*2+1]=r.nextInt(100);
              
          }
      }
  }
  
    public void moveX(int x,int frameTime) {
        float xx=x*3*frameTime/50;
      for(int slot=0,count=particleCount();slot<count;slot++) {
          int i=particleIndex(slot);
          
              int depth=info[i*2+1]/22;
              if(depth<=0) depth=1;
              if(depth>65) depth=65;
              
          if(info[i*2]!=0) { 
              coords[i*2]+=xx/depth;
          }
      }
  }
    
        public void moveX2(int x,int frameTime) {
float xx=x*4*frameTime/50;
      for(int slot=0,count=particleCount();slot<count;slot++) {
          int i=particleIndex(slot);
          if(info[i*2]!=0) { 
              coords[i*2]+=xx;
          }
      }
  }
    
    public void moveY(int y,int frameTime) {
float yy=y*1.3f*4*frameTime/50;
      for(int slot=0,count=particleCount();slot<count;slot++) {
          int i=particleIndex(slot);
          
              /*int depth=info[i*2+1]/25;
              if(depth<=0) depth=1;
              if(depth>65) depth=65;*/
              
          if(info[i*2]!=0) { 
              coords[i*2+1]+=yy;
          }
      }
  }
        public void moveY2(int y,int frameTime) {
float yy=y*1.3f*3*frameTime/80/50;
      for(int slot=0,count=particleCount();slot<count;slot++) {
          int i=particleIndex(slot);
          
              int depth=info[i*2+1]/25;
              if(depth<=0) depth=1;
              if(depth>65) depth=65;
              
          if(info[i*2]!=0) { 
              coords[i*2+1]+=yy/depth;
          }
      }
  }
    
    public void move(int z,int frameTime,int diry) {
      float zz=z*2.75f*frameTime/50;
      isZoom=true;
      float mz=1.0F+0.05F*z/5*frameTime/50;
      int count=particleCount();
      Random r = particleRandom();
      int centerY2=centerY*(90+diry*7/5)/90;
      for(int slot=0;slot<count;slot++) {
          int i=particleIndex(slot);
          
              
          if(info[i*2]!=0) { 
              float x=coords[i*2]=(coords[i*2]-centerX)*mz+centerX;
              float y=coords[i*2+1]=(coords[i*2+1]-centerY2)*mz+centerY2;
              
              info[i*2+1]-=zz/3.5f;
              
          if(x>screenWidth || x<0 || y>screenHeight || y<0) {
              coords[i*2]=r.nextInt(screenWidth);
              coords[i*2+1]=r.nextInt(screenHeight);
              info[i*2+1]=100;
          }
          }
          else if(info[i*2]==0 && canEmit(slot)) {
              coords[i*2]=r.nextInt(screenWidth);
              coords[i*2+1]=r.nextInt(screenHeight);
              info[i*2+1]=100;
              info[i*2]=generate;
          }
      }
  }
    

    
    
    public void moveB(int z,int frameTime,int diry) {
      float zz=z*2.75f*frameTime/50;
      float mz=1.0F-0.05F*z/5*frameTime/50;
      int count=particleCount();
      Random r = particleRandom();
      int centerY2=centerY*(90+diry*7/5)/90;
      for(int slot=0;slot<count;slot++) {
          int i=particleIndex(slot);
          
              
          if(info[i*2]!=0) { 
              float x=coords[i*2]=(coords[i*2]-centerX)*mz+centerX;
              float y=coords[i*2+1]=(coords[i*2+1]-centerY2)*mz+centerY2;
              
              info[i*2+1]+=zz/4;
              
          if(info[i*2+1]>100) {
              if(r.nextInt(2)==0) {
              coords[i*2]=r.nextInt(2)*screenWidth;
              coords[i*2+1]=r.nextInt(screenHeight); 
          }
              else{
              coords[i*2]=r.nextInt(screenWidth);
              coords[i*2+1]=r.nextInt(2)*screenHeight; 
          }
              info[i*2+1]=0;
          }
          }
      }
  }
  
  public void update(int frameTime,int diry, boolean underRoof) {
      
      int count=particleCount();
      Random r = particleRandom();
      
      
      for(int slot=0;slot<count;slot++) {
          int i=particleIndex(slot); // Удаляем партиклы за экраном
          
          
          if(coords[i*2+1]<-2) coords[i*2+1]+=screenHeight-1;
          if(coords[i*2]>screenWidth) coords[i*2]=coords[i*2]-screenWidth;
          if(coords[i*2]<-2) coords[i*2]=coords[i*2]+screenWidth+2;
          
          if(isZoom==false) {
          if(coords[i*2+1]>screenHeight) info[i*2]=0;
          if(coords[i*2+1]>(screenHeight*(diry+90)/180)+screenHeight/5 && info[i*2+1]>40)  { info[i*2]=0; }
          
          if(coords[i*2]>screenWidth+10) info[i*2]=0;
          if(coords[i*2]<-12) info[i*2]=0;
         
          
          
          if(info[i*2]==0 && !underRoof && canEmit(slot)) { // Генерируем новые партиклы
              if(!lastUnderRoof) {
                  coords[i*2+1] = 0;
                  coords[i*2] = r.nextInt(screenWidth);
                  info[i*2] = generate;
                  info[i*2+1] = r.nextInt(100);
              } else {
                  coords[i*2+1] = r.nextInt(screenHeight);
                  coords[i*2] = r.nextInt(screenWidth);
                  info[i*2] = generate;
                  info[i*2+1] = 100;
              }
          }
          
          
          }
          
          if(info[i*2]==2) { // Двигаем снег
              int rand=r.nextInt(3)-1;
              
              info[i*2+1]+=rand*snowSpeed*frameTime/50/4;
              int depth=info[i*2+1];
              if(depth<=0) depth=1;
              if(depth>100) depth=100;
              depth=100-depth;
              if(info[i*2+1]>100) info[i*2+1]=100;
              if(info[i*2+1]<0) info[i*2+1]=0;
              
              coords[i*2]+=rand*2*snowSpeed/((100-depth)/50+1)*frameTime/50/4;
              coords[i*2+1]+=(snowSpeed+r.nextInt(4)/2)*(depth/40+2)/2*frameTime/50;
          } else if(info[i*2]==1) { // Двигаем дощ
          
              int depth=info[i*2+1];
              if(depth<=0) depth=1;
              if(depth>100) depth=100;
              depth=100-depth;
              if(info[i*2+1]>100) info[i*2+1]=100;
              if(info[i*2+1]<0) info[i*2+1]=0;
              float speed=(rainSpeed)*(depth/40+2)/2*frameTime/50;
              coords[i*2]-=speed/4;
              coords[i*2+1]+=speed;
          }
          
          
      }
      
      retireSnow();
      if( lighting && System.currentTimeMillis()>=nextLighting ) {
          lastLighting = System.currentTimeMillis();
          genNewLighting(r);
      }
      
      isZoom=false;
      lastUnderRoof = underRoof;
      
  }
  
  public void genNewLighting(Random r) {
      if(reverseLightning && reverseLightningInterval>0) {
          lightingTwice=false;
          nextLighting=lastLighting+reverseLightningInterval;
          return;
      }
      if(r==null) r = new Random();
      
      nextLighting = lastLighting + r.nextInt(lightingTimes[1]-lightingTimes[0])+lightingTimes[0];
      
      boolean oldLightingTwice = lightingTwice;
      lightingTwice = (r.nextInt(lightingTwice?5:2)==0);
      if(lightingTwice) nextLighting = lastLighting + 200+r.nextInt(175)-(oldLightingTwice?75:0);
  }
  
  /** Compatibility wrapper for standalone callers. GameScreen uses prepareM3G
   * and submits weather inside the world's final transaction. */
  public boolean paintM3G(DirectX7 g) {
      ScreenLines particles=prepareM3G(g);
      return particles!=null && g.renderScreenLines(particles);
  }

  /** Snapshot geometry only: no bind, readback, drawing or simulation update. */
  public ScreenLines prepareM3G(DirectX7 g) {
      setRenderer(g.getRenderer());
      if(code.HUD.DeveloperMenu.drawPortals)
          throw new IllegalStateException("native weather unavailable");
      try {
          if(nativeParticles==null) nativeParticles=new ScreenLines();
          nativeParticles.clear();
          boolean light = lighting && System.currentTimeMillis()-lastLighting<135;
          int rain=0;
          for(int slot=0,count=particleCount();slot<count;slot++) {
              int i=particleIndex(slot);
              int type=info[i*2];
              if(type==1) {
                  if(rain++>=RAIN_LIMIT) continue;
                  int depth=info[i*2+1];
                  int size=(rainSize*(100-depth)+depth)/100;
                  if(depth<0) size=rainSize*(100-depth)/100;
                  depth=Math.max(0,Math.min(100,depth));
                  int color=light?0xffffff:mixColor(rainColorNear,rainColorFar,depth);
                  int x=(int)coords[i*2],y=(int)coords[i*2+1];
                  nativeParticles.line(x,y,x-size/4,y+size,1,color,false);
                  continue;
              }
              if(type != 2) continue;
              int depth=info[i*2+1];
              int base=snowSize;
              int size=(base*(100-depth)+depth)/100;
              if(depth<0) size=base*(100-depth)/100;
              depth=Math.max(0,Math.min(100,depth));
              int color=light?0xffffff:mixColor(snowColorNear,snowColorFar,depth);
              int x=(int)coords[i*2],y=(int)coords[i*2+1];
              if(size>1) nativeParticles.rect(x-size/2,y-size/2,size-1,size-1,color);
              else nativeParticles.rect(x,y,1,1,color);
          }
          if(reverseLightning) addReverseLightning(nativeParticles);
          return nativeParticles;
      } catch(OutOfMemoryError ex) {
          throw ex; // No LCDUI fallback remains in the M3G-only build.
      }
  }

  private void addReverseLightning(ScreenLines lines) {
      long age=System.currentTimeMillis()-lastLighting;
      if(age<0 || age>=170) return;
      buildReverseBolt();
      int glowWidth=Math.max(2,screenWidth/100);
      for(int i=0;i<reverseBoltSegments;i++) {
          int p=i*4;
          lines.line(reverseBolt[p],reverseBolt[p+1],reverseBolt[p+2],reverseBolt[p+3],glowWidth,0x6ecbff,false);
          lines.line(reverseBolt[p],reverseBolt[p+1],reverseBolt[p+2],reverseBolt[p+3],1,0xffffff,false);
      }
  }

  /** Software-renderer equivalent, following the master branch's direct
   * DirectX7.drawLine weather effect path. Call from the Software frame pass. */
  public void lightingEffect(DirectX7 g3d,float rotateX) {
      if(!reverseLightning) return;
      long age=System.currentTimeMillis()-lastLighting;
      if(age<0 || age>=170) return;
      buildReverseBolt();
      int glowWidth=Math.max(2,screenWidth/100);
      for(int i=0;i<reverseBoltSegments;i++) {
          int p=i*4;
          g3d.drawLine(reverseBolt[p]-1,reverseBolt[p+1],reverseBolt[p+2]-1,reverseBolt[p+3],glowWidth,0x6ecbff);
          g3d.drawLine(reverseBolt[p]+1,reverseBolt[p+1],reverseBolt[p+2]+1,reverseBolt[p+3],glowWidth,0x6ecbff);
      }
      for(int i=0;i<reverseBoltSegments;i++) {
          int p=i*4;
          g3d.drawLine(reverseBolt[p],reverseBolt[p+1],reverseBolt[p+2],reverseBolt[p+3],1,0xffffff);
      }
  }

  private void paintReverseLightning(Graphics g,int yOffset) {
      long age=System.currentTimeMillis()-lastLighting;
      if(age<0 || age>=170) return;
      buildReverseBolt();
      g.setColor(0x6ecbff);
      for(int i=0;i<reverseBoltSegments;i++) {
          int p=i*4,x1=reverseBolt[p],y1=reverseBolt[p+1]+yOffset;
          int x2=reverseBolt[p+2],y2=reverseBolt[p+3]+yOffset;
          g.drawLine(x1-1,y1,x2-1,y2);
          g.drawLine(x1+1,y1,x2+1,y2);
      }
      g.setColor(0xffffff);
      for(int i=0;i<reverseBoltSegments;i++) {
          int p=i*4;
          g.drawLine(reverseBolt[p],reverseBolt[p+1]+yOffset,
                  reverseBolt[p+2],reverseBolt[p+3]+yOffset);
      }
      g.setColor(0xffffff);
  }

  /** Cached screen-space bolt: its trunk starts at the ground and every
   * branch climbs away from it. Rebuild only when a new strike begins. */
  private void buildReverseBolt() {
      if(reverseBoltSeed==lastLighting) return;
      reverseBoltSeed=lastLighting;
      reverseBoltSegments=0;
      Random r=new Random(lastLighting ^ (lastLighting>>>32));
      int baseX=screenWidth/5+r.nextInt(Math.max(1,screenWidth*3/5));
      int baseY=screenHeight-1;
      int topY=Math.max(2,screenHeight/7);
      int count=10;
      reverseBoltNodesX[0]=baseX;reverseBoltNodesY[0]=baseY;
      for(int i=1;i<count;i++) {
          int y=baseY-(baseY-topY)*i/(count-1);
          int x=reverseBoltNodesX[i-1]+r.nextInt(Math.max(1,screenWidth/12))-screenWidth/24;
          reverseBoltNodesX[i]=Math.max(0,Math.min(screenWidth-1,x));
          reverseBoltNodesY[i]=y;
          addBoltSegment(reverseBoltNodesX[i-1],reverseBoltNodesY[i-1],
                  reverseBoltNodesX[i],reverseBoltNodesY[i]);
      }
      int spread=Math.max(4,screenWidth/16);
      for(int node=1;node<count-1;node++) {
          if(r.nextInt(4)==0) continue;
          int branches=1+(r.nextInt(4)==0?1:0);
          for(int b=0;b<branches;b++) {
              int x=reverseBoltNodesX[node],y=reverseBoltNodesY[node];
              int direction=(b==0?(r.nextInt(2)==0?-1:1):(b==1?-1:1));
              int steps=2+r.nextInt(3);
              for(int k=0;k<steps && y>1;k++) {
                  int nx=x+direction*(spread/steps+r.nextInt(Math.max(1,spread/steps+1)));
                  int ny=y-Math.max(2,screenHeight/(18+r.nextInt(8)));
                  nx=Math.max(0,Math.min(screenWidth-1,nx));
                  ny=Math.max(0,ny);
                  addBoltSegment(x,y,nx,ny);
                  x=nx;y=ny;
                  // Small upward forks off the first branch segment.
                  if(k==0 && r.nextInt(3)==0) {
                      int forkX=x+direction*(spread/2);
                      int forkY=Math.max(0,y-screenHeight/12);
                      addBoltSegment(x,y,Math.max(0,Math.min(screenWidth-1,forkX)),forkY);
                  }
              }
          }
      }
  }

  private void addBoltSegment(int x1,int y1,int x2,int y2) {
      if(reverseBoltSegments>=reverseBolt.length/4) return;
      int p=reverseBoltSegments++*4;
      reverseBolt[p]=x1;reverseBolt[p+1]=y1;
      reverseBolt[p+2]=x2;reverseBolt[p+3]=y2;
  }

  /** Successful native weather is never duplicated after flush. */
  public void paintAfterScene(Graphics g,int xx,int renderer,boolean nativeWeather) {
      setRenderer(renderer);
      if(nativeWeather) {g.setColor(0xffffff);return;}
      paint(g,xx,false); // Bounded cheap fallback for empty native weather.
      paintCheapRain(g,xx);
      if(reverseLightning) paintReverseLightning(g,xx);
  }

  private void paintCheapRain(Graphics g,int xx) {
      particleCount();
      int count=activeParticles==null?coords.length/2:rainSlots;
      int step=activeParticles==null?Math.max(1,(count+RAIN_LIMIT-1)/RAIN_LIMIT):1;
      boolean light=lighting && System.currentTimeMillis()-lastLighting<135;
      g.setColor(light?0xffffff:mixColor(rainColorNear,rainColorFar,50));
      for(int slot=0;slot<count;slot+=step) {
          int i=particleIndex(slot);
          if(info[i*2]!=1) continue;
          int x=(int)coords[i*2],y=(int)coords[i*2+1];
          if(x<0 || x>=screenWidth || y>=screenHeight || y+3<0) continue;
          // Fixed one-pixel-wide vertical stroke: no size/depth math or geometry.
          g.drawLine(x,y+xx,x,y+xx+3);
      }
      g.setColor(0xffffff);
  }

  public void paint(Graphics g,int xx) { paint(g,xx,true); }

  private void paint(Graphics g,int xx,boolean includeRain) {
      
      /*int light = 0;
      final int litTim = 1000;
      
      if(lighting && System.currentTimeMillis()-lastLighting<litTim) {
          light = 100-(int)(System.currentTimeMillis()-lastLighting)*100/litTim;
      }*/
      
      boolean light = lighting && System.currentTimeMillis()-lastLighting<135;
      
      for(int slot=0,count=particleCount();slot<count;slot++) {
          int i=particleIndex(slot); // Рендерим партиклы
          if(info[i*2]==2) {
              
              int depth=info[i*2+1];
              int size=(snowSize*(100-depth)+depth)/100;
              if(depth<0) size=snowSize*(100-depth)/100;
              if(depth<0) depth=0;
              if(depth>100) depth=100;
              int col = mixColor(snowColorNear,snowColorFar,depth);
              if(light) col = 0xffffff;
              g.setColor(col);
              int x=(int)coords[i*2];
              int y=(int)coords[i*2+1];
              
              if(size>1)g.fillRect(x-size/2, y-size/2+xx, size-1, size-1);
              if(size<=1 )g.drawLine(x, y+xx, x,y+xx);
              
          } else if(includeRain && info[i*2]==1) {
              
              int depth=info[i*2+1];
              
              int size=(rainSize*(100-depth)+depth)/100;
              if(depth<0) size=rainSize*(100-depth)/100;
              if(depth<0) depth=0;
              if(depth>100) depth=100;
              int col = mixColor(rainColorNear,rainColorFar,depth);
              //if(light>0) col = mixColor(col,mixColor(0xffffff,0xcccccc,depth),light);
              if(light) col = 0xffffff;
              g.setColor(col);
              int x=(int)coords[i*2];
              int y=(int)coords[i*2+1];
              
              g.drawLine(x, y+xx, x-size/4,y+xx+size);
              
          }
      }
      

      g.setColor(0xffffff);
      
      
      //Looks like shit
      /* 
      if(lighting && System.currentTimeMillis()-lastLighting<=250) {
          int percentage = 1000-(int)(System.currentTimeMillis()-lastLighting)*1000/250;
          percentage = Matrix.sin(percentage*90/1000)*1000/Matrix.FP;
          
          int steps = 8;
          for(int i=0;i<steps;i++) {
              int size = screenHeight*percentage/1000/steps;
              g.fillRect(0,screenHeight*i/steps+screenHeight/2/steps-size/2,
                      screenWidth,size);
          }
          
          
      }*/
  }

    public int mixColor(int col1, int col2, int mix) {

        int cr = ((col1>>16)&0xff) * (100-mix) + ((col2>>16)&0xff) * mix;
        int cg = ((col1>>8)&0xff) * (100-mix) + ((col2>>8)&0xff) * mix;
        int cb = (col1&0xff) * (100-mix) + (col2&0xff) * mix;
        cr/=100;
        cg/=100;
        cb/=100;
        return ((cr<<16) | (cg<<8) | cb);

    }


    

  
}
