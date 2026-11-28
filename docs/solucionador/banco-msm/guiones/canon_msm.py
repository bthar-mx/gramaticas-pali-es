#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""¿Está en el canon (OSBCT, los 40 volúmenes de la Pāḷi) cada forma del banco MSM?

Cuenta la forma impresa (unida) como ficha del texto corrido del canon, con
la misma normalización del solucionador (normalizar.cotejo), y guarda las
tres primeras referencias: volumen, página impresa, id del párrafo y un
contexto de ±4 palabras.

Uso: python3 canon_msm.py OSBCT_SITE BANCO.tsv REPO_GRAMATICAS SALIDA.json
"""
import csv, glob, json, os, re, sys
from collections import defaultdict

site, banco, repo, salida = sys.argv[1:5]
sys.path.insert(0, os.path.join(repo, "nuestro"))
from normalizar import cotejo

objetivos = {}
for r in csv.DictReader(open(banco, encoding="utf-8"), delimiter="\t"):
    c = cotejo(re.sub(r"[¹²³]", "", r["forma_impresa"]))
    objetivos.setdefault(c, []).append(r["id"])

cuenta = defaultdict(int)
refs = defaultdict(list)
for f in sorted(glob.glob(os.path.join(site, "*.json"))):
    vol = os.path.basename(f)[:-5]
    for p in json.load(open(f, encoding="utf-8"))["paragraphs"]:
        txt = (p.get("text") or "").replace("ṁ", "ṃ")
        palabras = txt.split()
        for i, w in enumerate(palabras):
            c = cotejo(w)
            if c in objetivos:
                cuenta[c] += 1
                if len(refs[c]) < 3:
                    refs[c].append(dict(vol=vol, pagina=p.get("printed"), id=p.get("id"),
                                        contexto=" ".join(palabras[max(0, i - 4):i + 5])))

out = {c: dict(ids=ids, canon=cuenta.get(c, 0), refs=refs.get(c, []))
       for c, ids in objetivos.items()}
json.dump(out, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "formas;", sum(1 for v in out.values() if v["canon"]), "en el canon")
