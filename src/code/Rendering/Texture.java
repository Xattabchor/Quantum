package code.Rendering;

import code.Math.FastMath;
import code.utils.Asset;
import code.utils.FrameClock;

public class Texture {

    public boolean perspectiveCorrection;
    public RawImage rImg;
    public ByteRawImage brImg;
    public RawImage[] mip = null;
    public RawImage[] brMip = null;
    public byte drawmode = DirectX7.standartDrawmode;
    public int addsz = 0;
    public boolean castShadow = true;
    public boolean collision = true;

    public Texture[] animMIP;
    public float animation_speed = 1.0f;

    Texture() {
    }

    public Texture(RawImage ri, boolean perspectiveCorrection, ByteRawImage bri) {
        setTexture(ri,perspectiveCorrection,bri);
    }
    
    void setTexture(RawImage ri, boolean perspectiveCorrection, ByteRawImage bri) {
        this.perspectiveCorrection = perspectiveCorrection;
        rImg = ri;
        drawmode = DirectX7.standartDrawmode;
        brImg = bri;
    }

    public int[] getPixels() {
        return this.rImg.img;
    }

    public byte getDrawMode() {
        return this.drawmode;
    }

    public void setDrawMode(byte dr) {
        drawmode = dr;
    }

    public void setPerspectiveCorrection(boolean perspectiveCorrection) {
        this.perspectiveCorrection = perspectiveCorrection;
    }

    public static Texture createTexture(String file) {
        RawImage rimg = Asset.getRawImage(file);
        return new Texture(rimg,false,null);
    }

    /**
     * Кэш периода анимации: раньше (long)(animMIP.length*1000/animation_speed)
     * пересчитывался с float-делением каждый кадр для каждой текстуры.
     * Поля без private - MultyTexture (тот же пакет) сбрасывает animPeriod,
     * когда переустанавливает animMIP.
     */
    long animPeriod = 0;
    float animPeriodSpeed = 0f;
    /** animMIP.length - 1, если длина - степень двойки, иначе 0. */
    int animLenMask = 0;
    int animShift = 5;

    public void updateAnimation() {
        if(animMIP == null) return;
        if(animPeriodSpeed != animation_speed) {
            animPeriodSpeed = animation_speed;
            if(animLenMask == 0 && animMIP.length > 1) {
                if(FastMath.isPow2(animMIP.length)) animLenMask = animMIP.length - 1;
                else animLenMask = -1;
            }
            // speed -> shift бесплатно: 2.0=быстро 4, 1.0=5, 0.5=6
            animShift = animation_speed >= 2.0f ? 4 : animation_speed >= 1.0f ? 5 : 6;
        }
        int tick = FrameClock.elapsed() >> animShift;
        int idx = animLenMask > 0 ? (tick & animLenMask) : animLenMask == -1 ? tick % animMIP.length : 0;
        Texture t = animMIP[idx];
        rImg = t.rImg; mip = t.mip; brMip = t.brMip;
    }
}
