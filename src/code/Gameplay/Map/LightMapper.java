package code.Gameplay.Map;

import code.Rendering.Meshes.Mesh;
import code.Rendering.Vertex;
import code.Math.Vector3D;
import code.Rendering.Meshes.LightedPolygon3V;
import code.Rendering.Meshes.LightedPolygon4V;
import code.Rendering.Meshes.ColorLightedPolygon3V;
import code.Rendering.Meshes.ColorLightedPolygon4V;
import code.Rendering.RenderObject;
import code.Rendering.Meshes.Polygon3V;
import code.Rendering.Meshes.Polygon4V;
import code.utils.Main;
import java.io.DataInputStream;
import java.io.InputStream;

// LightMapper: генерация вырезана (опция 2), оставлен только загрузчик .vla для drawmode 9/13
public class LightMapper implements Runnable {
    public static int[] ambientLight,skyLight,sunLight,giIntensity,giFallOff,lumFromTextures;
    public static int ambientLightMid,skyLightIntensityMid,sunLightIntensityMid;
    public static int giRays;
    public static boolean cameraVectorLight;
    public static boolean bwGI, bwTexGI, allRooms, fastCalc, slCheap;
    public static int raysC;
    public static Light[] lights;
    public static int smoothMax = 2700;
    public static int aoDistance, aoIntensity;
    public static final int sqrMeter = 100*100;

    public static void reset() {
        ambientLight=new int[]{64,64,64};
        ambientLightMid=64;
        lumFromTextures=new int[]{0,0,0};
        skyLight=new int[]{0,0,0};
        sunLight=new int[]{0,0,0};
        giIntensity=new int[]{0,0,0};
        giFallOff=new int[]{255,255,255};
        aoDistance=500; aoIntensity=64; giRays=16;
        bwGI=false; bwTexGI=false; allRooms=false; fastCalc=true; slCheap=false;
        raysC=5; lights=null;
    }
    public static void setFastCalc(boolean fast) { fastCalc=fast; }
    public static void setRays(int rays) { raysC=rays; }
    public static void setslCheap(boolean i) { slCheap=i; }
    public static void ambientLightSet(int[] c) { if(c==null) return; ambientLight[0]=c[0]; if(c.length==1) ambientLight[1]=ambientLight[2]=c[0]; else {ambientLight[1]=c[1]; ambientLight[2]=c[2];} ambientLightMid=(ambientLight[0]+ambientLight[1]+ambientLight[2])/3; }
    public static void lumFromTexturesSet(int[] c) { if(c==null) return; lumFromTextures[0]=c[0]; if(c.length==1) lumFromTextures[1]=lumFromTextures[2]=c[0]; else {lumFromTextures[1]=c[1]; lumFromTextures[2]=c[2];} }
    public static void skyLightIntensitySet(int[] c) { if(c==null) return; skyLight[0]=c[0]; if(c.length==1) skyLight[1]=skyLight[2]=c[0]; else {skyLight[1]=c[1]; skyLight[2]=c[2];} skyLightIntensityMid=(skyLight[0]+skyLight[1]+skyLight[2])/3; }
    public static void sunLightIntensitySet(int[] c) { if(c==null) return; sunLight[0]=c[0]; if(c.length==1) sunLight[1]=sunLight[2]=c[0]; else {sunLight[1]=c[1]; sunLight[2]=c[2];} sunLightIntensityMid=(sunLight[0]+sunLight[1]+sunLight[2])/3; }
    public static void giIntensitySet(int[] c) { if(c==null) return; giIntensity[0]=c[0]; if(c.length==1) giIntensity[1]=giIntensity[2]=c[0]; else {giIntensity[1]=c[1]; giIntensity[2]=c[2];} }
    public static void giFallOffSet(int[] c) { if(c==null) return; giFallOff[0]=c[0]; if(c.length==1) giFallOff[1]=giFallOff[2]=c[0]; else {giFallOff[1]=c[1]; giFallOff[2]=c[2];} }

    // генерация вырезана — заглушки для совместимости с LevelLoader
    public static final void generateLightMapSaveThread(House house2, Mesh[] meshes2, String path2) {}
    public static final void generateLightMap(House house, Mesh[] meshes) {}
    public static void saveLightMap(Mesh[] meshes, String lightdataFile) {}
    public void run() {}
    private static void print(String text) { System.out.println(text); }

    public static void loadLightMap(Mesh[] meshes, String lightdataFile) {
    try {
      InputStream is = new Object().getClass().getResourceAsStream(lightdataFile);
      DataInputStream dis = new DataInputStream(is);
      for(int i=0;i<meshes.length;i++) {
          RenderObject[] objs=meshes[i].getPolygons();
          for(int x=0;x<objs.length;x++) {
              if(objs[x] instanceof LightedPolygon3V) {
                  LightedPolygon3V pol=(LightedPolygon3V)objs[x];
                  pol.la=dis.readByte() + 128;
                  pol.lb=dis.readByte() + 128;
                  pol.lc=dis.readByte() + 128;
              } else if(objs[x] instanceof LightedPolygon4V) {
                  LightedPolygon4V pol=(LightedPolygon4V)objs[x];
                  pol.la=dis.readByte() + 128;
                  pol.lb=dis.readByte() + 128;
                  pol.lc=dis.readByte() + 128;
                  pol.ld=dis.readByte() + 128;
              } else if(objs[x] instanceof ColorLightedPolygon3V) {
                  ColorLightedPolygon3V pol=(ColorLightedPolygon3V)objs[x];
                  pol.ar = dis.readByte() + 128;
                  pol.br = dis.readByte() + 128;
                  pol.cr = dis.readByte() + 128;
                  if (dis.readBoolean()) {
                      pol.ag = dis.readByte() + 128;
                      pol.ab = dis.readByte() + 128;
                      pol.bg = dis.readByte() + 128;
                      pol.bb = dis.readByte() + 128;
                      pol.cg = dis.readByte() + 128;
                      pol.cb = dis.readByte() + 128;
                      if(Main.fogQ==1) objs[x] = new LightedPolygon3V(pol);
                  } else {
                      pol.ag = pol.ab = pol.ar;
                      pol.bg = pol.bb = pol.br;
                      pol.cg = pol.cb = pol.cr;
                      objs[x] = new LightedPolygon3V(pol);
                  }
              } else if(objs[x] instanceof ColorLightedPolygon4V) {
                  ColorLightedPolygon4V pol=(ColorLightedPolygon4V)objs[x];
                  pol.ar = dis.readByte() + 128;
                  pol.br = dis.readByte() + 128;
                  pol.cr = dis.readByte() + 128;
                  pol.dr = dis.readByte() + 128;
                  if (dis.readBoolean()) {
                      pol.ag = dis.readByte() + 128;
                      pol.ab = dis.readByte() + 128;
                      pol.bg = dis.readByte() + 128;
                      pol.bb = dis.readByte() + 128;
                      pol.cg = dis.readByte() + 128;
                      pol.cb = dis.readByte() + 128;
                      pol.dg = dis.readByte() + 128;
                      pol.db = dis.readByte() + 128;
                      if(Main.fogQ==1) objs[x] = new LightedPolygon4V(pol);
                  } else {
                      pol.ag = pol.ab = pol.ar;
                      pol.bg = pol.bb = pol.br;
                      pol.cg = pol.cb = pol.cr;
                      pol.dg = pol.db = pol.dr;
                      objs[x] = new LightedPolygon4V(pol);
                  }
              }
          }
      }
            dis.close();
            is.close();
            System.gc();
      } catch(Exception exc) {
          System.out.println("Lightmap load error: "+exc.getMessage());
      }
    }
    public static long distanceSqr(Vertex a, Vector3D b) {
        long dx=(long)a.x-b.x; long dy=(long)a.y-b.y; long dz=(long)a.z-b.z;
        return dx*dx+dy*dy+dz*dz;
    }
    public static long distanceSqr(Vector3D a, Vector3D b) {
        long dx=(long)a.x-b.x; long dy=(long)a.y-b.y; long dz=(long)a.z-b.z;
        return dx*dx+dy*dy+dz*dz;
    }
}
