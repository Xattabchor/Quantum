#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal .3d parser (format contract used by chaes_check.py).

Format (big-endian):
  i32 nmeshes
  per mesh:
    i16 nv; nv * 3*i16 (x, y, z)          -- int16 model units
    i16 ntris;  per tri:  3*i16 indices, 6 uv bytes (u, v per corner)
    i16 nquads; per quad: 4*i16 indices, 8 uv bytes
  index == -32768 starts a material switch: i16 mat_id follows, then the
  real index; the material applies to this and all following polys.

parse3d(path) -> {'meshes': [{'verts': [(x, y, z)],
                              'tris':  [rec, ...],
                              'quads': [rec, ...]}]}
  rec = (k, k, 0, mat, (i0, i1, i2[, i3]), uv_bytes)
  - rec[3] material in force for this poly (after its own marker, if any)
  - rec[4] vertex indices
  - rec[5] raw uv bytes, two per corner (engine: texel = byte * size >> 8)
The whole file must be consumed; a trailing remainder raises AssertionError.
"""
import struct


def parse3d(path):
    data = open(path, 'rb').read()
    off = 0

    def i16():
        nonlocal off
        v = struct.unpack_from('>h', data, off)[0]
        off += 2
        return v

    nmeshes = struct.unpack_from('>i', data, 0)[0]
    off = 4
    meshes = []
    for _ in range(nmeshes):
        nv = i16()
        verts = [(i16(), i16(), i16()) for _ in range(nv)]
        tris, quads = [], []
        cur_mat = 0

        def read_poly(k, dest):
            nonlocal off, cur_mat
            idx = []
            marker = None
            for _ in range(k):
                v = i16()
                if v == -32768:
                    marker = i16()
                    idx.append(i16())
                else:
                    idx.append(v)
            if marker is not None:
                cur_mat = marker
            uv = bytes(data[off:off + 2 * k])
            off += 2 * k
            dest.append((k, k, 0, cur_mat, tuple(idx), uv))

        ntris = i16()
        for _ in range(ntris):
            read_poly(3, tris)
        nquads = i16()
        for _ in range(nquads):
            read_poly(4, quads)
        meshes.append({'verts': verts, 'tris': tris, 'quads': quads})
    assert off == len(data), 'trailing bytes: consumed %d of %d' % (off, len(data))
    return {'meshes': meshes}
