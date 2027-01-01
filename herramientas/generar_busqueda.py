#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
La búsqueda en todo el sitio (rediseño de la navegación, etapa 4a,
2026-10-08).

    python3 herramientas/generar_busqueda.py

Escribe:

  * site/assets/busqueda-es.json y site/assets/busqueda-en.json, el índice.
    Sólo lo descarga site/assets/buscar.js, y sólo cuando alguien busca:
    ninguna página lo pide al cargar;
  * site/buscar/index.html y site/en/buscar/index.html, la página de
    resultados: una caja y la lista. Son noindex, como los borradores, de
    modo que generar_seo.py no las mete en sitemap.xml.

Qué entra en el índice —título, un texto corto, la dirección y el tipo—, y
de dónde sale. Se lee lo YA PUBLICADO (o los datos que la página publica tal
cual), para que la búsqueda no encuentre nada que el sitio no enseñe:

  Suttas      las 405 páginas /s/N/ (/en/s/N/): §N, el sutta en pāḷi, su
              línea de traducción y, como claves que no se enseñan, las
              palabras pāḷi del bloque del sutta (vutti y ejemplos) y de su
              desglose;
  Glosario    las fichas de la vista alfabética del glosario publicado
              (#g-<id>, el ancla que la página ya tenía): el lema y su
              traducción (la lista normativa, si no Nandisena, si no Smith);
  Raíces      las raíces de Saddanīti-dhātumālā (#r<id>): raíz y
              significado, con la glosa pāḷi como clave;
  Paradigmas  los paradigmas de declinación (#<código>): nombre y género;
  Recursos    las páginas de /recursos/, con su línea de la portada.

BORRADORES (análisis, clasificación, casos, comentarios): NI UNA PALABRA de
su texto. Entran sólo por el título de la página, rotulados «borrador», y
—clasificación y análisis, que tienen una fila por §— por su número: el
índice lleva el título y los § que cubren, y buscar.js arma «§N ·
Clasificación de los suttas» al buscar un número. Decisión del IEBH,
2026-10-08: el contenido de borrador se queda en las páginas de borrador.

La normalización de las claves (norm(), abajo) es la de buscar.js y la de
los buscadores de las páginas (plegar() de pali.js, fold() de raíces):
minúsculas, sin diacríticos (ā = a, ṃ = m, ñ = n…), sin puntuación.

Va en generar_todo.py después de generar_hub.py (lee sus páginas) y antes
de generar_indices.py y generar_seo.py. Es determinista.
"""

import hashlib
import html as H
import json
import os
import re
import sys
import time
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

import cabecera  # noqa: E402
import generar_capitulo as GC  # noqa: E402
import generar_indices as GI  # noqa: E402
from generar_secciones import mapa as mapa_secciones  # noqa: E402

SITIO = os.path.join(RAIZ, "site")
ASSETS = os.path.join(SITIO, "assets")

# Los tipos, en el orden en que salen los grupos de resultados.
TIPOS = ("suttas", "saddaniti", "rupasiddhi", "glosario", "raices", "dhatupatha", "dhatvattha",
         "dhatvattha_versos", "paradigmas", "recursos")

# Las páginas de una sola URL que entienden ?lang=en; las demás siguen la
# lengua guardada (pali_lang).
CON_LANG = ("recursos/glosario/", "recursos/analisis/",
            "recursos/clasificacion/", "recursos/comentarios/")

# El texto corto de una ficha del glosario no pasa de aquí: la definición
# entera está en la página, y el índice tiene que ser pequeño.
CORTO = 110

T = {
    "es": {
        "titulo": "Buscar en el sitio",
        "titulo_pagina": "Buscar · Gramáticas Pāḷi",
        "descripcion": "Búsqueda en todo el sitio: Kaccāyana, Saddanīti, Rūpasiddhi, glosario, raíces "
                       "(Saddanīti, Dhātupāṭha y Dhātvatthasaṅgaha), "
                       "paradigmas y recursos.",
        # La explicación que llevaba la caja grande de la portada, que se quitó
        # (pedido del IEBH, 2026-10-08): la caja de la barra es la única.
        "intro": "Un número lleva a la página de ese sutta ({n} publicados). "
                 "Una palabra, en pāḷi o en español, con diacríticos o sin "
                 "ellos, se busca en los suttas de Kaccāyana, Saddanīti y "
                 "Rūpasiddhi, el glosario, las raíces, los paradigmas y los "
                 "recursos.",
        "etiqueta": "Palabra, término, raíz o número de sutta",
        "boton": "Buscar",
        "ayuda": "Con diacríticos o sin ellos: «karaka» encuentra kāraka. "
                 "Un número busca ese §.",
        "sin_js": "La búsqueda necesita JavaScript. Los suttas se pueden "
                  "abrir por su número desde la barra (§).",
        "tema": "Modo oscuro",
        "copyright": GC.COPYRIGHT,
    },
    "en": {
        "titulo": "Search the site",
        "titulo_pagina": "Search · Pāḷi Grammars",
        "descripcion": "Search the whole site: Kaccāyana, Saddanīti, Rūpasiddhi, glossary, roots "
                       "(Saddanīti, Dhātupāṭha and Dhātvatthasaṅgaha), "
                       "paradigms and resources.",
        "intro": "A number takes you to that sutta's page ({n} published). "
                 "A word, in Pāḷi or English, with or without diacritics, is "
                 "looked up in the suttas of Kaccāyana, Saddanīti and "
                 "Rūpasiddhi, the glossary, the roots, the paradigms and the "
                 "resources.",
        "etiqueta": "Word, term, root or sutta number",
        "boton": "Search",
        "ayuda": "With or without diacritics: «karaka» finds kāraka. "
                 "A number looks up that §.",
        "sin_js": "Search needs JavaScript. Suttas can be opened by number "
                  "from the bar (§).",
        "tema": "Dark mode",
        "copyright": GC.COPYRIGHT_EN,
    },
}

# Lo que buscar.js escribe: van en el atributo data-textos de la página.
TEXTOS_JS = {
    "es": {
        "grupos": {"suttas": "Suttas · Kaccāyana", "saddaniti": "Saddanīti",
                   "rupasiddhi": "Rūpasiddhi", "glosario": "Glosario",
                   "raices": "Raíces · Saddanīti",
                   "dhatupatha": "Raíces · Dhātupāṭha",
                   "dhatvattha": "Raíces · Dhātvatthasaṅgaha",
                   "dhatvattha_versos": "Versos del Dhātvatthasaṅgaha",
                   "paradigmas": "Paradigmas", "recursos": "Recursos"},
        "borrador": "borrador",
        "cargando": "Cargando el índice…",
        "error": "No se pudo cargar el índice de búsqueda.",
        "n_resultados": "{n} resultados para «{q}»",
        "un_resultado": "1 resultado para «{q}»",
        "nada": "Nada coincide con «{q}».",
        "sugerencia": "Pruebe sin diacríticos (karaka, no kāraka) o con un "
                      "número de sutta, por ejemplo 290.",
        "ver_mas": "Ver {n} más",
        "quedan": "de {n}",
    },
    "en": {
        "grupos": {"suttas": "Suttas · Kaccāyana", "saddaniti": "Saddanīti",
                   "rupasiddhi": "Rūpasiddhi", "glosario": "Glossary",
                   "raices": "Roots · Saddanīti",
                   "dhatupatha": "Roots · Dhātupāṭha",
                   "dhatvattha": "Roots · Dhātvatthasaṅgaha",
                   "dhatvattha_versos": "Verses of the Dhātvatthasaṅgaha",
                   "paradigmas": "Paradigms", "recursos": "Resources"},
        "borrador": "draft",
        "solo_es": "No English text yet",
        "cargando": "Loading the index…",
        "error": "The search index could not be loaded.",
        "n_resultados": "{n} results for «{q}»",
        "un_resultado": "1 result for «{q}»",
        "nada": "Nothing matches «{q}».",
        "sugerencia": "Try without diacritics (karaka, not kāraka) or with a "
                      "sutta number, for example 290.",
        "ver_mas": "Show {n} more",
        "quedan": "of {n}",
    },
}

GENERO = {
    "masculino": ("masculino", "masculine"),
    "femenino": ("femenino", "feminine"),
    "neutro": ("neutro", "neuter"),
    "pronombre-m": ("pronombre, masculino", "pronoun, masculine"),
    "pronombre-f": ("pronombre, femenino", "pronoun, feminine"),
    "pronombre-n": ("pronombre, neutro", "pronoun, neuter"),
    "pronombre": ("pronombre", "pronoun"),
    "numeral": ("numeral", "numeral"),
    "sufijos": ("sufijos que son inflexiones", "inflectional suffixes"),
}

# ---------------------------------------------------------------- texto

# La puntuación que los buscadores de las páginas quitan sin dejar hueco
# (plegar() de pali.js): «§290» → «290», «Sattamī-atthe» → «sattamiatthe».
PUNTUACION = re.compile(r"[’'‘\"“”«».,;:()\[\]§+=¿?—–\-]")


def norm(s):
    """Minúsculas, sin diacríticos y sin puntuación: lo mismo que norm() de
    buscar.js. Lo demás que no es letra ni cifra, a espacio."""
    s = unicodedata.normalize("NFD", unicodedata.normalize("NFC", s or ""))
    s = "".join(c for c in s if not unicodedata.category(c).startswith("M"))
    s = s.replace("ŋ", "n").replace("Ŋ", "n").lower()
    s = PUNTUACION.sub("", s)
    s = re.sub(r"[^0-9a-z]+", " ", s)
    return s.strip()


def plano(fragmento):
    t = re.sub(r"<[^>]+>", " ", fragmento or "")
    return re.sub(r"\s+", " ", H.unescape(t)).strip()


def corto(t, n=CORTO):
    t = re.sub(r"\s+", " ", t or "").strip()
    if len(t) <= n:
        return t
    t = t[:n].rsplit(" ", 1)[0].rstrip(" ,;:.—–-")
    return t + "…"


def nfc(t):
    return unicodedata.normalize("NFC", t or "")


def claves(*textos, quitar=""):
    """Las palabras, normalizadas y sin repetir, en el orden en que salen;
    sin las que ya están en `quitar` (el título) ni las de una letra."""
    vistas = set(norm(quitar).split())
    out = []
    for t in textos:
        for w in norm(t).split():
            if len(w) > 1 and not w.isdigit() and w not in vistas:
                vistas.add(w)
                out.append(w)
    return " ".join(out)


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- suttas


def suttas(lengua, secc):
    """Las páginas /s/N/ ya escritas por generar_hub.py: lo que enseñan."""
    out = []
    for n in sorted(int(k) for k in secc["secciones"]):
        cap = secc["secciones"][str(n)]
        en = lengua == "en" and secc["capitulos"][cap]["en"]
        url = "{0}s/{1}/".format("en/" if en else "", n)
        s = leer(os.path.join(SITIO, url, "index.html"))
        pali = plano(re.search(r'<h1 lang="pi">(.*?)</h1>', s, re.S).group(1))
        trad = plano(re.search(r'<p class="hub-trad">(.*?)</p>', s, re.S).group(1))
        bloque = re.search(r'<div class="pali-block">(.*?)</div>', s, re.S)
        bloque = re.sub(r"<abbr\b[^>]*>.*?</abbr>", " ", bloque.group(1) if bloque else "",
                        flags=re.S)
        desglose = re.search(r'<div class="sutta-breakdown">\[(.*?)=', s, re.S)
        k = claves(plano(desglose.group(1)) if desglose else "", plano(bloque),
                   quitar=pali)
        out.append(["suttas", "§{0} {1}".format(n, pali), trad, url, k])
    return out


# ---------------------------------------------------------------- Saddanīti y Rūpasiddhi
# (2027-01-01) Lo publicado de las dos obras: sus páginas en site/, como los suttas de
# Kaccāyana. Si una obra no está publicada, no entra nada de ella.


def titulo_pagina(s):
    return plano(re.search(r"<title>(.*?)</title>", s, re.S).group(1))


def capitulos_de(obra, lengua):
    """Una entrada por capítulo publicado (y por la introducción), con el título de la página.
    En inglés, el capítulo que aún no tiene inglés entra con su página española."""
    out = []
    base = os.path.join(SITIO, obra)
    if not os.path.isdir(base):
        return out
    for raiz, dirs, fs in sorted(os.walk(base)):
        dirs.sort()
        rel = os.path.relpath(raiz, SITIO).replace(os.sep, "/") + "/"
        if "index.html" not in fs or "/s/" in rel or rel == obra + "/":
            continue
        url, l_texto = rel, ""
        if lengua == "en":
            en = os.path.join(SITIO, "en", rel, "index.html")
            if os.path.exists(en):
                url = "en/" + rel
            else:
                l_texto = "es"
        s = leer(os.path.join(SITIO, url, "index.html"))
        t = titulo_pagina(s)
        if obra == "rupasiddhi" and not t.startswith(("Padarūpasiddhi", "Introduc")):
            continue
        out.append([obra, t, "", url, "", False] + ([l_texto] if l_texto else []))

    def orden(e):        # la introducción, los libros, y los capítulos por su número
        m = re.search(r"· (\d+|[IVXL]+)\. ", e[1])
        if not m:
            return (0 if "introduc" in e[3] else 1, 0, e[1])
        n = m.group(1)
        n = int(n) if n.isdigit() else ROMANOS.index(n) + 1
        return (2, n, e[1])
    return sorted(out, key=orden)


ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV",
           "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV",
           "XXVI", "XXVII", "XXVIII"]


def saddaniti(lengua):
    """Las páginas /saddaniti/s/N/ (/en/saddaniti/s/N/): §N, el sutta, su línea de traducción
    y, como claves, las palabras pāḷi de su desglose y de su vutti; y un enlace por capítulo."""
    out = []
    base = os.path.join(SITIO, "saddaniti", "s")
    if not os.path.isdir(base):
        return out
    for n in sorted(os.listdir(base), key=lambda x: (int(re.match(r"\d+", x).group(0)), x)):
        url = "saddaniti/s/{0}/".format(n)
        if lengua == "en" and os.path.exists(os.path.join(SITIO, "en", url, "index.html")):
            url = "en/" + url
        s = leer(os.path.join(SITIO, url, "index.html"))
        pali = plano(re.search(r'<h1 lang="pi"[^>]*>(.*?)</h1>', s, re.S).group(1))
        trad = re.search(r'<p class="hub-trad">(.*?)</p>', s, re.S)
        bloque = re.search(r'<div class="pali-block"[^>]*>(.*?)</div>', s, re.S)
        desglose = re.search(r'<div class="sutta-breakdown">\[(.*?)=', s, re.S)
        k = claves(plano(desglose.group(1)) if desglose else "", plano(bloque.group(1)) if bloque else "",
                   quitar=pali)
        out.append(["saddaniti", "§{0} {1}".format(n, pali), plano(trad.group(1)) if trad else "", url, k])
    return out + capitulos_de("saddaniti", lengua)


def rupasiddhi(lengua):
    """Los suttas de los capítulos publicados de Rūpasiddhi (#sN en la página del capítulo):
    §N, el sutta en pāḷi y su traducción; las palabras del comentario no entran (el índice
    tiene que ser pequeño). Y un enlace por capítulo, del texto y de la Ṭīkā."""
    out = []
    base = os.path.join(SITIO, "rupasiddhi")
    if not os.path.isdir(base):
        return out
    for slug in sorted(os.listdir(base)):
        if slug in ("tika", "introduccion") or not os.path.isdir(os.path.join(base, slug)):
            continue
        url = "rupasiddhi/{0}/".format(slug)
        if lengua == "en" and os.path.exists(os.path.join(SITIO, "en", url, "index.html")):
            url = "en/" + url
        s = leer(os.path.join(SITIO, url, "index.html"))
        trozos = re.split(r'<div class="sutta-card" id="s(\d+)">', s)
        for n, card in zip(trozos[1::2], trozos[2::2]):
            pali = re.search(r'<span class="sutta-pali-title[^"]*" lang="pi">(.*?)</span>', card, re.S)
            trad = re.search(r'<p class="gloss-p"><strong>(.*?)</strong>', card, re.S)
            if not pali:
                raise SystemExit("rupasiddhi/{0} §{1}: sin el sutta en pāḷi".format(slug, n))
            out.append(["rupasiddhi", "§{0} {1}".format(n, plano(pali.group(1))),
                        plano(trad.group(1)) if trad else "", url + "#s" + n, ""])
    out.sort(key=lambda e: int(re.match(r"§(\d+)", e[1]).group(1)))
    return out + capitulos_de("rupasiddhi", lengua)


# ---------------------------------------------------------------- glosario


def datos_glosario():
    """El JSON que lleva dentro la página publicada del glosario."""
    s = leer(os.path.join(SITIO, "recursos", "glosario", "index.html"))
    i = s.index('{"nota"')
    datos, _ = json.JSONDecoder().raw_decode(s[i:])
    return datos


def glosario(lengua, d):
    url = "recursos/glosario/" + ("?lang=en" if lengua == "en" else "")
    out = []
    for g in d["agrupado"]:
        norma = [d["normativo"][i] for i in g["g"]]
        nand = [d["nandisena"][i] for i in g["n"]]
        smith = [d["conspectus"][i] for i in g["c"]]
        texto = ""
        solo_es = False
        # la traducción que enseña la ficha, por la misma prelación que el
        # lema: la lista normativa, Nandisena, Smith. En inglés, lo que la
        # página publica en inglés; si no hay, el español, como la página,
        # y rotulado igual que en ella: «ES», sólo en español (el séptimo
        # campo de la entrada, que buscar.js convierte en la etiqueta).
        for capa in (norma, nand, smith):
            for e in capa:
                t = (e.get("en") if lengua == "en" else None) or e.get("es")
                if t:
                    texto = t
                    solo_es = lengua == "en" and not e.get("en")
                    break
            if texto:
                break
        texto = corto(plano(re.sub(r"\*\*?|`|~~", "", texto)))
        otras = " ".join(p for p, _f in g.get("gr", [])[1:])
        fila = ["glosario", nfc(g["p"]), texto, url + "#g-" + g["id"],
                claves(otras, quitar=g["p"])]
        if solo_es:
            fila += [0, "es"]
        out.append(fila)
    return out


# ---------------------------------------------------------------- raíces


def raices(lengua):
    d = json.load(open(os.path.join(RAIZ, "recursos", "raices", "raices.json"),
                       encoding="utf-8"))
    out = []
    for r in d["raices"]:
        texto = (r.get("en") if lengua == "en" else r.get("es")) or r.get("es") or ""
        out.append(["raices", " / ".join(r["raices"]), corto(texto),
                    "recursos/raices/#r{0}".format(r["id"]),
                    claves(r.get("glosa", ""), quitar=" ".join(r["raices"]))])
    return out


# ------------------------------------------- Dhātupāṭha y Dhātvatthasaṅgaha
#
# Sesión 66, pedido del IEBH: las otras dos obras de la pestaña de raíces
# entran en el índice, cada una en su grupo. Sólo lo publicado y cotejado:
# del Dhātvatthasaṅgaha, el significado pāḷi y, cuando coincide con una glosa
# del Saddanīti, la traducción de Nandisena; las traducciones en borrador de
# las glosas birmanas NO entran (como los demás borradores, que no se
# indexan) hasta que el IEBH firme el glosario. Las traducciones salen de las
# mismas funciones que usa generar_raices.py, para que digan lo mismo.

_OBRAS = {}
_GANAS = ("bhūvādi", "rudhādi", "divādi", "svādi", "kiyādi", "gahādi",
          "tanādi", "curādi")


def _obras():
    if _OBRAS:
        return _OBRAS
    import generar_raices as GR
    datos = json.load(open(GR.DATOS, encoding="utf-8"))
    if os.path.exists(GR.DHATUPATHA):
        dp = json.load(open(GR.DHATUPATHA, encoding="utf-8"))
        ingles = (json.load(open(GR.DP_INGLES, encoding="utf-8"))
                  if os.path.exists(GR.DP_INGLES) else None)
        GR.traducir_dp(datos, dp, ingles)
        _OBRAS["dp"] = dp
    if os.path.exists(GR.DHATVATTHA):
        dv = json.load(open(GR.DHATVATTHA, encoding="utf-8"))
        glosas = (json.load(open(GR.DV_GLOSAS, encoding="utf-8"))
                  if os.path.exists(GR.DV_GLOSAS) else None)
        GR.concordar_dv(datos, dv)
        GR.traducir_dv(datos, dv, glosas)
        _OBRAS["dv"] = dv
    return _OBRAS


def dhatupatha(lengua):
    dp = _obras().get("dp")
    if not dp:
        return []
    out = []
    for i, x in enumerate(dp["entradas"]):
        tr = x.get("en") if lengua == "en" else x.get("es")
        texto = x["glosa"] + (" — " + tr if tr else "")
        ref = "nº {0}{1}, gaṇa {2}".format(x["n"], x.get("sufijo", ""), x.get("gana", ""))
        out.append(["dhatupatha", x["raiz"], corto(texto) + " · " + ref,
                    "recursos/raices/#dp{0}".format(i),
                    ""])
    return out


def dhatvattha(lengua):
    dv = _obras().get("dv")
    if not dv:
        return []
    out = []
    for i, x in enumerate(dv["entradas"]):
        partes = []
        for s in x["sentidos"]:
            t = s.get("pali") or ""
            if s.get("tr") == "sad":         # sólo lo que no es borrador
                tr = s.get("en") if lengua == "en" else s.get("es")
                if tr:
                    t += " — " + tr.rstrip(".")
            if t:
                partes.append(t)
        ref = ["v. {0}".format(x["verso"])] if x.get("verso") else []
        if x.get("gana"):
            ref.insert(0, " · ".join(_GANAS[n - 1] for n in x["gana"]))
        ref.append("p. {0}".format(x["pagina"]))
        texto = corto("; ".join(partes)) if partes else ""
        texto = (texto + " · " if texto else "") + ", ".join(ref[1:] if x.get("gana") else ref)
        if x.get("gana"):
            texto += " · " + ref[0]
        titulo = " / ".join(x["nombres"]) if x.get("nombres") else x["raiz"]
        out.append(["dhatvattha", titulo, texto,
                    "recursos/raices/#dv{0}".format(i),
                    claves(x["raiz"], quitar=titulo + " " + texto)])
    return out


def dhatvattha_versos(lengua):
    dv = _obras().get("dv")
    if not dv:
        return []
    out = []
    for v in dv.get("versos", []):
        texto = " / ".join(v["lineas"])
        extra = " ".join(t for t in (v.get("cierre"), v.get("kanda_fin")) if t)
        out.append(["dhatvattha_versos", "v. {0}".format(v["n"]),
                    corto(texto, 220),
                    "recursos/raices/#dvv{0}".format(v["n"]),
                    claves(texto, extra, quitar=corto(texto, 220))])
    return out


# ---------------------------------------------------------------- paradigmas


def paradigmas(lengua):
    base = os.path.join(RAIZ, "recursos", "paradigmas")
    d = json.load(open(os.path.join(base, "paradigmas.json"), encoding="utf-8"))
    ing = json.load(open(os.path.join(base, "ingles.json"), encoding="utf-8"))
    en_ok = bool(ing.get("adjudicado"))
    out = []
    for p in d["paradigmas"]:
        nombre = p["paradigma"]
        if lengua == "en" and en_ok:
            nombre = ing.get("paradigmas", {}).get(p["codigo"], {}).get("paradigma") or nombre
        gen = GENERO.get(p.get("genero"), (p.get("genero", ""),) * 2)
        out.append(["paradigmas", "{0} · {1}".format(p["codigo"], nombre),
                    gen[1 if lengua == "en" else 0],
                    "recursos/paradigmas/#" + p["codigo"].replace("#", "num"), ""])
    return out


# ---------------------------------------------------------------- recursos


def recursos(lengua):
    out = []
    for _grupo, items in GI.recursos_descritos():
        for href, t_es, t_en, d_es, d_en, borrador in items:
            url = "recursos/" + href
            if lengua == "en" and url in CON_LANG:
                url += "?lang=en"
            titulo = t_en if lengua == "en" else t_es
            # de un borrador, sólo el título: ni su línea
            # las etiquetas de la línea son de texto corrido (<i>…</i>): se
            # quitan sin dejar hueco, o queda «Saddanīti , con»
            texto = "" if borrador else plano(re.sub(r"<[^>]+>", "", d_en if lengua == "en" else d_es))
            e = ["recursos", titulo, texto, url, ""]
            if borrador:
                e.append(1)
            out.append(e)
    return out


def tramos(ns):
    """[1, 2, 3, 7] → [[1, 3], [7, 7]]."""
    out = []
    for n in sorted(ns):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return out


def borradores_por_sutta(lengua):
    """Los dos borradores que tienen una fila por §: su título y los § que
    cubren. Nada más."""
    lq = "?lang=en" if lengua == "en" else ""
    titulos = {}
    for _g, items in GI.recursos_descritos():
        for href, t_es, t_en, _de, _dn, _b in items:
            titulos[href] = t_en if lengua == "en" else t_es
    return [
        {"t": titulos["clasificacion/"], "u": "recursos/clasificacion/" + lq + "#s{n}",
         "n": tramos(GC.filas_borrador("clasificacion"))},
        {"t": titulos["analisis/"], "u": "recursos/analisis/" + lq + "#s{n}",
         "n": tramos(GC.filas_borrador("analisis"))},
    ]


# ---------------------------------------------------------------- página

PAGINA = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<meta name="robots" content="noindex"/>
<title>{titulo_pagina}</title>
<meta content="{descripcion}" name="description"/>
<link href="{raiz}assets/favicon.svg" rel="icon" type="image/svg+xml"/>
<link href="{raiz}assets/pali.css?v={v}" rel="stylesheet"/>
</head>
<body>
<script>/* Tema guardado, antes de pintar (clave común pali_dark). */
try{{var _d=localStorage.getItem('pali_dark');
if(_d==='1'||(_d===null&&matchMedia('(prefers-color-scheme: dark)').matches))
document.body.classList.add('dark');}}catch(e){{}}
/* Lengua: la misma regla y la misma redirección que los capítulos y las
   páginas de sutta; la búsqueda (?q=) viaja con ella. */
function paliLang(){{var g=null;
try{{g=localStorage.getItem('pali_lang');}}catch(e){{}}
if(g==='en'||g==='es')return g;
var n=(navigator.languages&&navigator.languages[0])||navigator.language||'';
return /^en\\b/i.test(n)?'en':'es';}}
try{{if(paliLang()==='{otra_lang}')location.replace('{otra_url}'+location.search+location.hash)}}catch(e){{}}</script>
<button id="dark-btn" type="button" aria-label="{tema}" onclick="document.body.classList.toggle('dark');try{{localStorage.setItem('pali_dark',document.body.classList.contains('dark')?'1':'0')}}catch(e){{}}">◐</button>
<a id="lang-btn" href="{otra_url}" onclick="try{{localStorage.setItem('pali_lang','{otra_lang}')}}catch(e){{}};this.href='{otra_url}'+location.search+location.hash">{otra_lang_may}</a>
<main class="busca" id="busca" data-indice="{raiz}assets/busqueda-{lang}.json?v={vi}" data-textos="{textos}">
<h1>{titulo}</h1>
<p class="busca-intro">{intro}</p>
<form class="busca-form" id="busca-form" role="search" action="./" method="get">
<label for="busca-q">{etiqueta}</label>
<div class="busca-fila"><input id="busca-q" name="q" type="search" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" aria-describedby="busca-ayuda"/>
<button type="submit">{boton}</button></div>
<p class="busca-ayuda" id="busca-ayuda">{ayuda}</p>
</form>
<p class="busca-estado" id="busca-estado" role="status" aria-live="polite"></p>
<div class="busca-res" id="busca-res"></div>
<noscript><p class="busca-estado">{sin_js}</p></noscript>
<div class="idx-foot hub-pie">
<span class="marca-lockup"></span>
<p>{copyright}</p>
</div>
</main>
<script defer src="{raiz}assets/buscar.js?v={vb}"></script>
</body>
</html>
"""


def huella(ruta):
    with open(ruta, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def pagina(lengua, v_indice, n_suttas):
    t = T[lengua]
    raiz = "../" if lengua == "es" else "../../"
    otra = "en" if lengua == "es" else "es"
    otra_url = "/en/buscar/" if otra == "en" else "/buscar/"
    buscar_js = os.path.join(ASSETS, "buscar.js")
    html = PAGINA.format(
        lang=lengua, raiz=raiz, v=cabecera.version_assets(), vi=v_indice,
        vb=huella(buscar_js) if os.path.exists(buscar_js) else "0",
        titulo_pagina=H.escape(t["titulo_pagina"]), descripcion=H.escape(t["descripcion"]),
        otra_lang=otra, otra_url=otra_url, otra_lang_may=otra.upper(),
        tema=H.escape(t["tema"]), titulo=H.escape(t["titulo"]),
        intro=H.escape(t["intro"].format(n=n_suttas)),
        etiqueta=H.escape(t["etiqueta"]), boton=H.escape(t["boton"]),
        ayuda=H.escape(t["ayuda"]), sin_js=H.escape(t["sin_js"]),
        copyright=t["copyright"],
        textos=H.escape(json.dumps(TEXTOS_JS[lengua], ensure_ascii=False,
                                   separators=(",", ":")), quote=True))
    return cabecera.insertar(html, "buscar", idioma=lengua, otra_url=otra_url, raiz=raiz)


# ---------------------------------------------------------------- main


def main():
    t0 = time.time()
    secc = mapa_secciones()
    glos = datos_glosario()
    informe = []
    for lengua in ("es", "en"):
        entradas = (suttas(lengua, secc) + saddaniti(lengua) + rupasiddhi(lengua)
                    + glosario(lengua, glos) + raices(lengua)
                    + dhatupatha(lengua) + dhatvattha(lengua)
                    + dhatvattha_versos(lengua)
                    + paradigmas(lengua) + recursos(lengua))
        for e in entradas:
            e[0] = TIPOS.index(e[0])
            e[1], e[2] = nfc(e[1]), nfc(e[2])
        indice = {
            "_nota": "Generado por herramientas/generar_busqueda.py; no editar a mano. "
                     "Cada entrada: [tipo, título, texto, dirección desde la raíz del "
                     "sitio, claves normalizadas, borrador, lengua del texto "
                     "si no es la de la página].",
            "tipos": list(TIPOS),
            "borradores": borradores_por_sutta(lengua),
            "e": entradas,
        }
        texto = json.dumps(indice, ensure_ascii=False, separators=(",", ":"))
        ruta = os.path.join(ASSETS, "busqueda-{0}.json".format(lengua))
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        tam = os.path.getsize(ruta)
        if tam > 2 * 1024 * 1024:
            print("✗ {0}: {1} bytes, más de 2 MB".format(os.path.relpath(ruta, RAIZ), tam))
            return 1
        cuenta = [sum(1 for e in entradas if e[0] == i) for i in range(len(TIPOS))]
        destino = os.path.join(SITIO, "buscar") if lengua == "es" else os.path.join(SITIO, "en", "buscar")
        os.makedirs(destino, exist_ok=True)
        with open(os.path.join(destino, "index.html"), "w", encoding="utf-8") as f:
            f.write(pagina(lengua, huella(ruta), cuenta[TIPOS.index("suttas")]))
        informe.append("{0}: {1} entradas ({2}) · {3} KB".format(
            lengua.upper(), len(entradas),
            " · ".join("{0} {1}".format(c, n) for c, n in zip(cuenta, TIPOS)),
            (tam + 1023) // 1024))
    print("índice de búsqueda y /buscar/, /en/buscar/ · {0:.1f} s\n{1}".format(
        time.time() - t0, "\n".join(informe)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
