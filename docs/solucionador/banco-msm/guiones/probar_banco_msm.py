#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prueba del solucionador contra el banco de junturas del MSM (vol. I, pp. 137-146).

Dos direcciones, por fila:
  A. impresa -> separada: solucionar(forma_impresa); ¿hay una lectura cuyos
     componentes son los que dice la separación de la edición moderna (EM)?
  B. separada -> impresa: combinar(ka, kb, escrita_a, escrita_b) con los
     componentes que se siguen de la EM; ¿recompone exactamente la impresa?

Los componentes «esperados» se deducen de la EM con reglas mecánicas y
declaradas (ver esperadas()); no son firma de nadie.

Uso: python3 probar_banco_msm.py BANCO.tsv REFERENCIA.tsv REPO SALIDA.json [--pagina]
"""
import csv, json, re, sys

banco, referencia, repo, salida = sys.argv[1:5]
PAGINA = "--pagina" in sys.argv
sys.path.insert(0, repo + "/nuestro")
import os
os.chdir(repo)
import solucionar_sandhis as S
if PAGINA:
    S.SOLO_CANON = True
    S.DPD_FILTRO = True

VOC = "aāiīuūeo"
CORTA = {"ā": "a", "ī": "i", "ū": "u"}
NASAL = "mnñṅṇ"


def limpia(t):
    t = re.sub(r"[“”\"‘¹²³*,.;?—]", "", t)
    return t.lower()


def tokens(em):
    """Tokens de la EM, con el apóstrofo de elisión conservado y las comillas
    de cierre quitadas. Un ’ tras vocal es comilla; tras consonante, elisión;
    al principio del token, elisión de la vocal inicial."""
    out = []
    for t in em.split():
        abre = t.lstrip("“\"").startswith("‘")
        t = limpia(t)
        if t.endswith("’") and len(t) > 1 and (t[-2] in VOC or abre):
            t = t[:-1]                       # comilla de cierre
        if t:
            out.append(t)
    return out


def izquierda(x, y):
    """Candidatas a primera voz subyacente desde lo escrito a la izquierda."""
    if x.endswith("’"):
        st = x[:-1]
        return {st + v for v in VOC}
    if x in ("icc", "cc"):
        return {"iti"}
    if x == "tv":
        return {"tu", "ti"}
    if x == "nanv":
        return {"nanu"}
    if x == "p’" or x == "p":
        return {"api", "pi"}
    if x[-1] in NASAL:
        return {x[:-1] + "ṃ"}
    if x[-1] in CORTA and y in ("ti",):
        return {x, x[:-1] + CORTA[x[-1]]}
    return {x}


def derecha(y):
    if y.startswith("’"):
        st = y[1:]
        return {v + st for v in VOC} | {st}
    if y == "ti":
        return {"iti"}
    if y == "pi":
        return {"api", "pi"}
    if y in ("yeva", "yevā"):
        return {"eva", "yeva"}
    if y == "h’":
        return {"hi"}
    return {y}


def voz(t, primera, ultima, sig):
    """Candidatas subyacentes de un token en un grupo de varias junturas."""
    if t in ("cc", "icc"):
        base = {"iti"}
    elif t == "tv":
        base = {"iti", "ti", "tu"}
    elif primera:
        base = {t}
    else:
        base = set(derecha(t))
        if t[:1] in CORTA:                       # inicial alargada por §15
            base |= {CORTA[t[0]] + x[1:] for x in base}
    if ultima:
        return base
    out = set()
    for b in base:
        out |= izquierda(b, sig)
        if b[-1:] in CORTA:
            out.add(b[:-1] + CORTA[b[-1]])
        if b[-1:] in ("e", "o"):                 # a + i → e, a + u → o
            out.add(b[:-1] + "a")
    return out


def esperadas(tk):
    """Lista de juntas: para cada par contiguo, (escrita_a, escrita_b, {ka}, {kb})."""
    js = []
    for i in range(len(tk) - 1):
        x, y = tk[i], tk[i + 1]
        js.append((x, y, izquierda(x, y), derecha(y)))
    return js


def fragmentos(ref):
    """(página impresa, línea) cuyo renglón anterior termina en guion: el
    primer token del renglón es continuación de palabra."""
    filas = list(csv.DictReader(open(ref, encoding="utf-8"), delimiter="\t"))
    frag, notas = set(), {}
    for i, r in enumerate(filas):
        if not r["line"].isdigit():
            continue
        notas[(int(r["printed_page"]), int(r["line"]))] = {
            "error_type": r["error_type"], "note": r["note"],
            "iebh": r["iebh_correction"], "primera": r["claude_first_reading"]}
        if i and filas[i - 1]["final"].rstrip().rstrip("*").endswith("-"):
            frag.add((int(r["printed_page"]), int(r["line"]),
                      limpia(r["final"].split()[0]) if r["final"].split() else ""))
    return frag, notas


frag, notas = fragmentos(referencia)
co = S.cotejo if hasattr(S, "cotejo") else (lambda t: t)
res = []
for r in csv.DictReader(open(banco, encoding="utf-8"), delimiter="\t"):
    imp = re.sub(r"[¹²³]", "", r["forma_impresa"])
    tk = tokens(r["forma_separada_EM"])
    js = esperadas(tk)
    pag, lin = int(r["pagina_impresa"]), int(r["linea"])
    es_frag = any(p == pag and l == lin and
                  co(f.replace("’", "")) == co(tk[0].replace("’", ""))
                  for p, l, f in frag)
    fila = dict(id=r["id"], impresa=imp, em=r["forma_separada_EM"],
                categoria=r["categoria"], estado_iebh=r["estado"],
                fragmento=es_frag, n_junturas=len(js), tokens=tk,
                nota_iebh=notas.get((pag, lin), {}))
    # --- A: impresa -> separada (sólo con una juntura)
    sol = S.solucionar(imp)
    lect = [[co(x) for x in (l.get("componentes") or [])] for l in sol["lecturas"]]
    fila["A_estado"] = sol["estado"]
    fila["A_senal"] = sol.get("senal")
    fila["A_n"] = len(lect)
    fila["A_primera"] = lect[0] if lect else None
    fila["A_rango"] = None
    if len(js) == 1:
        x, y, KA, KB = js[0]
        for k, c in enumerate(lect):
            if len(c) == 2 and c[0] in {co(a) for a in KA} and c[1] in {co(b) for b in KB}:
                fila["A_rango"] = k + 1
                fila["A_componentes"] = c
                fila["A_pasos"] = sol["lecturas"][k].get("pasos")
                break
    # --- B: separada -> impresa
    deriv = []
    objetivo = co(imp)
    if len(js) == 1:
        x, y, KA, KB = js[0]
        # escrita_a sólo cuando lo escrito acaba en consonante (es para lo que
        # está hecho el filtro de combinar); escrita_b, lo escrito tal cual.
        ea = x if (x[-1] not in VOC and not x.endswith("’")
                   and x not in ("icc", "cc", "tv", "nanv")) else None
        eb = None if y.startswith("’") else y
        libre = []
        for a in sorted(KA):
            for b in sorted(KB):
                for forma, l in S.combinar(a, b, escrita_a=ea, escrita_b=eb):
                    if co(forma) == objetivo:
                        deriv.append(dict(componentes=[a, b], pasos=l.get("pasos"),
                                          procedencia=l.get("procedencia")))
                for forma, l in S.combinar(a, b):
                    if co(forma) == objetivo:
                        libre.append(dict(componentes=[a, b], pasos=l.get("pasos"),
                                          procedencia=l.get("procedencia")))
        fila["B_libre"] = libre
    else:
        # varias junturas: todas las combinaciones de candidatas, plegando
        import itertools
        conjuntos = [voz(t, i == 0, i == len(tk) - 1,
                         tk[i + 1] if i + 1 < len(tk) else "")
                     for i, t in enumerate(tk)]
        fila["B_conjuntos"] = [sorted(c) for c in conjuntos]
        if all(len(c) <= 9 for c in conjuntos):
            for voces in itertools.product(*[sorted(c) for c in conjuntos]):
                for forma, l in S.combinar_varias(list(voces)):
                    if co(forma) == objetivo:
                        deriv.append(dict(componentes=list(voces), pasos=l.get("pasos"),
                                          procedencia=l.get("procedencia")))
    fila["B_derivaciones"] = deriv
    res.append(fila)

json.dump(res, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(res), "filas ->", salida)
