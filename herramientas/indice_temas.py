# -*- coding: utf-8 -*-
"""
El índice lateral por temas de los capítulos largos de la Padamālā, que no tienen
divisiones propias. Padamālā V, aprobado por el IEBH el 2027-01-01.

Cada lista es docs/privado/saddaniti/indice-temas/<libro>-NN.json. Los títulos no son
de Aggavaṃsa y la página lo dice; sólo salen en la navegación: el índice lateral,
«Ir a una parte» y el rótulo de la barra del capítulo. poner() se detiene si los
pasajes de la página no son los de la lista o si cambiara una palabra del capítulo.
El aspecto está en pali.css y el comportamiento en pali.js («Índice por temas»).
"""
import glob
import html as H
import json
import os
import re

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "docs", "privado", "saddaniti", "indice-temas")
T = {"es": ("Títulos del IEBH para orientarse; no son del texto.", "Filtrar por tema"),
     "en": ("Headings by the IEBH, as a guide; they are not part of the text.", "Filter by topic")}
e = H.escape


def listas(carpeta=CARPETA):
    """{capítulo: lista}"""
    d = (json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(carpeta, "*.json"))))
    return {x["capitulo"]: x for x in d}


def _indice(d, l):
    o, partes, vistos = [], [], []
    for g, gr in enumerate(d["grupos"]):
        o.append('<div class="toc-group{2}" id="tocg-t{0}"><button type="button" class="toc-kanda-btn toc-tema-b" '
                 'aria-expanded="{3}" onclick="toggleTocGroup(\'t{0}\')"><span class="toc-caret" aria-hidden="true">▸</span>'
                 '<span>{1}</span></button><div class="toc-group-items">'.format(
                     g, e(gr[l]), "" if g else " open", "false" if g else "true"))
        for x in gr["entradas"]:
            vistos.append(x[0])
            o.append('<a class="toc-item toc-tema" id="toc-p{0}" href="#p{0}" data-grupo="{2}">{1}</a>'.format(
                x[0], e(x[1 if l == "es" else 2]), e(gr[l], True)))
        o.append("</div></div>")
        partes.append('<button type="button" class="kanda-nav-btn cap-parte" onclick="location.hash=\'p{0}\';'
                      'this.closest(\'details\').open=false">{1}</button>'.format(gr["entradas"][0][0], e(gr[l])))
    if vistos != sorted(set(vistos)) or vistos[0] != 0 or vistos[-1] >= d["pasajes"]:
        raise ValueError("índice por temas: entradas fuera de orden en " + d["capitulo"])
    return '<p class="toc-temas-nota">{0}</p>'.format(T[l][0]) + "".join(o), "".join(partes)


def _una(h, patron, nuevo, que):
    h, n = re.subn(patron, nuevo, h, flags=re.S)
    if n != 1:
        raise ValueError("índice por temas: {0}: {1} veces".format(que, n))
    return h


def poner(h, lengua, d):
    if re.findall(r'<div class="sad-pasaje" id="p(\d+)"', h) != [str(i) for i in range(d["pasajes"])]:
        raise ValueError("índice por temas: los pasajes de {0} no son los de la lista".format(d["capitulo"]))
    texto = h[h.index('<div class="kanda-section">'):]
    ind, partes = _indice(d, lengua)
    h = _una(h, r'(<nav aria-label="[^"]*" id="toc">.*?<div class="toc-jump-wrap">.*?</div>).*?(</nav>)',
             lambda m: re.sub(r'(aria-label|placeholder)="[^"]*"(?=[^<]*type="search")',
                              lambda k: '{0}="{1}"'.format(k[1], T[lengua][1]), m[1]) + ind + "\n" + m[2], "índice")
    h = _una(h, r'(<div class="cap-partes"><p class="cap-partes-r">[^<]*</p>).*?</div>',
             lambda m: m[1] + partes + "</div>", "partes")
    if h[h.index('<div class="kanda-section">'):] != texto:
        raise ValueError("índice por temas: cambiaría el texto del capítulo")
    return h
