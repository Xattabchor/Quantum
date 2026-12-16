# DMODE 14 — подключение к софт-рендеру Quantum

**DMODE 14** — новый режим рендера: **текстура + преломление**.
Берёт преломление режима 7 (`paintPers_glass`: R/G текстуры смещают выборку
фона — «иллюзия многомерности») и **добавляет рисование самой текстуры**
(смесь 50/50 с преломлённым фоном). Чёрный texel (`0`) — cutout-дырка,
как в режиме 0.

Работает в **софт-рендере** (TexturingPers / TexturingAffine). M3G-путь
не затрагивается. Включается в конфиге уровня:

```ini
DMODE = 14
```

---

## Что менять

Меняются ровно **два файла** (TexturingFloors.java и остальные — не трогаются):

| Файл | Что добавлено |
|---|---|
| `src/code/Rendering/TexturingPers.java` | `case 14` в **обоих** `switch (dmode)` (перспективный растр) + метод `paintPers_glass_tex` |
| `src/code/Rendering/TexturingAffine.java` | `case 14` в `switch` (аффинный растр) + метод `paint_glass_tex` |

---

## Способ А — патч (рекомендуется)

Файл патча: [`downloads/dmode14_softrender.patch`](../downloads/dmode14_softrender.patch)
(сделан против основного репозитория — master == rmn20/Quantum, файлы идентичны).

```sh
cd <корень репозитория софт-кванта>
git apply downloads/dmode14_softrender.patch
# или, если git нет:
patch -p1 < downloads/dmode14_softrender.patch
```

## Способ Б — заменить файлы целиком

Если ваши `TexturingPers.java` / `TexturingAffine.java` совпадают с основным
репозиторием, просто скопируйте поверх наши версии (они = оригинал + DMODE 14):

- `src/code/Rendering/TexturingPers.java`
- `src/code/Rendering/TexturingAffine.java`

(в этом репозитории они уже закоммичены: SHA `e242fe8`)

## Способ В — вручную

1. В `TexturingPers.java` в **обоих** `switch (dmode)` после блока `case 7`
   добавьте копию блока с `case 14:` и вызовом `paintPers_glass_tex(...)`
   (аргументы — те же, что у `paintPers_glass`).
2. В `TexturingAffine.java` в `switch` после `case 7` добавьте
   `case 14:{ paint_glass_tex(g3d,texture,a,au,av,b,bu,bv,c,cu,cv,fogc,sz2); break; }`
3. Скопируйте методы `paintPers_glass` → `paintPers_glass_tex` и
   `paint_glass` → `paint_glass_tex` (имена поменять), заменив пиксельное
   ядро (см. ниже) во всех местах.

---

## Пиксельное ядро (вся суть)

Было (режим 7 — только преломление):

```java
col = tex[...];
coord = ((((col & 0xff0000) - 0x800000) * scale) >> 24)
      + ((((col & 0xff00) - 0x8000) * scale) >> 16) * w + x1;
if(coord < 0) rgb[x1] = rgb[0];
else if(coord > g3dlen) rgb[x1] = rgb[g3dlen];
else rgb[x1] = rgb[coord];
```

Стало (DMODE 14 — преломление + текстура):

```java
col = tex[...];
if (col != 0) { // DMODE 14: texture preserved, refraction like mode 7
    coord = ((((col & 0xff0000) - 0x800000) * scale) >> 24)
          + ((((col & 0xff00) - 0x8000) * scale) >> 16) * w + x1;
    if(coord < 0) coord = 0;
    else if(coord > g3dlen) coord = g3dlen;
    rgb[x1] = ((col >>> 2) & 0x3f3f3f) * 3 + ((rgb[coord] >>> 2) & 0x3f3f3f);
}
```

Семантика:
* R/G текстуры — смещение преломления (как в режиме 7), масштаб `scale` тот же;
* `col == 0` — пиксель не пишется (дырка, как в режиме 0);
* смесь **75/25** текстура/отражение (`((col>>>2)&0x3f3f3f)*3 + ((bg>>>2)&0x3f3f3f)`) — отражение слабое, как на чёрном лаке.

### Если хочется другой баланс

Последняя строка — единственное, что нужно менять:

* сильнее текстура: `rgb[x1] = ((col >>> 2) & 0x3f3f3f) * 3 ...` или просто `rgb[x1] = col;` (только текстура);
* сильнее/слабее отражение: меняет доля `rgb[coord]` (сейчас 1/4);
* модуляция («витраж»): `rgb[x1] = (((col & 0xFEFEFE) * (rgb[coord] | 0x010101)) >> 8) ...` — текстура тонирует фон;
* своя непрозрачность по texel — использовать синий канал (в преломлении он не занят).

---

## Проверка

* демо пиксельной математики (фон | текстура | режим 7 | DMODE 14):
  `python3 scripts/dmode14_demo.py [фон.jpg]` → `diagnostics/_dmode14_demo.png`;
* в игре: уровень с `DMODE=14`, материал с текстурой (R/G — «толщина» стекла
  около 128 = без смещения).

Файлы в этом репозитории (SHA `e242fe8`):
`src/code/Rendering/TexturingPers.java`, `src/code/Rendering/TexturingAffine.java`,
`src/code/Rendering/TexturingFloors.java` (восстановлен как зависимость, без правок),
`scripts/dmode14_demo.py`, `downloads/dmode14_softrender.patch`.
