package code.Gameplay;

import code.AI.Bot;
import code.AI.Player;
import code.AI.misc.BloodDot;
import code.AI.misc.Splinter;
import code.Collision.Ray;
import code.Gameplay.Map.Character;
import code.Gameplay.Map.House;
import code.Gameplay.Objects.GameObject;
import code.Gameplay.Objects.MeshObject;
import code.HUD.DeveloperMenu;
import code.Math.FastMath;
import code.Math.MathUtils2;
import code.Math.Matrix;
import code.Math.Vector3D;
import code.Rendering.DirectX7;
import code.Rendering.Meshes.Polygon3V;
import code.Rendering.Meshes.Polygon4V;
import code.Rendering.RenderObject;
import code.utils.Asset;
import code.utils.FrameClock;
import code.utils.QFPS;
import code.utils.ImageResize;
import code.utils.Main;
import code.utils.Sound;
import java.util.Vector;
import javax.microedition.lcdui.Graphics;
import javax.microedition.lcdui.Image;
import javax.microedition.lcdui.game.Sprite;

public final class Weapon {

    public static final Splinter splinter = new Splinter();
    private static final Ray ray = new Ray();
    private final short damageValue; // Урон от выстрела
    private final short delay; // Задержка между выстрелами
    private final short shotTime; // Продолжительность выстрела
    // Кол-во кадров прорисованных во время выстрела и после; -256 (= -1.0) -
    // нет выстрела. ARM9: переведено в int Q8, покадровые float-сложения и
    // сравнения исчезли; semantics прежний: 0 = старт выстрела, >0 = анимация
    // выстрела, < -256 = откат задержки.
    public int frame = -256;
    private final String fileWeapon, fileFire;
    public String fileSight, fileSightWeapon;
    public String filePatron, filePatronLow;
    private final float kW; // коэф. смещения вспышки по горизонтали относительно правого нижнего угла спрайта оружия
    private final float kH; // коэф. смещения вспышки по вертикали
    public boolean patronbuy = true;
    private Image imgWeapon, imgFire;
    private Image sight, sightWeapon;
    public Image imgPatron, imgPatronLow;
	public int lowPatronAmount = 20;
    private long distance = 999999999L;
    public boolean meleeAnim = false;
    private short dx_fire = 1; // смещение вспышки по горизонтали относительно правого нижнего угла спрайта оружия
    private short dy_fire = 1; // смещение вспышки по вертикали
    public short dx_max = 0; // максимально возможное dx
    public short dy_max = 0; // максимально возможное dy
    private short dx = 0; // смещение спрайта оружия по горизонтали (от левого нижнего угла) в текущем кадре
    private short dy = 0; // смещение спрайта оружия по вертикали (от левого нижнего угла) в текущем кадре
    private short widthShift = 2; // смещение смешения оружия по горизонтали при ходьбе
    private short heightShift = 5; // смещение смешения оружия по вертикали при ходьбе
    private boolean twoHands = false; // Оружие в двух руках
    public boolean leftHand = false;
    private boolean shake = false; // Тряска оружия
    public boolean newanim = false;
    public Magazine magazine;
    public int stdFov, zoomFov;
    public boolean hasZoom;
    public String shoot = null;
    public String reload = null;
    public boolean canShoot = true;
    // кэш звуков — 1 Asset.getSound при создании оружия вместо 3× Hashtable на выстрел
    private Sound shootSnd = null;
    private Sound reloadSnd = null;
    private int cachedVolume = -1;
    private long lastShootMs = 0;
    public boolean ignoreSightOnDraw = false;
    public int attackIntensity = 256;   // Q8: 1.0 = 256 (было float 1.0F/5.0F)
    public boolean debugWeapon = false;

    public int weaponId = 1;
    public boolean customPos = false;
    public float customPosX = 1.0F;
    public boolean centreAlign = false;
    public boolean shootLight = true;
    
	public float ammoPriceFactor = 1 / 3f;
	public int ammoBundled = 100, ammoInShop = 100;

    public Weapon(String fileWeapon, String fileFire, float kW, float kH, int damageValue, int delay, int shotTime, boolean twoHands, int capacity, int reloadTime, long distance, boolean pb, int weaponId) {
        this.distance = distance;
        this.patronbuy = pb;
        this.fileWeapon = fileWeapon;
        this.fileFire = fileFire;
        this.kW = kW;
        this.kH = kH;
        this.damageValue = (short) damageValue;
        this.delay = (short) delay;
        this.shotTime = (short) shotTime;
        this.twoHands = twoHands;
        magazine = new Magazine(capacity, reloadTime);
        newanim = false;
        this.weaponId = weaponId;
        stdFov = Main.stdFov;
        zoomFov = Main.zoomFov;
        hasZoom = Main.hasZoom;
    }

    public final void reset() {
        imgWeapon = imgFire = sight = sightWeapon = null;
    }

    // вызывается WeaponCreator после установки shoot/reload — кэширует Sound 1 раз
    public final void cacheSounds() {
        if (shoot != null) shootSnd = Asset.getSound(shoot);
        else shootSnd = null;
        if (reload != null) reloadSnd = Asset.getSound(reload);
        else reloadSnd = null;
        cachedVolume = -1;
    }

    // ?
    public final void createSprite(int width_g3d, int height_g3d) {
        float coof=(float) (height_g3d) / (256.0F);
        float coof2=(float) (width_g3d) / (240.0F);
        if(customPos || !Main.resizeWeapons) coof2=coof;
        
        if(fileWeapon != null) {
            imgWeapon = ImageResize.createImage(fileWeapon, coof2, coof);
            this.dx_fire = (short) ((int) ((float) imgWeapon.getWidth() * kW));
            this.dy_fire = (short) ((int) ((float) imgWeapon.getHeight() * kH));
            this.dx_max = (short) (imgWeapon.getWidth() / 5);
            this.dy_max = (short) (imgWeapon.getHeight() / 5);
            if(attackIntensity > 256) {
                dx_max = (short) (imgWeapon.getWidth() / 2);
                dy_max = (short) (imgWeapon.getHeight() / 2);
            }
        }
        
        if(fileFire != null) imgFire = ImageResize.createImage(fileFire, coof2, coof);
    }

    private void createSights(int width, int height) {
        float coof = (float) (height) / (256.0F);
        if (sight == null && fileSight != null) 
            sight = ImageResize.createImage(fileSight, width, height);
            
        if (sightWeapon == null && fileSightWeapon != null) 
            sightWeapon = ImageResize.createImage(fileSightWeapon, coof, coof);
    }

    // true, если происходит выстрел
    private boolean isFire() {
        return frame >= 0;
    }

    public short getDamageValue() {
        return damageValue;
    }
    public final void draw(Graphics g, int x, int y, int width, int height) {
        if (imgWeapon == null && fileWeapon != null) createSprite(width, height);
        
        if ((sight == null && fileSight != null) || (sightWeapon == null && fileSightWeapon != null)) 
            createSights(width, height);
        
        short dxb, dxmb;
        dxb = dx;
        dxmb = dx_max;
        if (meleeAnim) {
            dx = (short) (dx_max - dx);
            dy = (short) (dy_max - dy);
        }
        
        int oldWidth=width;
        if (customPos) {
            x = (int) ((width - (height * 240 / 256)) * customPosX / 2);
            width = (int) (height * 240 * customPosX / 256);
        } else {
            x = 0;
        }
        if (centreAlign && imgWeapon != null) x += imgWeapon.getWidth() / 2;
        

        if (!newanim) {
            if (twoHands || !leftHand) {
            if (isFire()) {
                if (imgFire != null) 
                    g.drawImage(imgFire, width - dx_fire + dx + x, height - dy_fire + dy + y, 3); // 3=2+1 = VCENTER+HCENTER
                
            }
            if(imgWeapon != null) 
                g.drawImage(imgWeapon, width + dx + x, height + dy + y, 40); // 40=32+8 = BOTTOM+RIGHT
            }
            
            if (twoHands || leftHand) {
                if (isFire() && imgFire != null) 
                        g.drawRegion(imgFire, 0, 0, imgFire.getWidth(), imgFire.getHeight(), 2, oldWidth-(width - dx_fire + dx + x), height - dy_fire + dy + y, 3); // 3=2+1 = VCENTER+HCENTER
                
                if(imgWeapon != null) 
                    g.drawRegion(imgWeapon, 0, 0, imgWeapon.getWidth(), imgWeapon.getHeight(), 2, oldWidth-(width + dx + x), height + dy + y, 36); // 36=32+4 = BOTTOM+LEFT
            }
        } else {
            if (twoHands || !leftHand) {
            if (isFire()) {
                if(imgFire != null) 
                    g.drawImage(imgFire, width + dx + x, height + dy + y, 40); // 40=32+8 = BOTTOM+RIGHT
            } else if(imgWeapon != null) {
                g.drawImage(imgWeapon, width + dx + x, height + dy + y, 40); // 40=32+8 = BOTTOM+RIGHT
            }
            }

            if (twoHands || leftHand) {
                if (isFire()) {
                    if (imgFire != null) 
                        g.drawRegion(imgFire, 0, 0, imgFire.getWidth(), imgFire.getHeight(), 2, oldWidth-(width + dx + x), height + dy + y, 36);// 3=2+1 = VCENTER+HCENTER
                } else if(imgWeapon != null) {
                    g.drawRegion(imgWeapon, 0, 0, imgWeapon.getWidth(), imgWeapon.getHeight(), 2, oldWidth-(width + dx + x), height + dy + y, 36); // 36=32+4 = BOTTOM+LEFT
                }
            }
        }
        if (meleeAnim) dy = (short) (dy_max - dy);
        dx_max = dxmb;
        dx = dxb;

    }

    public final void drawSight(Graphics g, int x, int y, int width, int height) {
        if (ignoreSightOnDraw) draw(g, x, y, width, height);
        
        if ((sight == null && fileSight != null) || (sightWeapon == null && fileSightWeapon != null)) 
            createSights(width, height);
        
        if (sight == null && sightWeapon == null) return;
        
        if (meleeAnim) {
            dx = (short) (dx_max - dx);
            dy = (short) (dy_max - dy);
        }
        
        if (sightWeapon != null) {
            if (!twoHands) {
                g.drawImage(sightWeapon, width / 2, height + y + dy, Graphics.BOTTOM | Graphics.HCENTER);
            } else {
                g.drawImage(sightWeapon, width / 2, height + y + dy, Graphics.BOTTOM | Graphics.LEFT);
                g.drawRegion(sightWeapon, 0, 0, sightWeapon.getWidth(), sightWeapon.getHeight(), Sprite.TRANS_MIRROR, width / 2, height + y + dy, Graphics.BOTTOM | Graphics.RIGHT);
            }
        }
        if (sight != null) g.drawImage(sight, 0, y, Graphics.TOP | Graphics.LEFT);
        
        if (meleeAnim) {
            dx = (short) (dx_max - dx);
            dy = (short) (dy_max - dy);
        }
    }

    public void renderSplinter(DirectX7 g3d) {
        if (splinter.isShatters()) splinter.render(g3d, 1500);
    }

    public final void enableShake() {
        shake = true;
    }

    public final int getRounds() {
        return magazine.rounds;
    }

    public int getAmmo() {
        return magazine.ammo;
    }

    public void setAmmo(int number) {
        magazine.setAmmo(number);
        magazine.recount();
    }

    // true, если нужно перезаряжаться (продолжать перезарядку)
    public final boolean isReloading() {
        return magazine.isReloading();
    }

    public final int reloadingPercentage() {
        return magazine.percentage();
    }

    // Анимация ходьбы. Нанисение урона врагу. Задание точки столкновения осколка выстрела (splinter).
    // Возвращает ссылку на врага, если он убит, иначе null
    public final GameObject update(House house, GameObject player) {
        if (canShoot) magazine.update();
        
        int anima = 29; //wrong wrong wrong
        if (attackIntensity > 256) anima = 17;
        
        boolean fire = (frame == 0);
        if (isFire() && canShoot) {
            // было: frame += ft/50f; теперь ft*256/50 с округлением (div50)
            frame += FastMath.div50((QFPS.frameTime << 8) + 25);
            if (frame > shotTime << 8) frame = -delay << 8;
        }

        if (frame < -256) {
            // было: frame += ft/16.6f (wrong QFPS fix); ft/16.6 = ft*5/83,
            // в Q8 с округлением: (ft*1280 + 41)/83
            frame += (QFPS.frameTime * 1280 + 41) / 83;
            if (frame > -256) frame = -256;
            
        }

        if (isFire() && canShoot) {
            // attackIntensity в Q8: *ai>>8; для штатных 1.0 и 5.0 произведение
            // целое, поэтому dx/dy совпадают с float-версией бит-в-бит
            dx = (short) (dx + ((Math.abs(widthShift) << 1) * QFPS.frameTime / anima * attackIntensity >> 8));
            dy = (short) (dy + ((Math.abs(heightShift) << 1) * QFPS.frameTime / anima * attackIntensity >> 8));
        }

        if (shake && frame >= -256) {
            if (anima != 17) {
                dx += (byte) (widthShift * QFPS.frameTime / anima);
                dy += (byte) (heightShift * QFPS.frameTime / anima);
            }
            shake = false;
        } else {
            dx = (short) (dx + -dx * QFPS.frameTime / anima / 6);
            dy = (short) (dy + -dy * QFPS.frameTime / anima / 6);
        }

        if (dy <= 0) {
            dy = 0;
            heightShift = (short) (-heightShift);
        }

        if (dy > dy_max) {
            dy = dy_max;
            heightShift = (short) (-heightShift);
        }

        if (dx <= 0) {
            dx = 0;
            widthShift = (short) (-widthShift);
        }

        if (dx >= dx_max) {
            dx = dx_max;
            widthShift = (short) (-widthShift);
        }

        if (fire && canShoot) {
            Matrix mat = player.getCharacter().getTransform();
            ray.reset();
            Vector3D start = ray.getStart();
            Vector3D end = ray.getDir();
            start.set(mat.m03, mat.m13 + ((Player)player).getEyesHeight(), mat.m23);
            end.set(-mat.m02 << 1, -mat.m12 << 1, -mat.m22 << 1);
            ray.reset();
            house.rayCast(player.getPart(), ray, true);
            if (ray.isCollision()) end.setLengthFast(ray.getDistance());

            GameObject pobj = player;
            Character pchar = player.getCharacter();

            GameObject damagedEnemy = null;
            long dist = Integer.MAX_VALUE;
            Vector objects = house.getObjects();
            Vector3D headPos = new Vector3D();
            final long maxDist2 = distance * distance;
            final int objCount = objects.size();

            for (int var8 = 0; var8 < objCount; ++var8) {
                Object raw = objects.elementAt(var8);
                if (!(raw instanceof GameObject)) continue;
                GameObject obj = (GameObject) raw;
                if(obj instanceof MeshObject && ((MeshObject)obj).ignoreWeaponRayCast) continue;
                if (obj == pobj || obj.isDead()) continue;
                Character chr = obj.getCharacter();
                // ранний отсеч по дистанции без distanceToRay — далёкие боты не считаем вообще
                if (chr.distance(pchar) > maxDist2) continue;
                Matrix mat2 = chr.getTransform();
                headPos.set(mat2.m03, mat2.m13 + chr.getHeight(), mat2.m23);
                int radius = chr.getRadius();
                if (MathUtils2.distanceToRay(headPos, start, end) >= radius * radius) continue;
                int x = headPos.x - start.x;
                int y = headPos.y - start.y;
                int z = headPos.z - start.z;
                long dist2 = (long) x * (long) x + (long) y * (long) y + (long) z * (long) z;
                if (dist2 < dist) {
                    damagedEnemy = obj;
                    dist = dist2;
                }
            }

            fire = damagedEnemy != null;
            boolean damaged = false;
            if (fire) {
                if (damagedEnemy.getCharacter().distance(pchar) < distance * distance) {
                    damaged = damagedEnemy.damage(player, damageValue);
                    if (damaged) {
                        // красная точка вместо спрайта крови — дешево
                        int hx = damagedEnemy.getCharacter().getTransform().m03;
                        int hy = damagedEnemy.getCharacter().getTransform().m13 + damagedEnemy.getCharacter().getHeight() / 2;
                        int hz = damagedEnemy.getCharacter().getTransform().m23;
                        BloodDot.spawn(hx, hy, hz);
                    }
                }
            }

            if (ray.isCollision()) {
                Vector3D colPoint = ray.getCollisionPoint();
                if (!fire && ray.getDistance() < distance) splinter.set(colPoint.x, colPoint.y, colPoint.z);
                
                if (DeveloperMenu.debugMode && (debugWeapon || DeveloperMenu.showShootCollision)) {
                    System.out.println("Shoot Collision: "+colPoint.x + "," + colPoint.y + "," + colPoint.z);
                }
                
            }

            if(damaged) return damagedEnemy;
        }
        return null;
    }

    //? Если есть патроны в магазине, начать анимацию выстрела и пересчитаь кол-во патронов в магазине, иначе начать перезарядку.
    public final boolean fire(DirectX7 g3d) {
        if (!canShoot) return false;
        
        if (patronbuy == false) {
            magazine.addAmmo(1);
            magazine.takeRounds(-1);
            if (twoHands) {
                magazine.addAmmo(1);
                magazine.takeRounds(-1);
            }
        }

        if (frame == -256) {
            if (magazine.rounds > 0) {
                frame = 0;
                if (shootLight) g3d.shootIntensity = g3d.shootLength = shotTime * 90;
                
                if (shoot != null && Main.isSounds && Main.sounds != 0) {
                    // кэш: без Hashtable, громкость только при смене, троттл 60мс от хрипа автомата
                    long now = FrameClock.time();
                    if (now - lastShootMs >= 60) {
                        if (shootSnd == null && shoot != null) shootSnd = Asset.getSound(shoot);
                        if (shootSnd != null) {
                            if (cachedVolume != Main.sounds) { shootSnd.setVolume(Main.sounds); cachedVolume = Main.sounds; }
                            // перезапуск без stop(): setMediaTime(0)+start достаточно, stop лишь рвал буфер
                            try { shootSnd.start(0); } catch (Exception ignored) {}
                            lastShootMs = now;
                        }
                    }
                    // прервать звук перезарядки если играл
                    if (reloadSnd == null && reload != null) reloadSnd = Asset.getSound(reload);
                    if (reloadSnd != null) { try { reloadSnd.stop(); } catch (Exception ignored) {} }
                }

                magazine.takeRounds(twoHands ? 2 : 1);
                return true;
            }

            if (!magazine.isReloading()) {
                magazine.reload();
                if (magazine.isReloading() && reload != null && Main.isSounds && Main.sounds != 0) {
                    if (reloadSnd == null) reloadSnd = Asset.getSound(reload);
                    if (reloadSnd != null) {
                        if (cachedVolume != Main.sounds) { reloadSnd.setVolume(Main.sounds); cachedVolume = Main.sounds; }
                        try { reloadSnd.start(0); } catch (Exception ignored) {}
                    }
                }
            }
        }

        return false;
    }
    public final boolean isTwoHands() {
        return twoHands;
    }
    public final void addAmmo(int number) {
        magazine.addAmmo(number);
    }

}
