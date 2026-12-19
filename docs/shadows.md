# SHADOWMAP+PCF — тени динамических объектов (шадоумап + PCF)

Заказ: «Шадоумап+ pcf» (после меню цен: 15–25% кадра) — тени от динамических
объектов на пол, как можно дешевле, не сломав рендер. Статические .vla-лайтмапы
НЕ трогаются вообще: теневая модель отдельная, накладывается только на пиксели
пола при отрисовке.

## Как работает

1. **Проход глубины** (GameScreen, после `BlinkLight.tick()`, только вне
   `l2dRoomRendering`): `ShadowMap.begin(px, py, pz)` ставит орто-камеру теней
   (right/up из cross-произведений, `lightDir=(500,1000,250)` fp14,
   нормализация isqrt); для каждого NPC-меша `ShadowMap.raster(meshImage,
   transform)` растеризует треугольники (Polygon3V/4V) в карту глубины
   64×64 (по умолчанию), `dp()` — аналитическая глубина плоскости (аффинна);
   сохраняется только min-depth (ближайший к свету). Скользящая тень — на
   плоскости пола под ногами игрока (`planeY`).
2. **Карта покрытия**: `ShadowMap.finish()` — сравнение каждой ячейки с
   глубиной (`bias 64`), PCF 2×2 (4 суб-луча ±¼ тайла) + blur 3×3 (1-2-1 /10) →
   `cov[i] = 16 + (s*239)>>8` (16..255; mul ×255/256 = невидимое затемнение
   фоновых пикселей). Итог — мягкие тени (прототип: shadow_proto.png).
3. **Теневые UV на пикселе пола**: шейдерные пиксельные петли
   `paintFloor`/`paintFloor_9_HQ`/`paintFloor_13` (TexturingFloors — base,
   BlinnHQ, rgb-mul; остальные 5 пейнеров пола НЕ тронуты) получают
   span-setup из statics (`shuStart/shvStart...` пишет TexturingPers.paint
   перед каждым switch(dmode)), дальше `shu+=dshus, shv+=dshvs` на пиксель.
   Lookup: `cov[((shv>>>shShift)&maskY)<<wBit | ((shu>>>shShift)&maskX)]`,
   `rgb = packed_mul(col, shs)` — тот же шаблон `&0xFF00FF00/&0x00FF0000`,
   что в DYN_LIGHT (режим 41).
4. **Ветка на спан**: каждая пиксельная петля обёрнута
   `if(!ShadowMap.recv){оригинал}else{теневой клон}`. recv = `enabled &&
   ny<=-4000 && q>999` (пол, по машиночитаемому ny-признаку флоор-полигона).
   Ветка на спан = 0 ops старому пути; без опций (`SHADOWMAP=0`) стоимость
   ровно 0 — новые statics не читаются, switch не тронут.

## Конфиг

```
settings: ...
  SHADOWMAP = 1        # включить тени (0/по умолчанию — выключено)
  SHADOWMAP_SIZE = 64  # размер карты (2^n, 32..256; по умолчанию 64)
```

## Пиксель (теневой клон)

```
shres = <исходное выражение>;          // сайд-эффекты (f+=df2, rC+=dr2...) один раз
shu += dshus; shv += dshvs;
shs = ShadowMap.cov[...];              // nearest-lookup (bilinear — опция позже)
rgb[x1] = (((shres&0xFF00FF)*shs)&0xFF00FF00 | ((shres&0x00FF00)*shs)&0x00FF0000)>>>8;
```

## Цена кадра (расчёт + замер по прототипу)

- Выключено: 0 ops (ветка не вызывается).
- Включено: depth-pass ~1–2% кадра (3–5 мешей × сотни треугольников,
  min-depth); finish с PCF+blur по 64² = 4096×11 ≈ 45K ops раз в кадр (~1%);
  пиксель пола +9–10 ops к обычному (сравнение + сложение каналов + mul);
  база пола ~30–40% кадра → **итого ~10–12% кадра** (в озвученном бюджете
  15–25% для +PCF 2×2).

## Правка глубины (починка «некорректных теней»)

Глубина считается как расстояние ОТ солнца: `d = dot(C − P, unit_light)`
( раньшe было `dot(P − C, light)` — обратный знак: карта почти пустовала,
вместо силуэтов появлялись крапинки акне возле объектов). Тот же знак в
`planeDepthAtTexel` (плюс приведение к точке C — раньшe плоскость считалась
в других константах). Проверка: `scripts/shadow_check.py` → `shadow_check.png`
(пол 8192², тень столба = полоса вдоль света), юнит-смоук `cov min=16`.

## Страховки (после починки вылета)

- Весь теневой проход GameScreen обёрнут в `try/catch(Throwable)` — при любом
  сбое тени один раз выключаются (`enabled=false`), игра продолжается.
- `ShadowMap.raster()` — свой `try/catch(Throwable)` + null-guards
  (`mesh/getMesh/getPolygons/вертексы/character`).
- `ShadowMap.setSize()` приводит размер к степени двойки (иначе битовые маски
  лукапа уходят за пределы `cov[]`).
- Разбор ключей LevelLoader — в `try/catch`, при сбое тени выключены.
- Формат классов jar = 49/47-смесь, идентично рабочим Quantum_dmode14.jar
  (major 49 у пересобранных — так же, как в рабочих сборках).

## Что НЕ покрыто (лимиты)

- **BigZombie** (extends Bot) — не является NPC, проходом глубины не
  растеризуется (как и в DYN_LIGHT).
- Спрайты/партиклы (шарики взрывов, капли) теней не отбрасывают.
- Шейдерные флооры (paintFloor_1.._4, _3_HQ, _6_HQ — haze/bump/noise) тени не
  получают (используются редко; классика — 3 основных пейнера).
- Тени ложатся только на пол (ny<=-4000); стены/потолки не принимают.
- Тень персонажа НЕ растеризуется (только NPC).

## Сборка

```
python3 scripts/build_jar.py downloads/Quantum_shadow.jar \
  downloads/dmode14_softrender.patch downloads/blink_light.patch \
  downloads/lightning_flash.patch downloads/mode15_mul.patch \
  downloads/night_vision.patch downloads/blend_extra.patch \
  downloads/geo_shaders.patch downloads/post_effects.patch \
  downloads/dyn_light.patch downloads/shadow_map.patch
```

`downloads/shadow_map.patch` — 5 файлов: TexturingPers (14 точек вставки),
TexturingFloors (3 функции × span-setup + 2 обёртки), GameScreen (проход),
LevelLoader (ключи), ShadowMap.java (новый). Генератор: `scripts/gen_shadows.py`
(идемпотентен только на чистом дереве; при повторе — восстановить жертв из
origin+9 патчей). Оба jar: `Quantum_shadow.jar` (полный, 156 классов) и
`Quantum_shadow_code.jar` (code-only, 117 классов).

## Проверено

- javac EXIT 0 (все 5 файлов + ShadowMap).
- zipfile-верификация обоих jar: 6/6 ключевых классов, zip цел (testzip OK).
- Юнит-смоук под JVM: begin/tri (вкл. вырожденный)/finish/raster(null) +
  загрузка и инициализация 10 ключевых классов — PASS.
- Прототип `scripts/shadow_proto.py` → `shadow_proto.png`/`shadow_proto_map.png`
  — мягкие тени вдоль света, без блочности (PCF+blur), только на полу.
