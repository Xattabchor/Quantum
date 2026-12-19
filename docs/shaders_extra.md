# Шейдеры 27–40 + пост-эффекты (семейство «Все»)

Три патча поверх night_vision: `blend_extra.patch` (режимы 27–36),
`geo_shaders.patch` (режимы 37–40), `post_effects.patch` (пост-обработка
кадра, ключ `POST=`). Сборка: `Quantum_dmode14.jar` (все патчи),
`Quantum_lightning.jar` (без blink).

## A. Режимы смешивания 27–36 (drawmode в имени текстуры: `имя.bmp;27`)

Как семья 16–26: `bri` = синий канал текселя, pr/pg/pb — каналы фона.
Методы `paint_*` / `paintPers_*`, диспетчеры TexturingAffine/TexturingPers.

| # | имя | формула (на канал) | цена/пиксель |
|---|-----|--------------------|--------------|
| 27 | exclusion | `v+b−(v·b>>7)` — мягкий difference | ~14 ops, 1–2% |
| 28 | divide | `v·255/bri` (INV-ЛУТ) | ~20 ops, 2–3% |
| 29 | reflect | `v²/(255−bri)` — блики | ~20 ops, 2–3% |
| 30 | vivid light | dodge/burn ×2 (ветка bri<128) | ~25 ops, 2–4% |
| 31 | linear light | `v+2·bri−255` | ~15 ops, 2% |
| 32 | grain extract | `clamp(v−bri+128)` — тиснение | ~13 ops, 1–2% |
| 33 | grain merge | `clamp(v+bri−128)` | ~13 ops, 1–2% |
| 34 | hard mix | порог `v+bri≥255` | ~12 ops, 1–2% |
| 35 | negation | `255−\|255−v−bri\|` | ~14 ops, 2% |
| 36 | average | `(v+bri)>>1` | ~11 ops, 1–2% |

Цена дана для полноэкранного полигона (240×320); вне полигона — 0.

## B. Гео-шейдеры 37–40 (drawmode в имени текстуры)

| # | имя | что делает | цена |
|---|-----|-----------|------|
| 37 | haze | UV-волна по строкам (синус-ЛУТ, время) — дымка/рябь | +2 ЛУТа/строку ≈ 0 поверх opaque |
| 38 | bump | саморельеф: 2-я выборка текселя со смещением по его же R/G | ~18 ops/пиксель, 2–3% |
| 39 | env | хром-маткап: UV из отражения луча о нормаль (invers-camera), per-polygon | +60 ops/полигон ≈ ≤1% кадра |
| 40 | toon | квантизация света вершин в 4 ступени (как режим 5, свет округлён) | +50 ops/полигон ≈ ≤0.5% |

Примечания:
- haze/bump — клоны paintAffine_0 / paintMiniTrianglePers_0 (старые
  пейнеры не тронуты); line_bump — общий пиксельный раннер.
- env: нормаль мира → камера (invCamera, fp 14), отражение луча
  взгляда → UV один на полигон (фасеточный хром, PS1-стиль).
  Маршрутизируется в режим 0 (текстура рисуется «как есть»).
- toon маршрутизируется в режим 5 (свет), af..cb округляются до
  0/64/128/192/255.

## C. Пост-эффекты кадра (ключ `POST=` в конфиге уровня)

Работает на 3D-буфере (HUD не трогает), после ночного прицела.

| POST= | эффект | цена/кадр |
|-------|--------|-----------|
| THERMAL | тепловизор white-hot (палитра по яркости, ЛУТ) | ~12 ops/px, 6–10% |
| THERMAL_RED | тепловизор red-hot | ~12 ops/px, 6–10% |
| SCANLINES | CRT-строки (чётные строки /2) | ~2 ops/px, ~1% |
| POSTERIZE | постеризация в 4 уровня/канал (packed) | ~6 ops/px, 3–5% |
| SEPIA | сепия (luma × 232/200/160) | ~14 ops/px, 6–8% |
| GRAYSCALE | ч/б (luma) | ~10 ops/px, 5–6% |
| RED_PULSE | пульсирующая красная вспышка (треугольная волна) | ~11 ops/px, 6–8% |

Пример: `POST=SCANLINES` (или `POST=3`). Можно вместе с `NIGHT=1`
(зелёный + пост-эффект). Вне кадра/в меню не применяется.

## Патчи и сборка

```
PATCHES = [dmode14, blink, lightning, mode15_mul, night_vision,
           blend_extra, geo_shaders, post_effects]
```

Генераторы: `scripts/gen_blend27.py` (27–36, клоны paint_diff),
`scripts/gen_geo37.py` (37–40 + хуки). Исходники:
src/code/Rendering/Texturing{Affine,Pers}.java,
src/code/Gameplay/{GameScreen,LevelLoader}.java.
