package javax.microedition.m3g;
public class Light extends Node {
    public static final int AMBIENT = 128, DIRECTIONAL = 129, OMNI = 130, SPOT = 131;
    public void setColor(int RGB) {}
    public int getColor() { return 0; }
    public void setMode(int mode) {}
    public int getMode() { return 0; }
    public void setIntensity(float intensity) {}
    public float getIntensity() { return 0; }
    public void setSpotAngle(float angle) {}
    public void setSpotAttenuation(float constant, float linear, float quadratic) {}
}
