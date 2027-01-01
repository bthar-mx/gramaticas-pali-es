# -*- coding: utf-8 -*-
"""
El botón «···» de cada sutta y de cada pasaje (IEBH, 2027-01-01): citar, copiar el
pāḷi o la traducción, copiar el enlace y compartir. En todos los capítulos de
Kaccāyana, Rūpasiddhi y su Ṭīkā, Padamālā y Suttamālā.

poner() lo llama cada generador al final de un capítulo. Aquí sólo va el marcado:
el menú y lo que copia están en pali.js («Citar, copiar y compartir») y el
aspecto en pali.css. Cada botón lleva su ancla (data-a) y su referencia (data-ref).

El enlace de un pasaje de Saddanīti es la página y la línea de Smith donde empieza
(#smith-99-12), no su orden (#p12), que cambiaría si se partiera un pasaje.
"""
import html as H
import json
import re

BASE = "https://gramaticas.buddha-dhamma.net"
T = {"es": dict(pasaje="Citar, copiar o compartir este pasaje", sutta="Citar, copiar o compartir este sutta",
                trad="Traducción: Bhikkhu Nandisena (IEBH), versión {0}{1}.", borr=" (borrador)"),
     "en": dict(pasaje="Quote, copy or share this passage", sutta="Quote, copy or share this sutta",
                trad="Translation: Bhikkhu Nandisena (IEBH), version {0}{1}.", borr=" (draft)")}
ICO = ('<svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><circle cx="4.5" cy="10" r="1.6"/>'
       '<circle cx="10" cy="10" r="1.6"/><circle cx="15.5" cy="10" r="1.6"/></svg>')


def _plano(h):
    h = re.sub(r'<span class="fn-tip.*?</span></span>', "", h, flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", h))).strip()


def _boton(lengua, que, ancla, ref):
    t, r = T[lengua][que], H.escape(ref, True)
    return ('<button type="button" class="cit-b" aria-haspopup="menu" aria-expanded="false" '
            'aria-label="{0}: {1}" data-tip="{0}" data-a="{2}" data-ref="{1}">{3}</button>').format(t, r, ancla, ICO)


def poner(html, lengua, obra, url, version, borrador=False):
    """obra: «Aggavaṃsa, Saddanīti, Padamālā, V. …»; url: «/en/saddaniti/…/»."""
    i = html.index("</head>")
    cab, c = html[:i], html[i:]
    vistos = set()

    def ancla(a):
        if a in vistos:
            raise ValueError("citar: ancla repetida: " + a)
        vistos.add(a)
        return a

    # los pasajes de Saddanīti, junto a la página de Smith
    def sad(m):
        s = re.match(r"Smith pp?\. (\d+)(?:,(\d+))?", m[3])
        if not s:
            raise ValueError("citar: pasaje sin página de Smith: " + m[3])
        a = "smith-" + "-".join(x for x in s.groups() if x)
        if not s[2]:                    # los versos del comienzo, «Smith p. 1», sin línea: smith-1, smith-1b…
            a += next(x for x in " bcdefgh" if a + x.strip() not in vistos).strip()
        ancla(a)
        if 'id="{0}"'.format(a) in c:
            raise ValueError("citar: ancla repetida: " + a)
        return ('<div class="sad-pasaje" id="{0}"><span class="cit-anc" id="{1}"></span>{2}<div class="sad-concord">{3}{4}</div>'
                .format(m[1], a, m[2], m[3], _boton(lengua, "pasaje", a, _plano(m[3]).split(" · ")[0])))
    n, k = re.subn(r'<div class="sad-pasaje" id="(p\d+)">((?:\s*<p class="sad-rotulo">.*?</p>)*)\s*'
                   r'<div class="sad-concord">(.*?)</div>', sad, c, flags=re.S)
    # sin referencia a Smith no hay botón: el homenaje inicial y la línea «Idāni visesalakkhaṇāni bhavanti» (XXVI)
    sin = len(re.findall(r'<div class="sad-pasaje" id="p\d+"><div class="pali-block"', c))
    if k + sin != c.count('class="sad-pasaje"') or sin > 1:
        raise ValueError("citar: {0} botones para {1} pasajes".format(k, c.count('class="sad-pasaje"')))

    # las partes sin número de Rūpasiddhi y la Ṭīkā: el ancla es la de su título
    trozos = re.split(r'(?=<div class="rs-pasaje">)', n)
    for j in range(1, len(trozos)):
        x = trozos[j]
        fin = re.search(r'<div class="(?:sutta-card|rs-sub|kanda-section)', x)
        if 'class="pali-block"' not in x[:fin.start() if fin else len(x)]:
            continue                    # sólo el botón a la otra página
        t = re.findall(r'<div class="rs-sub rs-ancla" id="([^"]+)">(.*?)</div>|'
                       r'<span class="rs-ancla" id="([^"]+)"></span>(.*?)</div>', trozos[j - 1], re.S)
        if not t:
            raise ValueError("citar: parte sin ancla")
        a, tit = t[-1][0] or t[-1][2], _plano(t[-1][1] or t[-1][3])
        b = _boton(lengua, "pasaje", ancla(a), "«{0}»".format(tit) if lengua == "es" else "“{0}”".format(tit))
        ir = re.match(r'<div class="rs-pasaje"><p class="rs-ir">.*?</a>', x, re.S)
        if ir:                          # junto al botón de la otra página
            trozos[j] = x[:ir.end()] + b + x[ir.end():]
        else:                           # si no lo hay, en el renglón del título
            y, k = re.subn(r"</div>\s*$", lambda m: " " + b + m[0], trozos[j - 1])
            if k != 1:
                raise ValueError("citar: parte sin título delante: " + a)
            trozos[j - 1] = y
    n = "".join(trozos)

    # las tarjetas: tras la cabecera, que ya es un botón, y no dentro
    trozos = re.split(r'(?=<div class="sutta-card)', n)
    for j in range(1, len(trozos)):
        x = trozos[j]
        sid = re.match(r'<div class="sutta-card[^"]*" id="([^"]+)">', x)
        kacc = 'class="sutta-concord"' in x.split('<div class="sutta-body">')[0]
        if sid[1] == "intro":           # los versos introductorios de Kaccāyana (Sandhi y Ākhyāta)
            tit = _plano(re.search(r'<span class="sutta-pali-title">(.*?)</span>', x, re.S)[1])
            ref = tit[0].lower() + tit[1:]
        elif kacc:                      # Kaccāyana: su número y, entre paréntesis, los de las otras dos
            con = _plano(re.search(r'<div class="sutta-concord">(.*?)</div>', x, re.S)[1])
            ref = "§{0} ({1})".format(sid[1][1:], re.sub(r"(Rū|Sad) ", r"\1. §", con))
        else:
            ref = "§" + _plano(re.search(r'<span class="sutta-ref">(.*?)</span>', x, re.S)[1]).rstrip(".")
        s = re.search(r'<div class="sad-concord">(.*?)</div>', x, re.S)
        kc = re.search(r'<div class="sutta-breakdown">(.*?)</div>', x, re.S)
        if s:
            ref += " ({0})".format(_plano(s[1]).split(" · ")[0])
        elif not kacc and kc and _plano(kc[1]).startswith("Kacc. §"):
            ref += " ({0})".format(_plano(kc[1]))
        y, k = re.subn(r'\n?<div class="sutta-body">', lambda m: _boton(lengua, "sutta", ancla(sid[1]), ref) + m[0], x, count=1)
        if k != 1:
            raise ValueError("citar: tarjeta sin cuerpo: " + sid[1])
        trozos[j] = y
    n = "".join(trozos)

    if not vistos:
        raise ValueError("citar: capítulo sin pasajes ni suttas")
    t = T[lengua]
    cita = {"obra": obra, "trad": t["trad"].format(version, t["borr"] if borrador else ""), "url": BASE + url}
    f = n.rindex("<script")              # antes del último guion de la página; pali.js lo lee al pulsar
    return cab + n[:f] + "<script>window.CITA=" + json.dumps(cita, ensure_ascii=False).replace("</", "<\\/") + ";</script>\n" + n[f:]
