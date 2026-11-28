#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Comprobaciones dirigidas para las filas que la prueba general no resuelve.

Tres grados, que no se mezclan:
  VERIFICADA          combinar() recompone con el léxico tal cual.
  CON VOZ ADMITIDA    combinar() recompone sólo si se admite en memoria una voz
                      que no está en el léxico del corpus. Prueba la MECÁNICA
                      de la escalera, no atestigua la voz.
  PARCIAL             se verifica un tramo; el resto no lo construye combinar().
Uso: python3 casos_especiales.py REPO SALIDA.json
"""
import json, os, sys
repo, salida = sys.argv[1:3]
sys.path.insert(0, os.path.join(repo, "nuestro"))
os.chdir(repo)
import solucionar_sandhis as S
S.SOLO_CANON = True
S.DPD_FILTRO = True
lex = S.cargar()["lexico"]


def prueba(a, b, objetivo, ea=None, eb=None, admitir=()):
    nuevas = [v for v in admitir if v not in lex]
    for v in nuevas:
        lex.add(v)
    S._cache.pop("solucion", None) if hasattr(S, "_cache") else None
    try:
        out = [(f, l["pasos"]) for f, l in S.combinar(a, b, escrita_a=ea, escrita_b=eb)
               if S.cotejo(f) == S.cotejo(objetivo)]
    finally:
        for v in nuevas:
            lex.discard(v)
    return dict(a=a, b=b, objetivo=objetivo, admitidas=nuevas,
                atestiguadas={v: v in lex for v in (a, b)},
                resultado=out)


casos = {
    # fragmentos: palabra entera = final del renglón anterior + forma del banco
    "MSM.I.143.22.1": prueba("ālambitabbadhammavasena", "iti", "ālambitabbadhammavasenāti"),
    "MSM.I.143.22.1-larga": prueba("ālambitabbadhammavasenā", "iti", "ālambitabbadhammavasenāti"),
    "MSM.I.144.08.1": prueba("kāmāvacarādināmāvatthānaṃ", "iti", "kāmāvacarādināmāvatthānanti", ea="kāmāvacarādināmāvatthānan", eb="ti"),
    "MSM.I.146.10.1": prueba("rūpāvacarādināmaṃ", "api", "rūpāvacarādināmampi", ea="rūpāvacarādināmam", eb="pi"),
    "MSM.I.146.10.1-pi": prueba("rūpāvacarādināmaṃ", "pi", "rūpāvacarādināmampi", ea="rūpāvacarādināmam", eb="pi"),
    "MSM.I.140.04.1": prueba("sāmippāyaṃ", "atthaṃ", "sāmippāyamatthaṃ", ea="sāmippāyam"),
    # voces no atestiguadas
    "MSM.I.137.09.3": prueba("vuddhyattho", "api", "vuddhyatthopi", eb="pi"),
    "MSM.I.137.09.3-adm": prueba("vuddhyattho", "api", "vuddhyatthopi", eb="pi", admitir=["vuddhyattho"]),
    "MSM.I.138.20.1": prueba("avatthābhūmi", "eva", "avatthābhūmiyeva"),
    "MSM.I.138.20.1-adm": prueba("avatthābhūmi", "eva", "avatthābhūmiyeva", admitir=["avatthābhūmi"]),
    "MSM.I.137.13.2": prueba("vānani", "iti", "vānaniti"),
    "MSM.I.137.13.2-adm": prueba("vānani", "iti", "vānaniti", admitir=["vānani"]),
    "MSM.I.137.13.2-adm-larga": prueba("vānanī", "iti", "vānaniti", admitir=["vānanī"]),
    # varias junturas, por tramos
    "MSM.I.140.19.1-a": prueba("duvidho", "api", "duvidhopi", eb="pi"),
    "MSM.I.140.19.1-b": prueba("duvidhopi", "esa", "duvidhopesa"),
    "MSM.I.140.19.1-b-adm": prueba("duvidhopi", "esa", "duvidhopesa", admitir=["duvidhopi"]),
    "MSM.I.142.21.1-a": prueba("kāmāvacaraṃ", "iti", "kāmāvacaramiti", ea="kāmāvacaram"),
    "MSM.I.142.21.1-b": prueba("iti", "eva", "icceva"),
    "MSM.I.142.20.1": prueba("iti", "eva", "tveva"),
    "MSM.I.141.06.1": prueba("nanu", "ayaṃ", "nanvayaṃ"),
    "MSM.I.138.10.1-a": prueba("cittaṃ", "iti", "cittanti", ea="cittan", eb="ti"),
    "MSM.I.138.10.1-b": prueba("cittanti", "ādinā", "cittantiādinā"),
    "MSM.I.138.08.2-a": prueba("ādiṃ", "āha", "ādimāha", ea="ādim"),
    "MSM.I.138.08.2-b": prueba("āha", "iti", "āhāti", eb="ti"),
    "MSM.I.138.08.2-c": prueba("ādimāha", "iti", "ādimāhāti", eb="ti"),
    "MSM.I.138.07.1-a": prueba("somanassasahagataṃ", "iti", "somanassasahagatanti", ea="somanassasahagatan", eb="ti"),
    "MSM.I.138.07.1-b": prueba("ādiṃ", "eva", "ādimeva", ea="ādim"),
    "MSM.I.138.07.1-b-adm": prueba("ādiṃ", "eva", "ādimeva", ea="ādim", admitir=["ādiṃ"]),
    # filtros de combinar() con lo escrito
    "filtro-pi": prueba("puggalassa", "api", "puggalassapi", eb="pi"),
    "filtro-yeva": prueba("so", "eva", "soyeva", eb="yeva"),
}
json.dump(casos, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in casos.items():
    r = v["resultado"]
    print(f"{k:28} {v['a']}+{v['b']} → {v['objetivo']}: "
          f"{'SÍ ' + ' · '.join(r[0][1]) if r else 'no'}"
          f"{'  [admitida: ' + ','.join(v['admitidas']) + ']' if v['admitidas'] else ''}"
          f"  atest={v['atestiguadas']}")
