#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Los desplegables de la barra común: Kaccāyana, Rūpasiddhi y Saddanīti
(rediseño aprobado por el IEBH, 2027-01-01).

    python3 herramientas/generar_menus.py --sitio

Escribe site/assets/menus.js, con los tres menús en las dos lenguas. Lo
cargan todas las páginas que llevan la barra (cabecera.insertar), de modo que
los menús no se repiten dentro de cada una de las 3.868 páginas. El enlace de
cada obra está en la barra misma: sin JavaScript se sigue llegando a todo.

Los capítulos salen de donde los toman las páginas: CAPITULOS de
generar_capitulo.py, CAP de generar_rupasiddhi.py y catalogo() de
generar_saddaniti.py. Va lo primero en generar_todo.py, porque menus.js entra
en la huella ?v= de todas las páginas.
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

import generar_capitulo as GC  # noqa: E402
import generar_rupasiddhi as GR  # noqa: E402
import generar_saddaniti as GS  # noqa: E402
import generar_indices as GI  # noqa: E402

DESTINO = os.path.join(RAIZ, "site", "assets", "menus.js")
ABRIR = {"es": "Abrir el menú de {0}", "en": "Open the {0} menu"}
REGION = {"es": "Capítulos de Kaccāyana", "en": "Chapters of Kaccāyana"}
SUB = {"es": "los ocho capítulos", "en": "the eight chapters"}
PREVISTA = {"es": "prevista", "en": "planned"}


def kaccayana(lengua):
    con = {m["num"]: (clave, m) for clave, m in GC.CAPITULOS.items() if m["obra_slug"] == "kaccayana"}
    filas = []
    for num, titulo, _clave, _desc in GI.CAPITULOS_KACC:
        clave, m = con.get(num, (None, None))
        md = clave and os.path.join(RAIZ, "kaccayana", clave + ".md")
        rot = '<b>{0}</b><i lang="pi">{1}</i>'.format(num, titulo)
        if md and os.path.exists(md):
            en = lengua == "en" and os.path.exists(md[:-3] + ".en.md")
            filas.append('<li><a href="@/{0}kaccayana/{1}/">{2}</a></li>'.format(
                "en/" if en else "", m["slug"], rot))
        else:
            filas.append('<li><span class="cab-m-pend">{0}<em>{1}</em></span></li>'.format(rot, PREVISTA[lengua]))
    return ('<div class="cab-m-libro"><a href="@/kaccayana/{0}" lang="pi">Kaccāyana-Byākaraṇaṃ'
            '<span lang="{1}">{2}</span></a><ul>{3}</ul></div>').format(
                "?lang=en" if lengua == "en" else "", lengua, SUB[lengua], "".join(filas))


def menus():
    GS.CAPITULOS = GS.catalogo()
    for slug, c in GR.CAP.items():
        for l in ("es", "en"):
            if GR.publico(slug, l) and GR.archivos(c, "rupa", l):
                GR.DISPONIBLE.add((slug, l))
    out = {}
    for l in ("es", "en"):
        out[l] = {
            "kaccayana": [ABRIR[l].format("Kaccāyana"), REGION[l], kaccayana(l)],
            "rupasiddhi": [ABRIR[l].format("Rūpasiddhi"), GR.MENU_T[l]["region"], GR.menu_html(l, "@/")],
            "saddaniti": [ABRIR[l].format("Saddanīti"), GS.MENU_T[l]["libros"], GS.menu_html(l, "@/")],
        }
        for clave, (_a, _r, html) in out[l].items():
            if 'href="' not in html or re.search(r'href="(?!@/)', html):
                raise SystemExit("generar_menus: enlace sin raíz en el menú de " + clave)
    return out


JS = """/* Los desplegables de la barra común. SALIDA de herramientas/generar_menus.py:
   no editar a mano. */
(function () {
  'use strict';
  var M = %s;
  var cab = document.getElementById('cab');
  if (!cab) return;
  var raiz = cab.getAttribute('data-raiz') || '';
  var ms = [].slice.call(cab.querySelectorAll('.cab-m'));
  function limpia(u) { return u.split('#')[0].split('?')[0].replace(/index\\.html$/, ''); }
  function abrir(m, si) {
    m.classList.toggle('abierto', si);
    m.querySelector('.cab-m-b').setAttribute('aria-expanded', si ? 'true' : 'false');
  }
  function cerrar(menos) { ms.forEach(function (m) { if (m !== menos) abrir(m, false); }); }
  var puesta = '';
  function pintar() {
    var l = cab.getAttribute('data-idioma-actual') || cab.getAttribute('data-idioma') || 'es';
    if (l === puesta || !M[l]) return;
    puesta = l;
    ms.forEach(function (m) {
      var d = M[l][m.getAttribute('data-menu')], p = m.querySelector('.cab-m-p');
      m.querySelector('.cab-m-b').setAttribute('aria-label', d[0]);
      p.setAttribute('aria-label', d[1]);
      p.setAttribute('lang', l);
      p.innerHTML = d[2].split('"@/').join('"' + (raiz || './'));
      p.querySelectorAll('a').forEach(function (a) {
        if (limpia(a.href) === limpia(location.href)) a.setAttribute('aria-current', 'page');
      });
    });
  }
  ms.forEach(function (m) {
    m.querySelector('.cab-m-b').addEventListener('click', function () {
      var si = !m.classList.contains('abierto');
      cerrar(m); abrir(m, si);
    });
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest || !e.target.closest('.cab-m')) cerrar();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var a = cab.querySelector('.cab-m.abierto');
    if (a) { var dentro = a.contains(document.activeElement); cerrar(); if (dentro) a.querySelector('.cab-m-b').focus(); }
  });
  pintar();
  if (window.MutationObserver) {
    new MutationObserver(pintar).observe(cab, { attributes: true, attributeFilter: ['data-idioma-actual'] });
  }
})();
"""


def main():
    if "--sitio" not in sys.argv:
        raise SystemExit("generar_menus: correr con --sitio")
    js = JS % json.dumps(menus(), ensure_ascii=False, separators=(",", ":"))
    with open(DESTINO, "w", encoding="utf-8") as f:
        f.write(js)
    print("site/assets/menus.js: {0} kB".format(len(js.encode("utf-8")) // 1024))


if __name__ == "__main__":
    main()
