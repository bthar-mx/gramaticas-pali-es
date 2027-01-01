#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Las páginas de Padarūpasiddhi y de su Ṭīkā: VISTA PREVIA PRIVADA.

    python3 herramientas/generar_rupasiddhi.py
    python3 -m http.server 8796 --bind 127.0.0.1 \\
            --directory docs/privado/rupasiddhi-sitio/vista-previa

Los borradores son de otro trabajo (docs/privado/rupasiddhi/, la traducción):
aquí sólo se leen, nunca se tocan. Este guion NO está en generar_todo.py y,
sin --sitio, sólo escribe bajo docs/privado/, que .gitignore excluye.

Con --sitio escribe en site/rupasiddhi/ y site/en/rupasiddhi/, y nada más: lo
que diga PUBLICAR. Lo llama generar_todo.py desde el día del lanzamiento (el
paso lo añade docs/privado/rupasiddhi-sitio/lanzamiento/lanzar_rupasiddhi.py).
No depende de Saddanīti: si Rūpasiddhi no sale, Saddanīti no cambia.

Escribe, bajo la salida:

  rupasiddhi/                       la portada de la obra
  rupasiddhi/introduccion/          la introducción
  rupasiddhi/<capítulo>/            Rūpasiddhi, una tarjeta por sutta
  rupasiddhi/tika/<capítulo>/       la Ṭīkā del mismo capítulo, con los mismos números
  en/rupasiddhi/…                   lo mismo, en inglés

Cada tarjeta lleva un botón «Ṭīkā» (o «Rūpasiddhi», en la Ṭīkā) que lleva al
mismo sutta en la otra página, con su globo, como en las páginas de revisión.

El guion se detiene si un borrador no tiene la forma esperada, si alguna
palabra suya no llega a la página, si una nota no tiene llamada (o al revés),
o si hay texto que no esté en NFC.
"""
import html as H
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

import cabecera  # noqa: E402
import generar_capitulo as GC  # noqa: E402

SITIO = os.path.join(RAIZ, "site")
PRIVADO = os.path.join(RAIZ, "docs", "privado")
FUENTE = os.path.join(PRIVADO, "rupasiddhi")           # los borradores (otro trabajo: sólo lectura)
SALIDA = os.path.join(PRIVADO, "rupasiddhi-sitio", "vista-previa")
SITIO_MODO = "--sitio" in sys.argv
if SITIO_MODO:
    SALIDA = SITIO

# ---------------------------------------------------------------- publicación
# Lo aprobado por el IEBH, con su fecha: lo demás lleva «borrador» en la vista previa.
APROBADO = {
    ("introduccion", "es"): "2026-12-25", ("introduccion", "en"): "2026-12-25",
    ("sandhi", "en"): "2026-12-29", ("nama", "en"): "2026-12-29", ("karaka", "en"): "2026-12-29",
    # el español de Sandhi y Nāma, con los cambios de sus respuestas (IEBH, 2026-12-29)
    ("sandhi", "es"): "2026-12-29", ("nama", "es"): "2026-12-29",
    # el español de Kāraka y el inglés de Samāsa (IEBH, 2026-12-29)
    ("karaka", "es"): "2026-12-29", ("samasa", "en"): "2026-12-29",
    # el español de Samāsa y el inglés de Taddhita (IEBH, 2026-12-29)
    ("samasa", "es"): "2026-12-29", ("taddhita", "en"): "2026-12-29",
    # el español de Taddhita y el inglés de Ākhyāta y Kibbidhāna (IEBH, 2026-12-29)
    ("taddhita", "es"): "2026-12-29", ("akhyata", "en"): "2026-12-29", ("kibbidhana", "en"): "2026-12-29",
    # el español de Ākhyāta y de Kibbidhāna (IEBH, 2026-12-29): la obra entera
    ("akhyata", "es"): "2026-12-29", ("kibbidhana", "es"): "2026-12-29",
}
# Lo que sale al sitio. Lo decide el IEBH: estos valores sólo cambian con su visto bueno.
# El 1 de enero, toda la obra (IEBH, 2026-12-29): la introducción y los siete capítulos en
# inglés y en español, todo aprobado por el IEBH: es la versión 1.0.
PUBLICAR = {
    ("introduccion", "es"): True, ("introduccion", "en"): True,
    ("sandhi", "en"): True, ("nama", "en"): True, ("karaka", "en"): True,
    ("sandhi", "es"): True, ("nama", "es"): True, ("karaka", "es"): True,
    ("samasa", "en"): True, ("samasa", "es"): True,
    ("taddhita", "en"): True, ("taddhita", "es"): True,
    ("akhyata", "en"): True, ("akhyata", "es"): True,
    ("kibbidhana", "en"): True, ("kibbidhana", "es"): True,
}
INDEXAR = True        # como el resto del sitio, desde el primer día (como Saddanīti)


def publico(clave, lengua):
    """En la vista previa se ve todo lo que hay; en el sitio, sólo lo de PUBLICAR."""
    return not SITIO_MODO or PUBLICAR.get((clave, lengua), False)


def aprobado(clave, lengua):
    return (clave, lengua) in APROBADO


CAPS = [  # dirección, prefijo de los archivos, kaṇḍa, nombre corto, contenido (es, en), suttas
    ("sandhi", "0", "Sandhikaṇḍa", "Sandhi", "Combinación eufónica", "Euphonic combination", "§1–§59"),
    ("nama", "[12]", "Nāmakaṇḍa", "Nāma", "El nombre, con los prefijos y las partículas",
     "The noun, with the prefixes and particles", "§60–§282"),
    ("karaka", "3", "Kārakakaṇḍa", "Kāraka", "Los *kāraka* y los significados de las inflexiones",
     "The *kārakas* and the meanings of the inflections", "§283–§329"),
    ("samasa", "4", "Samāsakaṇḍa", "Samāsa", "Compuestos", "Compounds", "§330–§360"),
    ("taddhita", "5", "Taddhitakaṇḍa", "Taddhita", "Derivados secundarios", "Secondary derivatives",
     "§361–§423"),
    ("akhyata", "6", "Ākhyātakaṇḍa", "Ākhyāta", "El verbo", "The verb", "§424–§544"),
    ("kibbidhana", "7", "Kibbidhānakaṇḍa", "Kibbidhāna", "Derivados primarios", "Primary derivatives",
     "§545–§684"),
]
CAP = {c[0]: dict(slug=c[0], pre=c[1], pali=c[2], corto=c[3], es=c[4], en=c[5], rango=c[6], num=i)
       for i, c in enumerate(CAPS, 1)}

T = {
    "es": {
        "aviso": "Vista previa privada: no está publicada.",
        "borrador": "borrador", "aprobado": "aprobado", "en_ingles": "en inglés",
        "prep": "en preparación",
        "borr_cap": "Borrador: esta traducción aún no la ha aprobado el IEBH.",
        "obra_sub": "Gramática pāḷi de Buddhappiya", "tika_sub": "Ṭīkā de Buddhappiya a su Padarūpasiddhi",
        "ver_tika": "Ṭīkā", "ver_rupa": "Rūpasiddhi",
        "tip_tika": "Ir a la Ṭīkā de este sutta", "tip_tika_p": "Ir a la Ṭīkā de esta parte",
        "tip_rupa": "Volver a este sutta en Rūpasiddhi", "tip_rupa_p": "Volver a esta parte en Rūpasiddhi",
        "sin_tika": "La Ṭīkā no comenta este sutta.",
        "a_tika": "La Ṭīkā de este capítulo", "a_tika_sub": "Padarūpasiddhiṭīkā, con los mismos números",
        "a_rupa": "El texto de este capítulo", "a_rupa_sub": "Padarūpasiddhi, con los mismos números",
        "como": "Cómo se lee", "correcciones": "Correcciones al texto pāḷi",
        "ver_notas": "Notas", "parte": "Parte", "inicio": "Inicio",
        "cap_anterior": "Capítulo anterior", "siguiente": "Capítulo siguiente", "obra": "Padarūpasiddhi",
        "cap_de": "Capítulo {0} de 7",
        "credito": 'Traducción del IEBH. Licencia <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.es">CC BY-NC-ND 4.0</a>.',
        "ayuda": "El pāḷi y la traducción van juntos, pasaje por pasaje. «Cómo se lee», arriba, explica las marcas.",
        "titulo": "Padarūpasiddhi y su Ṭīkā", "autor": "de Buddhappiya (siglos XII–XIII)",
        "intro": "Traducción de Padarūpasiddhi, la gramática pāḷi de Buddhappiya, y de su Ṭīkā, "
                 "capítulo por capítulo, con los mismos números y enlaces de una a otra. Se traduce "
                 "primero al inglés y después al español.",
        "intro_l": "Introducción a la traducción", "caps": "Los siete capítulos",
        "texto": "Texto", "tika": "Ṭīkā", "intro_t": "Introducción", "cont": "Contenido",
        "notas": "Notas", "volver": "volver",
    },
    "en": {
        "aviso": "Private preview: not published.",
        "borrador": "draft", "aprobado": "approved", "en_ingles": "in English",
        "prep": "in preparation",
        "borr_cap": "Draft: this translation has not yet been approved by IEBH.",
        "obra_sub": "Buddhappiya's Pāḷi grammar", "tika_sub": "Buddhappiya's Ṭīkā on his Padarūpasiddhi",
        "ver_tika": "Ṭīkā", "ver_rupa": "Rūpasiddhi",
        "tip_tika": "Go to the Ṭīkā of this sutta", "tip_tika_p": "Go to the Ṭīkā of this part",
        "tip_rupa": "Go back to this sutta in Rūpasiddhi", "tip_rupa_p": "Go back to this part in Rūpasiddhi",
        "sin_tika": "The Ṭīkā has no comment on this sutta.",
        "a_tika": "The Ṭīkā of this chapter", "a_tika_sub": "Padarūpasiddhiṭīkā, with the same numbers",
        "a_rupa": "The text of this chapter", "a_rupa_sub": "Padarūpasiddhi, with the same numbers",
        "como": "How to read it", "correcciones": "Corrections to the Pāḷi text",
        "ver_notas": "Notes", "parte": "Part", "inicio": "Beginning",
        "cap_anterior": "Previous chapter", "siguiente": "Next chapter", "obra": "Padarūpasiddhi",
        "cap_de": "Chapter {0} of 7",
        "credito": 'Translation by IEBH. Licence <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.en">CC BY-NC-ND 4.0</a>.',
        "ayuda": "The Pāḷi and the translation go together, passage by passage. “How to read it”, above, explains the marks.",
        "titulo": "Padarūpasiddhi and its Ṭīkā", "autor": "by Buddhappiya (12th–13th century)",
        "intro": "Translation of Padarūpasiddhi, Buddhappiya's Pāḷi grammar, and of its Ṭīkā, chapter "
                 "by chapter, with the same numbers and links from one to the other. It is translated "
                 "first into English and then into Spanish.",
        "intro_l": "Introduction to the translation", "caps": "The seven chapters",
        "texto": "Text", "tika": "Ṭīkā", "intro_t": "Introduction", "cont": "Contents",
        "notas": "Notes", "volver": "back",
    },
}

CSS = """<meta content="noindex, nofollow" name="robots"/>
<style>
/* Lo propio de Rūpasiddhi; los colores y las letras son los de base.css. */
.rs-aviso{font:600 13px/1.45 var(--sans);color:var(--rakta);border:1px solid;border-radius:6px;padding:.5rem .8rem;margin:0 0 1rem}
.rs-parte,.rs-sub,.rs-pasaje,.rs-ancla{scroll-margin-top:calc(var(--cabecera-h,0px) + 3.5rem)}
.kanda-heading{text-transform:none;letter-spacing:0}.kanda-heading i{font-family:var(--serif);font-style:normal}
.rs-sub{font:600 13px/1.4 var(--sans);color:var(--text2);margin:1.4rem 0 .5rem}
.rs-pasaje{margin:0 0 .8rem;padding:.8rem 1.25rem;border-left:3px solid var(--border2)}
.rs-pasaje .pali-block,.sutta-body .pali-block{margin-bottom:.5rem}
.rs-trad p,.rs-trad li{font:400 15px/1.7 var(--serif);margin:0 0 .5rem}
.rs-trad ul{margin:0 0 .5rem;padding-left:1.3rem}
.rs-trad .gloss-p{font-weight:600}
.rs-tabla{overflow-x:auto;margin:.6rem 0}.rs-tabla table{border-collapse:collapse;font-size:.95em}
.rs-tabla th,.rs-tabla td{border-bottom:1px solid var(--border);padding:.25rem .7rem .25rem 0;text-align:left;vertical-align:top}
.rs-tabla th{font:600 12px/1.4 var(--sans);color:var(--text2)}
.rs-ir{margin:0 0 .6rem}
.rs-ir-cap{margin:0 0 1rem}
.rs-ir a{display:inline-block;font:600 12px/1 var(--sans);padding:.35rem .6rem;border:1px solid var(--border2);border-radius:999px;color:var(--accent);text-decoration:none;position:relative}
.rs-ir a:hover{border-color:var(--accent)}
.rs-ir a[data-tip]:hover::after,.rs-ir a[data-tip]:focus::after{content:attr(data-tip);position:absolute;left:0;top:calc(100% + 6px);z-index:30;white-space:nowrap;font:400 12px/1.3 var(--sans);background:var(--text);color:var(--bg);padding:.35rem .55rem;border-radius:5px}
.rs-sin{font:13px/1.4 var(--sans);color:var(--text3);margin:0 0 .6rem}
.rs-cuadros{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:.6rem;margin:0 0 1rem}
.rs-tabla-l{display:block;padding:.7rem 1rem;border:1px solid var(--border2);border-radius:8px;text-decoration:none;color:var(--text)}
.rs-tabla-l:hover{border-color:var(--accent)}
.rs-tabla-l strong{color:var(--accent);font:600 15px/1.4 var(--sans)}.rs-tabla-l span{display:block;font:13px/1.4 var(--sans);color:var(--text2)}
details.rs-como{border:1px solid var(--border);border-radius:8px;padding:.5rem 1rem;margin:0 0 1rem;font:14px/1.55 var(--sans)}
details.rs-como summary{cursor:pointer;font-weight:600;color:var(--text2)}
details.rs-como ul{margin:.5rem 0 0;padding-left:1.2rem}
.rs-corr{margin-top:2rem;padding-top:1rem;border-top:1px solid var(--border)}
.rs-corr h2{font:600 15px/1.4 var(--sans);color:var(--text2)}
.rs-corr .rs-trad p,.rs-corr .rs-trad li{font-size:14px}
.sutta-breakdown a{color:var(--accent)}
.rs-cola{font:13px var(--sans);color:var(--text2);margin-left:.4rem}
.fn-tip-box,.fn-item{overflow-wrap:anywhere}
.sad-notas,.fn-block{font-size:14px}
@media(max-width:760px){.rs-pasaje{padding:.7rem .8rem}}
@media print{.rs-aviso,.rs-ir{display:none}}
</style>
"""


class Error(Exception):
    pass


def e(t):
    return H.escape(t, quote=True)


ESCRIBIBLES_SITIO = [os.path.join("site", "rupasiddhi"), os.path.join("site", "en", "rupasiddhi")]


def escribir(ruta, texto):
    real = os.path.realpath(ruta)
    if SITIO_MODO:
        if not any(real.startswith(os.path.join(os.path.realpath(RAIZ), d) + os.sep) for d in ESCRIBIBLES_SITIO):
            raise Error("en el sitio sólo se escribe en site/rupasiddhi/ y site/en/rupasiddhi/: " + ruta)
        texto = para_el_sitio(texto, ruta)
    elif not real.startswith(os.path.realpath(PRIVADO) + os.sep):
        raise Error("sólo se escribe bajo docs/privado/: " + ruta)
    if unicodedata.normalize("NFC", texto) != texto:
        raise Error("texto que no está en NFC: " + ruta)
    if "ṁ" in texto:
        raise Error("«ṁ» en " + ruta)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)


def para_el_sitio(texto, ruta):
    """Lo que la vista previa lleva y el sitio no: el aviso de vista privada y el
    noindex. Y nada que lleve a lo que no se publica."""
    for l in ("es", "en"):
        texto = texto.replace('<p class="rs-aviso">{0}</p>\n'.format(T[l]["aviso"]), "")
        texto = texto.replace('<p class="rs-aviso">{0}</p>'.format(T[l]["aviso"]), "")
    if INDEXAR:
        texto = texto.replace('<meta content="noindex, nofollow" name="robots"/>\n', "")
        texto = texto.replace('<meta content="noindex, nofollow" name="robots"/>', "")
    prohibido = ["Vista previa privada", "Private preview", "file://", "docs/privado", "DUDA",
                 'class="borrador"']
    for slug in CAP:
        for l in ("es", "en"):
            if not publico(slug, l):
                u = "{0}rupasiddhi/{1}/".format("en/" if l == "en" else "", slug)
                prohibido += [u, u.replace("rupasiddhi/", "rupasiddhi/tika/")]
    for x in prohibido:
        for m in re.finditer(re.escape(x), texto):
            antes = texto[max(0, m.start() - 4):m.start()]
            if x.startswith(("rupasiddhi/", "en/")) and antes.endswith("en/") and not x.startswith("en/"):
                continue        # «en/rupasiddhi/x/» no es «rupasiddhi/x/»
            raise Error("{0} lleva «{1}», que no sale al sitio".format(os.path.relpath(ruta, RAIZ), x))
    return texto


# ---------------------------------------------------------------- los borradores

def archivos(cap, tipo, lengua):
    """Los borradores de un capítulo, en orden: Rūpasiddhi (tipo = su dirección) o la Ṭīkā."""
    import glob
    pat = os.path.join(FUENTE, "{0}?-{1}-*.md".format(cap["pre"], "tika" if tipo == "tika" else cap["slug"]))
    fs = sorted(f for f in glob.glob(pat) if f.endswith(".en.md") == (lengua == "en"))
    if tipo != "tika":
        fs = [f for f in fs if "-tika-" not in os.path.basename(f)]
    return fs


RE_CORR = re.compile(r"^## (Corrections|Correcciones)\b.*$", re.M)
RE_COMO = re.compile(r"^\*\*(How to read it|Cómo se lee)\*\*\s*$", re.M)


def une(fs):
    """Une los archivos: la guía del primero, el cuerpo de todos, las notas
    numeradas seguidas y las correcciones al final. Devuelve (guía, cuerpo,
    correcciones, notas)."""
    guia, cuerpo, corr, notas = "", "", "", {}
    for k, f in enumerate(fs):
        x = re.sub(r"<!--.*?-->", "", open(f, encoding="utf-8").read(), flags=re.S)
        m = re.search(r"^#{2,3} ", x, re.M)
        if not m:
            raise Error(os.path.basename(f) + ": sin ningún título ##")
        pre, x = x[:m.start()], x[m.start():]
        if k == 0:
            mc = RE_COMO.search(pre)
            if mc:
                guia = pre[mc.end():].split("\n---")[0].strip()
        mc = RE_CORR.search(x)
        if mc:
            x, c = x[:mc.start()], x[mc.end():]
            corr += "\n\n" + c.strip()
        # las notas de cada archivo se numeran seguidas en todo el capítulo
        defs = re.findall(r"^\[\^([\w-]+)\]: ", x + "\n" + (c if mc else ""), re.M)
        o = {d: str(len(notas) + i) for i, d in enumerate(defs, 1)}
        for d in defs:
            notas[o[d]] = None

        def ren(m):
            if m.group(1) not in o:
                raise Error("{0}: llamada sin nota [^{1}]".format(os.path.basename(f), m.group(1)))
            return "[^{0}]".format(o[m.group(1)])
        x = re.sub(r"\[\^([\w-]+)\]", ren, x)
        if mc:
            corr = corr[:len(corr) - len(c.strip())] + re.sub(r"\[\^([\w-]+)\]", ren, c.strip())
        cuerpo += x + "\n\n"
    for parte in (cuerpo, corr):
        for k, v in re.findall(r"^\[\^(\d+)\]: (.*?)\s*$", parte, re.M):
            notas[k] = v
    if any(v is None for v in notas.values()):
        raise Error("nota sin texto: " + ", ".join(k for k, v in notas.items() if v is None))
    quitar = lambda s: re.sub(r"^\[\^\d+\]: .*$", "", s, flags=re.M)  # noqa: E731
    return guia, quitar(cuerpo), quitar(corr).strip(), notas


def clave_parte(tit):
    """«Saññāvidhānavaṇṇanā: …», «Ṭīkā on Opasaggikapada: …», «The close of the chapter» → clave común."""
    t = tit.split(":")[0]
    t = re.sub(r"^(Ṭīkā (on|de|del|sobre) )", "", t)
    t = re.sub(r"vaṇṇanā$", "", t.strip())
    t = re.sub(r"^\d+\.\s*", "", t)
    t = unicodedata.normalize("NFKD", t.lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in t if not unicodedata.combining(c))).strip("-")


def secciones(cuerpo):
    """[{'niv', 'tit', 'n' (§ de Rūpasiddhi o None), 'kacc', 'c'}] en orden."""
    out = []
    partes = re.split(r"^(#{2,3}) (.*)$", cuerpo, flags=re.M)
    if partes[0].strip(" \n-"):
        raise Error("texto antes del primer título: " + partes[0].strip()[:60])
    for i in range(1, len(partes), 3):
        niv, tit, c = len(partes[i]), partes[i + 1].strip(), partes[i + 2]
        m = re.search(r"Rū\. §(\d+)", tit)
        kacc = []
        mk = re.search(r"\(([^)]*Kacc\.[^)]*)\)", tit)
        if mk:
            kacc = re.findall(r"§(\d+)", mk.group(1))
        out.append(dict(niv=niv, tit=tit, n=m.group(1) if m else None, kacc=kacc, c=c))
    return out


def pares(c):
    """El cuerpo de una sección en pares [(pāḷi, traducción)]: líneas «>» y las que siguen."""
    out, modo = [], None
    for l in c.split("\n"):
        if l.strip() == "---":
            continue
        p = l.startswith(">")
        if not l.strip():
            if out:
                out[-1][modo].append("")
            continue
        if p and modo != "pi":
            out.append({"pi": [], "tr": []})
            modo = "pi"
        elif not p:
            if not out:
                out.append({"pi": [], "tr": []})
            modo = "tr"
        out[-1][modo].append(re.sub(r"^> ?", "", l) if p else l)
    return out


# ---------------------------------------------------------------- texto en línea

class Render:
    def __init__(self, lengua, notas, cap, tipo, raiz, mapa):
        self.lengua, self.notas, self.cap, self.tipo, self.raiz, self.mapa = lengua, notas, cap, tipo, raiz, mapa
        self.usadas, self.todas = [], []

    def url_kacc(self, n):
        if os.path.exists(os.path.join(SITIO, "s", n, "index.html")):
            return "{0}{1}s/{2}/".format(self.raiz, "en/" if self.lengua == "en" else "", n)
        return None

    def url_ru(self, n):
        """Un sutta de Rūpasiddhi: en esta página, o en la de su capítulo si se publica."""
        slug = self.mapa.get(int(n))
        if not slug:
            return None
        if slug == self.cap["slug"] and self.tipo == "rupa":
            return "#s" + n
        if (slug, self.lengua) not in DISPONIBLE or n not in SUTTAS.get((slug, self.lengua), ()):
            return None
        return "{0}{1}rupasiddhi/{2}/#s{3}".format(self.raiz, "en/" if self.lengua == "en" else "", slug, n)

    def enlazar(self, t):
        previo = {"fin": 0, "obra": ""}

        def rep(m):
            n, antes = m.group(1), t[:m.start()]
            entre = t[previo["fin"]:m.start()]
            mo = re.search(r"\b(Kacc|Rū|Kac)\.\s?$", antes)
            if mo:
                obra = "Kacc" if mo.group(1).startswith("Kac") else "Rū"
            elif previo["fin"] and re.match(r"^(,|, and| and| y| or| o|–|-| to| a)\s?$", entre):
                obra = previo["obra"]
            elif re.search(r"\b[A-ZĀĪŪ][\w-]*\.\s?$", antes):
                obra = "otra"                         # Sad. §, Mogg. §, Nir. §…
            else:
                obra = "Rū"                           # «§ alone is a sutta of Rūpasiddhi»
            previo.update(fin=m.end(), obra=obra)
            url = self.url_kacc(n) if obra == "Kacc" else self.url_ru(n) if obra == "Rū" else None
            if not url:
                return m.group(0)
            if url.startswith("#"):
                return '<a class="sutta-xref" href="{0}" onclick="jumpOpen(\'{1}\')">{2}</a>'.format(
                    url, url[1:], m.group(0))
            return '<a class="sutta-xref" href="{0}">{1}</a>'.format(url, m.group(0))
        return re.sub(r"§(\d+)\b", rep, t)

    def inline(self, t, con_notas=True):
        enlaces = []

        def guardar(m):
            url = m.group(2)
            if url.startswith("/"):
                url = self.raiz + url[1:]
            enlaces.append('<a href="{0}">{1}</a>'.format(e(url), GC.enfasis(GC.escapar_html(m.group(1)))))
            return "\x00{0}\x00".format(len(enlaces) - 1)
        t = re.sub(r"\[([^\]^]+)\]\(([^)\s]+)\)", guardar, t)
        t = GC.escapar_html(GC.desescapar(t))
        t = re.sub(r"\*\*\*(?!\s)(.+?)(?<!\s)\*\*\*", r"<strong><i>\1</i></strong>", t)
        t = GC.enfasis(t)
        t = self.enlazar(t)

        def nota(m):
            k = m.group(1)
            if k not in self.notas:
                raise Error("llamada sin nota: " + k)
            if not con_notas:
                return ""
            if k not in self.usadas:
                self.usadas.append(k)
                self.todas.append(k)
            return ('<span class="fn-tip"><span class="fn-sup">{0}</span>'
                    '<span class="fn-tip-box">{1}</span></span>').format(k, self.inline(self.notas[k], False))
        t = re.sub(r"\[\^(\d+)\]", nota, t)
        return re.sub(r"\x00(\d+)\x00", lambda m: enlaces[int(m.group(1))], t)

    def parrafos(self, ls, pali=False):
        out = []
        for b in re.split(r"\n\s*\n", "\n".join(ls).strip()):
            if not b.strip():
                continue
            f = [x.rstrip() for x in b.strip().split("\n")]
            if f[0].startswith("- "):
                items = []
                for x in f:
                    if x.startswith("- "):
                        items.append(x[2:])
                    else:
                        items[-1] += " " + x.strip()
                out.append("<ul>{0}</ul>".format("".join("<li>{0}</li>".format(self.inline(x)) for x in items)))
            elif all(x.startswith("|") for x in f):
                filas = [[c.strip() for c in x.strip().strip("|").split("|")] for x in f
                         if not re.match(r"^\|[\s:|-]+\|$", x)]
                out.append('<div class="rs-tabla"><table><thead><tr>{0}</tr></thead><tbody>{1}</tbody></table></div>'.format(
                    "".join("<th>{0}</th>".format(self.inline(c)) for c in filas[0]),
                    "".join("<tr>{0}</tr>".format("".join("<td>{0}</td>".format(self.inline(c)) for c in r))
                            for r in filas[1:])))
            else:
                cls = ' class="pali-para"' if pali else ""
                if not pali and len(f) == 1 and re.fullmatch(r"\*\*[^*].*[^*]\*\*(\[\^\d+\])*", f[0]):
                    cls = ' class="gloss-p"'
                out.append("<p{0}>{1}</p>".format(cls, "<br/>\n".join(self.inline(x) for x in f)))
        return "".join(out)

    def bloque(self, c):
        h = ""
        for p in pares(c):
            if any(x.strip() for x in p["pi"]):
                h += '<div class="pali-block" lang="pi">{0}</div>'.format(self.parrafos(p["pi"], True))
            if any(x.strip() for x in p["tr"]):
                h += '<div class="rs-trad" lang="{0}">{1}</div>'.format(self.lengua, self.parrafos(p["tr"]))
        return h

    def boton_notas(self, sid):
        ks, self.usadas = self.usadas, []
        if not ks:
            return ""
        lista = '<div class="fn-block">{0}</div>'.format("".join(
            '<div class="fn-item"><span class="fn-num">{0}</span><span class="fn-text">{1}</span></div>'.format(
                k, self.inline(self.notas[k], False)) for k in ks))
        return ('<hr class="divider"/><button class="collapsible-btn" data-type="fn" data-count="{1}" '
                'onclick="toggleSeq(\'{0}fn\', this)"><svg fill="none" stroke="currentColor" stroke-width="1.5" '
                'viewbox="0 0 20 20"><path d="M4 6h12M4 10h8M4 14h10"></path></svg> {3} ({1})</button>'
                '<div class="collapsible-content" id="{0}fn">{2}</div>\n').format(
                    sid, len(ks), lista, T[self.lengua]["ver_notas"])


def plano(t):
    t = re.sub(r"\[\^[\w-]+\]", "", t)
    t = re.sub(r"\[([^\]^]+)\]\(([^)\s]+)\)", r"\1", t)
    return re.sub(r"\s+", " ", re.sub(r"\*+", "", GC.desescapar(t))).strip()


# ---------------------------------------------------------------- el capítulo

DISPONIBLE = set()          # (dirección, lengua) de los capítulos que tienen página
SUTTAS = {}                 # (dirección, lengua) → los § que tiene ya su borrador
TITULOS = {}                # (lengua, §) → el sutta en pāḷi, para las tarjetas de la Ṭīkā


def titulo_sutta(s):
    """El sutta en pāḷi: la línea en negrita «**1. Attho akkharasaññāto.**» del pāḷi
    (a veces la precede un pasaje que la introduce)."""
    for p in pares(s["c"]):
        for l in p["pi"]:
            m = re.match(r"^\*\*(\d+)\.\s+(.+?)\*\*\s*$", l.strip())
            if m and m.group(1) == s["n"]:
                return m.group(2), l
    return None, None


def boton(url, rot, tip):
    return '<p class="rs-ir"><a href="{0}" aria-label="{1}" data-tip="{1}">{2}</a></p>'.format(url, e(tip), rot)


def capitulo(cap, tipo, lengua, datos, otras):
    """Una página: Rūpasiddhi (tipo «rupa») o la Ṭīkā («tika») de un capítulo."""
    t = T[lengua]
    GC.L = GC.IDIOMAS[lengua]
    L = GC.L
    guia, cuerpo, corr, notas = datos
    prof = 2 + (1 if tipo == "tika" else 0) + (1 if lengua == "en" else 0)
    raiz = "../" * prof
    mapa = MAPA
    r = Render(lengua, notas, cap, tipo, raiz, mapa)
    secs = secciones(cuerpo)
    hermana = otras                        # {"suttas": set(§), "partes": set(claves)} de la otra página
    if tipo == "rupa":
        url_otra = "../tika/{0}/".format(cap["slug"])
    else:
        url_otra = "../../{0}/".format(cap["slug"])
    h, toc, nav = [], [], []
    g, abierta = 0, False
    total, primero, ultimo = 0, None, None
    ids = set()
    padre = None                           # la clave de la parte «##» en curso

    def cerrar():
        if abierta:
            h.append("</div>\n")
            toc.append("</div></div>")

    for s in secs:
        if s["n"]:
            n = s["n"]
            sid = "s" + n
            if sid in ids:
                sid += "-2"
            ids.add(sid)
            if not abierta:
                g += 1
                abierta = True
                h.append('<div class="kanda-section"><div class="kanda-heading rs-parte rs-auto" id="kanda-{0}">'
                         '<i lang="pi">{1}</i></div>\n'.format(g, e(cap["pali"])))
                toc.append('<div class="toc-group" id="tocg-{0}"><button class="toc-kanda toc-kanda-btn" '
                           'onclick="toggleTocGroup({0})"><span class="toc-caret">▸</span><span>{1}</span>'
                           '<span class="toc-kanda-range"></span></button><div class="toc-group-items">'.format(
                               g, e(cap["pali"])))
                nav.append((g, e(cap["corto"]), cap["pali"]))
            total += 1
            primero = primero or n
            ultimo = n
            c = s["c"]
            if tipo == "rupa":
                pali, linea = titulo_sutta(s)
                primera = next((l for l in c.split("\n") if l.strip() and l.strip() != "---"), "")
                dup = " rs-dup"
                if pali and primera.strip() == "> " + linea.strip():
                    c = c.replace(primera, ">", 1)     # al principio: va en la cabecera de la tarjeta
                    dup = ""
                if pali:
                    TITULOS.setdefault((lengua, n), pali)
                pali = pali or TITULOS.get((lengua, n))
                cab = " · ".join('<a href="{0}">Kacc. §{1}</a>'.format(r.url_kacc(k), k) if r.url_kacc(k)
                                 else "Kacc. §" + k for k in s["kacc"]) or e(re.sub(r"^Rū\. §\d+\s*", "", s["tit"]).strip("() "))
                if n in hermana["suttas"]:
                    ir = boton("{0}#s{1}".format(url_otra, n), t["ver_tika"], t["tip_tika"])
                else:
                    ir = '<p class="rs-sin">{0}</p>'.format(t["sin_tika"])
            else:
                pali = TITULOS.get((lengua, n)) or TITULOS.get(("en", n))
                dup = " rs-dup"
                cab = e(s["tit"])
                ir = boton("{0}#s{1}".format(url_otra, n), t["ver_rupa"], t["tip_rupa"]) \
                    if n in hermana["suttas"] else ""
            pali = pali or ""
            # «Rū. §312 (Kacc. §275), continued»: lo que sigue al número y a su paréntesis
            cola = re.sub(r"^(Ṭīkā \w+ )?Rū\. §\d+\s*(\([^)]*\))?", "", s["tit"]).strip()
            r.usadas = []
            cuerpo_h = r.bloque(c)
            notas_h = r.boton_notas(sid)
            h.append(
                '<div class="sutta-card" id="{sid}">\n'
                '<div class="sutta-header" onclick="toggleCard(\'{sid}\')" role="button" tabindex="0">'
                '<div class="sutta-meta"><div class="sutta-ref-line"><span class="sutta-ref">{n}.</span>'
                '<span class="sutta-pali-title{dup}" lang="pi">{pali}</span>{cola}</div>\n'
                '<div class="sutta-breakdown">{cab}</div></div>\n'
                '<svg class="chevron" fill="none" stroke="currentColor" stroke-width="1.5" '
                'viewbox="0 0 20 20"><path d="M5 7.5l5 5 5-5"></path></svg></div>\n'
                '<div class="sutta-body">\n{ir}{cuerpo}\n{notas}{pie}</div>\n</div>\n'.format(
                    sid=sid, n=n, pali=r.inline(pali, False), cab=cab, dup=dup,
                    cola='<span class="rs-cola">{0}</span>'.format(e(cola)) if cola else "", ir=ir, cuerpo=cuerpo_h,
                    notas=notas_h, pie=GC.pie_tarjeta(sid)))
            corto = plano(pali) if len(plano(pali)) <= 26 else plano(pali)[:24].rstrip() + "…"
            toc.append('<a class="toc-item" id="toc-{0}" onclick="jumpTo(\'{0}\')">§{1} {2}</a>'.format(
                sid, n, e(corto)))
            continue
        # una parte (##) o una subparte (###) sin número
        k = clave_parte(s["tit"])
        pid = "p-" + k
        if pid in ids:
            pid += "-2"
        ids.add(pid)
        pal, _, trd = s["tit"].partition(":")
        if s["niv"] == 2:
            padre = k
            cerrar()
            g += 1
            abierta = True
            h.append('<div class="kanda-section"><div class="kanda-heading rs-parte" id="kanda-{0}">'
                     '<span class="rs-ancla" id="{1}"></span><i lang="pi">{2}</i>{3}</div>\n'.format(
                         g, pid, r.inline(pal.strip(), False),
                         '<span class="kanda-es">· {0}</span>'.format(r.inline(trd.strip(), False)) if trd else ""))
            toc.append('<div class="toc-group" id="tocg-{0}"><button class="toc-kanda toc-kanda-btn" '
                       'onclick="toggleTocGroup({0})"><span class="toc-caret">▸</span><span>{1}</span>'
                       '<span class="toc-kanda-range"></span></button><div class="toc-group-items">'.format(
                           g, e(plano(trd or pal))))
            nav.append((g, e(rotulo_parte(pal)), plano(s["tit"])))
        else:
            if not abierta:
                g += 1
                abierta = True
                h.append('<div class="kanda-section"><div class="kanda-heading rs-parte rs-auto" id="kanda-{0}">'
                         '<i lang="pi">{1}</i></div>\n'.format(g, e(cap["pali"])))
                toc.append('<div class="toc-group" id="tocg-{0}"><button class="toc-kanda toc-kanda-btn" '
                           'onclick="toggleTocGroup({0})"><span class="toc-caret">▸</span><span>{1}</span>'
                           '<span class="toc-kanda-range"></span></button><div class="toc-group-items">'.format(
                               g, e(cap["pali"])))
                nav.append((g, e(cap["corto"]), cap["pali"]))
            h.append('<div class="rs-sub rs-ancla" id="{0}"><i lang="pi">{1}</i>{2}</div>\n'.format(
                pid, r.inline(pal.strip(), False), " · " + r.inline(trd.strip(), False) if trd else ""))
            toc.append('<a class="toc-item" href="#{0}">{1}</a>'.format(pid, e(plano(trd or pal))[:30]))
        # botón a la misma parte en la otra página (o a la parte que la contiene)
        destino = k if k in hermana["partes"] else padre if padre in hermana["partes"] else None
        ir = ""
        if destino:
            ir = boton("{0}#p-{1}".format(url_otra, destino), t["ver_tika"] if tipo == "rupa" else t["ver_rupa"],
                       t["tip_tika_p"] if tipo == "rupa" else t["tip_rupa_p"])
        r.usadas = []
        b = r.bloque(s["c"])
        if b or ir:
            h.append('<div class="rs-pasaje">{0}{1}{2}</div>\n'.format(ir, b, r.boton_notas(pid + "-")))
    cerrar()

    # lo que va arriba: el aviso, la otra página del capítulo y «Cómo se lee»
    # la otra página del capítulo: un botón como el de cada sutta, con la explicación en el
    # rótulo emergente (IEBH, 2026-12-29)
    tip_cap = "{0}: {1}".format(t["a_tika"] if tipo == "rupa" else t["a_rupa"],
                                t["a_tika_sub"] if tipo == "rupa" else t["a_rupa_sub"])
    arriba = ('<p class="rs-ir rs-ir-cap"><a href="{0}" aria-label="{1}" data-tip="{1}">{2}</a></p>\n'.format(
        url_otra, e(tip_cap), t["ver_tika"] if tipo == "rupa" else t["ver_rupa"])
        if hermana["existe"] else "")
    if guia:
        r.usadas = []
        arriba += '<details class="rs-como"><summary>{0}</summary>{1}</details>\n'.format(
            t["como"], r.bloque(guia).replace('<div class="rs-trad" lang="{0}">'.format(lengua), "<div>"))
        if r.usadas:
            raise Error("nota en «Cómo se lee»")
    fin = ""
    if corr:
        r.usadas = []
        fin = '<section class="rs-corr" id="correcciones"><h2>{0}</h2>{1}{2}</section>\n'.format(
            t["correcciones"], r.bloque(corr), r.boton_notas("corr"))
        toc.append('<a class="toc-item" href="#correcciones">{0}</a>'.format(t["correcciones"]))
    if sorted(set(r.todas), key=int) != sorted(notas, key=int):
        raise Error("notas sin llamada: " + ", ".join(sorted(set(notas) - set(r.todas), key=int)))

    obra = "Padarūpasiddhi" if tipo == "rupa" else "Padarūpasiddhiṭīkā"
    sub = t["obra_sub"] if tipo == "rupa" else t["tika_sub"]
    titulo = "{0}. {1}".format(cap["num"], cap["pali"])
    toc_html = ('<p class="toc-title">{0}</p><div class="toc-jump-wrap"><input aria-label="{1}" '
                'class="toc-jump" id="toc-jump" oninput="filterToc(this.value)" '
                'onkeydown="tocJumpKey(event)" placeholder="{2}" type="search"/></div>{3}').format(
        titulo, L["toc_aria"], L["toc_placeholder"], "".join(toc))
    nav_html = ('<div class="kanda-nav" id="kanda-nav"><span class="kanda-nav-label">{0}</span>{1}'
                '<input aria-label="{2}" class="kanda-jump" id="kanda-jump" onkeydown="kandaJumpKey(event)" '
                'placeholder="§…" type="search"/></div>').format(t["parte"], "".join(
                    '<button aria-label="{1}" class="kanda-nav-btn" id="knav-{0}" onclick="jumpKanda({0})" '
                    'data-tip="{1}">{2}</button>'.format(k, e(tip), n) for k, n, tip in nav), L["kanda_aria"])
    # los capítulos vecinos que tienen página en esta lengua
    vecinos = [c for c in CAP.values() if (c["slug"], lengua) in DISPONIBLE]
    i = vecinos.index(cap)
    ant = vecinos[i - 1] if i else None
    sig = vecinos[i + 1] if i + 1 < len(vecinos) else None
    flecha = ('<svg fill="none" stroke="currentColor" stroke-width="1.5" viewbox="0 0 20 20">'
              '<path d="M{0}"></path></svg>')
    base = "../" if tipo == "rupa" else "../../"
    sub_t = "" if tipo == "rupa" else "tika/"

    def btn(c, etiqueta, izq):
        if c is None:
            href, txt = base, t["titulo"]
        else:
            href, txt = "{0}{1}{2}/".format(base, sub_t, c["slug"]), "{0}. {1}".format(c["num"], c["pali"])
        a = flecha.format("12 5l-5 5 5 5" if izq else "8 5l5 5-5 5")
        s = '<span><span class="chapter-nav-label">{0}</span>{1}</span>'.format(etiqueta, txt)
        return '<a class="chapter-nav-btn" href="{0}">{1}</a>'.format(href, a + s if izq else s + a)
    barra = ('<div class="chapter-nav">\n{0}\n<div class="chapter-nav-title"><strong>{1}</strong><br/>'
             '<span style="font-size:11px">{2}</span></div>\n{3}\n</div>\n').format(
        btn(ant, t["cap_anterior"] if ant else t["obra"], True), titulo, t["cap_de"].format(cap["num"]),
        btn(sig, t["siguiente"] if sig else t["obra"], False))
    otra = "en" if lengua == "es" else "es"
    hay_otra = (cap["slug"], otra) in DISPONIBLE
    pre_otra = "/en/" if otra == "en" else "/"
    otra_url = "{0}rupasiddhi/{1}{2}/".format(pre_otra, sub_t, cap["slug"]) if hay_otra else "{0}rupasiddhi/".format(pre_otra)
    alt = lang_script = ""
    if hay_otra:
        alt = '<link href="{0}" hreflang="{1}" rel="alternate"/>'.format(otra_url, otra)
        lang_script = ("<script>try{{if(paliLang()==='{1}')location.replace('{0}'+location.hash)}}"
                       "catch(e){{}}</script>").format(otra_url, otra)
    lang_btn = boton_lengua(otra, otra_url)
    borr = not aprobado(cap["slug"], lengua)
    html = GC.PLANTILLA.format(
        lang=lengua, raiz=raiz, alt=alt, lang_btn=lang_btn, lang_script=lang_script,
        obra=obra, obra_sub=sub, obra_display=GC.marcar_diacriticos(obra),
        insignia=' <span class="borrador">{0}</span>'.format(t["borrador"]) if borr else "",
        fin_capitulo=fin, barra_capitulos=barra, copyright=t["credito"], version_pie=version_pie(lengua),
        primero=primero or "", ultimo=ultimo or "", version=VERSIONES[-1][0], version_fecha=VERSIONES[-1][1],
        titulo_pali=titulo, titulo_es=plano(cap[lengua]), total=total, nk=g,
        nk_txt="{0} {1}".format(g, L["secciones"][1 if g != 1 else 0]),
        edicion=L["edicion"], buscar=L["buscar"], imprimir=L["imprimir"],
        expandir=L["expandir"], colapsar=L["colapsar"], reducir=L["reducir"],
        aumentar=L["aumentar"], estudiados=L["estudiados"], estudiados_t=L["estudiados_t"],
        pie_ayuda=t["ayuda"], modo_oscuro=L["modo_oscuro"], modo_oscuro_t=L["modo_oscuro_t"],
        volver_inicio=L["volver_inicio"], toc_label=L["toc_label"],
        js_capitulo=json.dumps({
            "id": "rupasiddhi-{0}{1}".format("tika-" if tipo == "tika" else "", cap["slug"]),
            "doneKey": "rupasiddhi_{0}{1}{2}_done".format("tika_" if tipo == "tika" else "", cap["slug"],
                                                          "_en" if lengua == "en" else ""),
            "obra": obra, "obraSubtitulo": sub, "capituloPali": titulo,
            "capituloEs": plano(cap[lengua]), "idioma": lengua, "textos": L["js"]}, ensure_ascii=False),
        toc=toc_html, kanda_nav=arriba + nav_html, assets_v=cabecera.version_assets(), cuerpo="".join(h))
    # el EPUB de pali.js acredita la traducción de Kaccāyana a Bhikkhu Nandisena: aquí no vale
    html = cambiar(html, '<button class="epub-btn" onclick="exportEpub()">EPUB</button>\n', "")
    html = cambiar(html, '<script src="https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js"></script>\n', "")
    aviso = '<p class="rs-aviso">{0}</p>\n'.format(t["aviso"])
    if borr:
        aviso += '<p class="rs-aviso">{0}</p>\n'.format(t["borr_cap"])
    html = cambiar(html, '<div class="page-hdr">', aviso + '<div class="page-hdr">')
    html = cambiar(html, "</head>", CSS + "</head>")
    cotejar(html, guia, cuerpo, corr, notas, "{0} {1} {2}".format(cap["slug"], tipo, lengua), tipo == "tika")
    return barra_comun(html, lengua, raiz, otra_url), total, len(notas), borr


def cotejar(html, guia, cuerpo, corr, notas, quien, tika):
    """Cada palabra del borrador llega a la página (las marcas aparte)."""
    def palabras_md(s):
        s = re.sub(r"\[([^\]^]+)\]\(([^)\s]+)\)", r"\1", s)
        s = re.sub(r"\[\^\d+\]", " ", s)
        s = re.sub(r"^#{2,3} ", "", s, flags=re.M)
        return re.findall(r"\w+", GC.desescapar(s).replace("*", ""))
    a = palabras_md(guia + "\n" + cuerpo + "\n" + corr + "\n" + "\n".join(notas.values()))
    # en la página: el cuerpo, sin las notas emergentes (repiten la lista de notas)
    m = re.search(r'<details class="rs-como">.*?</details>', html, re.S)
    pag = (m.group(0) if m else "") + html[html.index('<div class="kanda-section">'):html.index('<div class="footer-box">')]
    pag = re.sub(r'<span class="fn-tip-box">.*?</span></span>', "</span>", pag)
    pag = re.sub(r'<div class="kanda-heading rs-parte rs-auto".*?</div>', " ", pag)
    pag = re.sub(r'<p class="rs-ir">.*?</p>|<p class="rs-sin">.*?</p>|<div class="sutta-footer">.*?</div>\n</div>\n|'
                 r'<button class="collapsible-btn".*?</button>|<span class="fn-num">\d+</span>|<span class="fn-sup">\d+</span>|'
                 r'<span class="sutta-ref">\d+\.</span>|<div class="sutta-breakdown">.*?</div>|<summary>.*?</summary>|'
                 r'<h2>[^<]*</h2>|<span class="sutta-pali-title rs-dup" lang="pi">.*?</span>', " ", pag, flags=re.S)
    pag = re.sub(r"<(br|/?p|/?div|/?li|/?ul|/?table|/?tr|/?td|/?th|/?thead|/?tbody|/?details|/?section|/?h\d)\b[^>]*>", " ", pag)
    b = re.findall(r"\w+", H.unescape(re.sub(r"<[^>]+>", "", pag)))
    # los títulos de las tarjetas: el «Rū. §N (Kacc. §M)» del borrador no se copia tal cual
    a = [x for x in a if x not in ("Rū", "Kacc", "Ṭīkā", "on", "de")]
    b = [x for x in b if x not in ("Rū", "Kacc", "Ṭīkā", "on", "de")]
    ca, cb = Counter(a), Counter(b)
    # los números de § de los títulos de las tarjetas tampoco
    faltan = {k: v for k, v in (ca - cb).items() if not k.isdigit()}
    sobran = {k: v for k, v in (cb - ca).items() if not k.isdigit()}
    if faltan or sobran:
        raise Error("{0}: el texto no llega entero: faltan {1}, sobran {2}".format(
            quien, list(faltan.items())[:10], list(sobran.items())[:10]))


def boton_lengua(otra, url):
    return ('<a href="{0}" id="lang-btn" onclick="try{{localStorage.setItem(\'pali_lang\',\'{1}\')}}'
            'catch(e){{}};this.href=\'{0}\'+location.hash">{2}</a>').format(url, otra, otra.upper())


def cambiar(html, viejo, nuevo):
    if html.count(viejo) != 1:
        raise Error("la plantilla ha cambiado ({0} veces): {1}".format(html.count(viejo), viejo[:70]))
    return html.replace(viejo, nuevo)


def barra_comun(html, lengua, raiz, otra_url, indice=False, tema="clase", ctl_tema="#dark-btn"):
    cabecera.PAGINAS["rupasiddhi"] = dict(
        raiz=raiz, seccion="rupasiddhi", indice=indice,
        idioma="enlace" if otra_url else "solo-es", ctl_idioma="#lang-btn",
        tema=tema, ctl_tema=ctl_tema)
    html = cabecera.insertar(html, "rupasiddhi", idioma=lengua, otra_url=otra_url, raiz=raiz)
    return con_menu(html, lengua, raiz)


# ---------------------------------------------------------------- el menú de la barra
# «Rūpasiddhi» en la barra, con su desplegable como el de Saddanīti (IEBH, 2027-01-01):
# la introducción; el texto, con sus siete capítulos; la Ṭīkā, con los suyos. El aspecto
# y el comportamiento (teclado, pantalla estrecha, tema oscuro) son los del menú de
# Saddanīti: su CSS y su JS se toman de generar_saddaniti.py, con otro prefijo.
ACTUAL = None            # la página que se está escribiendo: ("rupa"|"tika", dirección), "portada", "intro"
MENU_T = {
    "es": {"region": "Capítulos de Padarūpasiddhi y de su Ṭīkā", "abrir": "Abrir el menú de Rūpasiddhi",
           "intro": "Introducción a la traducción", "texto": "Padarūpasiddhi", "texto_sub": "el texto",
           "tika": "Ṭīkā", "tika_sub": "Padarūpasiddhiṭīkā", "borr": "borrador", "en_ingles": "en inglés"},
    "en": {"region": "Chapters of Padarūpasiddhi and its Ṭīkā", "abrir": "Open the Rūpasiddhi menu",
           "intro": "Introduction to the translation", "texto": "Padarūpasiddhi", "texto_sub": "the text",
           "tika": "Ṭīkā", "tika_sub": "Padarūpasiddhiṭīkā", "borr": "draft", "en_ingles": "in English"},
}


def menu_css_js():
    import generar_saddaniti as GS
    css = GS.MENU_CSS.replace("sad-m", "rs-m").replace("sad-menu-css", "rs-menu-css").replace(
        "/* Menú de Saddanīti (vista previa; al publicar pasa a cabecera.css y cabecera.py) */",
        "/* Menú de Rūpasiddhi: el de Saddanīti (generar_saddaniti.py), con otro prefijo */")
    js = GS.MENU_JS.replace("sad-m", "rs-m")
    if "sad-m" in css + js or css.count("rs-m") < 20:
        raise Error("el menú de Saddanīti ha cambiado: revisar menu_css_js()")
    return css, js


def menu_html(lengua, raiz):
    m, pre = MENU_T[lengua], "en/" if lengua == "en" else ""
    cols = []
    for tipo, nombre, sub in (("rupa", m["texto"], m["texto_sub"]), ("tika", m["tika"], m["tika_sub"])):
        items = []
        for c in CAP.values():
            if tipo == "tika" and not any(archivos(c, "tika", l) for l in (lengua, "en")):
                continue
            u, l = url_cap(c["slug"], tipo, lengua, raiz)
            if not u:
                continue
            marca = ""
            if l != lengua:
                marca = "<em>{0}</em>".format(m["en_ingles"])
            elif not aprobado(c["slug"], l):
                marca = "<em>{0}</em>".format(m["borr"])
            cur = ' aria-current="page"' if ACTUAL == (tipo, c["slug"]) else ""
            items.append('<li><a href="{0}"{1}><b>{2}</b><i lang="pi">{3}</i>{4}</a></li>'.format(
                u, cur, c["num"], c["pali"], marca))
        if not items:
            continue
        if tipo == "rupa":
            cab = '<a href="{0}{1}rupasiddhi/" lang="pi">{2}<span>{3}</span></a>'.format(raiz, pre, nombre, sub)
        else:
            cab = '<p class="rs-m-sin" lang="pi">{0}<span>{1}</span></p>'.format(nombre, sub)
        cols.append('<div class="rs-m-libro">{0}<ul>{1}</ul></div>'.format(cab, "".join(items)))
    if cols and publico("introduccion", lengua) and os.path.exists(intro_ruta(lengua)):
        cols[0] = cols[0].replace('<div class="rs-m-libro">', '<div class="rs-m-libro"><a class="rs-m-intro" '
                                  'href="{0}{1}rupasiddhi/introduccion/"{2}>{3}</a>'.format(
                                      raiz, pre, ' aria-current="page"' if ACTUAL == "intro" else "",
                                      m["intro"]), 1)
    return '<div class="rs-m-p" id="rs-m-p" role="region" aria-label="{0}">{1}</div>'.format(
        m["region"], "".join(cols))


def con_menu(html, lengua, raiz):
    m = re.search(r'<a class="cab-enlace" href="[^"]*" data-cab-t="rupasiddhi"[^>]*>[^<]*</a>', html)
    if not m:
        raise Error("la barra no tiene el enlace de Rūpasiddhi")
    css, js = menu_css_js()
    nuevo = ('<div class="rs-m">{0}<button type="button" class="rs-m-b" aria-expanded="false" '
             'aria-controls="rs-m-p" aria-label="{1}">▾</button>{2}</div>').format(
        m.group(0), MENU_T[lengua]["abrir"], menu_html(lengua, raiz))
    html = html[:m.start()] + nuevo + html[m.end():]
    html = cambiar(html, "</head>", css + "\n</head>")
    i = html.rindex("</body>")
    return html[:i] + js + "\n" + html[i:]


# ---------------------------------------------------------------- la portada y la introducción

LIBRO_CSS = """<style>
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 var(--serif)}
main.rs-libro{max-width:900px;margin:0 auto;padding:28px 22px 60px}
.rs-libro h1{font:700 2.4rem/1.1 var(--serif);margin:.2em 0 .1em}
.rs-libro .autor{font:400 1rem var(--sans);color:var(--text2);margin:0 0 1rem}
.rs-libro .autor a{color:var(--accent)}
.rs-libro .intro{color:var(--text2);max-width:46em}
.rs-aviso{font:600 13px/1.45 var(--sans);color:var(--rakta);border:1px solid;border-radius:6px;padding:.5rem .8rem;margin:0 0 1rem}
.rs-libro h2{font:700 1.5rem var(--serif);margin:1.8rem 0 .4rem}
.obra-version{font:400 .9rem var(--sans);color:var(--text3);margin:-.6rem 0 1rem}.obra-version a{color:inherit}.obra-versiones{font:400 .95rem/1.5 var(--sans);color:var(--text2);padding-left:1.2em}
.rs-caps{list-style:none;margin:0;padding:0;border-top:1px solid var(--border)}
.rs-caps>li{border-bottom:1px solid var(--border);display:grid;grid-template-columns:2.4em minmax(0,1fr) auto;gap:2px 12px;align-items:baseline;padding:.55rem .4rem}
.rs-caps .n{font:600 13px var(--sans);color:var(--text2)}
.rs-caps .p{font-size:1.1rem;overflow-wrap:anywhere}
.rs-caps .t{grid-column:2;font:13.5px var(--sans);color:var(--text2)}
.rs-caps .l{grid-row:1;grid-column:3;font:600 13px var(--sans);white-space:nowrap}
.rs-caps .l a{color:var(--accent);text-decoration:none;margin-left:.8rem}
.rs-caps .l a:hover{text-decoration:underline}
.rs-caps .e{font:600 11px var(--sans);text-transform:uppercase;letter-spacing:.03em;color:var(--text3);margin-left:.6rem}
.rs-caps .e.b{color:var(--rakta)}
.rs-libro .mas{font:15px var(--sans)}.rs-libro .mas a{color:var(--accent)}
#dark-btn{display:none}
@media (max-width:600px){.rs-caps>li{grid-template-columns:2em minmax(0,1fr)}.rs-caps .l{grid-row:auto;grid-column:2}.rs-caps .l a:first-child{margin-left:0}}
</style>"""

INTRO_CSS = """<style>
.rs-intro h1{font-size:1.9rem}
.rs-intro .in-sub{font:600 13px var(--sans);letter-spacing:.04em;color:var(--text2);margin:0 0 1.2rem}
.rs-intro h2{font:700 1.4rem var(--serif);margin:2rem 0 .5rem}
.rs-intro h3{font:700 1.1rem var(--serif);margin:1.4rem 0 .4rem}
.rs-intro p,.rs-intro li{max-width:46em}
.rs-intro a{color:var(--accent)}
.rs-intro .in-indice{border:1px solid var(--border);border-radius:8px;padding:.6rem 1rem;margin:1rem 0 1.5rem;font:14px/1.6 var(--sans);background:var(--bg2)}
.rs-intro .in-indice p{margin:0 0 .2rem;font-weight:600;color:var(--text2)}
.rs-intro .in-indice ol{margin:0;padding-left:0;list-style:none;columns:2}
.rs-intro .in-indice a{text-decoration:none}
.in-tabla{overflow-x:auto}.in-tabla table{border-collapse:collapse;font:14px/1.45 var(--sans);margin:.6rem 0 1rem}
.in-tabla th,.in-tabla td{border-bottom:1px solid var(--border);padding:.3rem .8rem .3rem 0;text-align:left;vertical-align:top}
.in-tabla th{font-weight:600;color:var(--text2)}
.rs-intro blockquote{margin:.6rem 0 1rem;padding:.2rem 0 .2rem 1rem;border-left:3px solid var(--border2);font-style:normal}
.rs-intro sup.in-n a{text-decoration:none;font:600 11px var(--sans)}
.rs-intro .in-firma{margin:1.6rem 0 0}.rs-intro .in-firma p{margin:0;line-height:1.5}
.rs-intro .in-firma p:first-child{font-weight:600}
.in-notas{margin-top:2.5rem;border-top:1px solid var(--border);font-size:.92em}
.in-notas li{margin:.3rem 0}
.rs-intro h2,.rs-intro h3,.in-notas li{scroll-margin-top:calc(var(--cabecera-h,56px) + 12px)}
@media (max-width:600px){.rs-intro .in-indice ol{columns:1}}
</style>"""


def pagina_simple(lengua, raiz, titulo, cuerpo, otra_url, css2="", clase="rs-libro"):
    html = ('<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"/>'
            '<meta content="width=device-width, initial-scale=1" name="viewport"/>'
            '<meta content="noindex, nofollow" name="robots"/><title>{tit}</title>{css}{css2}</head>\n<body>\n'
            '<script>try{{var _d=localStorage.getItem(\'pali_dark\');'
            'if(_d===\'1\'||(_d===null&&matchMedia(\'(prefers-color-scheme: dark)\').matches))'
            'document.body.classList.add(\'dark\')}}catch(e){{}}</script>'
            '<button id="dark-btn" type="button" onclick="document.body.classList.toggle(\'dark\');'
            'try{{localStorage.setItem(\'pali_dark\',document.body.classList.contains(\'dark\')?\'1\':\'0\')}}'
            'catch(e){{}}">◐</button>{lb}\n'
            '<main class="{clase}"><p class="rs-aviso">{aviso}</p>{cuerpo}</main>\n</body></html>\n').format(
        lang=lengua, tit=e(titulo), css=LIBRO_CSS, css2=css2, aviso=T[lengua]["aviso"], cuerpo=cuerpo,
        clase=clase, lb='<span hidden>{0}</span>'.format(boton_lengua("en" if lengua == "es" else "es", otra_url))
        if otra_url else "")
    return barra_comun(html, lengua, raiz, otra_url, indice=True)


def url_cap(slug, tipo, lengua_pag, raiz):
    """La página de un capítulo vista desde una portada o la introducción: en su
    lengua si la tiene; si no, en inglés (la traducción va primero al inglés)."""
    for l in (lengua_pag, "en"):
        if (slug, l) in DISPONIBLE:
            return "{0}{1}rupasiddhi/{2}{3}/".format(raiz, "en/" if l == "en" else "", "tika/" if tipo == "tika" else "", slug), l
    return None, None


# El número de versión de la obra (IEBH, 2026-12-29): 1.0 es la obra completa; 1.1, 1.2…,
# correcciones o pasajes resueltos; 2.0, una revisión entera. Mientras no estén los siete
# capítulos, 0.N con N = capítulos publicados. Una versión nueva es una línea más aquí: la
# última manda en la portada, en el pie de cada capítulo y en la lista pública de cambios.
def primera_version():
    """La primera entrada sale de PUBLICAR: 1.0 si va la obra entera en las dos lenguas;
    si no, 0.9, y la lista dice qué falta en español (IEBH, 2026-12-29)."""
    falta = [c for c in CAP.values() if not PUBLICAR.get((c["slug"], "es"))]
    if not falta and all(PUBLICAR.get((c["slug"], "en")) for c in CAP.values()):
        return ("1.0", "2027-01-01",
                "Primera versión publicada: la obra entera, con la introducción y los siete "
                "capítulos, cada uno con su Ṭīkā, en español y en inglés.",
                "First published version: the whole work, with the introduction and the seven "
                "chapters, each with its Ṭīkā, in English and in Spanish.")
    y = lambda xs, c: ", ".join(xs[:-1]) + c + xs[-1] if len(xs) > 1 else xs[0]
    es_ = [c["corto"] for c in falta]
    return ("0.9", "2027-01-01",
            "Primera versión publicada: la introducción y los siete capítulos, cada uno con su "
            "Ṭīkā, en inglés y en español, salvo {0} en español, que se {1} en cuanto el IEBH {2} "
            "apruebe. Con {3}, la obra completa será la versión 1.0.".format(
                y(es_, " y "), "añadirán" if len(es_) > 1 else "añadirá",
                "los" if len(es_) > 1 else "lo", "ellos" if len(es_) > 1 else "él"),
            "First published version: the introduction and the seven chapters, each with its "
            "Ṭīkā, in English and in Spanish, except {0} in Spanish, which will be added as soon "
            "as IEBH approves {1}. With {1}, the complete work will be version 1.0.".format(
                y(es_, " and "), "them" if len(es_) > 1 else "it"))


VERSIONES = [
    primera_version(),
]


def fecha_larga(f, lengua):
    a, m, d = (int(x) for x in f.split("-"))
    if lengua == "es":
        return "{0} de {1} de {2}".format(d, ("enero febrero marzo abril mayo junio julio agosto "
                                             "septiembre octubre noviembre diciembre").split()[m - 1], a)
    return "{0} {1} {2}".format(d, ("January February March April May June July August "
                                    "September October November December").split()[m - 1], a)


def version_linea(lengua, enlace):
    """«Versión 1.0 · 1 de enero de 2027 · Cambios», bajo el autor en la portada de la obra."""
    v, f = VERSIONES[-1][0], VERSIONES[-1][1]
    return ('<p class="obra-version">{0} {1} · <time datetime="{2}">{3}</time> · '
            '<a href="{4}">{5}</a></p>').format("Versión" if lengua == "es" else "Version", v, f,
                                                fecha_larga(f, lengua), enlace,
                                                "Cambios" if lengua == "es" else "Changes")


def version_lista(lengua):
    """La lista pública de cambios, de la versión más nueva a la más vieja."""
    filas = "".join('<li><b>{0}</b> · <time datetime="{1}">{2}</time>: {3}</li>'.format(
        v, f, fecha_larga(f, lengua), es if lengua == "es" else en)
        for v, f, es, en in reversed(VERSIONES))
    return '<h2 id="versiones">{0}</h2><ul class="obra-versiones">{1}</ul>'.format(
        "Versiones" if lengua == "es" else "Versions", filas)


def version_pie(lengua):
    """El pie de cada capítulo, con la clase del pie de versión de Kaccāyana."""
    v, f = VERSIONES[-1][0], VERSIONES[-1][1]
    return '<p class="version-foot">{0} {1} — <time datetime="{2}">{3}</time>.</p>'.format(
        "Versión" if lengua == "es" else "Version", v, f, fecha_larga(f, lengua))


def rotulo_parte(pal):
    """El rótulo del botón de una parte, entero (IEBH, 2026-12-29: nada de cortarlo): el
    término pāḷi entre paréntesis si lo hay; si no, el título sin «The commentary on the»,
    «El comentario de», el artículo inicial, etc. El título entero va en el rótulo emergente."""
    t = re.sub(r"^\d+\.\s*", "", plano(pal)).strip()
    m = re.search(r"\(([^()]+)\)\s*$", t)
    if m and " " not in m.group(1).strip():
        return m.group(1).strip()
    t = re.sub(r"^(The commentary on |El comentario (de|sobre) |Comentario (de|sobre) )", "", t)
    t = re.sub(r"^(the |The |los |las |el |la |Los |Las |El |La |lo |Lo )", "", t)
    return t[:1].upper() + t[1:]


def portada(lengua):
    t = T[lengua]
    raiz = "../" if lengua == "es" else "../../"
    filas = []
    for c in CAP.values():
        u, l = url_cap(c["slug"], "rupa", lengua, raiz)
        ut, _ = url_cap(c["slug"], "tika", lengua, raiz)
        if u:
            est = ""
            if l != lengua:
                est = '<span class="e">{0}</span>'.format(t["en_ingles"])
            if not aprobado(c["slug"], l):
                est += '<span class="e b borrador">{0}</span>'.format(t["borrador"])
            lk = '<span class="l"><a href="{0}">{1}</a>{2}{3}</span>'.format(
                u, t["texto"], '<a href="{0}">{1}</a>'.format(ut, t["tika"]) if ut else "", est)
        else:
            lk = '<span class="l"><span class="e">{0}</span></span>'.format(t["prep"])
        filas.append('<li><span class="n">{0}</span><span class="p" lang="pi">{1}</span>{2}'
                     '<span class="t">{3} · {4}</span></li>'.format(
                         c["num"], c["pali"], lk, GC.enfasis(GC.escapar_html(c[lengua])), c["rango"]))
    intro = ""
    if publico("introduccion", lengua) and os.path.exists(intro_ruta(lengua)):
        intro = '<p class="mas"><a href="introduccion/">{0} →</a></p>'.format(t["intro_l"])
    cuerpo = ('<h1>{tit}</h1><p class="autor">{autor}</p>{ver}<p class="intro">{intro}</p>{li}'
              '<h2>{caps}</h2><ul class="rs-caps">{filas}</ul>{vers}').format(
        tit=t["titulo"], autor=t["autor"], intro=t["intro"], li=intro, caps=t["caps"], filas="".join(filas),
        ver=version_linea(lengua, "#versiones"), vers=version_lista(lengua))
    otra_url = "/{0}rupasiddhi/".format("en/" if lengua == "es" else "")
    return pagina_simple(lengua, raiz, t["titulo"], cuerpo, otra_url)


def intro_ruta(lengua):
    return os.path.join(FUENTE, "00-introduccion-borrador{0}.md".format(".en" if lengua == "en" else ""))


def md_inline(t, raiz, vistas):
    enlaces = []

    def guardar(m):
        url = m.group(2)
        if url.startswith("/"):
            url = raiz + url[1:]
        enlaces.append('<a href="{0}">{1}</a>'.format(e(url), GC.enfasis(GC.escapar_html(m.group(1)))))
        return "\x00{0}\x00".format(len(enlaces) - 1)
    t = re.sub(r"\[([^\]^]+)\]\(([^)\s]+)\)", guardar, t)
    t = GC.enfasis(GC.escapar_html(GC.desescapar(t)))

    def nota(m):
        vistas.append(m.group(1))
        return '<sup class="in-n"><a href="#n{0}" id="r{0}">{0}</a></sup>'.format(m.group(1))
    t = re.sub(r"\[\^(\d+)\]", nota, t)
    return re.sub(r"\x00(\d+)\x00", lambda m: enlaces[int(m.group(1))], t)


# §6.6 y §9 de la introducción, con la redacción aprobada por el IEBH el 2026-12-29
# (docs/privado/rupasiddhi-sitio/propuesta-introduccion-6.6-y-9.md). El borrador es de
# otro trabajo y no se toca: los cambios se aplican aquí, y si el texto de partida ya no
# está tal cual, el generador se detiene en vez de publicar la redacción vieja.
INTRO_66 = {
    "en": [
        ("### 6.6. Works to be used from Samāsa on", "### 6.6. Works used from Samāsa on"),
        ("The first three chapters were drafted without them.",
         "The first three chapters were drafted without them. Afterwards every uncertain place of "
         "the Ṭīkā in Sandhi, Nāma and Kāraka was checked against the nissaya of U Budh, and some "
         "places also against the Bhāsāṭīkā, the Gaṇṭhi and the nissaya of 1964; the notes say so."),
        (", and will be the main aid for it.", ", and is the main aid for it."),
        ("It will be the main aid for the text.", "It is the main aid for the text."),
        ("anything taken from it will be marked as such.", "anything taken from it is marked as such."),
    ],
    "es": [
        ("### 6.6. Obras que se usarán desde Samāsa", "### 6.6. Obras usadas desde Samāsa"),
        ("Los tres primeros capítulos se prepararon sin ellas.",
         "Los tres primeros capítulos se prepararon sin ellas. Después, todos los lugares dudosos "
         "de la Ṭīkā en Sandhi, Nāma y Kāraka se cotejaron con el nissaya de U Budh, y algunos "
         "lugares también con la Bhāsāṭīkā, la Gaṇṭhi y el nissaya de 1964; las notas lo dicen."),
        ("y será la ayuda principal para ella.", "y es la ayuda principal para ella."),
        ("Será la ayuda principal para el texto.", "Es la ayuda principal para el texto."),
        ("lo que se tome de ella irá señalado.", "lo que se toma de ella va señalado."),
    ],
}
INTRO_9 = {
    "en": dict(titulo="## 9. The present state", fecha="State on 1 January 2027", cap="Chapter",
               frase="Each chapter is published here, in each language, when IEBH has approved it.",
               y=", ", ambos="English and Spanish approved by IEBH and published",
               ingles="English approved by IEBH and published; Spanish in draft",
               nada="whole English draft, under review by IEBH",
               aprob="English approved by IEBH, not yet published; Spanish in preparation"),
    "es": dict(titulo="## 9. El estado actual", fecha="Estado el 1 de enero de 2027", cap="Capítulo",
               frase="Cada capítulo se publica aquí, en cada lengua, cuando el IEBH lo ha aprobado.",
               y=", ", ambos="inglés y español aprobados por el IEBH y publicados",
               ingles="inglés aprobado por el IEBH y publicado; español en borrador",
               nada="borrador inglés completo, en revisión por el IEBH",
               aprob="inglés aprobado por el IEBH, todavía sin publicar; español en preparación"),
}


def intro_al_dia(txt, lengua):
    for viejo, nuevo in INTRO_66[lengua]:
        if txt.count(viejo) != 1:
            sys.exit("generar_rupasiddhi.py: la introducción ({0}) ha cambiado y no encuentro, "
                     "para ponerle la redacción aprobada de §6.6:\n  {1}".format(lengua, viejo))
        txt = txt.replace(viejo, nuevo)
    d = INTRO_9[lengua]
    m = re.search(re.escape(d["titulo"]) + r"\n\n(.*?\.)\n\n(.*?)\n\n(?=## 10\.)", txt, flags=re.S)
    if not m or not m.group(2).startswith("| "):
        sys.exit("generar_rupasiddhi.py: la introducción ({0}) ha cambiado y no encuentro "
                 "la tabla de §9.".format(lengua))
    # el estado de cada capítulo sale de PUBLICAR (también en la vista previa, que enseña
    # más): así la tabla dice lo que está en el sitio
    grupos = []
    pub = lambda k, l: PUBLICAR.get((k, l), False)
    for c in CAP.values():
        e = ("ambos" if pub(c["slug"], "es") and pub(c["slug"], "en")
             else "ingles" if pub(c["slug"], "en")
             else "aprob" if aprobado(c["slug"], "en") else "nada")
        if grupos and grupos[-1][0] == e:
            grupos[-1][1].append(c["corto"])
        else:
            grupos.append((e, [c["corto"]]))
    filas = ["| {0} | {1} |".format(", ".join(n[:-1]) + d["y"] + n[-1] if len(n) > 1 else n[0], d[e])
             for e, n in grupos]
    tabla = "\n".join(["| {0} | {1} |".format(d["cap"], d["fecha"]), "| --- | --- |"] + filas)
    return txt[:m.start()] + "{0}\n\n{1} {2}\n\n{3}\n\n".format(
        d["titulo"], m.group(1), d["frase"], tabla) + txt[m.end():]


def introduccion(lengua):
    if not (publico("introduccion", lengua) and os.path.exists(intro_ruta(lengua))):
        return None
    t = T[lengua]
    raiz = "../../" if lengua == "es" else "../../../"
    txt = re.sub(r"<!--.*?-->", "", open(intro_ruta(lengua), encoding="utf-8").read(), flags=re.S)
    txt = intro_al_dia(txt, lengua)
    notas, lineas = {}, []
    for l in txt.split("\n"):
        m = re.match(r"^\[\^(\d+)\]:\s*(.+)$", l)
        if m:
            notas[m.group(1)] = m.group(2)
        else:
            lineas.append(l)
    bloques, buf = [], []
    for l in lineas + [""]:
        if l.strip():
            buf.append(l.rstrip())
        elif buf:
            bloques.append(buf)
            buf = []
    nombres = {c["corto"]: c["slug"] for c in CAP.values()}

    def celda(c, k):
        h = md_inline(c, raiz, vistas)
        m = re.match(r"^(\d)\. (\S+)$", c.strip()) if k == 0 else None
        slug = nombres.get(m.group(2)) if m else None
        u = url_cap(slug, "rupa", lengua, raiz)[0] if slug else None
        return '<a href="{0}">{1}</a>'.format(u, h) if u else h

    vistas, out, indice, titulos = [], [], [], []
    for b in bloques:
        if all(re.match(r"^\*\*[^*]+\*\*$", l) for l in b):
            titulos += [l[2:-2] for l in b]
        elif b[0].startswith("#"):
            n = len(b[0]) - len(b[0].lstrip("#"))
            tx = b[0].lstrip("#").strip()
            hid = "i" + re.sub(r"\W+", "-", plano(tx).lower()).strip("-")
            if n == 2:
                indice.append('<li><a href="#{0}">{1}</a></li>'.format(hid, md_inline(tx, raiz, [])))
            out.append('<h{0} id="{1}">{2}</h{0}>'.format(n, hid, md_inline(tx, raiz, vistas)))
        elif all(l.startswith("|") for l in b):
            filas = [[c.strip() for c in l.strip().strip("|").split("|")] for l in b
                     if not re.match(r"^\|[\s:|-]+\|$", l)]
            out.append('<div class="in-tabla"><table><thead><tr>{0}</tr></thead><tbody>{1}</tbody></table></div>'.format(
                "".join("<th>{0}</th>".format(md_inline(c, raiz, vistas)) for c in filas[0]),
                "".join("<tr>{0}</tr>".format("".join("<td>{0}</td>".format(celda(c, k)) for k, c in enumerate(f)))
                        for f in filas[1:])))
        elif b[0].startswith("- "):
            items = []
            for l in b:
                if l.startswith("- "):
                    items.append(l[2:])
                else:
                    items[-1] += " " + l.strip()
            out.append("<ul>{0}</ul>".format("".join("<li>{0}</li>".format(md_inline(x, raiz, vistas)) for x in items)))
        elif all(l.startswith(">") for l in b):
            out.append("<blockquote lang=\"pi\">{0}</blockquote>".format("<br/>".join(
                md_inline(re.sub(r"^> ?", "", l), raiz, vistas) for l in b)))
        else:
            out.append("<p>{0}</p>".format(md_inline(" ".join(x.strip() for x in b), raiz, vistas)))
    k = len(out)
    while k and re.fullmatch(r"<p>[^<]{1,60}(?<!\.)</p>", out[k - 1]):
        k -= 1
    if len(out) - k >= 2:
        out[k:] = ['<div class="in-firma">{0}</div>'.format("".join(out[k:]))]
    if sorted(vistas, key=int) != sorted(notas, key=int):
        raise Error("introducción ({0}): llamadas {1}, notas {2}".format(lengua, vistas, sorted(notas)))
    pie = ('<section class="in-notas"><h2>{1}</h2><ol>{0}</ol></section>'.format("".join(
        '<li id="n{0}" value="{0}">{1} <a href="#r{0}" aria-label="{2}">↩</a></li>'.format(
            k, md_inline(notas[k], raiz, []), t["volver"]) for k in sorted(notas, key=int)), t["notas"])
        if notas else "")
    borr = "" if aprobado("introduccion", lengua) else '<p class="rs-aviso">{0}</p>'.format(t["borr_cap"])
    cuerpo = ('{borr}<p class="autor"><a href="../">{obra}</a></p><h1>{t1}</h1><p class="in-sub">{t2}</p>'
              '<nav class="in-indice"><p>{cont}</p><ol>{ind}</ol></nav>{texto}{pie}').format(
        borr=borr, obra=t["titulo"], t1=e(titulos[-1].capitalize()) if titulos else t["intro_t"],
        t2=" · ".join(e(x) for x in titulos[:-1]), cont=t["cont"], ind="".join(indice), texto="".join(out), pie=pie)
    # el cotejo: cada palabra del borrador está en la página
    a = re.findall(r"\w+", plano("\n".join(lineas + list(notas.values()))).replace("#", "").replace("|", " ")
                   .replace("---", " "))
    pag = re.sub(r'<nav class="in-indice">.*?</nav>|<p class="rs-aviso.*?</p>|<p class="autor">.*?</p>|'
                 r'<section class="in-notas"><h2>[^<]*</h2>|<sup class="in-n">.*?</sup>|'
                 r'<a href="#r\d+" aria-label="[^"]*">↩</a>', " ", cuerpo)
    b_ = re.findall(r"\w+", H.unescape(re.sub(r"<[^>]+>", " ", pag)))
    a, b_ = [x.lower() for x in a], [x.lower() for x in b_]
    if sorted(a) != sorted(b_):
        raise Error("introducción ({0}): el texto no llega entero: faltan {1}, sobran {2}".format(
            lengua, list((Counter(a) - Counter(b_)).items())[:8], list((Counter(b_) - Counter(a)).items())[:8]))
    otra = "en" if lengua == "es" else "es"
    otra_url = "/{0}rupasiddhi/introduccion/".format("en/" if otra == "en" else "") \
        if publico("introduccion", otra) and os.path.exists(intro_ruta(otra)) else None
    return pagina_simple(lengua, raiz, "{0} · {1}".format(t["intro_t"], t["titulo"]), cuerpo, otra_url,
                         INTRO_CSS, "rs-libro rs-intro")


# ---------------------------------------------------------------- todo

MAPA = {}        # § de Rūpasiddhi → dirección de su capítulo


def preparar_salida():
    if os.path.lexists(SALIDA):
        shutil.rmtree(SALIDA)                         # no sigue los enlaces simbólicos
    for d in (SALIDA, os.path.join(SALIDA, "en")):
        os.makedirs(d)
    for sub in ("", "en"):
        for f in sorted(os.listdir(os.path.join(SITIO, sub))):
            dest = os.path.join(SALIDA, sub, f)
            if not os.path.lexists(dest) and f != "rupasiddhi":
                os.symlink(os.path.join(SITIO, sub, f), dest)


def main():
    global ACTUAL
    if not SITIO_MODO:
        if "rupasiddhi" not in [x for x, _ in cabecera.NAV]:
            cabecera.NAV = (cabecera.NAV[0], ("rupasiddhi", "rupasiddhi/")) + cabecera.NAV[1:]
        for l in ("es", "en"):
            cabecera.TEXTOS[l]["rupasiddhi"] = "Rūpasiddhi"
    for slug, c in CAP.items():
        a, b = (int(x) for x in re.findall(r"\d+", c["rango"]))
        for n in range(a, b + 1):
            MAPA[n] = slug
    # leer todo antes de escribir nada
    leidos = {}
    for slug, c in CAP.items():
        for l in ("es", "en"):
            if not publico(slug, l):
                continue
            fr, ft = archivos(c, "rupa", l), archivos(c, "tika", l)
            if not fr:
                continue
            try:
                dr = une(fr)
                dt = une(ft) if ft else None
            except Error as err:
                raise Error("{0} ({1}): {2}".format(slug, l, err))
            leidos[(slug, l)] = (dr, dt)
            SUTTAS[(slug, l)] = {x["n"] for x in secciones(dr[1]) if x["n"]}
            DISPONIBLE.add((slug, l))
    if SITIO_MODO:
        for d in (os.path.join(SALIDA, "rupasiddhi"), os.path.join(SALIDA, "en", "rupasiddhi")):
            if os.path.isdir(d):
                shutil.rmtree(d)                      # todo lo de Rūpasiddhi se rehace entero
    else:
        preparar_salida()
    for (slug, l), (dr, dt) in leidos.items():
        c = CAP[slug]
        base = os.path.join(SALIDA, "en" if l == "en" else "", "rupasiddhi")
        info = {}
        for tipo, d in (("rupa", dr), ("tika", dt)):
            if d:
                ss = secciones(d[1])
                info[tipo] = {"suttas": {s["n"] for s in ss if s["n"]},
                              "partes": {clave_parte(s["tit"]) for s in ss if not s["n"]}, "existe": True}
            else:
                info[tipo] = {"suttas": set(), "partes": set(), "existe": False}
        try:
            ACTUAL = ("rupa", slug)
            html, n, nn, borr = capitulo(c, "rupa", l, dr, info["tika"])
            escribir(os.path.join(base, slug, "index.html"), html)
            linea = "{0} {1}: {2} suttas, {3} notas".format(slug, l, n, nn)
            if dt:
                ACTUAL = ("tika", slug)
                html, n, nn, _ = capitulo(c, "tika", l, dt, info["rupa"])
                escribir(os.path.join(base, "tika", slug, "index.html"), html)
                linea += "; Ṭīkā {0} secciones con número, {1} notas".format(n, nn)
        except Error as err:
            raise Error("{0} ({1}): {2}".format(slug, l, err))
        print(linea + (" · borrador" if borr else ""))
    for l in ("es", "en"):
        base = os.path.join(SALIDA, "en" if l == "en" else "", "rupasiddhi")
        ACTUAL = "portada"
        escribir(os.path.join(base, "index.html"), portada(l))
        ACTUAL = "intro"
        h = introduccion(l)
        if h:
            escribir(os.path.join(base, "introduccion", "index.html"), h)
        print("portada {0}; introducción {0}: {1}".format(l, "hecha" if h else "no sale"))
    print("→ " + os.path.relpath(SALIDA, RAIZ))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Error as err:
        sys.exit("generar_rupasiddhi: " + str(err))
