Черновой уровень ЧАЭС (draft)
=============================

Сгенерировано scripts/build_chaes_draft.py (детерминированно, фиксированный seed).
Проверка и превью: python3 scripts/chaes_check.py

Файлы
-----
- configs/chaes/level14.txt                        - конфиг уровня (CP1251)
- configs/chaes/gamedata/maps/chaes/chaes_draft.3d - world-модель (формат Quantum .3d)
- configs/chaes/gamedata/maps/chaes/chaes_atlas.png- черновой атлас 256x256 (процедурный)
- chaes_draft/preview_*.png                        - превью (программный растерайзер)
- configs/chaes/                                   - готовый каталог для --resource-overlay

Каждый меш .3d = одна комната движка (Room.createFrom3d). Волдинг CCW снаружи
(нормаль правой руки наружу, y-up) — как в CBlock1_00.3d / checkpoint_sign_lowpoly.3d.
Юниты мира = миллиметры (уровень глаз игрока 1503); модель в масштабе 1/24,
в конфиге WORLD_SCALE=24.

Геометрия и бюджет
------------------
  ground           quads=  324 tris=   0 verts=  400  tri-equiv=  648
  u4_sarcophagus   quads= 1016 tris=  22 verts= 1482  tri-equiv= 2054
  u1_block         quads=  308 tris=   0 verts=  364  tri-equiv=  616
  u2_u3            quads=  150 tris=   0 verts=  188  tri-equiv=  300
  vent_stack       quads=   21 tris=  32 verts=   44  tri-equiv=   74
  cooling_towers   quads=  160 tris=  40 verts=  246  tri-equiv=  360
  admin            quads=   66 tris=   0 verts=   96  tri-equiv=  132
  checkpoint       quads=   28 tris=   0 verts=   48  tri-equiv=   56
  fence            quads=  166 tris=   0 verts=  250  tri-equiv=  332
  misc_yard        quads=  142 tris=   0 verts=  235  tri-equiv=  284
  portals          quads=    9 tris=   0 verts=   36  tri-equiv=   18
  ИТОГО tri-equiv: 4874

Раскладка: основной бюджет - 4-й блок со старым саркофагом (арка, обрушенная
гребёнка западного фасада, мачта вентиляции, машинный зал), затем 1-й блок,
затем труба, градирни, АБК, КПП, забор, двор с трансформаторами и трубами.
Запас бюджета (~10000 треугольников уровня) оставлен под вашу детализацию -
в первую очередь в u4_sarcophagus.

Черновые текстуры: процедурный атлас (бетон, ржавчина, металл, асфальт,
трава, стекло, предупреждающие полосы, панель саркофага, кирпич, бетон градирен,
полосы трубы, щебень). UV-байты 1:1 на блоки атласа (тексель = uv*size >> 8).
Весь мир — один текстурный слот (slot 0): единственный атлас в WORLD_TEXTURE,
все полигоны модели с material 0, других слотов нет.

Структура для движка (HouseCreator): каждый меш — комната, ПОСЛЕДНИЙ меш —
порталы (квады-связи между комнатами, в полигон-рендер не попадают). Портал
связывает две комнаты, если его вершины совпадают с вершинами обеих (допуск 25
мировых единиц). У нас: земля — комната 0, здания — комнаты, последний меш —
силуэтные порталы здание↔земля (они же окно видимости для портального отсчёта).

Сборка в игру
-------------
Сборка test/game jar с оверлеем (см. res/README.md):
  python3 scripts/build_cldc.py --ecj-jar ... --api-dir ... --proguard-jar ... \
      --resource-archive '<путь к q 92 20251201y.jar.zip>' \
      --resource-overlay configs/chaes ...
Ресурсы уровня попадут в jar как /level14.txt и /gamedata/maps/chaes/*.
Проба уровней: tests/m3g/StlkrLevelsProbe.java с -Dlevel.probe=14.

Чего ещё нет (черновик)
-----------------------
- Лайтмапы: запечь оффлайн-лайтмаппером (см. docs/blink_light.md, readme
  lightmapper.txt в ресурсах) и выставить LIGHTMAP=<файл>.vla.
- Молния: включается механиками игры; на уровне дождь задан (WEATHER=RAIN).
- Объекты: КПП-укреля, ежи и т.п. добавляются секциями [OBJECT] с MODEL=.
- Коллизии/порталы: считаются движком (CHUNK_SIZE/CHUNK_COLLISION_SIZE);
  старт игрока лежит на меше ground - проверка startRoom пройдена.
- Детализация: щёлкать бюджетом в u4_sarcophagus (фасад, обвал, кровля).
