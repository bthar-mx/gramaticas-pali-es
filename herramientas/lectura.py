# -*- coding: utf-8 -*-
"""
El pāḷi y su traducción, distinguibles a simple vista (IEBH, 2027-01-01), en
Padamālā, Suttamālā, Rūpasiddhi y su Ṭīkā: el pāḷi en un recuadro con filete, la
traducción en la página lisa; y, en los capítulos, la elección de lectura del menú
«Herramientas»: pāḷi y traducción, sólo pāḷi o sólo traducción.

poner() marca la página con body.dos-textos y añade los mandos. Lo llama
barra_comun() de generar_saddaniti.py y de generar_rupasiddhi.py, después de
cabecera.insertar(). El aspecto está en pali.css y el comportamiento en pali.js
(«Qué se lee»). La elección se guarda en el navegador, en `pali_ver`.
"""
import re

T = {"es": dict(rot="Qué se lee", ambos="Pāḷi y traducción", pali="Sólo pāḷi", trad="Sólo traducción",
                todo="Mostrar pāḷi y traducción"),
     "en": dict(rot="What to read", ambos="Pāḷi and translation", pali="Only Pāḷi", trad="Only translation",
                todo="Show Pāḷi and translation")}

# en la cabecera, para que la página no se pinte entera antes de ocultar nada
PRONTO = ("<script>try{var v=localStorage.getItem('pali_ver');"
          "if(v==='pali'||v==='trad')document.documentElement.dataset.ver=v}catch(e){}</script>\n")


def _antes(html, ancla, nuevo):
    if html.count(ancla) != 1:
        raise ValueError("lectura: {0} veces: {1}".format(html.count(ancla), ancla))
    return html.replace(ancla, nuevo + ancla)


def poner(html, lengua):
    i = html.index("</head>")          # el <body> de verdad es el primero después de </head>
    cruda = re.search(r"\[\^[^\]\s]+\]", re.sub(r"<(script|style)\b.*?</\1>", "", html[i:], flags=re.S))
    if cruda:
        raise ValueError("lectura: llamada de nota en crudo: " + cruda[0])
    if 'class="pali-block"' not in html[i:]:
        return html
    if html[i:].count("<body>") != 1:
        raise ValueError("lectura: el <body> ha cambiado")
    html = html[:i] + html[i:].replace("<body>", '<body class="dos-textos">')
    if '<details class="cap-menu">' not in html:
        return html                     # la página de un sutta: sólo el aspecto
    t = T[lengua]
    html = _antes(html, "</head>", PRONTO)
    html = _antes(html, '<div class="cap-fila dos"><button class="ctrl-btn" onclick="expandAll()"',
                  '<div class="cap-ver" role="group" aria-label="{0}"><p>{0}</p>{1}</div>\n'.format(t["rot"], "".join(
                      '<button type="button" class="ctrl-btn" data-v="{0}">{1}</button>'.format(v, t[v])
                      for v in ("ambos", "pali", "trad"))))
    return _antes(html, '<details class="cap-menu">',
                  '<button type="button" class="cap-filtro cap-solo" aria-label="{0}" title="{0}" hidden></button>'
                  .format(t["todo"]))
