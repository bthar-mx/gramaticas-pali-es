# -*- coding: utf-8 -*-
"""
La barra de los capítulos (rediseño aprobado por el IEBH, 2027-01-01): los
botones de capítulo anterior y siguiente, y todo lo demás —búsqueda, partes,
letra, estudiados, imprimir, EPUB— en un solo menú, «Herramientas».

componer() recibe la página que arman los tres generadores de capítulos con
la plantilla de generar_capitulo.py y reúne sus mandos. Lo llama
cabecera.insertar(), como a recursos_comun.componer(); en las páginas que no
son capítulos no hace nada. El aspecto está en pali.css y el comportamiento en
pali.js («El menú del capítulo»).
"""
import re

TX = {"es": dict(menu="Herramientas", letra="Tamaño de la letra", partes="Ir a una parte",
                 capitulo="Buscar en el capítulo (pāḷi o español)…", vistos="Abiertos en esta visita", quitar="Quitar el filtro de la búsqueda"),
      "en": dict(menu="Tools", letra="Text size", partes="Go to a part",
                 capitulo="Search the chapter (Pāḷi or English)…", vistos="Opened in this visit", quitar="Clear the search filter")}


def _uno(patron, html):
    if len(re.findall(patron, html, re.S)) != 1:
        raise ValueError("menu_capitulo: la plantilla de los capítulos ha cambiado: " + patron[:60])
    return re.search(patron, html, re.S)


def componer(html, idioma):
    if '<div class="controls">' not in html:
        return html
    L = TX[idioma]
    bus = _uno(r'<div class="search-wrap">.*?<div id="search-count"></div>\s*</div>\n?', html)[0]
    ctl = _uno(r'<div class="controls">(?:<div class="ctrl-sep"></div>|(?!</div>).)*</div>\n?', html)[0]
    kan = _uno(r'<div class="kanda-nav" id="kanda-nav">.*?</div>', html)[0]
    nav = _uno(r'<div class="chapter-nav">(.*?)<div class="chapter-nav-title"><strong>(.*?)</strong><br/>'
               r'<span[^>]*>(.*?)</span></div>', html)
    _uno(r'<div id="pbadge"></div>\n?', html)
    if 'class="sutta-card' not in html:   # sin suttas numerados se buscan los pasajes
        entero, bus = bus, re.sub(r'placeholder="[^"]*"', 'placeholder="{0}"'.format(L["capitulo"]), bus)
        html = html.replace(entero, bus, 1)
    bot = re.findall(r'<button class="(?:ctrl|epub)-btn".*?</button>', ctl, re.S)
    if len(bot) not in (5, 6):          # imprimir, expandir, colapsar, A−, A+ y, en Kaccāyana, EPUB
        raise ValueError("menu_capitulo: {0} mandos en lugar de 5 o 6".format(len(bot)))
    lbl = _uno(r'<span id="font-lbl">.*?</span>', ctl)[0]
    est = re.search(r'<span class="done-count".*?</span>', ctl, re.S)
    partes = []
    for a, _ in re.findall(r"<button([^>]*)>(.*?)</button>", kan, re.S):
        nombre = re.search(r'aria-label="([^"]*)"', a)[1]
        k = re.search(r"\((.*-kaṇḍa.*)\)$", nombre, re.I)     # Kaccāyana: «Ir a … (Paṭhama-kaṇḍa, §1–§11)»
        if k:
            nombre = k[1].replace(", §", " · §")
        n = re.search(r'id="knav-([^"]+)"', a)[1]
        partes.append('<button type="button" class="kanda-nav-btn cap-parte" id="knav-{0}" '
                      'onclick="jumpKanda({0})">{1}</button>'.format(n, nombre))
    if est:
        cuenta = ('<div class="cap-fila">{0}</div><div class="cap-fila"><span class="cap-rot">{1}</span>'
                  '<span id="pbadge"></span></div>').format(est[0], L["vistos"])
    else:
        cuenta = '<span id="pbadge" hidden></span>'
    barra = (
        '<div class="cap-barra" id="kanda-nav"><span class="cap-donde">{donde}</span>'
        '<button type="button" class="cap-filtro" aria-label="{quitar}" hidden></button>\n'
        '<details class="cap-menu"><summary>{menu}</summary><div class="cap-panel">\n{bus}\n'
        '<div class="cap-fila dos">{b[1]}{b[2]}</div>\n'
        '<div class="cap-fila"><span class="cap-rot">{letra}</span>{b[3]}{lbl}{b[4]}</div>\n{cuenta}\n'
        '<div class="cap-fila dos">{b[0]}{epub}</div>\n{partes}</div></details></div>').format(
            donde=nav[2], quitar=L["quitar"], menu=L["menu"], bus=bus.strip(), b=bot, letra=L["letra"],
            lbl=lbl, cuenta=cuenta, epub=bot[5] if len(bot) > 5 else "",
            partes='<div class="cap-partes"><p class="cap-partes-r">{0}</p>{1}</div>\n'.format(
                L["partes"], "".join(partes)) if partes else "")
    fina = '<div class="chapter-nav fina">{0}<div class="chapter-nav-title">{1}</div>'.format(nav[1], nav[3])
    html = re.sub(r'<div id="pbadge"></div>\n?', "", html)
    html = html.replace(bus, "", 1).replace(ctl, "", 1).replace(nav[0], fina, 1).replace(kan, barra, 1)
    for i in ("search-box", "search-count", "font-lbl", "kanda-nav", "pbadge"):
        if html.count('id="{0}"'.format(i)) != 1:
            raise ValueError("menu_capitulo: id repetido o perdido: " + i)
    return html
