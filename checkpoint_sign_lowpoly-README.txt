Low-poly military checkpoint sign

Files
- checkpoint_sign_lowpoly.3d — the sign model.
- checkpoint_sign_atlas.png — compact 256x256 atlas, assembled from only the needed pieces of the supplied prop_ukazatel texture.

Model: one mesh, 16 vertices, 0 triangles, 12 quads; all polygons use texture slot 0.
Approximate dimensions: landscape plate 1014 x 500 x 40 units; square post 120 x 120 units; overall height 1750 units. The origin is at ground level under the sign center (X=0); the post sits behind the plate. The sign front faces +Z.

Packed atlas layout (all 256x256 pixels are assigned):
- V=0..107: rusty stand/post texture, rotated 90 degrees to pack tightly.
- V=108..235: only the middle "СТОП! ВОЕННЫЙ БЛОКПОСТ ПРИГОТОВИТЬ ДОКУМЕНТЫ!" panel, enlarged with nearest-neighbour sampling to preserve its 2:1 proportions.
- V=236..255: the orange/rust border strip for the plate edges.
The unrelated upper "ВЕДЁТСЯ ОГОНЬ" and lower "МИНЫ! MINES!" sections are excluded. Assign checkpoint_sign_atlas.png to slot 0.
