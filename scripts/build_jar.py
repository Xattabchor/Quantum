#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка Quantum_dmode14.jar из ОРИГИНАЛЬНОГО master-кода (rmn20/Quantum, 214a3fc)
+ патч DMODE 14 (downloads/dmode14_softrender.patch).

Пайплайн (работает в песочнице Arena: pypi + registry.npmjs.org доступны):
  1. Дерево master:      git archive 214a3fc | tar -x -C /tmp/bt
  2. Патч DMODE 14:      patch -p1 < downloads/dmode14_softrender.patch
  3. javac 1.8.0_131:    npm 'dataslope-tools-jar' (OpenJDK8 tools.jar),
                         запуск через jdk4py JRE 25 с -Dsun.boot.class.path
  4. Стабы CLDC/MIDP:    scripts/j2me_stubs/ (java.* + javax.*) — компилируются
                         вместе с игрой через -sourcepath, В JAR НЕ ВКЛЮЧАЮТСЯ
  5. Упаковка:           классы code/** (115 свежих + 39 оригинальных без
                         исходников: StringTools/IniFile/canvas/...),
                         ресурсы из Quantum_Sym9_Mode9.jar (все, кроме *.class),
                         манифест оригинала (MIDlet-1: Quantum,,code.utils.Main)
  6. Совместимость:      java/lang/StringBuilder -> StringBuffer (в CLDC нет
                         StringBuilder; имена методов совпадают)

КАВЕТЫ (важно):
  - class-файлы target 1.5 (major 49), а не CLDC 47.x — javac8 минимум 1.5.
    Реальному телефону нужен WTK/JWT javac + preverify (в песочнице их нет).
  - preverify не прогнан.
  - Ссылки байткода проверены: только CLDC-1.1 + MIDP-2.0 + JSR-184 (m3g) +
    MMAPI + JSR-75 — всё родное для M3G-телефонов (Sony Ericsson и пр.).
"""
import os, re, shutil, struct, subprocess, sys, tarfile, zipfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BT = '/tmp/bt'
STUBS = os.path.join(ROOT, 'scripts', 'j2me_stubs')
TOOLS_JAR = '/tmp/toolsjar/package/tools.jar'
TOOLS_TGZ = 'https://registry.npmjs.org/dataslope-tools-jar/-/dataslope-tools-jar-1.0.0.tgz'
SRC_JAR = os.path.join(ROOT, 'downloads', 'Quantum_Sym9_Mode9.jar')
OUT_JAR = os.path.join(ROOT, 'downloads', 'Quantum_dmode14.jar')
MASTER_SHA = '214a3fc'
PATCHES = [
    os.path.join(ROOT, 'downloads', 'dmode14_softrender.patch'),
    os.path.join(ROOT, 'downloads', 'blink_light.patch'),
    os.path.join(ROOT, 'downloads', 'lightning_flash.patch'),
    os.path.join(ROOT, 'downloads', 'mode15_mul.patch'),
    os.path.join(ROOT, 'downloads', 'night_vision.patch'),
    os.path.join(ROOT, 'downloads', 'blend_extra.patch'),
    os.path.join(ROOT, 'downloads', 'geo_shaders.patch'),
    os.path.join(ROOT, 'downloads', 'post_effects.patch'),
    os.path.join(ROOT, 'downloads', 'dyn_light.patch'),
]


def sh(cmd, **kw):
    print('+', cmd)
    subprocess.run(cmd, shell=True, check=True, **kw)


def get_javac():
    java = subprocess.check_output(
        [sys.executable, '-c', 'import jdk4py; print(jdk4py.JAVA_HOME)']).decode().strip()
    java = os.path.join(java, 'bin', 'java')
    if not os.path.exists(TOOLS_JAR):
        os.makedirs('/tmp/toolsjar', exist_ok=True)
        tgz = '/tmp/toolsjar/tools.tgz'
        urllib.request.urlretrieve(TOOLS_TGZ, tgz)
        sh(f'cd /tmp/toolsjar && tar -xzf tools.tgz')
    os.makedirs('/tmp/empty', exist_ok=True)
    return (f'{java} -Dsun.boot.class.path=/tmp/empty -cp {TOOLS_JAR} '
            f'com.sun.tools.javac.Main')


def swap_sb(data, old=b'java/lang/StringBuilder', new=b'java/lang/StringBuffer'):
    """StringBuilder->StringBuffer в UTF8-записях constant pool."""
    cp_count = struct.unpack('>H', data[8:10])[0]
    out = bytearray(data[:10]); i = 10; idx = 1
    while idx < cp_count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack('>H', data[i+1:i+3])[0]
            s = data[i+3:i+3+ln]
            if old in s:
                s = s.replace(old, new)
                out += b'\x01' + struct.pack('>H', len(s)) + s
            else:
                out += data[i:i+3+ln]
            i += 3 + ln
        elif tag in (7, 8, 16, 19, 20): out += data[i:i+3]; i += 3
        elif tag == 15: out += data[i:i+4]; i += 4
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18): out += data[i:i+5]; i += 5
        elif tag in (5, 6): out += data[i:i+9]; i += 9; idx += 1
        else: raise ValueError('bad constant pool tag %d' % tag)
        idx += 1
    out += data[i:]
    return bytes(out)


def main():
    # 1-2: дерево master + патч
    # usage: build_jar.py [out.jar patch1 patch2 ...]  (default: все патчи)
    outjar = OUT_JAR
    patches = list(PATCHES)
    if len(sys.argv) > 1:
        outjar = sys.argv[1]
        patches = sys.argv[2:]
    if os.path.exists(BT):
        shutil.rmtree(BT)
    os.makedirs(BT)
    sh(f'git archive {MASTER_SHA} | tar -x -C {BT}', cwd=ROOT)
    for pt in patches:
        sh(f'cd {BT} && patch -p1 < {pt}')

    # 3-4-5: компиляция (стабы + игра вместе, стабы через -sourcepath)
    javac = get_javac()
    srcs = '/tmp/srcs.txt'
    sh(f'find {BT}/src {STUBS} -name "*.java" > {srcs}')
    out = os.path.join(BT, 'classes')
    os.makedirs(out, exist_ok=True)
    sh(f'{javac} -source 1.5 -target 1.5 -nowarn -Xlint:-options '
       f'-bootclasspath /tmp/empty -classpath {SRC_JAR} '
       f'-d {out} -sourcepath {STUBS}:{BT}/src @{srcs}')

    # 6: упаковка + свап StringBuilder
    fresh = set()
    root = os.path.join(out, 'code')
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.endswith('.class'):
                fresh.add(os.path.relpath(os.path.join(dp, f), out).replace(os.sep, '/'))
    swapped = 0
    with zipfile.ZipFile(SRC_JAR) as zin, \
         zipfile.ZipFile(outjar, 'w', zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            n = it.filename
            if n.endswith('.class'):
                if n.startswith('java/') or n.startswith('javax/') or n in fresh:
                    continue
                d = swap_sb(zin.read(n))
                swapped += 1
                zout.writestr(it, d)
            else:
                zout.writestr(it, zin.read(n))   # ресурсы + манифест
        for n in sorted(fresh):
            d = swap_sb(open(os.path.join(out, n), 'rb').read())
            swapped += 1
            zout.writestr(zipfile.ZipInfo(n), d)
    z = zipfile.ZipFile(outjar)
    print('ГОТОВО:', outjar)
    print('  классов:', len([n for n in z.namelist() if n.endswith(".class")]),
          '| ресурсов:', len([n for n in z.namelist() if not n.endswith(".class")]),
          '| StringBuilder->StringBuffer:', swapped)


if __name__ == '__main__':
    main()
