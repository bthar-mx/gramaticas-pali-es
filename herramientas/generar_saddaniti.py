#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Las páginas de la Suttamālā de Saddanīti: VISTA PREVIA PRIVADA.

    python3 herramientas/generar_saddaniti.py
    python3 -m http.server 8791 --bind 127.0.0.1 \\
            --directory docs/privado/saddaniti/vista-previa

Nada de la edición de Smith se publica antes del 1-1-2027 (saddaniti/CLAUDE.md,
«Derechos»), y el hook de pre-commit añade al commit todo archivo nuevo de
site/. Por eso este guion NO está en generar_todo.py y sólo sabe escribir bajo
docs/privado/, que .gitignore excluye: escribir() se detiene ante cualquier otra
ruta, también a través de un enlace simbólico.

No es un generador aparte: usa las piezas de los que ya hay. De
generar_capitulo.py, la plantilla del capítulo, el énfasis y el pie de la
tarjeta; de generar_hub.py, la plantilla de la página de sutta; de cabecera.py,
la barra común. Lo propio es el análisis del maestro, porque el formato de la
Suttamālā es otro (docs/privado/saddaniti/propuesta-formato.md): un solo número,
a veces con letra (8A), línea de concordancia {{…}} y pasajes sin número.

Escribe, bajo vista-previa/:

  saddaniti/suttamala/          el índice aprobado, con la barra común
  saddaniti/suttamala/sandhi/   el capítulo, una tarjeta por sutta
  saddaniti/s/N/                la página de cada sutta
  s/N/ y en/s/N/                copia de las páginas de Kaccāyana que tienen
                                correspondencia, con el número de Saddanīti
                                enlazado
  lo demás                      enlaces simbólicos a site/, para que la vista
                                previa funcione entera

La edición inglesa sale en en/saddaniti/… en cuanto exista el maestro paralelo
(«….en.md»); mientras no exista, la barra dice «Solo en español».

El guion se detiene si el maestro no tiene la forma esperada, si alguna palabra
del maestro no llega a la página, o si hay texto que no esté en NFC.
"""

import html as H
import json
import os
import re
import shutil
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

import cabecera  # noqa: E402
import generar_capitulo as GC  # noqa: E402
import generar_hub as HUB  # noqa: E402

SITIO = os.path.join(RAIZ, "site")
PRIVADO = os.path.join(RAIZ, "docs", "privado")
FUENTE = os.path.join(PRIVADO, "saddaniti")
SALIDA = os.path.join(FUENTE, "vista-previa")

# ---------------------------------------------------------------- publicación
# Sin argumentos, la vista previa privada (docs/privado/saddaniti/vista-previa/).
# Con --sitio, el sitio: desde el 1 de enero de 2027, cuando lo llame
# generar_todo.py (el paso lo añade docs/privado/saddaniti/lanzamiento/lanzar.py).
SITIO_MODO = "--sitio" in sys.argv
if SITIO_MODO:
    SALIDA = os.path.join(RAIZ, "site")
# Lo que sale al sitio. Lo decide el IEBH: estos valores sólo cambian con su visto bueno.
PUBLICAR = {
    "suttamala": True,       # XX–XXVIII con la Nigamanakathā; el inglés, en borrador (IEBH, 2026-12-24)
    "padamala": True,        # I–XIV en español; su inglés, después (IEBH, 2026-12-25)
    "introduccion": True,    # el español, aprobado por el IEBH el 2026-12-25; el inglés, en borrador
    "tabla_general": True,   # la tabla general del sandhi, bajo el XX (IEBH, 2026-12-25)
    "indexar": True,         # como el resto del sitio, desde el primer día (IEBH, 2026-12-25)
}


# El inglés de la Padamālā sale en borrador, capítulo por capítulo, a medida que esté
# listo (IEBH, 2027-01-01: «publish them as draft until I revise the questions»). Un
# capítulo entra aquí cuando su borrador inglés está terminado; en la vista previa se ven
# todos los que tienen maestro inglés.
PADAMALA_EN = {"I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV"}
# el día en que sale el primer inglés de la Padamālā: la versión 1.1 de la lista de cambios
FECHA_PADAMALA_EN = "2027-01-01"


def publico(clave):
    """En la vista previa se ve todo; en el sitio, sólo lo aprobado en PUBLICAR."""
    return not SITIO_MODO or PUBLICAR[clave]

# Los capítulos de los dos libros, en su orden. El nombre pāḷi y el
# traducido salen del propio maestro (su título o su colofón); la dirección del
# XX está aprobada (IEBH, 2026-12-20); las demás siguen el mismo modelo.
ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV",
           "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV",
           "XXVI", "XXVII", "XXVIII"]
SUTTAMALA = [  # maestro, dirección, nombre pāḷi (el del índice aprobado)
    ("20-sandhikappa-borrador", "sandhi", "Sandhikappa"),
    ("21-namakappa-borrador", "nama", "Nāmakappa"),
    ("22-karakavibhaga-borrador", "karaka", "Kārakavibhāga"),
    ("23-samasakappa-borrador", "samasa", "Samāsakappa"),
    ("24-taddhitakappa-borrador", "taddhita", "Taddhitakappa"),
    ("25-akhyatakappa-borrador", "akhyata", "Ākhyātakappa"),
    ("26-kibbidhanakappa-borrador", "kibbidhana", "Kibbidhānakappa"),
    ("27-catupadavibhaga-borrador", "catupada", "Vācogadhapadavibhatti"),
    ("28-palinayadisangaha-borrador", "palinaya", "Pāḷinayādisaṅgaha"),
]
# Padamālā: el español aprobado por el IEBH, I el 2026-12-24 y II–XIV el
# 2026-12-25 (fuera del lanzamiento del 1 de enero: PUBLICAR["padamala"])
PADAMALA_APROBADOS = {"I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
                      "XI", "XII", "XIII", "XIV"}


def frase(t):
    """«CAPÍTULO DE NOMBRES» → «Capítulo de nombres»; lo que no va en
    mayúsculas se deja como está."""
    t = t.strip()
    if t.upper() != t:
        return t
    t = t.lower()
    return t[:1].upper() + t[1:]


def catalogo():
    caps = []
    nombres = {"20-sandhikappa-borrador": {"es": "Capítulo de Sandhi", "en": "Sandhi Chapter"}}
    for libro, lista in (("padamala", None), ("suttamala", SUTTAMALA)):
        if not publico(libro):
            continue
        if lista is None:
            lista = []
            for f in sorted(os.listdir(FUENTE)):
                m = re.match(r"^(\d\d)-(.+)-borrador\.md$", f)
                if m and 1 <= int(m.group(1)) <= 14:
                    lista.append((f[:-3], m.group(2), None))
        for maestro, slug, pali in lista:
            num = ROMANOS[int(maestro[:2]) - 1]
            c = {"maestro": maestro, "slug": slug, "num": num, "libro": libro, "pali": pali}
            for lengua, ext in (("es", ".md"), ("en", ".en.md")):
                ruta = os.path.join(FUENTE, maestro + ext)
                if not os.path.exists(ruta):
                    continue
                tit = re.findall(r"^\*\*(.+)\*\*\s*$", open(ruta, encoding="utf-8").read(), re.M)[:3]
                tit = [re.sub(r"^[0-9IVXL]+\.\s*", "", x) for x in tit]
                if libro == "padamala" and c["pali"] is None:
                    c["pali"] = frase(tit[0])
                c[lengua] = nombres.get(maestro, {}).get(lengua) or frase(tit[1])
            if c["pali"].startswith("Saddanītippakaraṇaṃ"):     # el capítulo I no lleva título propio
                col = re.search(r"\*\*(\w+)\*\* nāma paṭhamo paricchedo",
                                open(os.path.join(FUENTE, maestro + ".md"), encoding="utf-8").read())
                c["pali"] = col.group(1)[:-1] + "a"
                c["es"] = ""
            c["aprobado_es"] = libro == "suttamala" or num in PADAMALA_APROBADOS
            c["hay_en"] = (os.path.exists(os.path.join(FUENTE, maestro + ".en.md"))
                           and (libro != "padamala" or not SITIO_MODO or num in PADAMALA_EN))
            caps.append(c)
    for libro in ("padamala", "suttamala"):
        del_libro = [c for c in caps if c["libro"] == libro]
        for k, c in enumerate(del_libro):
            c["orden"], c["de"] = k + 1, len(del_libro)
            c["anterior"] = del_libro[k - 1] if k else None
            c["siguiente"] = del_libro[k + 1] if k + 1 < len(del_libro) else None
    return caps


# el capítulo que se está generando (lo fija main). Fuera de main vale el XX:
# docs/privado/saddaniti/sandhi/tabla_web.py lee G.CAPITULO["maestro"].
CAPITULO = {"maestro": "20-sandhikappa-borrador", "slug": "sandhi", "num": "XX", "pali": "Sandhikappa",
            "libro": "suttamala"}
CAPITULOS = []
TODOS = {}               # § de la Suttamālā → dirección de su capítulo

# Las divisiones son las del propio texto y salen del índice aprobado
# (indice.json). Su nombre en español es el que les da la traducción en las
# fórmulas de apertura y de cierre; no se añade ninguno.
DIVISIONES = {
    "Saññāparibhāsāvidhāna": ("Asignación de términos y máximas", "Assignment of terms and maxims"),
    "Mūlasaññāvidhāna": ("Asignación de términos básicos", "Assignment of basic terms"),
    "Sikkhāvidhāna": ("Reglas de pronunciación", "Rules of pronunciation"),
    "Upakaraṇasaññāvidhāna": ("Asignación de términos accesorios", "Assignment of accessory terms"),
    "Padādīnaṃ saññāvidhāna": ("Asignación de términos para la palabra, etc.", "Assignment of terms for the word, etc."),
    "Sarasandhividhāna": ("Sandhi de vocales", "Sandhi of vowels"),
    "Sarānaṃ pakatividhāna": ("Forma original de las vocales", "Original form of the vowels"),
    "Vyañjanasandhividhāna": ("Sandhi de consonantes", "Sandhi of consonants"),
    "Vomissasandhividhāna": ("Sandhi mixto", "Mixed sandhi"),
}

# Un § sin rótulo es de Saddanīti, salvo en estos lugares de las notas, donde la
# frase habla de Kaccāyana. Si el maestro pasa a decir «Kacc. §N», la línea sobra.
SON_DE_KACCAYANA = ("§13 sólo enseña", "“ca” de §35", "“vā” de §31")

T = {
    "es": {
        "aviso": "Vista previa privada: no publicar antes del 1 de enero de 2027.",
        "ver_notas": "Ver notas", "notas": "Notas", "preambulo": "Preámbulo",
        "propuesto": "propuesto, sin aprobar", "borrador": "borrador",
        "todo": "Todo sobre §{0}", "parte": "Parte:", "indice": "Índice de la Suttamālā",
        "anterior": "Índice", "siguiente": "Capítulo siguiente",
        "cap_de": "Capítulo {0} de {1}", "obra_sub": "Suttamālā de Aggavaṃsa",
        "obra_sub_pada": "Padamālā de Aggavaṃsa",
        "texto": "Texto y traducción", "leer": "Leer en el capítulo →",
        "citado": "Dónde se cita en este capítulo", "paralelo": "En Kaccāyana",
        "pagina": "En esta página", "sin_pub": "aún sin publicar",
        "sadd": "Saddanīti", "suttamala": "Suttamālā", "parrafo_nota": "nota",
        "ayuda": "Pasa el cursor por el número de una nota, o tócalo, para leerla. "
                 "«Ver notas» las enseña todas.",
        "credito": "Traducción al español: IEBH. Texto pāḷi del Sexto Concilio "
                   "(Chaṭṭha Saṅgāyana); las lecturas de la edición de Helmer Smith "
                   "(<i>Saddanīti</i>, vol. III, Lund 1930) van en las notas, y sus "
                   "páginas en la línea de referencias de cada sutta.",
        "tabla": "Tabla general del sandhi de este capítulo",
        "tabla_sub": "todas las reglas, con sus ejemplos y su forma unida",
        "tabla_breve": "Tabla breve del sandhi",
        "tabla_breve_sub": "las reglas de una ojeada (en Recursos)",
        "pag_sandhi": "La combinación eufónica (sandhi)",
        "pag_sandhi_sub": "la página del sandhi de Kaccāyana y Saddanīti (en Recursos)",
        "cap_anterior": "Capítulo anterior", "inicio": "Comienzo", "estrofa": "Estrofa {0}",
        "pasajes": "{0} pasajes",
        "aviso_borrador": "Borrador: esta traducción aún no la ha aprobado el IEBH.",
        "suttas": "{0} suttas numerados, más {1}", "y": " y ",
        # aprobada por el IEBH el 2026-12-23 (la idea y la redacción, en los dos idiomas)
        "numeracion": "Los capítulos se numeran como en los colofones de Aggavaṃsa, que "
                      "cuentan de corrido la obra entera: así, Sandhikappa es el capítulo XX "
                      "(<i lang=\"pi\">Sandhikappo nāma vīsatimo paricchedo</i>). Los "
                      "encabezados de la edición del Sexto Concilio, en cambio, cuentan los "
                      "capítulos de la Suttamālā desde 1 («1-Sandhikappa», «2-Nāmakappa»).",
    },
    "en": {
        "aviso": "Private preview: not to be published before 1 January 2027. "
                 "The English is a draft translation of the approved Spanish, "
                 "not yet reviewed by IEBH.",
        "ver_notas": "Show notes", "notas": "Notes", "preambulo": "Preamble",
        "propuesto": "proposed, not yet approved", "borrador": "draft",
        "todo": "All about §{0}", "parte": "Part:", "indice": "Index of the Suttamālā",
        "anterior": "Index", "siguiente": "Next chapter",
        "cap_de": "Chapter {0} of {1}", "obra_sub": "Aggavaṃsa's Suttamālā",
        "obra_sub_pada": "Aggavaṃsa's Padamālā",
        "texto": "Text and translation", "leer": "Read in the chapter →",
        "citado": "Where it is cited in this chapter", "paralelo": "In Kaccāyana",
        "pagina": "On this page", "sin_pub": "not yet published",
        "sadd": "Saddanīti", "suttamala": "Suttamālā", "parrafo_nota": "note",
        "ayuda": "Hover over the number of a note, or tap it, to read it. "
                 "“Show notes” opens them all.",
        "credito": "English translation: IEBH, draft not yet reviewed. Pāḷi text of "
                   "the Sixth Council (Chaṭṭha Saṅgāyana); the readings of Helmer Smith's "
                   "edition (<i>Saddanīti</i>, vol. III, Lund 1930) are in the notes, and "
                   "his pages in the reference line of each sutta.",
        "tabla": "General sandhi chart of this chapter (in Spanish)",
        "tabla_sub": "every rule, with its examples and the joined form",
        "tabla_breve": "Short sandhi chart (in Spanish)",
        "tabla_breve_sub": "the rules at a glance (in Resources)",
        "pag_sandhi": "Euphonic combination (sandhi)",
        "pag_sandhi_sub": "the sandhi page of Kaccāyana and Saddanīti (in Resources)",
        "cap_anterior": "Previous chapter", "inicio": "Opening", "estrofa": "Stanza {0}",
        "pasajes": "{0} passages",
        "aviso_borrador": "Draft: this translation has not yet been approved by IEBH.",
        "suttas": "{0} numbered suttas, plus {1}", "y": " and ",
        "numeracion": "The chapters are numbered as in Aggavaṃsa's colophons, which count "
                      "the whole work continuously: thus Sandhikappa is chapter XX "
                      "(<i lang=\"pi\">Sandhikappo nāma vīsatimo paricchedo</i>). The "
                      "headings of the Sixth Council edition, by contrast, count the "
                      "chapters of the Suttamālā from 1 (“1-Sandhikappa”, “2-Nāmakappa”).",
    },
}

# La licencia es la misma de Kaccāyana (IEBH, 2026-12-20) y sale de su pie, para
# que no se separen. Sin el DOI, que es el del depósito de Kaccāyana.
def licencia(pie, desde):
    m = re.search(re.escape(desde) + r".*?(?= · DOI)", pie)
    if not m:
        raise SystemExit("generar_saddaniti: ha cambiado el pie de generar_capitulo.py")
    return " " + m.group(0) + "."


T["es"]["credito"] += licencia(GC.COPYRIGHT, "Este material")
T["en"]["credito"] += licencia(GC.COPYRIGHT_EN, "This material")

# Siglas de las citas, para el title del emergente. Las de GC.ABREVIATURAS y las
# variantes que usa el borrador.
SIGLAS = dict(GC.ABREVIATURAS, An="Aṅguttara-nikāya", Sam="Saṃyutta-nikāya",
              Ma="Majjhima-nikāya", DiA="Dīgha-nikāya-aṭṭhakathā",
              BvA="Buddhavaṃsa-aṭṭhakathā", BuA="Buddhavaṃsa-aṭṭhakathā")
# las abreviaturas unificadas de los comentarios y las ṭīkās (IEBH, 2026-12-25)
NUEVAS = {
    "KhuA": "Khuddaka-nikāya-aṭṭhakathā", "KhpA": "Khuddakapāṭha-aṭṭhakathā",
    "ItiA": "Itivuttaka-aṭṭhakathā", "ThA": "Theragāthā-aṭṭhakathā",
    "ThīA": "Therīgāthā-aṭṭhakathā", "ApA": "Apadāna-aṭṭhakathā",
    "CariyāA": "Cariyāpiṭaka-aṭṭhakathā", "NiddesaA": "Mahāniddesa-aṭṭhakathā",
    "PaṭisA": "Paṭisambhidāmagga-aṭṭhakathā", "NettiA": "Netti-aṭṭhakathā",
    "DhsA": "Dhammasaṅgaṇī-aṭṭhakathā", "VibhA": "Vibhaṅga-aṭṭhakathā",
    "PpA": "Puggalapaññatti-aṭṭhakathā", "KvA": "Kathāvatthu-aṭṭhakathā",
    "PañcA": "Pañcappakaraṇa-aṭṭhakathā",
    "DṬ": "Dīgha-nikāya-ṭīkā", "MṬ": "Majjhima-nikāya-ṭīkā", "AṬ": "Aṅguttara-nikāya-ṭīkā",
    "VinṬ": "Sāratthadīpanī (Vinaya-ṭīkā)", "VajiraṬ": "Vajirabuddhiṭīkā",
    "AbhiṬ": "Mūlaṭīkā (Abhidhamma)", "VismṬ": "Visuddhimagga-mahāṭīkā",
}
SIGLAS.update(NUEVAS)
# citadas también sólo con la página, sin tomo («BuA. 320», «KhpA. 12»)
UN_TOMO = ("UdānaA", "VimānaA", "PetavatthuA", "BuA", "BvA") + tuple(NUEVAS)

CSS = """<meta content="noindex, nofollow" name="robots"/>
<style>
/* Lo propio de la Suttamālā; los colores y las letras son los de base.css. */
.sad-aviso{font:600 13px/1.45 var(--sans);color:var(--rakta);border:1px solid;border-radius:6px;padding:.5rem .8rem;margin:0 0 1rem}
.sad-concord{font:12px/1.5 var(--mono);color:var(--text2);margin-top:5px}
.sad-parte{scroll-margin-top:calc(var(--cabecera-h,0px) + 3.5rem)}
.sad-sub{font:600 13px/1.4 var(--sans);color:var(--text2);margin:1.4rem 0 .5rem;scroll-margin-top:calc(var(--cabecera-h,0px) + 3.5rem)}
.sad-sub i,.kanda-heading i{font-family:var(--serif);font-style:normal}
.kanda-heading{text-transform:none;letter-spacing:0}
.sad-pasaje{margin:0 0 .8rem;padding:.8rem 1.25rem;border-left:3px solid var(--border2)}
.sad-pasaje .sad-concord{margin:0 0 .5rem}
.sad-pasaje .pali-block{background:none;border:0;padding:0;margin-bottom:.5rem}
.sad-rotulo{font:700 16px/1.5 var(--serif);text-align:center;margin:0 0 .6rem}
.sad-trad p{font:400 15px/1.7 var(--serif);margin:0 0 .5rem}
.sad-verso{display:grid;grid-template-columns:1.8rem minmax(0,1fr);margin:0 0 .6rem}
.sad-verso>.num{font:11px/2.4 var(--mono);color:var(--text3)}
.vutti.sad-verso{margin-bottom:.4rem}.vutti.sad-verso>.num{line-height:2.1}
.sad-verso .tr{font:400 15px/1.7 var(--serif);margin:.2rem 0 .4rem;grid-column:2}
.pali-block .sad-verso:last-child{margin-bottom:0}
.sad-tabla{display:block;margin:0 0 1rem;padding:.7rem 1rem;border:1px solid var(--border2);border-radius:8px;background:var(--surface,transparent);text-decoration:none;color:var(--text)}
.sad-tabla strong{color:var(--accent);font:600 15px/1.4 var(--sans)}.sad-tabla span{display:block;font:13px/1.4 var(--sans);color:var(--text2)}
.sad-num{font:14px/1.5 var(--sans);color:var(--text2);margin:0 0 1rem}
.sad-tabla-par{overflow-x:auto;margin:.6rem 0}
.sad-tabla-par table{border-collapse:collapse;font-size:.95em}
.sad-tabla-par th,.sad-tabla-par td{border-bottom:1px solid var(--border);padding:.25rem .7rem .25rem 0;text-align:left;vertical-align:top}
.sad-tabla-par th{font:600 12px/1.4 var(--sans);color:var(--text2)}
.sad-verso-tr,.sad-verso-tr div{font-style:normal;font-family:var(--serif)}
.sad-cuadros{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:.6rem;margin:0 0 1rem}
.sad-cuadros .sad-tabla{margin:0}
.sad-tabla:hover{border-color:var(--accent)}.sad-toc-tabla{margin-top:.6rem;border-top:1px solid var(--border);padding-top:.6rem}
.toc-sub{font:600 11px/1.4 var(--sans);color:var(--text3);padding:.5rem .75rem .15rem}
.hub-titulo h1.largo{font-size:clamp(22px,3.4vw,30px);line-height:1.25}
.hub-titulo-fila{flex-wrap:nowrap}
/* el número, del mismo tamaño que el sutta (IEBH, 2026-12-20); en Kaccāyana es mayor (pali.css) */
.hub-titulo-fila .hub-n{font-size:clamp(30px,5vw,44px);line-height:1.1}
.hub-titulo-fila:has(h1.largo) .hub-n{font-size:clamp(22px,3.4vw,30px);line-height:1.25}
.hub-migas ol{align-items:center}
.hub-sec-cab{flex-wrap:nowrap;align-items:baseline}.hub-leer{flex:none}
@media(max-width:760px){.hub-sec-cab{flex-wrap:wrap}}
.hub-chips a{color:var(--accent)}
.sad-notas{margin-top:1.2rem;padding-top:1rem;border-top:1px solid var(--border)}
.sad-notas h3{font:600 14px/1.4 var(--sans);margin-bottom:.4rem}
.sad-notas .fn-block{font-size:14px}
.fn-tip-box,.fn-item{overflow-wrap:anywhere}
abbr.hub-cita{text-decoration:none}
@media(max-width:760px){.sad-pasaje{padding:.7rem .8rem}.hub-titulo-fila{flex-wrap:wrap}}
@media print{.sad-aviso{display:none}}
</style>
"""


class Error(Exception):
    pass


def e(t):
    return H.escape(t, quote=True)


ESCRIBIBLES_SITIO = [os.path.join("site", "saddaniti"), os.path.join("site", "en", "saddaniti"),
                     os.path.join("site", "s"), os.path.join("site", "en", "s")]


def escribir(ruta, texto):
    real = os.path.realpath(ruta)
    if SITIO_MODO:
        if not any(real.startswith(os.path.join(os.path.realpath(RAIZ), d) + os.sep) for d in ESCRIBIBLES_SITIO):
            raise Error("en el sitio sólo se escribe en site/saddaniti/, site/en/saddaniti/ "
                        "y las páginas /s/N/: " + ruta)
        texto = para_el_sitio(texto, ruta)
    elif not real.startswith(os.path.realpath(PRIVADO) + os.sep):
        raise Error("sólo se escribe bajo docs/privado/: " + ruta)
    else:
        # cabecera.js es aquí otro archivo: otra versión, por la caché del navegador
        texto = texto.replace("assets/cabecera.js?v=", "assets/cabecera.js?v=sad-")
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)


def para_el_sitio(texto, ruta):
    """Lo que la vista previa lleva y el sitio no: el aviso de vista privada y,
    si se indexa, el noindex. Y nada que lleve a lo que no se publica."""
    for l in ("es", "en"):
        texto = texto.replace('<p class="sad-aviso">{0}</p>\n'.format(T[l]["aviso"]), "")
        texto = texto.replace('<p class="sad-aviso">{0}</p>'.format(T[l]["aviso"]), "")
    if PUBLICAR["indexar"]:
        texto = texto.replace('<meta content="noindex, nofollow" name="robots"/>\n', "")
        texto = texto.replace('<meta content="noindex, nofollow" name="robots"/>', "")
        texto = texto.replace("<meta name=robots content=noindex>", "")   # la tabla general
    prohibido = ["Vista previa privada", "Private preview", "file://", "docs/privado", "DUDA",
                 "Documento privado", "no publicar antes", "Private document"]
    if not publico("padamala"):
        prohibido.append("saddaniti/padamala/")
    if not publico("introduccion"):
        prohibido.append("saddaniti/introduccion/")
    if not publico("tabla_general"):
        prohibido.append("saddaniti/suttamala/sandhi/tabla/")
    for x in prohibido:
        if x in texto:
            raise Error("{0} lleva «{1}», que no sale al sitio".format(os.path.relpath(ruta, RAIZ), x))
    return texto


# ---------------------------------------------------------------- el maestro

RE_CAB = re.compile(r"^\*\*(\d+[A-Z]?)\\\.\s+(.+?)\*\*((?:\[\^\d+\])*)\s+\\\[(?:(.+),\s*)?(\d+)\\\]\s*$")
RE_REF = re.compile(r"^\{\{(.+)\}\}$")
RE_NOTA = re.compile(r"^\[\^(\d+)\]:\s*(.+)$")
RE_VERSO = re.compile(r"^(\d+)\)\s+(.*)$")


def parrafos(lineas):
    """Párrafos y estrofas. Estrofa: «N) …»; debajo, con cuatro espacios, sigue
    el pāḷi; con tres, la traducción. Las líneas seguidas de un párrafo se
    conservan (listas de la Padamālā); un párrafo de líneas «|…|» es una tabla.
    Una estrofa que repite el número de otra del mismo bloque, que no tenía
    traducción debajo, es esa traducción (así lo escriben XXII y otros)."""
    out, buf, verso = [], [], None

    def cerrar_verso():
        previa = next((x for x in out if x["t"] == "v" and x["n"] == verso["n"]), None)
        if previa is not None and not previa["tr"]:
            previa["tr"] = "\n".join(verso["x"])
        else:
            out.append(verso)

    for l in lineas + [""]:
        t = l.strip()
        m = RE_VERSO.match(l)
        if m or not t or not l.startswith(" "):
            if verso and (m or not l.startswith(" ")):
                cerrar_verso()
                verso = None
        if (m or not t) and buf:
            tabla = all(x.startswith("|") for x in buf)
            out.append({"t": "tabla" if tabla else "p", "x": "\n".join(buf)})
            buf = []
        if m:
            verso = {"t": "v", "n": m.group(1), "x": [m.group(2)], "tr": ""}
        elif verso and l.startswith("    "):
            verso["x"].append(t)
        elif verso and l.startswith("   "):
            verso["tr"] = (verso["tr"] + "\n" + t).strip()
        elif t:
            buf.append(t)
    return out


def leer(ruta):
    """El maestro como lista de elementos, en su orden: pasajes sin número y
    suttas. Se detiene ante lo que no reconozca."""
    txt = open(ruta, encoding="utf-8").read()
    if unicodedata.normalize("NFC", txt) != txt or "ṁ" in txt:
        raise Error("el maestro no está en NFC, o lleva ṁ")
    estado = dict(re.findall(r"<!-- §(\d+[A-Z]?), [^>]*?(APROBADO|PROPUESTO)", txt))
    dudas = len(re.findall(r"DUDA \w+:", txt))
    txt = re.sub(r"<!--.*?-->", "", txt, flags=re.S)
    notas, lineas = {}, []
    for l in txt.split("\n"):
        m = RE_NOTA.match(l)
        if m:
            if m.group(1) in notas:
                raise Error("nota repetida: " + m.group(1))
            notas[m.group(1)] = m.group(2).strip()
        else:
            lineas.append(l)
    segs, actual = [], []
    for l in lineas + ["---"]:
        if l.strip() == "---":
            if any(x.strip() for x in actual):
                segs.append(actual)
            actual = []
        else:
            actual.append(l)
    # los tres títulos del capítulo, que la página lleva en su cabecera
    # (el XX lleva tres; los demás, dos): todas las líneas en negrita del
    # principio, hasta el primer contenido
    titulos = []
    while segs[0] and (not segs[0][0].strip() or re.match(r"^\*\*[^*]+\*\*\s*$", segs[0][0])):
        l = segs[0].pop(0)
        if l.strip():
            titulos.append(l.strip()[2:-2])
    if not titulos:
        raise Error("se esperaba un título: " + (segs[0][0] if segs[0] else ""))
    if not any(x.strip() for x in segs[0]):
        segs.pop(0)
    # Cada bloque entre «---» es: un título (sólo líneas en negrita), un bloque
    # pāḷi (empieza por el sutta o lleva la línea {{Smith …}}), o la traducción
    # del bloque pāḷi anterior. Un bloque suelto que no es nada de eso, sin
    # traducción pendiente, es pāḷi sin referencia («Namo tassa…»).
    negrita = re.compile(r"^\*\*[^*].*\*\*$")
    elems, pendientes, espera = [], [], None
    for seg in segs:
        seg = list(seg)
        while seg and not seg[0].strip():
            seg.pop(0)
        while seg and not seg[-1].strip():
            seg.pop()
        if not seg:
            continue
        m = RE_CAB.match(seg[0])
        es_pali = bool(m) or any(RE_REF.match(l) for l in seg)
        llenas = [l.strip() for l in seg if l.strip()]
        if not es_pali and espera is not None:
            espera["tr"] = parrafos(seg)
            espera = None
            continue
        if not es_pali and all(negrita.match(l) for l in llenas):
            pendientes.append([x[2:-2] for x in llenas])
            continue
        if m:
            el = {"t": "s", "n": m.group(1), "pali": GC.desescapar(m.group(2)).strip(),
                  "desglose": GC.desescapar(m.group(4) or m.group(2)).strip(), "voces": int(m.group(5)),
                  "notas_cab": m.group(3),
                  "estado": estado.get(m.group(1), "")}
            seg.pop(0)
            rotulos = []
        else:
            el, rotulos = {"t": "p"}, []
            k = next((j for j, l in enumerate(seg) if RE_REF.match(l)), None)
            if k is not None:
                previo = [l.strip() for l in seg[:k] if l.strip()]
                if all(negrita.match(l) for l in previo):
                    rotulos = [l[2:-2] for l in previo]
                    seg = seg[k:]
        el["titulos"], pendientes = pendientes, []
        if seg and RE_REF.match(seg[0]):
            el["ref"] = [x.strip() for x in RE_REF.match(seg.pop(0)).group(1).split("|")]
        else:
            el["ref"] = []
        el["rotulos"] = rotulos
        el["pi"] = parrafos(seg)
        el["tr"] = []
        el["cierre"] = None
        elems.append(el)
        traducida = el["t"] == "p" and any(p["t"] == "v" and p["tr"] for p in el["pi"])
        espera = None if traducida else el
    if pendientes:
        elems.append({"t": "p", "titulos": pendientes, "ref": [], "rotulos": [], "pi": [],
                      "tr": [], "cierre": None})
    for el in elems:
        # el colofón de XXIII–XXVII: pāḷi y traducción, en negrita, en un solo bloque
        if el["t"] == "p" and not el["tr"] and len(el["pi"]) == 2 \
                and all(p["t"] == "p" and negrita.match(p["x"].split("[^")[0]) for p in el["pi"]) \
                and el["pi"][0]["x"].startswith("**Iti "):
            el["tr"] = [el["pi"].pop()]
        if el["t"] == "s" and not el["tr"]:
            raise Error("sin traducción: §" + el["n"])
        # la fórmula de cierre de una división, si es lo último, va aparte
        if el["t"] == "s" and el["pi"] and el["tr"] and el["pi"][-1]["t"] == "p" \
                and re.search(r"niṭṭhitaṃ\.$", el["pi"][-1]["x"]) \
                and re.match(r"^\*\*.+\*\*$", el["tr"][-1].get("x") or ""):
            el["cierre"] = (el["pi"].pop()["x"], el["tr"].pop()["x"][2:-2])
    vistos = [x["n"] for x in elems if x["t"] == "s"]
    if len(vistos) != len(set(vistos)):
        raise Error("suttas repetidos")
    nums = sorted({int(re.match(r"\d+", n).group()) for n in vistos})
    if nums and nums != list(range(nums[0], nums[-1] + 1)):
        raise Error("la numeración tiene huecos")
    return elems, notas, dudas, titulos


# ---------------------------------------------------------------- el texto

def url_id(n):
    return n.lower()


class Render:
    """El texto del maestro en HTML, para el capítulo o para la página de un
    sutta: sólo cambia adónde llevan los enlaces."""

    def __init__(self, lengua, elems, notas, en_capitulo, kacc, raiz):
        self.lengua, self.notas_md, self.cap = lengua, notas, en_capitulo
        self.kacc, self.raiz = kacc, raiz
        self.suttas = {x["n"]: x for x in elems if x["t"] == "s"}
        self.citas, self.actual = {}, None
        self.sin_enlace = set()
        self.usadas = []

    def url_kacc(self, n):
        return "{0}{1}s/{2}/".format(self.raiz, "en/" if self.lengua == "en" else "", n)

    def resumen(self, n):
        s = self.suttas[n]
        g = s["tr"][0]["x"] if s["tr"] else ""
        return "§{0} · {1} — {2}".format(n, s["pali"], plano(g))

    def enlace(self, n, texto):
        if n in self.suttas:
            if self.actual and self.actual != n:
                self.citas.setdefault(n, []).append(self.actual)
            if self.cap:
                return ('<a class="sutta-xref" href="#s{0}" onclick="jumpOpen(\'s{0}\')" '
                        'data-tip="{1}">{2}</a>').format(n, e(self.resumen(n)), texto)
            return '<a class="sutta-xref" href="../{0}/" title="{1}">{2}</a>'.format(
                url_id(n), e(self.resumen(n)), texto)
        # un sutta de otro capítulo: a su página, si la tiene; si no, a su línea del índice
        if n in TODOS:
            return '<a class="sutta-xref" href="{0}{1}saddaniti/s/{2}/">{3}</a>'.format(
                self.raiz, "en/" if self.lengua == "en" and TODOS[n] else "", url_id(n), texto)
        return '<a class="sutta-xref" href="{0}saddaniti/suttamala/#s{1}">{2}</a>'.format(
            self.raiz, n, texto)

    def enlazar(self, t):
        previo = {"fin": 0, "obra": ""}

        def rep(m):
            n, antes = m.group(1), t[:m.start()]
            entre = t[previo["fin"]:m.start()]
            mo = re.search(r"(Kacc|Rū|Sad)\.\s?$", antes)
            if mo:
                obra = mo.group(1)
            elif previo["fin"] and re.match(r"^(,| y| a| and| to)\s$", entre):
                obra = previo["obra"]
            elif re.search(r"(Rūpasiddhi|Nyāsa|Niruttidīpanī)(</i>)?\s\($", antes) \
                    or t[m.end():].startswith((" en la numeración de Smith", " in Smith")):
                obra = "otra"
            elif any(t.startswith(x, m.start() - x.index("§")) for x in SON_DE_KACCAYANA
                     if m.start() >= x.index("§")):
                obra = "Kacc"
            else:
                obra = "Sad"
            previo.update(fin=m.end(), obra=obra)
            if obra == "Sad":
                return self.enlace(n, m.group(0))
            if obra == "Kacc" and n in self.kacc:
                return '<a class="sutta-xref" href="{0}" title="{1}">{2}</a>'.format(
                    self.url_kacc(n), e("Kacc. §{0} · {1}".format(n, self.kacc[n])), m.group(0))
            if obra == "Kacc":
                self.sin_enlace.add(n)
            return m.group(0)
        return re.sub(r"§(\d+[A-Z]?)\b", rep, t)

    def citas_can(self, t):
        sig = "|".join(sorted((re.escape(k) for k in SIGLAS if k != "Sad"), key=len, reverse=True))
        t = re.sub(
            r"(?<![\w.])(?<!\">)(" + "|".join(UN_TOMO) + r")\. (\d+)(?!\d)",
            lambda m: '<abbr class="hub-cita" title="{0}">{1}</abbr>'.format(
                e("{0} · {1} {2}".format(SIGLAS[m.group(1)], "página" if self.lengua == "es" else "p.",
                                         m.group(2))), m.group(0)), t)
        return re.sub(
            r"(?<![\w.])(?<!\">)(" + sig + r")\. ([ivxlc]+), (\d+)(?!\d)",
            lambda m: '<abbr class="hub-cita" title="{0}">{1}</abbr>'.format(
                e(GC.IDIOMAS[self.lengua]["tomo_pag"].format(
                    obra=SIGLAS[m.group(1)], tomo=m.group(2), pag=m.group(3))), m.group(0)), t)

    def inline(self, t, con_notas=True):
        t = GC.enfasis(GC.escapar_html(GC.desescapar(t)))
        t = re.sub(r"&lt;(/?sup)&gt;", r"<\1>", t)          # 8<sup>A</sup>, en una nota
        t = self.citas_can(self.enlazar(t))

        def nota(m):
            k = m.group(1)
            if k not in self.notas_md:
                raise Error("llamada sin nota: " + k)
            if not con_notas:
                return ""
            if k not in self.usadas:
                self.usadas.append(k)
            return ('<span class="fn-tip"><span class="fn-sup">{0}</span>'
                    '<span class="fn-tip-box">{1}</span></span>').format(
                        k, self.inline(self.notas_md[k], False))
        return re.sub(r"\[\^(\d+)\]", nota, t).replace("\n", "<br/>\n")

    def verso(self, p, clase=""):
        return '<div class="{0}sad-verso"><span class="num">{1})</span><div>{2}</div>{3}</div>'.format(
            clase, p["n"], "<br/>".join(self.inline(x) for x in p["x"]),
            '<div class="tr" lang="{0}">{1}</div>'.format(self.lengua, self.inline(p["tr"])) if p["tr"] else "")

    def pali(self, ps):
        if not ps:
            return ""
        return '<div class="pali-block" lang="pi">{0}</div>'.format("".join(
            self.verso(p) if p["t"] == "v" else self.tabla(p) if p["t"] == "tabla" else
            '<p class="pali-para">{0}</p>'.format(self.inline(p["x"])) for p in ps))

    def tabla(self, p):
        """Tabla en markdown («| a | b |»): la primera fila es la cabecera."""
        filas = [[c.strip() for c in l.strip().strip("|").split("|")]
                 for l in p["x"].split("\n") if not re.match(r"^\|[\s:|-]+\|$", l.strip())]
        cab = "".join("<th>{0}</th>".format(self.inline(c)) for c in filas[0])
        cuerpo = "".join("<tr>{0}</tr>".format("".join(
            "<td>{0}</td>".format(self.inline(c)) for c in f)) for f in filas[1:])
        return '<div class="sad-tabla-par"><table><thead><tr>{0}</tr></thead><tbody>{1}</tbody></table></div>'.format(
            cab, cuerpo)

    def trad(self, ps):
        """La traducción de un pasaje: párrafos, estrofas y tablas."""
        out = []
        for p in ps:
            if p["t"] == "v":
                out.append('<div class="sad-verso sad-verso-tr"><span class="num">{0})</span>'
                           '<div>{1}</div></div>'.format(p["n"], "<br/>".join(
                               self.inline(x) for x in p["x"] + ([p["tr"]] if p["tr"] else []))))
            elif p["t"] == "tabla":
                out.append(self.tabla(p))
            else:
                out.append("<p>{0}</p>".format(self.inline(p["x"])))
        return "".join(out)

    def traduccion(self, s):
        out = ['<div class="gloss">{0}</div>'.format(self.inline(s["tr"][0]["x"]))]
        for p in s["tr"][1:]:
            out.append(self.verso(p, "vutti ") if p["t"] == "v" else self.tabla(p)
                       if p["t"] == "tabla" else
                       '<div class="vutti">{0}</div>'.format(self.inline(p["x"])))
        return "".join(out)

    def lista_notas(self, ks):
        return '<div class="fn-block">{0}</div>'.format("".join(
            '<div class="fn-item"><span class="fn-num">{0}</span>'
            '<span class="fn-text">{1}</span></div>'.format(
                k, self.inline(self.notas_md[k], False)) for k in ks))

    def boton_notas(self, sid, ks):
        if not ks:
            return ""
        return ('<hr class="divider"/><button class="collapsible-btn" data-type="fn" '
                'data-count="{1}" onclick="toggleSeq(\'{0}fn\', this)">'
                '<svg fill="none" stroke="currentColor" stroke-width="1.5" viewbox="0 0 20 20">'
                '<path d="M4 6h12M4 10h8M4 14h10"></path></svg> {3} ({1})</button>'
                '<div class="collapsible-content" id="{0}fn">{2}</div>\n').format(
                    sid, len(ks), self.lista_notas(ks), T[self.lengua]["ver_notas"])


def plano(t):
    """El texto del maestro sin marcas, para atributos y para el cotejo."""
    t = re.sub(r"\[\^\d+\]", "", t)
    return re.sub(r"\s+", " ", re.sub(r"\*+", "", GC.desescapar(t))).strip()


def kacc_de(s):
    """[(§, «cf.» o «»)] de la línea de concordancia."""
    out = []
    for x in s["ref"]:
        if "Kacc." in x:
            cf = "cf. " if x.startswith("cf.") else ""
            out += [(n, cf) for n in re.findall(r"§(\d+)", x)]
    return out


# ---------------------------------------------------------------- el capítulo

def titulo_div(nombre, lengua):
    return DIVISIONES[nombre][1 if lengua == "en" else 0]


def tarjeta(r, s):
    t = T[r.lengua]
    sid = "s" + s["n"]
    r.actual, r.usadas = s["n"], []
    notas_cab = r.inline(s["notas_cab"])
    cuerpo = r.pali(s["pi"]) + r.traduccion(s)
    notas = r.boton_notas(sid, list(r.usadas))
    r.actual = None
    enl = ['<a class="sutta-enl sutta-enl-hub" href="../../s/{0}/">{1}</a>'.format(
        url_id(s["n"]), t["todo"].format(s["n"]))]
    for n, cf in kacc_de(s):
        if n in r.kacc:
            enl.append('<a class="sutta-enl" href="{0}" title="{1}">{2}Kaccāyana §{3}</a>'.format(
                r.url_kacc(n), e(r.kacc[n]), cf, n))
    L = GC.IDIOMAS[r.lengua]
    prop = (' <span class="borrador">{0}</span>'.format(t["propuesto"])
            if s["estado"] == "PROPUESTO" and r.lengua == "es" else "")
    return (
        '<div class="sutta-card" id="{sid}">\n'
        '<div class="sutta-header" onclick="toggleCard(\'{sid}\')" role="button" tabindex="0">'
        '<div class="sutta-meta"><div class="sutta-ref-line"><span class="sutta-ref">{n}.</span>'
        '<span class="sutta-pali-title" lang="pi">{pali}</span>{ncab}{prop}</div>\n'
        '<div class="sutta-breakdown">[{des} = {v} {voz}]</div>\n'
        '<div class="sad-concord">{ref}</div></div>\n'
        '<svg class="chevron" fill="none" stroke="currentColor" stroke-width="1.5" '
        'viewbox="0 0 20 20"><path d="M5 7.5l5 5 5-5"></path></svg></div>\n'
        '<div class="sutta-body">\n{cuerpo}\n{notas}'
        '<nav class="sutta-enlaces" aria-label="{aria}">{enl}</nav>\n{pie}</div>\n</div>\n'
    ).format(sid=sid, n=s["n"], pali=e(s["pali"]), ncab=notas_cab, prop=prop, des=e(s["desglose"]),
             v=s["voces"], voz=L["voz"][0 if s["voces"] == 1 else 1],
             ref=e(" · ".join(s["ref"])), cuerpo=cuerpo, notas=notas,
             aria=L["enlaces_aria"].format(n=s["n"]), enl="".join(enl),
             pie=GC.pie_tarjeta(sid))


def pasaje(r, p, k):
    r.usadas = []
    rot = "".join('<p class="sad-rotulo">{0}</p>'.format(e(x)) for x in p["rotulos"])
    tr = r.trad(p["tr"])
    h = r.pali(p["pi"])
    if tr:
        h += '<div class="sad-trad">{0}</div>'.format(tr)
    if not h:
        return ""
    ref = '<div class="sad-concord">{0}</div>'.format(e(" · ".join(p["ref"]))) if p["ref"] else ""
    return '<div class="sad-pasaje" id="p{4}">{0}{1}{2}{3}</div>\n'.format(
        rot, ref, h, r.boton_notas("p{0}".format(k), list(r.usadas)), k)


def divisiones():
    ind = json.load(open(os.path.join(FUENTE, "indice", "indice.json"), encoding="utf-8"))
    cap = next((c for c in ind["capitulos"] if c["n"] == CAPITULO["num"]), None)
    if cap is None or CAPITULO["num"] != "XX":
        return []
    return [p for p in cap["partes"] if p[0] in (1, 2)]


def cuerpo_xx(r, elems, lengua):
    t = T[lengua]
    divs = divisiones()
    grandes = [d for d in divs if d[0] == 1]
    cuerpo, toc, nav = [], [], []
    # preámbulo: los pasajes de antes del primer sutta
    i = next(k for k, x in enumerate(elems) if x["t"] == "s")
    cuerpo.append('<div class="kanda-section"><div class="kanda-heading sad-parte" id="kanda-0">'
                  '{0}</div>\n'.format(t["preambulo"]))
    cuerpo += [pasaje(r, p, k) for k, p in enumerate(elems[:i])]
    cuerpo.append("</div>\n")
    nav.append((0, t["preambulo"], t["preambulo"]))
    pend, abierta = [], False
    for k, x in enumerate(elems[i:], start=i):
        if x["t"] == "p":
            pend.append(pasaje(r, x, k))
            continue
        for d in divs:
            if str(d[2]) != x["n"]:
                continue
            nombre = titulo_div(d[1], lengua)
            rango = "§{0}–§{1}".format(d[2], d[3])
            if d[0] == 1:
                g = grandes.index(d) + 1
                if abierta:
                    cuerpo.append("</div>\n")
                    toc.append("</div></div>")
                abierta = True
                cuerpo.append(
                    '<div class="kanda-section"><div class="kanda-heading sad-parte" id="kanda-{0}">'
                    '<i lang="pi">{1}</i><span class="kanda-es">· {2}</span></div>\n'.format(
                        g, d[1], nombre))
                toc.append(
                    '<div class="toc-group" id="tocg-{0}"><button class="toc-kanda toc-kanda-btn" '
                    'onclick="toggleTocGroup({0})"><span class="toc-caret">▸</span><span>{1}</span>'
                    '<span class="toc-kanda-range">{2}</span></button>'
                    '<div class="toc-group-items">'.format(g, nombre, rango))
                nav.append((g, re.sub("vidhāna$", "", d[1]), "{0} · {1}, {2}".format(d[1], nombre, rango)))
            else:
                cuerpo.append('<div class="sad-sub"><i lang="pi">{0}</i> · {1}</div>\n'.format(d[1], nombre))
                toc.append('<div class="toc-sub">{0}</div>'.format(nombre))
        cuerpo += pend
        pend = []
        cuerpo.append(tarjeta(r, x))
        corto = x["pali"] if len(x["pali"]) <= 26 else x["pali"][:24].rstrip() + "…"
        toc.append('<a class="toc-item" id="toc-s{0}" onclick="jumpTo(\'s{0}\')">§{0} {1}</a>'.format(
            x["n"], e(corto)))
        if x["cierre"]:
            cuerpo.append('<div class="kanda-end"><div class="kanda-end-pali">{0}</div>'
                          '<div class="kanda-end-es">{1}</div></div>\n'.format(
                              r.inline(x["cierre"][0]), r.inline(x["cierre"][1])))
    if pend:
        raise Error("pasaje suelto al final del capítulo")
    cuerpo.append("</div>\n")
    toc.append("</div></div>")
    return cuerpo, toc, nav, len(grandes), t["preambulo"]


def corto(t, n=26):
    t = plano(t)
    return t if len(t) <= n else t[:n - 2].rstrip() + "…"


def cuerpo_general(r, elems, lengua):
    """Capítulos sin la tabla de divisiones del XX: las secciones son los
    títulos del propio maestro (líneas en negrita entre «---»: el pāḷi y,
    debajo, su traducción)."""
    t = T[lengua]
    cuerpo, toc, nav = [], [], []
    g, abierta, inicial = 0, False, t["inicio"]
    if not (elems[0]["titulos"] or elems[0]["rotulos"]):
        abierta = True
        cuerpo.append('<div class="kanda-section"><div class="kanda-heading sad-parte" id="kanda-0">'
                      '{0}</div>\n'.format(inicial))
        nav.append((0, inicial, inicial))
    for k, x in enumerate(elems):
        grupos = x["titulos"] + ([x["rotulos"]] if x["rotulos"] else [])
        x = dict(x, rotulos=[])
        for j, tit in enumerate(grupos):
            pali, trad = frase(tit[0]), frase(tit[1]) if len(tit) > 1 else ""
            if j == 0:
                if abierta:
                    cuerpo.append("</div>\n")
                    if g:
                        toc.append("</div></div>")
                abierta = True
                g += 1
                cuerpo.append(
                    '<div class="kanda-section"><div class="kanda-heading sad-parte" id="kanda-{0}">'
                    '<i lang="pi">{1}</i>{2}</div>\n'.format(
                        g, r.inline(pali), '<span class="kanda-es">· {0}</span>'.format(r.inline(trad))
                        if trad else ""))
                toc.append(
                    '<div class="toc-group" id="tocg-{0}"><button class="toc-kanda toc-kanda-btn" '
                    'onclick="toggleTocGroup({0})"><span class="toc-caret">▸</span><span>{1}</span>'
                    '<span class="toc-kanda-range"></span></button>'
                    '<div class="toc-group-items">'.format(g, e(plano(trad or pali))))
                nav.append((g, e(corto(pali, 20)), "{0}{1}".format(plano(pali), " · " + plano(trad) if trad else "")))
            else:
                cuerpo.append('<div class="sad-sub"><i lang="pi">{0}</i>{1}</div>\n'.format(
                    r.inline(pali), " · " + r.inline(trad) if trad else ""))
                toc.append('<div class="toc-sub">{0}</div>'.format(e(plano(trad or pali))))
        if x["t"] == "s":
            cuerpo.append(tarjeta(r, x))
            toc.append('<a class="toc-item" id="toc-s{0}" onclick="jumpTo(\'s{0}\')">§{0} {1}</a>'.format(
                x["n"], e(corto(x["pali"]))))
            if x["cierre"]:
                cuerpo.append('<div class="kanda-end"><div class="kanda-end-pali">{0}</div>'
                              '<div class="kanda-end-es">{1}</div></div>\n'.format(
                                  r.inline(x["cierre"][0]), r.inline(x["cierre"][1])))
            continue
        h = pasaje(r, x, k)
        if not h:
            continue
        cuerpo.append(h)
        versos = [p["n"] for p in x["pi"] if p["t"] == "v"]
        if versos:
            rot = t["estrofa"].format(versos[0] if len(versos) == 1 else versos[0] + "–" + versos[-1])
        else:
            pr = next((p for p in x["pi"] if p["t"] == "p"), None)
            rot = corto(pr["x"]) if pr else "…"
            # pasaje de paradigma (su traducción lleva tabla): el índice lo
            # rotula con la palabra que declina, la primera forma del párrafo
            # en negrita («**Kaññā, kaññā, kaññāyo…**» → «kaññā»)
            if any(p["t"] == "tabla" for p in x["tr"]):
                cab = []
                for p in x["pi"]:
                    m = (re.match(r"\*\*“?([^\s,.;*“”]+)[,.]", p["x"])
                         or re.match(r"“([^\s,.;“”]+), [^\s,.;“”]+,", p["x"])
                         # conjugación (capítulo II): «Bhavati, bhavanti; bhavasi, …»
                         or re.match(r"([^\s,.;*“”]+), [^\s,.;*“”]+[,;] [^\s,.;*“”]+[,;]", p["x"])) if p["t"] == "p" else None
                    if m:
                        w = m.group(1)
                        w = w[:1].lower() + w[1:]
                        if w not in cab:
                            cab.append(w)
                if cab:
                    rot = corto(" · ".join(cab))
        toc.append('<a class="toc-item" href="#p{0}">{1}</a>'.format(k, e(rot)))
    if abierta:
        cuerpo.append("</div>\n")
    if g:
        toc.append("</div></div>")
    return cuerpo, toc, nav, g, inicial


def capitulo(lengua, elems, notas, kacc, hay_otra):
    t = T[lengua]
    GC.L = GC.IDIOMAS[lengua]
    L = GC.L
    raiz = "../../../" + ("../" if lengua == "en" else "")
    r = Render(lengua, elems, notas, True, kacc, raiz)
    if CAPITULO["num"] == "XX":
        cuerpo, toc, nav, ngrandes, inicial = cuerpo_xx(r, elems, lengua)
    else:
        cuerpo, toc, nav, ngrandes, inicial = cuerpo_general(r, elems, lengua)

    suttas = [x for x in elems if x["t"] == "s"]
    letras = [x["n"] for x in suttas if not x["n"].isdigit()]
    titulo = "{0}. {1}".format(CAPITULO["num"], CAPITULO["pali"])
    toc_html = (
        '<p class="toc-title">{0}</p><div class="toc-jump-wrap"><input aria-label="{1}" '
        'class="toc-jump" id="toc-jump" oninput="filterToc(this.value)" '
        'onkeydown="tocJumpKey(event)" placeholder="{2}" type="search"/></div>'
        '{4}{3}'
    ).format(titulo, L["toc_aria"], L["toc_placeholder"], "".join(toc),
             '<a class="toc-item" href="#kanda-0" onclick="jumpKanda(0);return false">{0}</a>'.format(inicial)
             if nav and nav[0][0] == 0 else "")
    nav_html = (
        '<div class="kanda-nav" id="kanda-nav"><span class="kanda-nav-label">{0}</span>{1}'
        '<input aria-label="{2}" class="kanda-jump" id="kanda-jump" '
        'onkeydown="kandaJumpKey(event)" placeholder="§…" type="search"/></div>'
    ).format(t["parte"], "".join(
        '<button aria-label="{1}" class="kanda-nav-btn" id="knav-{0}" onclick="jumpKanda({0})" '
        'data-tip="{1}">{2}</button>'.format(k, e(tip), n) for k, n, tip in nav), L["kanda_aria"])
    # los cuadros del capítulo (sólo el XX por ahora): el general es suyo; la
    # tabla breve y la página del sandhi siguen en Recursos (IEBH, 2026-12-23)
    tabla_html = ""
    for url, rot, sub in cuadros(CAPITULO, lengua, raiz):
        tabla_html += ('<a class="sad-tabla" href="{0}"><strong>{1} →</strong>'
                       '<span>{2}</span></a>\n').format(url, rot, sub)
        toc_html += '<a class="toc-item sad-toc-tabla" href="{0}">{1} →</a>'.format(url, rot)
    if tabla_html:
        tabla_html = '<div class="sad-cuadros">{0}</div>\n'.format(tabla_html)
    flecha = ('<svg fill="none" stroke="currentColor" stroke-width="1.5" viewbox="0 0 20 20">'
              '<path d="M{0}"></path></svg>')
    libro = CAPITULO["libro"]
    sub_obra = t["obra_sub"] if libro == "suttamala" else t["obra_sub_pada"]
    nombre_libro = t["suttamala"] if libro == "suttamala" else "Padamālā"
    ant, sig = CAPITULO["anterior"], CAPITULO["siguiente"]

    def junto(c):
        """El capítulo vecino: en inglés, su página española si aún no tiene inglés."""
        return "../{0}".format(c["slug"]) if lengua == "es" or c["hay_en"] else \
            "../../../../saddaniti/{0}/{1}".format(c["libro"], c["slug"])
    if ant:
        izq = ('<a class="chapter-nav-btn" href="{0}/">{1}<span><span class="chapter-nav-label">{2}</span>'
               '{3}. {4}</span></a>').format(ant["slug"], flecha.format("12 5l-5 5 5 5"), t["cap_anterior"],
                                             ant["num"], ant["pali"]).replace(
                                                 'href="{0}/"'.format(ant["slug"]), 'href="{0}/"'.format(junto(ant)), 1)
    else:
        izq = ('<a class="chapter-nav-btn" href="../">{0}<span><span class="chapter-nav-label">{1}</span>'
               '{2}</span></a>').format(flecha.format("12 5l-5 5 5 5"), t["anterior"], nombre_libro)
    if sig:
        der = ('<a class="chapter-nav-btn" href="{0}/"><span><span class="chapter-nav-label">{1}</span>'
               '{2}. {3}</span>{4}</a>').format(junto(sig), t["siguiente"], sig["num"], sig["pali"],
                                                flecha.format("8 5l5 5-5 5"))
    else:
        der = ('<a class="chapter-nav-btn" href="../">{0}<span><span class="chapter-nav-label">{1}</span>'
               '{2}</span></a>').format(flecha.format("8 5l5 5-5 5"), t["anterior"], nombre_libro)
    barra = ('<div class="chapter-nav">\n{izq}\n<div class="chapter-nav-title"><strong>{tit}</strong><br/>'
             '<span style="font-size:11px">{de}</span></div>\n{der}\n</div>\n').format(
        izq=izq, der=der, tit=titulo, de=t["cap_de"].format(CAPITULO["orden"], CAPITULO["de"]))
    otra = "en" if lengua == "es" else "es"
    otra_url = "/{0}saddaniti/{1}/{2}/".format("en/" if otra == "en" else "", libro, CAPITULO["slug"])
    alt = lang_btn = lang_script = ""
    if hay_otra:
        alt = '<link href="{0}" hreflang="{1}" rel="alternate"/>'.format(otra_url, otra)
        lang_btn = boton_lengua(otra, otra_url)
        lang_script = ("<script>try{{if(paliLang()==='{1}')location.replace('{0}'+location.hash)}}"
                       "catch(e){{}}</script>").format(otra_url, otra)
    total = len(suttas)
    html = GC.PLANTILLA.format(
        lang=lengua, raiz=raiz, alt=alt, lang_btn=lang_btn, lang_script=lang_script,
        obra="Saddanīti", obra_sub=sub_obra,
        obra_display=GC.marcar_diacriticos("Saddanīti"),
        insignia=' <span class="borrador">{0}</span>'.format(t["borrador"]) if borrador(lengua) else "",
        fin_capitulo="", barra_capitulos=barra, copyright=t["credito"], version_pie=version_pie(lengua),
        primero=suttas[0]["n"] if suttas else "", ultimo=suttas[-1]["n"] if suttas else "",
        version=VERSIONES[-1][0], version_fecha=VERSIONES[-1][1],
        titulo_pali=titulo, titulo_es=CAPITULO.get(lengua) or "", total=total, nk=ngrandes,
        nk_txt="{0} {1}".format(ngrandes, L["secciones"][1 if ngrandes != 1 else 0]),
        edicion=L["edicion"], buscar=L["buscar"], imprimir=L["imprimir"],
        expandir=L["expandir"], colapsar=L["colapsar"], reducir=L["reducir"],
        aumentar=L["aumentar"], estudiados=L["estudiados"], estudiados_t=L["estudiados_t"],
        pie_ayuda=t["ayuda"], modo_oscuro=L["modo_oscuro"], modo_oscuro_t=L["modo_oscuro_t"],
        volver_inicio=L["volver_inicio"], toc_label=L["toc_label"],
        js_capitulo=json.dumps({
            "id": "saddaniti-" + CAPITULO["slug"], "doneKey": "saddaniti_{0}{1}_done".format(
                CAPITULO["slug"], "_en" if lengua == "en" else ""),
            "obra": "Saddanīti", "obraSubtitulo": sub_obra, "capituloPali": titulo,
            "capituloEs": CAPITULO.get(lengua) or "", "idioma": lengua, "textos": L["js"]},
            ensure_ascii=False),
        toc=toc_html, kanda_nav=('<p class="sad-num">{0}</p>\n'.format(t["numeracion"])
                                 if libro == "suttamala" else "") + tabla_html + nav_html, assets_v=cabecera.version_assets(),
        cuerpo="".join(cuerpo))
    if not CAPITULO.get(lengua):
        html = html.replace("{0} · </".format(titulo), "{0}</".format(titulo))
    if letras:
        # «194 suttas» → los numerados y los que Smith numera con letra
        cuenta = t["suttas"].format(total - len(letras), ", ".join(letras[:-1]) + t["y"] + letras[-1])
        html = cambiar(html, " · {0} suttas · ".format(total), " · {0} · ".format(cuenta))
        html = cambiar(html, "· {0} suttas (§".format(total), "· {0} (§".format(cuenta))
    elif not suttas:
        # sin suttas numerados: se cuentan los pasajes
        np = sum(1 for x in elems if x["t"] == "p" and (x["pi"] or x["tr"]))
        html = cambiar(html, " · 0 suttas · ", " · {0} · ".format(t["pasajes"].format(np)))
        if not ngrandes:        # «84 pasajes · 0 secciones» → «84 pasajes»
            html = html.replace(" · {0} · 0 {1}".format(t["pasajes"].format(np), L["secciones"][1]),
                                " · {0}".format(t["pasajes"].format(np)), 1)
        html = cambiar(html, " · 0 suttas (§–§).", " · {0}.".format(t["pasajes"].format(np)))
        html = re.sub(r'<span class="done-count".*?</span>\n', "", html, count=1)
        html = cambiar(html, "</head>", "<style>#pbadge{display:none}</style></head>")
    if lengua == "es" and borrador(lengua):
        html = cambiar(html, '<div class="page-hdr">', '<p class="sad-aviso sad-aviso-b">{0}</p>\n'
                       '<div class="page-hdr">'.format(t["aviso_borrador"]))
    # El EPUB de pali.js acredita la traducción a Bhikkhu Nandisena: aquí no vale.
    html = cambiar(html, '<button class="epub-btn" onclick="exportEpub()">EPUB</button>\n', "")
    html = cambiar(html, '<script src="https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js"></script>\n', "")
    html = cambiar(html, '<div class="page-hdr">', '<p class="sad-aviso">{0}</p>\n<div class="page-hdr">'.format(t["aviso"]))
    # las cajas «§…» de pali.js sólo aceptan cifras; aquí hay 8A, 99A y 103A
    html = cambiar(html, "</body>", """<script>
(function(){['kandaJumpKey','tocJumpKey'].forEach(function(f){var antes=window[f];
window[f]=function(ev){var m=ev.key==='Enter'&&ev.target.value.trim().match(/^§?\\s*(\\d+[a-z])$/i);
var id=m&&'s'+m[1].toUpperCase();
if(id&&document.getElementById(id)){jump(id);return}
antes(ev)}})})();
</script>
</body>""")
    html = cambiar(html, "</head>", CSS + "</head>")
    return barra_comun(html, lengua, raiz, otra_url if hay_otra else None), r


def borrador(lengua, cap=None):
    """Borrador = lo que el IEBH aún no ha aprobado: todo el inglés y, de la
    Padamālā, los capítulos II–XIV."""
    cap = cap or CAPITULO
    return lengua == "en" or not cap["aprobado_es"]


def cuadros(cap, lengua, raiz):
    """[(dirección, rótulo, subtítulo)] de los cuadros que acompañan al capítulo."""
    t = T[lengua]
    if cap["slug"] != "sandhi":
        return []
    out = []
    if hay_tabla():
        out.append(("{0}saddaniti/suttamala/sandhi/tabla/".format(raiz), t["tabla"], t["tabla_sub"]))
    # la tabla breve sale con la página completa del sandhi (otro trabajo): en el
    # sitio, sólo si ya está publicada
    if not SITIO_MODO or os.path.exists(os.path.join(RAIZ, "site", "recursos", "sandhi", "tabla-breve",
                                                     "index.html")):
        out.append(("{0}recursos/sandhi/tabla-breve/".format(raiz), t["tabla_breve"], t["tabla_breve_sub"]))
    out.append(("{0}recursos/sandhi/".format(raiz), t["pag_sandhi"], t["pag_sandhi_sub"]))
    return out


TABLA = os.path.join(FUENTE, "sandhi", "tabla-general-sandhi-sitio.html")


def hay_tabla():
    return publico("tabla_general") and os.path.exists(TABLA)


def hay_intro():
    return publico("introduccion") and os.path.exists(INTRO)


def boton_lengua(otra, url):
    return ('<a href="{0}" id="lang-btn" onclick="try{{localStorage.setItem(\'pali_lang\',\'{1}\')}}'
            'catch(e){{}};this.href=\'{0}\'+location.hash">{2}</a>').format(url, otra, otra.upper())


def cambiar(html, viejo, nuevo):
    if html.count(viejo) != 1:
        raise Error("la plantilla ha cambiado ({0} veces): {1}".format(html.count(viejo), viejo[:70]))
    return html.replace(viejo, nuevo)


def barra_comun(html, lengua, raiz, otra_url, indice=False, tema="clase", ctl_tema="#dark-btn",
                seccion="saddaniti"):
    """La barra del sitio. «Saddanīti» se añade aquí y no en cabecera.py: en el
    sitio publicado no aparece hasta que se publique (aprobado, IEBH, 2026-12-20)."""
    cabecera.PAGINAS["saddaniti"] = dict(
        raiz=raiz, seccion=seccion, indice=indice,
        idioma="enlace" if otra_url else "solo-es", ctl_idioma="#lang-btn",
        tema=tema, ctl_tema=ctl_tema)
    html = cabecera.insertar(html, "saddaniti", idioma=lengua, otra_url=otra_url, raiz=raiz)
    return con_menu(html, lengua, raiz)


# ---------------------------------------------------------------- el menú

MENU_CSS = """<style id="sad-menu-css">
/* Menú de Saddanīti (vista previa; al publicar pasa a cabecera.css y cabecera.py) */
.cab .sad-m{position:relative;display:flex;align-items:center}
.cab .sad-m>a.cab-enlace{padding-right:4px}
.cab button.sad-m-b{display:inline-flex;align-items:center;justify-content:center;width:26px;min-height:44px;
 margin:0;padding:0;border:0;border-radius:8px;background:none;color:var(--accent);cursor:pointer;font:500 12px/1 var(--sans)}
.cab button.sad-m-b:hover{background:var(--accent-bg)}
.cab .sad-m::after{content:"";position:absolute;left:0;right:0;top:100%;height:14px}
.cab .sad-m-p{display:none;position:fixed;top:var(--cabecera-h);left:50%;transform:translateX(-50%);z-index:200;
 width:min(820px,calc(100vw - 32px));max-height:calc(100vh - var(--cabecera-h) - 16px);overflow:auto;
 gap:28px;padding:16px 20px;background:var(--bg2);color:var(--text);border:1px solid var(--border);
 border-radius:0 0 12px 12px;box-shadow:0 12px 28px rgba(0,0,0,.16);font:400 14px/1.35 var(--sans)}
@media (hover:hover){.cab .sad-m:hover .sad-m-p{display:flex}}
.cab .sad-m.abierto .sad-m-p{display:flex}
.cab .sad-m-libro{flex:1;min-width:0}
.cab .sad-m-libro>a{display:block;padding:2px 6px 6px;margin:0 0 4px;border-bottom:1px solid var(--border);
 font:700 17px/1.3 var(--serif);color:var(--text);text-decoration:none}
.cab .sad-m-libro>a span{font:400 12px var(--sans);color:var(--text2);margin-left:6px}
.cab .sad-m ul{list-style:none;margin:0;padding:0}
.cab .sad-m li a{display:flex;gap:8px;align-items:baseline;padding:4px 6px;border-radius:6px;color:var(--text);text-decoration:none}
.cab .sad-m li a:hover,.cab .sad-m li a[aria-current]{background:var(--accent-bg)}
.cab .sad-m li a[aria-current]{box-shadow:inset 3px 0 0 var(--accent-mid)}
.cab .sad-m li a b{flex:none;min-width:3.9em;font:600 12px var(--sans);color:var(--text2)}
.cab .sad-m li a i{flex:1 1 auto;min-width:0;overflow-wrap:anywhere;font-style:normal;font-family:var(--serif);font-size:15px}
.cab .sad-m li a em{font-style:normal;font-size:11px;color:var(--rakta);margin-left:auto;white-space:nowrap}
.cab .sad-m ul.sad-m-c{margin:0 0 4px 4.3em;padding-left:10px;border-left:2px solid var(--border)}
.cab .sad-m ul.sad-m-c a{font-size:13px;color:var(--accent);padding:3px 6px}
.cab .sad-m-libro>a.sad-m-intro{font:600 14px/1.3 var(--sans);color:var(--accent);border-bottom:0;margin:0 0 6px}
.cab .sad-m-libro>a.sad-m-intro span{color:var(--rakta)}
.cab .sad-m-sin{margin:0 0 4px;padding:2px 6px 6px;border-bottom:1px solid var(--border);font:700 17px/1.3 var(--serif);color:var(--text2)}
.cab .sad-m-sin span{font:400 12px var(--sans);margin-left:6px}
.cab .sad-m-nota{margin:8px 6px 0;font-size:12px;color:var(--text2)}
.cab .sad-m-nota a{color:var(--accent)}
@media (max-width:1000px){
 .cab-js .cab .sad-m{flex-wrap:wrap;border-bottom:1px solid var(--border)}
 .cab-js .cab .sad-m>a.cab-enlace{flex:1;border-bottom:0}
 .cab-js .cab button.sad-m-b{width:48px;min-height:48px;font-size:15px}
 .cab .sad-m::after{display:none}
 .cab .sad-m-p{position:static;transform:none;width:100%;max-height:none;flex-direction:column;gap:14px;
  padding:6px 0 12px 10px;border:0;border-radius:0;box-shadow:none;background:none}
 .cab .sad-m li a{padding:8px 6px}
}
</style>"""

MENU_JS = """<script>(function(){var m=document.querySelector('.sad-m');if(!m)return;var b=m.querySelector('.sad-m-b');
b.addEventListener('click',function(ev){ev.stopPropagation();var a=!m.classList.contains('abierto');
m.classList.toggle('abierto',a);b.setAttribute('aria-expanded',a)});
document.addEventListener('click',function(ev){if(!m.contains(ev.target)){m.classList.remove('abierto');b.setAttribute('aria-expanded','false')}});
document.addEventListener('keydown',function(ev){if(ev.key==='Escape'){m.classList.remove('abierto');b.setAttribute('aria-expanded','false')}});
})();</script>"""

MENU_T = {
    "es": {"libros": "Libros y capítulos de Saddanīti", "abrir": "Abrir el menú de Saddanīti",
           "pada_sub": "capítulos I–XIV", "sutta_sub": "capítulos XX–XXVIII", "borr": "borrador",
           "intro": "Introducción a la traducción", "borr_intro": "borrador", "prep": "en preparación",
           "dhatu": 'La Dhātumālā (XV–XIX) no se traduce aquí: sus raíces están en '
                    '<a href="{0}recursos/raices/">Recursos · Raíces</a>.'},
    "en": {"libros": "Books and chapters of Saddanīti", "abrir": "Open the Saddanīti menu",
           "pada_sub": "chapters I–XIV", "sutta_sub": "chapters XX–XXVIII", "borr": "in Spanish",
           "intro": "Introduction to the translation", "borr_intro": "Spanish draft",
           "borr_intro_en": "draft", "prep": "in preparation",
           "dhatu": 'The Dhātumālā (XV–XIX) is not translated here: its roots are in '
                    '<a href="{0}recursos/raices/">Resources · Roots</a>.'},
}


def url_cap(c, lengua, raiz):
    en = "en/" if lengua == "en" and c["hay_en"] else ""
    return "{0}{1}saddaniti/{2}/{3}/".format(raiz, en, c["libro"], c["slug"])


def menu_html(lengua, raiz):
    m = MENU_T[lengua]
    pre = "en/" if lengua == "en" else ""
    cols = []
    for libro, nombre, sub in (("padamala", "Padamālā", m["pada_sub"]),
                               ("suttamala", "Suttamālā", m["sutta_sub"])):
        items = []
        for c in CAPITULOS:
            if c["libro"] != libro:
                continue
            marca = ""
            if lengua == "es" and not c["aprobado_es"]:
                marca = "<em>{0}</em>".format(m["borr"])
            elif lengua == "en" and not c["hay_en"]:
                marca = "<em>{0}</em>".format(m["borr"])
            cur = ' aria-current="page"' if CAPITULO is c else ""
            li = '<li><a href="{0}"{1}><b>{2}</b><i lang="pi">{3}</i>{4}</a>'.format(
                url_cap(c, lengua, raiz), cur, c["num"], c["pali"], marca)
            cs = cuadros(c, lengua, raiz)
            if cs:
                li += '<ul class="sad-m-c">{0}</ul>'.format("".join(
                    '<li><a href="{0}">{1}</a></li>'.format(u, rot) for u, rot, _ in cs))
            items.append(li + "</li>")
        if items:
            cab = '<a href="{0}{1}saddaniti/{2}/" lang="pi">{3}<span>{4}</span></a><ul>{5}</ul>'.format(
                raiz, pre, libro, nombre, sub, "".join(items))
        else:
            cab = '<p class="sad-m-sin" lang="pi">{0}<span>{1} · {2}</span></p>'.format(nombre, sub, m["prep"])
        cols.append('<div class="sad-m-libro">{0}{1}</div>'.format(
            cab, '<p class="sad-m-nota">{0}</p>'.format(m["dhatu"].format(raiz)) if libro == "padamala" else ""))
    if hay_intro():
        # el español de la introducción está aprobado (IEBH, 2026-12-25): sin rótulo
        cols[0] = cols[0].replace('<div class="sad-m-libro">', '<div class="sad-m-libro"><a class="sad-m-intro" '
                                  'href="{0}">{1}{2}</a>'.format(
                                      url_intro(lengua, raiz), m["intro"],
                                      "" if lengua == "es" else "<span>{0}</span>".format(
                                          m["borr_intro_en"] if intro_en() else m["borr_intro"])), 1)
    return ('<div class="sad-m-p" id="sad-m-p" role="region" aria-label="{0}">{1}</div>'.format(
        m["libros"], "".join(cols)))


def con_menu(html, lengua, raiz):
    """El enlace «Saddanīti» de la barra, con su desplegable: libro → capítulo → cuadros
    (IEBH, 2026-12-24)."""
    m = re.search(r'<a class="cab-enlace" href="[^"]*" data-cab-t="saddaniti"[^>]*>[^<]*</a>', html)
    if not m:
        raise Error("la barra no tiene el enlace de Saddanīti")
    nuevo = ('<div class="sad-m">{0}<button type="button" class="sad-m-b" aria-expanded="false" '
             'aria-controls="sad-m-p" aria-label="{1}">▾</button>{2}</div>').format(
        m.group(0), MENU_T[lengua]["abrir"], menu_html(lengua, raiz))
    html = html[:m.start()] + nuevo + html[m.end():]
    html = cambiar(html, "</head>", MENU_CSS + "\n</head>")
    i = html.rindex("</body>")
    return html[:i] + MENU_JS + "\n" + html[i:]


# ---------------------------------------------------------------- cada sutta

def pagina_sutta(lengua, elems, notas, kacc, hay_otra, k, citas):
    t = T[lengua]
    raiz = "../../../" + ("../" if lengua == "en" else "")
    suttas = [x for x in elems if x["t"] == "s"]
    s = suttas[k]
    n = s["n"]
    r = Render(lengua, elems, notas, False, kacc, raiz)
    glosa = r.inline(s["tr"][0]["x"], False)
    notas_cab = r.inline(s["notas_cab"])
    texto = r.pali(s["pi"]) + r.traduccion(s)
    if r.usadas:
        texto += '<div class="sad-notas"><h3>{0}</h3>{1}</div>'.format(
            t["notas"], r.lista_notas(list(r.usadas)))
    parte = [d for d in divisiones() if isinstance(d[2], int)
             and d[2] <= int(re.match(r"\d+", n).group()) <= d[3]]
    titulo_cap = "{0}. {1}".format(CAPITULO["num"], CAPITULO["pali"])
    HT = HUB.T[lengua]

    def paso(x, clase, izq):
        if x is None:
            return ""
        cont = ('<span aria-hidden="true">←</span> §{0} <i>{1}</i>' if izq else
                '<i>{1}</i> §{0} <span aria-hidden="true">→</span>').format(x["n"], e(x["pali"]))
        return '<a class="hub-paso {0}" href="../{1}/" rel="{2}" aria-label="{3}: §{4} {5}">{6}</a>'.format(
            clase, url_id(x["n"]), "prev" if izq else "next", HT["anterior" if izq else "siguiente"],
            x["n"], e(x["pali"]), cont)

    migas = (
        '<nav class="hub-migas" aria-label="{0}"><ol><li><a href="{1}">{2}</a></li><li><a href="{1}{6}saddaniti/">Saddanīti</a></li>'
        '<li><a href="{1}{6}saddaniti/suttamala/">Suttamālā</a></li><li><a href="{3}">{4}</a></li>'
        '<li aria-current="page">§{5}</li></ol></nav>').format(
            HT["migas"], raiz, HT["inicio"], "../../suttamala/{0}/".format(CAPITULO["slug"]),
            titulo_cap, n, "en/" if lengua == "en" else "")
    chips = ['<li class="hub-chip-k">Saddanīti {0}</li>'.format(n)]
    for x in s["ref"]:
        # «Kacc. §38, §39» → Kaccāyana §38, §39, cada número con su enlace
        y = e(x.replace("Kacc.", "Kaccāyana").replace("Rū.", "Rūpasiddhi"))
        if "Kacc." in x:
            y = re.sub(r"§(\d+)", lambda m: '<a href="{0}">§{1}</a>'.format(
                r.url_kacc(m.group(1)), m.group(1)) if m.group(1) in kacc else m.group(0), y)
        chips.append("<li>{0}</li>".format(y))
    if parte and parte[-1][1] in DIVISIONES:
        chips.append("<li>{0}</li>".format(titulo_div(parte[-1][1], lengua)))
    secs = [("texto", t["texto"], (
        # encabeza el sutta, no «Texto y traducción», que ya está en el índice (IEBH, 2026-12-20)
        '<section class="hub-sec" id="texto" aria-label="{0}"><div class="hub-sec-cab">'
        '<h2>{2}. <span lang="pi">{8}</span></h2>'
        '<a class="hub-leer" href="../../suttamala/{1}/#s{2}">{3}</a></div>'
        '<div class="hub-sutta"><div class="sutta-breakdown">[{4} = {5} {6}]</div>{7}</div></section>'
    ).format(t["texto"], CAPITULO["slug"], n, t["leer"], e(s["desglose"]), s["voces"],
             GC.IDIOMAS[lengua]["voz"][0 if s["voces"] == 1 else 1], texto, e(s["pali"])))]
    ks = kacc_de(s)
    if ks:
        secs.append(("kaccayana", t["paralelo"],
                     '<section class="hub-sec hub-sec-plana" id="kaccayana"><h2>{0}</h2>'
                     '<ul class="hub-citas">{1}</ul></section>'.format(t["paralelo"], "".join(
                         '<li>{0}<a href="{1}">§{2} <i lang="pi">{3}</i></a></li>'.format(
                             cf, r.url_kacc(m), m, e(kacc[m])) if m in kacc else
                         "<li>{0}§{1} ({2})</li>".format(cf, m, t["sin_pub"]) for m, cf in ks))))
    orden = {x["n"]: j for j, x in enumerate(suttas)}
    cs = sorted(set(citas.get(n, [])), key=orden.get)
    if cs:
        secs.append(("citado", t["citado"],
                     '<section class="hub-sec hub-sec-plana" id="citado"><h2>{0}</h2>'
                     '<ul class="hub-citas">{1}</ul></section>'.format(t["citado"], "".join(
                         '<li><a href="../{0}/">§{1} <i lang="pi">{2}</i></a></li>'.format(
                             url_id(c), c, e(r.suttas[c]["pali"])) for c in cs))))
    indice = '<nav class="hub-indice" aria-label="{0}"><p>{0}</p>{1}</nav>'.format(
        t["pagina"], "".join('<a href="#{0}">{1}</a>'.format(a, b) for a, b, _ in secs))
    prop = (' <span class="borrador">{0}</span>'.format(t["propuesto"])
            if s["estado"] == "PROPUESTO" and lengua == "es" else "")
    cuerpo = (
        '<p class="sad-aviso">{aviso}</p>\n<div class="hub-cab">{migas}<div class="hub-pasos">{a}{b}</div></div>\n'
        '<header class="hub-titulo"><p class="hub-obra">Saddanīti · Suttamālā · {cap}{prop}</p>'
        '<div class="hub-titulo-fila"><span class="hub-n">§{n}</span><h1 lang="pi"{largo}>{pali}{ncab}</h1></div>'
        '<p class="hub-trad">{glosa}</p><ul class="hub-chips" aria-label="{num}">{chips}</ul></header>\n'
        '<div class="hub-cuerpo">{indice}<div class="hub-secs">{secs}</div></div>'
    ).format(aviso=t["aviso"], migas=migas, a=paso(suttas[k - 1] if k else None, "prev", True),
             b=paso(suttas[k + 1] if k + 1 < len(suttas) else None, "sig", False),
             cap=titulo_cap, prop=prop, n=n, pali=e(s["pali"]), ncab=notas_cab,
             largo=' class="largo"' if len(s["pali"]) > 45 else "", glosa=glosa,
             num=HT["numeros"], chips="".join(chips), indice=indice,
             secs="".join(x for _, _, x in secs))
    otra = "en" if lengua == "es" else "es"
    otra_url = "/{0}saddaniti/s/{1}/".format("en/" if otra == "en" else "", url_id(n))
    html = HUB.PAGINA.format(
        lang=lengua, titulo=e("§{0} {1} · Saddanīti · {2}".format(n, s["pali"], HT["titulo_sitio"])),
        descripcion=e("§{0} {1} {2}".format(n, s["pali"], plano(s["tr"][0]["x"]))), raiz=raiz,
        v=cabecera.version_assets(), otra_lang=otra, otra_url=otra_url, otra_lang_may=otra.upper(),
        tema=e(cabecera.TEXTOS[lengua]["tema"]), volver_inicio=e(HT["volver_inicio"]),
        cuerpo=cuerpo, copyright=t["credito"], preg_ok='""', preg_entrar='""')
    if not hay_otra:                    # sin la otra lengua no hay adónde redirigir
        html, c1 = re.subn(r"try\{if\(paliLang\(\)===.*?catch\(e\)\{\}</script>", "</script>", html)
        html, c2 = re.subn(r'<a id="lang-btn".*?</a>\n', "", html)
        if (c1, c2) != (1, 1):
            raise Error("la plantilla de generar_hub.py ha cambiado")
    html = cambiar(html, "</head>", CSS + "</head>")
    return barra_comun(html, lengua, raiz, otra_url if hay_otra else None)


# ---------------------------------------------------------------- el índice

def pagina_indice(suttas):
    """El índice aprobado, sin tocar su texto: se le pone la barra común, el
    tema, y los enlaces a las páginas de los suttas ya traducidos."""
    html = open(os.path.join(FUENTE, "indice", "indice-suttamala.html"), encoding="utf-8").read()
    html = html.replace("https://gramaticas.buddha-dhamma.net/s/", "../../s/")
    # el aviso de documento privado del índice aprobado ya no vale: está publicado (2027-01-01)
    html = re.sub(r'<p class="aviso">Documento privado[^<]*</p>\n?', "", html)
    html = cambiar(html, "<h1>Saddanīti, Suttamālā: índice</h1>",
                   '<h1>Saddanīti, Suttamālā: índice</h1>\n<p class="sad-num" style="font-size:.95em;'
                   'color:var(--text2,#666)">{0}</p>'.format(T["es"]["numeracion"]))
    for n in suttas:
        html = cambiar(html, '<li id="s{0}"><span class="n">§{0}</span>'.format(n),
                       '<li id="s{0}"><a class="n" href="../s/{1}/">§{0}</a>'.format(n, url_id(n)))
    for c in CAPITULOS:
        if c["libro"] == "suttamala":
            html = cambiar(html, '<section class="cap" id="{0}"><h2>{0}. <span lang="pi">{1}</span></h2>'.format(
                c["num"], c["pali"]), '<section class="cap" id="{0}"><h2>{0}. <a href="{2}/" lang="pi">{1}</a>'
                '</h2>'.format(c["num"], c["pali"], c["slug"]))
    html = cambiar(html, "</head>", '<meta content="noindex, nofollow" name="robots"/>\n'
                   '<style>a.n{text-decoration:none}.div li,.cap,.div{scroll-margin-top:calc(var(--cabecera-h,0px) + 1rem)}</style></head>')
    html = cambiar(html, "<body>", """<body>
<script>try{var _d=localStorage.getItem('pali_dark');
if(_d==='1'||(_d===null&&matchMedia('(prefers-color-scheme: dark)').matches))
document.body.classList.add('dark')}catch(e){}</script>
<button id="dark-btn" type="button" onclick="document.body.classList.toggle('dark');try{localStorage.setItem('pali_dark',document.body.classList.contains('dark')?'1':'0')}catch(e){}">◐</button>
""")
    return barra_comun(html, "es", "../../", None, indice=True)


# ---------------------------------------------------------------- los libros

LIBRO_T = {
    "es": {"titulo": "Saddanīti", "autor": "de Aggavaṃsa (Bagan, 1154)",
           "intro": "Traducción al español de las dos partes gramaticales de Saddanīti: la "
                    "Padamālā (capítulos I–XIV) y la Suttamālā (capítulos XX–XXVIII). Los capítulos "
                    "se numeran como en los colofones de Aggavaṃsa.",
           "pada": "Padamālā", "sutta": "Suttamālā", "dhatu": "Dhātumālā",
           "pada_d": "La serie de las formas: los verbos y los paradigmas nominales.",
           "sutta_d": "La serie de los suttas: 1.347 suttas numerados, con su vutti y sus ejemplos, "
                      "y los capítulos finales sin numerar.",
           "dhatu_d": 'Capítulos XV–XIX, las raíces: no se traducen aquí. Véase '
                      '<a href="{0}recursos/raices/">Recursos · Raíces</a>.',
           "aprobado": "aprobado", "borrador": "borrador", "en": "EN: borrador", "solo_es": "sólo en español",
           "ver": "Abrir", "indice": "Índice de los suttas"},
    "en": {"titulo": "Saddanīti", "autor": "by Aggavaṃsa (Bagan, 1154)",
           "intro": "Translation of the two grammatical parts of Saddanīti: the Padamālā "
                    "(chapters I–XIV) and the Suttamālā (chapters XX–XXVIII). The chapters are "
                    "numbered as in Aggavaṃsa's colophons. The English is a draft that follows "
                    "the Spanish approved by IEBH.",
           "pada": "Padamālā", "sutta": "Suttamālā", "dhatu": "Dhātumālā",
           "pada_d": "The series of forms: the verbs and the nominal paradigms.",
           "sutta_d": "The series of suttas: 1,347 numbered suttas, with their vutti and examples, "
                      "and the unnumbered closing chapters.",
           "dhatu_d": 'Chapters XV–XIX, the roots: not translated here. See '
                      '<a href="{0}recursos/raices/">Resources · Roots</a>.',
           "aprobado": "approved", "borrador": "draft", "en": "draft", "solo_es": "Spanish only",
           "ver": "Open", "indice": "Index of the suttas (in Spanish)"},
}

LIBRO_CSS = """<style>
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 var(--serif)}
main.sad-libro{max-width:900px;margin:0 auto;padding:28px 22px 60px}
.sad-libro h1{font:700 2.4rem/1.1 var(--serif);margin:.2em 0 .1em}
.sad-libro .autor{font:400 1rem var(--sans);color:var(--text2);margin:0 0 1rem}
.sad-libro .intro{color:var(--text2);max-width:46em}
.obra-version{font:400 .9rem var(--sans);color:var(--text3);margin:-.6rem 0 1rem}.obra-version a{color:inherit}.obra-versiones{font:400 .95rem/1.5 var(--sans);color:var(--text2);padding-left:1.2em}
.sad-aviso{font:600 13px/1.45 var(--sans);color:var(--rakta);border:1px solid;border-radius:6px;padding:.5rem .8rem;margin:0 0 1rem}
.sad-libro h2{font:700 1.5rem var(--serif);margin:1.8rem 0 .2rem}
.sad-libro h2 a{color:var(--text);text-decoration:none}.sad-libro h2 a:hover{color:var(--accent)}
.sad-libro .desc{color:var(--text2);font:14px/1.5 var(--sans);margin:0 0 .6rem}
.sad-caps{list-style:none;margin:0;padding:0;border-top:1px solid var(--border)}
.sad-caps>li{border-bottom:1px solid var(--border)}
.sad-caps>li>a{display:grid;grid-template-columns:4.2em minmax(0,1fr) auto;gap:2px 12px;align-items:baseline;padding:.55rem .4rem;color:var(--text);text-decoration:none}
.sad-caps>li>a:hover{background:var(--accent-bg)}
.sad-caps .n{font:600 13px var(--sans);color:var(--text2)}
.sad-caps .p{font-size:1.1rem;overflow-wrap:anywhere}
.sad-caps .t{grid-column:2;font:13.5px var(--sans);color:var(--text2)}
.sad-caps .e{grid-row:1;grid-column:3;font:600 11px var(--sans);text-transform:uppercase;letter-spacing:.03em}
.sad-caps .e.ok{color:var(--marakata)}.sad-caps .e.b{color:var(--rakta)}
.sad-cuad{list-style:none;margin:0 0 .5rem 4.6em;padding:0 0 0 10px;border-left:2px solid var(--border);font:13.5px var(--sans)}
.sad-cuad a{color:var(--accent)}
.sad-libro .mas{font:14px var(--sans)}
.sad-libro .mas a{color:var(--accent)}
#dark-btn{display:none}
@media (max-width:600px){.sad-caps>li>a{grid-template-columns:3.4em minmax(0,1fr)}.sad-caps .e{grid-row:auto;grid-column:2}.sad-cuad{margin-left:3.8em}}
</style>"""


def pada_desc(lengua):
    """La descripción de la Padamālā, con lo que hay de ella en inglés (sigue a PADAMALA_EN)."""
    d = LIBRO_T[lengua]["pada_d"]
    if lengua == "es":
        return d
    caps = [c for c in CAPITULOS if c["libro"] == "padamala"]
    con = [c["num"] for c in caps if c["hay_en"]]
    if not con:
        return d + " For now it is available in Spanish; the English translation will follow."
    if len(con) == len(caps):
        return d + " The English is a draft that follows the Spanish approved by IEBH."
    return d + " The English of {0} {1} is a draft that follows the Spanish approved by IEBH; the other " \
               "chapters are for now available in Spanish, and their English will follow.".format(
                   "chapter" if len(con) == 1 else "chapters", rango_romanos(con))


def rango_romanos(nums):
    """["I", "II", "III", "V"] → «I–III and V»."""
    idx = sorted(ROMANOS.index(n) for n in nums)
    tramos, ini = [], idx[0]
    for a, b in zip(idx, idx[1:] + [None]):
        if b != a + 1:
            tramos += ([ROMANOS[ini]] if ini == a else [ROMANOS[ini], ROMANOS[a]] if a == ini + 1
                       else ["{0}–{1}".format(ROMANOS[ini], ROMANOS[a])])
            ini = b
    return tramos[0] if len(tramos) == 1 else ", ".join(tramos[:-1]) + " and " + tramos[-1]


def lista_caps(lengua, libro, raiz):
    L = LIBRO_T[lengua]
    out = []
    for c in CAPITULOS:
        if c["libro"] != libro:
            continue
        if lengua == "es":
            est = ('<span class="e ok">{0}</span>'.format(L["aprobado"]) if c["aprobado_es"]
                   else '<span class="e b">{0}</span>'.format(L["borrador"]))
            sub = c.get("es") or ""
        else:
            est = ('<span class="e b">{0}</span>'.format(L["en"]) if c["hay_en"]
                   else '<span class="e b">{0}</span>'.format(L["solo_es"]))
            sub = c.get("en") or ""
        cs = cuadros(c, lengua, raiz)
        out.append('<li><a href="{0}"><span class="n">{1}</span><span class="p" lang="pi">{2}</span>{3}'
                   '<span class="t">{4}</span></a>{5}</li>'.format(
                       url_cap(c, lengua, raiz), c["num"], c["pali"], est, sub,
                       '<ul class="sad-cuad">{0}</ul>'.format("".join(
                           '<li><a href="{0}">{1}</a> · {2}</li>'.format(u, r_, s_) for u, r_, s_ in cs))
                       if cs else ""))
    return '<ul class="sad-caps">{0}</ul>'.format("".join(out))


# El número de versión de la obra (IEBH, 2026-12-29): 1.0 es la obra completa; 1.1, 1.2…,
# correcciones o pasajes resueltos; 2.0, una revisión entera. Una versión nueva es una línea
# más aquí: la última manda en la portada, en las de los dos libros, en el pie de cada
# capítulo y en la lista pública de cambios.
VERSIONES = [
    ("1.0", "2027-01-01",
     "Primera versión publicada: la introducción, la Padamālā (capítulos I–XIV) y la "
     "Suttamālā (capítulos XX–XXVIII), con el índice de sus suttas.",
     "First published version: the introduction, the Padamālā (chapters I–XIV, in Spanish "
     "only for now) and the Suttamālā (chapters XX–XXVIII), with the index of its suttas."),
]


def version_padamala_en():
    """La 1.1: el inglés de la Padamālā, en borrador, con los capítulos que haya en PADAMALA_EN."""
    if not PADAMALA_EN:
        return None
    nums = sorted(PADAMALA_EN, key=ROMANOS.index)
    es = rango_romanos(nums).replace(" and ", " y ")
    uno = len(nums) == 1
    if len(nums) == 14:
        return ("1.1", FECHA_PADAMALA_EN,
                "La edición inglesa de la Padamālā, capítulos I–XIV, en borrador que sigue al "
                "español aprobado por el IEBH.",
                "The English edition of the Padamālā, chapters I–XIV, as a draft that follows the "
                "Spanish approved by IEBH.")
    return ("1.1", FECHA_PADAMALA_EN,
            "La edición inglesa de la Padamālā empieza a publicarse, en borrador: {0} {1}. Los demás "
            "capítulos se añadirán a medida que estén listos.".format("el capítulo" if uno else "los capítulos", es),
            "The English edition of the Padamālā begins to be published, as a draft: {0} {1}. The other "
            "chapters will be added as they are ready.".format("chapter" if uno else "chapters", rango_romanos(nums)))


if version_padamala_en():
    VERSIONES.append(version_padamala_en())
VERSIONES.append(
    ("1.2", "2027-01-01",
     "Correcciones de forma en el inglés de la Padamālā (capítulos III, IV, V, VI, VIII, X, XI, "
     "XIII y XIV); en pantallas estrechas, los nombres largos de los capítulos ya no desbordan la página, "
     "y en el teléfono la barra de las partes queda arriba al desplazarse.",
     "Corrections of form in the English of the Padamālā (chapters III, IV, V, VI, VIII, X, XI, "
     "XIII and XIV); on narrow screens, long chapter names no longer overflow the page, "
     "and on a phone the bar of the parts stays at the top when scrolling."))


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


def pagina_libro(lengua, libro):
    """/saddaniti/ (libro None), /saddaniti/padamala/ y, en inglés, también
    /en/saddaniti/suttamala/ (el índice aprobado de la Suttamālā sólo está en español)."""
    global CAPITULO
    CAPITULO = None
    L, t = LIBRO_T[lengua], T[lengua]
    prof = 1 + (1 if libro else 0) + (1 if lengua == "en" else 0)
    raiz = "../" * prof
    if libro is None:
        titulo = L["titulo"]
        pada = ('<h2><a href="padamala/" lang="pi">{0}</a></h2><p class="desc">{1}</p>{2}'.format(
            L["pada"], pada_desc(lengua), lista_caps(lengua, "padamala", raiz)) if publico("padamala") else
            '<h2 lang="pi">{0}</h2><p class="desc">{1} <span class="borrador">{2}</span></p>'.format(
                L["pada"], L["pada_d"], MENU_T[lengua]["prep"]))
        cuerpo = ('<h1>Saddanīti</h1><p class="autor">{autor}</p>{ver}<p class="intro">{intro}</p>{lintro}'
                  '{pada}'
                  '<h2><a href="suttamala/" lang="pi">{sutta}</a></h2><p class="desc">{sd}</p>{ls}'
                  '<p class="mas"><a href="{ri}saddaniti/suttamala/">{ind} →</a></p>'
                  '<h2 lang="pi">{dhatu}</h2><p class="desc">{dd}</p>{vers}').format(
            ver=version_linea(lengua, "#versiones"), vers=version_lista(lengua),
            autor=L["autor"], intro=L["intro"], pada=pada, sutta=L["sutta"], sd=L["sutta_d"],
            ls=lista_caps(lengua, "suttamala", raiz), ind=L["indice"], dhatu=L["dhatu"],
            dd=L["dhatu_d"].format(raiz), ri=raiz,
            lintro='<p class="mas"><a href="{0}">{1} →</a>{2}</p>'.format(
                       url_intro(lengua, raiz), MENU_T[lengua]["intro"],
                       "" if lengua == "es" else ' <span class="borrador">{0}</span>'.format(
                           MENU_T[lengua]["borr_intro_en"] if intro_en() else MENU_T[lengua]["borr_intro"]))
            if hay_intro() else "")
    else:
        nombre = L["pada"] if libro == "padamala" else L["sutta"]
        titulo = "{0} · Saddanīti".format(nombre)
        cuerpo = ('<p class="autor"><a href="../">Saddanīti</a></p><h1 lang="pi">{0}</h1>{4}'
                  '<p class="desc">{1}</p>{2}{3}').format(
            nombre, pada_desc(lengua) if libro == "padamala" else L["sutta_d"], lista_caps(lengua, libro, raiz),
            '<p class="mas"><a href="{0}saddaniti/suttamala/">{1} →</a></p>'.format(raiz, L["indice"])
            if libro == "suttamala" else "", version_linea(lengua, "../#versiones"))
    otra = "en" if lengua == "es" else "es"
    otra_url = "/{0}saddaniti/{1}".format("en/" if otra == "en" else "", libro + "/" if libro else "")
    lang_btn = boton_lengua(otra, otra_url)
    html = ('<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"/>'
            '<meta content="width=device-width, initial-scale=1" name="viewport"/>'
            '<meta content="noindex, nofollow" name="robots"/><title>{tit}</title>{css}</head>\n<body>\n'
            '<script>try{{var _d=localStorage.getItem(\'pali_dark\');'
            'if(_d===\'1\'||(_d===null&&matchMedia(\'(prefers-color-scheme: dark)\').matches))'
            'document.body.classList.add(\'dark\')}}catch(e){{}}</script>'
            '<button id="dark-btn" type="button" onclick="document.body.classList.toggle(\'dark\');'
            'try{{localStorage.setItem(\'pali_dark\',document.body.classList.contains(\'dark\')?\'1\':\'0\')}}'
            'catch(e){{}}">◐</button><span hidden>{lb}</span>\n'
            '<main class="sad-libro"><p class="sad-aviso">{aviso}</p>{cuerpo}</main>\n</body></html>\n').format(
        lang=lengua, tit=e(titulo), css=LIBRO_CSS, aviso=t["aviso"], cuerpo=cuerpo, lb=lang_btn)
    return barra_comun(html, lengua, raiz, otra_url, indice=True)


# ---------------------------------------------------------------- la introducción

INTRO = os.path.join(FUENTE, "00-introduccion-borrador.md")
INTRO_EN = os.path.join(FUENTE, "00-introduccion-borrador.en.md")


def md_inline(t, raiz, notas_vistas):
    """Lo de dentro de una línea: énfasis, enlaces y llamadas a nota."""
    enlaces = []

    def guardar(m):
        texto, url = (m.group(1), m.group(2)) if m.lastindex == 2 else (m.group(1), m.group(1))
        if url.startswith("/"):
            url = raiz + url[1:]
        enlaces.append('<a href="{0}">{1}</a>'.format(e(url), GC.enfasis(GC.escapar_html(texto))))
        return "\x00{0}\x00".format(len(enlaces) - 1)
    t = re.sub(r"\[([^\]^]+)\]\(([^)\s]+)\)", guardar, t)
    t = re.sub(r"<(https?://[^>\s]+)>", guardar, t)
    t = GC.enfasis(GC.escapar_html(GC.desescapar(t)))

    def nota(m):
        notas_vistas.append(m.group(1))
        return '<sup class="in-n"><a href="#n{0}" id="r{0}">{0}</a></sup>'.format(m.group(1))
    t = re.sub(r"\[\^(\d+)\]", nota, t)
    return re.sub(r"\x00(\d+)\x00", lambda m: enlaces[int(m.group(1))], t)


INTRO_T = {
    "es": {"borr": "Borrador: este texto aún no lo ha aprobado el IEBH.", "cont": "Contenido",
           "notas": "Notas", "titulo": "Introducción", "volver": "volver"},
    "en": {"borr": "Draft: the English is a draft translation of the Spanish, not yet reviewed by IEBH.",
           "cont": "Contents", "notas": "Notes", "titulo": "Introduction", "volver": "back"},
}


def intro_en():
    return hay_intro() and os.path.exists(INTRO_EN)


def url_intro(lengua, raiz):
    return "{0}{1}saddaniti/introduccion/".format(raiz, "en/" if lengua == "en" and intro_en() else "")


def pagina_introduccion(lengua="es"):
    """La introducción (otro trabajo; borrador sin aprobar) en /saddaniti/introduccion/
    y, si está su inglés, /en/saddaniti/introduccion/. Las marcas DUDA no salen;
    cada palabra del borrador llega a la página."""
    if not hay_intro() or (lengua == "en" and not intro_en()):
        return False
    raiz = "../../" if lengua == "es" else "../../../"
    it = INTRO_T[lengua]
    txt = re.sub(r"<!--.*?-->", "", open(INTRO if lengua == "es" else INTRO_EN, encoding="utf-8").read(),
                 flags=re.S)
    notas, lineas = {}, []
    for l in txt.split("\n"):
        m = RE_NOTA.match(l)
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
    vistas, out, indice, titulos = [], [], [], []
    # tabla de capítulos (sección 2): «XX. Sandhikappa» enlaza a su capítulo, en
    # pestaña nueva (IEBH, 2026-12-25); sólo los capítulos que se publican
    # (catalogo() ya deja fuera los libros con PUBLICAR apagado); en inglés, a
    # la página inglesa si existe y, si no, a la española
    caps = {c["num"]: c for c in catalogo()}

    def celda(c, k):
        h = md_inline(c, raiz, vistas)
        m = re.match(r"^([IVXL]+)\. ", c) if k == 0 else None
        cap = caps.get(m.group(1)) if m else None
        if not cap:
            return h
        en = "en/" if lengua == "en" and cap["hay_en"] else ""
        return '<a href="{0}{1}saddaniti/{2}/{3}/" target="_blank" rel="noopener">{4}</a>'.format(
            raiz, en, cap["libro"], cap["slug"], h)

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
                "".join("<tr>{0}</tr>".format("".join("<td>{0}</td>".format(celda(c, k))
                                                       for k, c in enumerate(f))) for f in filas[1:])))
        elif b[0].startswith("- "):
            items = []
            for l in b:
                if l.startswith("- "):
                    items.append(l[2:])
                else:
                    items[-1] += " " + l.strip()
            out.append("<ul>{0}</ul>".format("".join("<li>{0}</li>".format(md_inline(x, raiz, vistas))
                                                    for x in items)))
        else:
            out.append("<p>{0}</p>".format(md_inline(" ".join(x.strip() for x in b), raiz, vistas)))
    # la firma: las líneas cortas del final, sin punto, juntas y sin el espacio de párrafo
    k = len(out)
    while k and re.fullmatch(r"<p>[^<]{1,60}(?<!\.)</p>", out[k - 1]):
        k -= 1
    if len(out) - k >= 2:
        out[k:] = ['<div class="in-firma">{0}</div>'.format("".join(out[k:]))]
    if sorted(vistas, key=int) != sorted(notas, key=int):
        raise Error("introducción: llamadas {0}, notas {1}".format(vistas, sorted(notas)))
    pie = '<section class="in-notas"><h2>{1}</h2><ol>{0}</ol></section>'.format("".join(
        '<li id="n{0}" value="{0}">{1} <a href="#r{0}" aria-label="{2}">↩</a></li>'.format(
            k, md_inline(notas[k], raiz, []), it["volver"]) for k in sorted(notas, key=int)), it["notas"])
    cuerpo = ('<p class="sad-aviso">{aviso}</p>{borr}'
              '<p class="autor"><a href="../">Saddanīti</a></p>'
              '<h1>{t1}</h1><p class="in-sub">{t2}</p>'
              '<nav class="in-indice"><p>{cont}</p><ol>{ind}</ol></nav>{texto}{pie}').format(
        aviso=T[lengua]["aviso"],
        borr="" if lengua == "es" else '<p class="sad-aviso sad-aviso-b">{0}</p>'.format(it["borr"]),
        t1=e(titulos[-1]) if titulos else it["titulo"],
        t2=" · ".join(e(x) for x in titulos[:-1]), cont=it["cont"],
        ind="".join(indice), texto="".join(out), pie=pie)
    # el cotejo: cada palabra del borrador (sin las marcas) está en la página
    a = re.findall(r"\w+", plano(re.sub(r"\[([^\]^]+)\]\(([^)\s]+)\)", r"\1",
                                       re.sub(r"<(https?://[^>\s]+)>", r"\1", "\n".join(lineas + list(notas.values()))))
                                .replace("#", "").replace("|", " ").replace("---", " ")))
    pagina = re.sub(r'<nav class="in-indice">.*?</nav>|<p class="sad-aviso.*?</p>|<p class="autor">.*?</p>|'
                    r'<section class="in-notas"><h2>[^<]*</h2>|<sup class="in-n">.*?</sup>|'
                    r'<a href="#r\d+" aria-label="[^"]*">↩</a>', " ", cuerpo)
    b_ = re.findall(r"\w+", H.unescape(re.sub(r"<[^>]+>", " ", pagina)))
    a, b_ = [x.lower() for x in a], [x.lower() for x in b_]
    if sorted(a) != sorted(b_):
        from collections import Counter
        raise Error("introducción: el texto no llega entero: faltan {0}, sobran {1}".format(
            list((Counter(a) - Counter(b_)).items())[:8], list((Counter(b_) - Counter(a)).items())[:8]))
    otra = "en" if lengua == "es" else "es"
    otra_url = None
    if intro_en():
        otra_url = "/{0}saddaniti/introduccion/".format("en/" if otra == "en" else "")
    html = ('<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"/>'
            '<meta content="width=device-width, initial-scale=1" name="viewport"/>'
            '<meta content="noindex, nofollow" name="robots"/><title>{tit} · Saddanīti</title>'
            '{css}{css2}</head>\n<body>\n<script>try{{var _d=localStorage.getItem(\'pali_dark\');'
            'if(_d===\'1\'||(_d===null&&matchMedia(\'(prefers-color-scheme: dark)\').matches))'
            'document.body.classList.add(\'dark\')}}catch(e){{}}</script>'
            '<button id="dark-btn" type="button" onclick="document.body.classList.toggle(\'dark\');'
            'try{{localStorage.setItem(\'pali_dark\',document.body.classList.contains(\'dark\')?\'1\':\'0\')}}'
            'catch(e){{}}">◐</button>{lb}\n<main class="sad-libro sad-intro">{cuerpo}</main>\n</body></html>\n').format(
        css=LIBRO_CSS, css2=INTRO_CSS, cuerpo=cuerpo, lang=lengua, tit=it["titulo"],
        lb='<span hidden>{0}</span>'.format(boton_lengua(otra, otra_url)) if otra_url else "")
    escribir(os.path.join(SALIDA, "en" if lengua == "en" else "", "saddaniti", "introduccion", "index.html"),
             barra_comun(html, lengua, raiz, otra_url, indice=True))
    return True


INTRO_CSS = """<style>
.sad-intro h1{font-size:1.9rem}
.sad-intro .in-sub{font:600 13px var(--sans);letter-spacing:.04em;color:var(--text2);margin:0 0 1.2rem}
.sad-intro .autor a{color:var(--accent)}
.sad-intro h2{font:700 1.4rem var(--serif);margin:2rem 0 .5rem}
.sad-intro h3{font:700 1.1rem var(--serif);margin:1.4rem 0 .4rem}
.sad-intro p,.sad-intro li{max-width:46em}
.sad-intro a{color:var(--accent)}
.sad-intro .in-indice{border:1px solid var(--border);border-radius:8px;padding:.6rem 1rem;margin:1rem 0 1.5rem;font:14px/1.6 var(--sans);background:var(--bg2)}
.sad-intro .in-indice p{margin:0 0 .2rem;font-weight:600;color:var(--text2)}
.sad-intro .in-indice ol{margin:0;padding-left:0;list-style:none;columns:2}
.sad-intro .in-indice a{text-decoration:none}
.in-tabla{overflow-x:auto}.in-tabla table{border-collapse:collapse;font:14px/1.45 var(--sans);margin:.6rem 0 1rem}
.in-tabla th,.in-tabla td{border-bottom:1px solid var(--border);padding:.3rem .8rem .3rem 0;text-align:left;vertical-align:top}
.in-tabla th{font-weight:600;color:var(--text2)}
.sad-intro sup.in-n a{text-decoration:none;font:600 11px var(--sans)}
.sad-intro .in-firma{margin:1.6rem 0 0}.sad-intro .in-firma p{margin:0;line-height:1.5}
.sad-intro .in-firma p:first-child{font-weight:600}
.in-notas{margin-top:2.5rem;border-top:1px solid var(--border);font-size:.92em}
.in-notas li{margin:.3rem 0}
.sad-intro h2,.sad-intro h3,.in-notas li{scroll-margin-top:calc(var(--cabecera-h,56px) + 12px)}
@media (max-width:600px){.sad-intro .in-indice ol{columns:1}}
</style>"""


# ---------------------------------------------------------------- comprobar

def palabras(html):
    html = re.sub(r"<br/>|</p>|</div>|</span><div>|</t[hd]>", " ", html)
    return re.findall(r"\w+", H.unescape(re.sub(r"<[^>]+>", "", html)))


def cotejar(lengua, elems, notas, kacc):
    """Cada palabra del maestro está en la página, en su orden, sin notas de
    por medio; y cada nota se usa."""
    r = Render(lengua, elems, notas, True, kacc, "")
    usadas = set()
    for x in elems:
        r.usadas = []
        crudo, hecho = [], ""
        for grupo in ("pi", "tr"):
            for p in x[grupo]:
                if p["t"] == "v":
                    crudo.append(p["n"] + " " + " ".join(p["x"]) + " " + p["tr"])
                else:
                    crudo.append(p["x"])
        r.inline(x.get("notas_cab", ""))
        hecho = r.pali(x["pi"])
        hecho += (r.traduccion(x) if x["t"] == "s" else
                  r.trad(x["tr"]))
        if x["cierre"]:
            r.inline(x["cierre"][1])
        hecho = re.sub(r'<span class="fn-tip">.*?</span></span>', "", hecho)
        a, b = re.findall(r"\w+", plano(" ".join(crudo))), palabras(hecho)
        if a != b:
            d = next((j for j, (p, q) in enumerate(zip(a, b)) if p != q), min(len(a), len(b)))
            raise Error("§{0}: el texto no llega entero: …{1} / …{2}".format(
                x.get("n", "pasaje"), a[d:d + 8], b[d:d + 8]))
        usadas |= set(r.usadas)
    if usadas != set(notas):
        raise Error("notas sin llamada: {0}".format(sorted(set(notas) - usadas)))


# ---------------------------------------------------------------- Kaccāyana

def expandir(numeros):
    """«138-9», como lo da la concordancia, → ["138", "139"]."""
    out = []
    for x in numeros or []:
        m = re.match(r"^(\d+)-(\d+)$", x)
        if m:
            a, b = m.groups()
            b = a[:len(a) - len(b)] + b if len(b) < len(a) else b
            out += [str(k) for k in range(int(a), int(b) + 1)]
        else:
            out.append(x)
    return out


def rangos(ns, orden):
    """[72, 73, … 85] → [(72, 85)], según el orden del capítulo."""
    out = []
    for n in sorted(ns, key=orden.index):
        if out and orden.index(n) == orden.index(out[-1][1]) + 1:
            out[-1] = (out[-1][0], n)
        else:
            out.append((n, n))
    return out


def enlazar_desde_kaccayana(conc, suttas, de_smith):
    """Copias de /s/N/ y /en/s/N/ con los números de Saddanīti enlazados y, en
    un rótulo aparte que lo dice, los que sólo da Smith (IEBH, 2026-12-20)."""
    hechas = 0
    orden = list(suttas)
    for lengua, base in (("es", "s"), ("en", os.path.join("en", "s"))):
        raiz = "../../" if lengua == "es" else "../../../"

        def a(n, texto):
            return '<a href="{0}saddaniti/s/{1}/" style="color:var(--accent)">{2}</a>'.format(
                raiz, url_id(n), texto)
        for n, c in conc.items():
            sad = c.get("saddaniti_suttamala") or []
            extra = de_smith.get(n, [])
            origen = os.path.join(SITIO, base, n, "index.html")
            if not (extra or any(expandir([x])[0] in suttas for x in sad)) or not os.path.exists(origen):
                continue
            html = open(origen, encoding="utf-8").read()
            if "saddaniti/s/" in html:     # ya enlazada (generar_hub no la rehízo; en la vista previa, la publicada)
                hechas += 1
                continue
            if sad:
                ancla = "<li>Saddanīti {0}</li>".format(", ".join(sad))
                nuevo = "<li>Saddanīti {0}</li>".format(", ".join(
                    a(expandir([x])[0], x) if expandir([x])[0] in suttas else x for x in sad))
            else:
                m = re.search(r"<li>Rūpasiddhi [^<]*</li>", html) or \
                    re.search(r'<li class="hub-chip-k">[^<]*</li>', html)
                ancla = nuevo = m.group(0)
            if extra:
                nuevo += "<li>Saddanīti {0} ({1} Smith)</li>".format(
                    ", ".join(a(x, x) if x == y else a(x, x) + "–" + a(y, y)
                              for x, y in rangos(extra, orden)),
                    "según" if lengua == "es" else "according to")
            destino = os.path.join(SALIDA, base, n)
            if not SITIO_MODO:
                os.unlink(destino)                    # el enlace simbólico, no su destino
            escribir(os.path.join(destino, "index.html"), cambiar(html, ancla, nuevo))
            hechas += 1
    return hechas


JS_SAD = """    /* «sad 72»: la página de ese sutta de Saddanīti; si aún no está
       traducido, su línea del índice de la Suttamālā. */
    var ms = crudo.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '')
      .match(/^sad(?:d(?:aniti)?)?\\.?\\s*§?\\s*0*(\\d+)\\s*([a-z]?)$/i);
    if (ms) {
      var ns = ms[1] + ms[2].toUpperCase();
      if (SADDANITI.suttas.indexOf(ns) >= 0) {
        abrir(false);
        location.href = BASE + (SADDANITI.en && idioma() === 'en' ? 'en/' : '') +
          'saddaniti/s/' + ns.toLowerCase() + '/';
      } else if (!ms[2] && +ns >= 1 && +ns <= SADDANITI.ultimo) {
        abrir(false);
        location.href = BASE + 'saddaniti/suttamala/#s' + ns;
      } else avisar(form, t('no_publicado').replace('{n}', ns));
      return;
    }
"""


def cabecera_js(suttas, hay_en):
    """Copia de cabecera.js que entiende «sad 72» (IEBH, 2026-12-20). Un número
    solo sigue siendo de Kaccāyana. En la vista previa es una copia; en el sitio,
    site/assets/cabecera.js es fuente: lo cambia una sola vez el lanzamiento
    (--sitio --cabecera-js), y después sólo se comprueba."""
    ruta = os.path.join(SITIO, "assets", "cabecera.js")
    js = open(ruta, encoding="utf-8").read()
    if SITIO_MODO:
        datos = "  var SADDANITI = {0};\n".format(json.dumps({"suttas": list(suttas), "ultimo": 0, "en": hay_en}))
        if "var SADDANITI = " in js:
            if "--cabecera-js" not in sys.argv:
                viejo = re.search(r'"suttas": (\[[^\]]*\])', js).group(1)
                if json.loads(viejo) != list(suttas):
                    raise Error("la lista de suttas de site/assets/cabecera.js no es la publicada: "
                                "rehacerla con --sitio --cabecera-js")
            return
        if "--cabecera-js" not in sys.argv:
            raise Error("site/assets/cabecera.js no entiende «sad N»: correr con --sitio --cabecera-js")
        del datos
    ind = open(os.path.join(FUENTE, "indice", "indice-suttamala.html"), encoding="utf-8").read()
    ultimo = max(int(n) for n in re.findall(r'<li id="s(\d+)"', ind))
    js = cambiar(js, "  function ir(form) {\n", "  var SADDANITI = {0};\n\n  function ir(form) {{\n".format(
        json.dumps({"suttas": list(suttas), "ultimo": ultimo, "en": hay_en})))
    ancla = "    if (!/^\\d+$/.test(v)) {\n"
    js = cambiar(js, ancla, JS_SAD + ancla)
    if SITIO_MODO:
        with open(ruta, "w", encoding="utf-8") as f:   # fuente, no salida: sólo en el lanzamiento
            f.write(js)
        print("site/assets/cabecera.js: ya entiende «sad N»")
        return
    destino = os.path.join(SALIDA, "assets", "cabecera.js")
    os.unlink(destino)                                # el enlace simbólico, no su destino
    escribir(destino, js)


def preparar_salida():
    if os.path.lexists(SALIDA):
        shutil.rmtree(SALIDA)                         # no sigue los enlaces simbólicos
    for d in (SALIDA, os.path.join(SALIDA, "s"), os.path.join(SALIDA, "en", "s"),
              os.path.join(SALIDA, "assets")):
        os.makedirs(d)
    for sub in ("", "assets", "en", "s", os.path.join("en", "s")):
        for f in sorted(os.listdir(os.path.join(SITIO, sub))):
            dest = os.path.join(SALIDA, sub, f)
            if not os.path.lexists(dest) and f != "saddaniti":   # lo publicado se rehace aquí
                os.symlink(os.path.join(SITIO, sub, f), dest)


def con_barra(html, raiz, seccion="saddaniti"):
    """Barra común para las tablas del sandhi, que omiten </head>, <body> y
    </body> (son opcionales en HTML) y cambian el tema con su botón #theme."""
    if "</head>" not in html:
        m = re.search(r"<body\b|<(?:header|nav|main|div|h1)\b", html)
        html = html[:m.start()] + "</head>\n" + ("" if m.group(0) == "<body" else "<body>\n") + html[m.start():]
    if "</body>" not in html:
        html = html.replace("</html>", "</body>\n</html>") if "</html>" in html else html + "\n</body>\n"
    return barra_comun(html, "es", raiz, None, tema="atributo", ctl_tema="#theme",
                       seccion=seccion)


PASO2 = os.path.join(PRIVADO, "sandhi-pagina", "paso2", "salida")


def pagina_sandhi_completa():
    """La página completa del sandhi (paso 2, otro trabajo: docs/privado/sandhi-pagina/)
    y la tabla breve, en /recursos/sandhi/ de la vista previa. El resto de
    /recursos/ sigue enlazado a site/."""
    origen = os.path.join(PASO2, "recursos", "sandhi")
    if not os.path.isdir(origen):
        return False
    rec = os.path.join(SALIDA, "recursos")
    os.unlink(rec)                                    # el enlace simbólico, no su destino
    os.makedirs(rec)
    for f in os.listdir(os.path.join(SITIO, "recursos")):
        if f != "sandhi":
            os.symlink(os.path.join(SITIO, "recursos", f), os.path.join(rec, f))
    privada = "file://" + os.path.join(SALIDA, "saddaniti", "suttamala", CAPITULO["slug"], "index.html")
    for d, _, fs in os.walk(origen):
        for f in fs:
            o = os.path.join(d, f)
            dest = os.path.join(rec, "sandhi", os.path.relpath(o, origen))
            if not f.endswith(".html"):
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copy(o, dest)
                continue
            html = open(o, encoding="utf-8").read()
            prof = os.path.relpath(o, origen).count(os.sep) + 2
            html = html.replace(privada, "../" * prof + "saddaniti/suttamala/{0}/".format(CAPITULO["slug"]))
            if 'class="cab"' not in html:
                html = con_barra(html, "../" * prof, "recursos")
            escribir(dest, html)
    # la tabla breve y su PDF, de su fuente (la copia de paso2 puede ser anterior)
    breve = os.path.join(FUENTE, "sandhi", "tabla-breve-sandhi-sitio.html")
    if os.path.exists(breve):
        html = open(breve, encoding="utf-8").read().replace(
            "https://gramaticas.buddha-dhamma.net/", "/")
        escribir(os.path.join(rec, "sandhi", "tabla-breve", "index.html"),
                 con_barra(html, "../../../", "recursos"))
        pdf = breve.replace(".html", "-pdf.pdf")
        if os.path.exists(pdf):
            shutil.copy(pdf, os.path.join(rec, "sandhi", "tabla-breve-sandhi.pdf"))
    return True


def tabla_sandhi():
    """La tabla general del sandhi (la hace otro trabajo, en docs/privado/saddaniti/
    sandhi/) en la dirección que tendría: compañera del capítulo (IEBH, 2026-12-23).
    Sólo se copia, con los enlaces al sitio vueltos relativos para la vista previa."""
    origen = TABLA
    if not hay_tabla():
        return False
    html = open(origen, encoding="utf-8").read()
    if SITIO_MODO and "file://" in html:
        raise Error("la tabla general enlaza a la vista previa: rehacerla con PUB = True en tabla_web.py")
    html = html.replace(
        "https://gramaticas.buddha-dhamma.net/", "/")
    html = con_barra(html, "../../../../")
    escribir(os.path.join(SALIDA, "saddaniti", "suttamala", CAPITULO["slug"], "tabla",
                          "index.html"), html)
    pdf = origen.replace(".html", "-pdf.pdf")
    if os.path.exists(pdf):
        shutil.copy(pdf, os.path.join(SALIDA, "saddaniti", "suttamala", CAPITULO["slug"],
                                      "tabla", "tabla-general-sandhi.pdf"))
    return True


def main():
    global CAPITULO, CAPITULOS
    if SITIO_MODO:
        if ("saddaniti", "saddaniti/") not in cabecera.NAV:
            raise Error("cabecera.py no tiene aún «Saddanīti» en la barra: es el lanzamiento "
                        "(docs/privado/saddaniti/lanzamiento/lanzar.py)")
    else:
        if ("saddaniti", "saddaniti/") not in cabecera.NAV:    # ya está en la barra desde el 1-1-2027
            cabecera.NAV = (cabecera.NAV[0], ("saddaniti", "saddaniti/")) + cabecera.NAV[1:]
        for l in ("es", "en"):
            cabecera.TEXTOS[l]["saddaniti"] = "Saddanīti"
    datos = json.load(open(os.path.join(RAIZ, "comun", "concordancia.json"), encoding="utf-8"))
    conc = {str(s["kaccayana"]): s for c in datos["capitulos"].values() for s in c["suttas"]}
    kacc = {n: s["pali"] for n, s in conc.items()
            if os.path.exists(os.path.join(SITIO, "s", n, "index.html"))}
    CAPITULOS = catalogo()

    # leer y cotejar todo antes de escribir nada
    leidos = []
    for c in CAPITULOS:
        CAPITULO = c
        rutas = {"es": os.path.join(FUENTE, c["maestro"] + ".md"),
                 "en": os.path.join(FUENTE, c["maestro"] + ".en.md")}
        lenguas = {l: leer(p)[:3] for l, p in rutas.items()
                   if os.path.exists(p) and (l == "es" or c["hay_en"])}
        ids = {l: [x.get("n") for x in d[0]] for l, d in lenguas.items()}
        if len(ids) == 2 and [x for x in ids["es"] if x] != [x for x in ids["en"] if x]:
            raise Error("{0}: las dos ediciones no tienen los mismos suttas".format(c["num"]))
        for l, (elems, notas, _) in lenguas.items():
            try:
                cotejar(l, elems, notas, kacc)
            except Error as err:
                raise Error("{0} ({1}): {2}".format(c["num"], l, err))
            for x in elems:
                if x["t"] == "s":
                    TODOS[x["n"]] = len(lenguas) == 2
        leidos.append((c, lenguas))

    if SITIO_MODO:
        for d in (os.path.join(SALIDA, "saddaniti"), os.path.join(SALIDA, "en", "saddaniti")):
            if os.path.isdir(d):
                shutil.rmtree(d)                      # todo lo de Saddanīti se rehace entero
    else:
        preparar_salida()
    todos_es = {}
    for c, lenguas in leidos:
        CAPITULO = c
        hay_otra = len(lenguas) == 2
        for l, (elems, notas, dudas) in lenguas.items():
            base = os.path.join(SALIDA, "en" if l == "en" else "", "saddaniti")
            html, r = capitulo(l, elems, notas, kacc, hay_otra)
            escribir(os.path.join(base, c["libro"], c["slug"], "index.html"), html)
            suttas = [x["n"] for x in elems if x["t"] == "s"]
            for k, n in enumerate(suttas):
                escribir(os.path.join(base, "s", url_id(n), "index.html"),
                         pagina_sutta(l, elems, notas, kacc, hay_otra, k, r.citas))
            print("{0} {1} {2}: {3} suttas, {4} pasajes, {5} notas, {6} DUDA{7}".format(
                c["libro"][:5], c["num"], l, len(suttas), sum(x["t"] == "p" for x in elems), len(notas),
                dudas, "" if not borrador(l, c) else " · borrador"))
            if r.sin_enlace:
                print("   Kaccāyana, sin página todavía: §" + ", §".join(sorted(r.sin_enlace, key=int)))
            if l == "es":
                todos_es.update({x["n"]: x for x in elems if x["t"] == "s"})
    CAPITULO = None
    escribir(os.path.join(SALIDA, "saddaniti", "suttamala", "index.html"), pagina_indice(todos_es))
    for l in ("es", "en"):
        pre = os.path.join(SALIDA, "en" if l == "en" else "", "saddaniti")
        escribir(os.path.join(pre, "index.html"), pagina_libro(l, None))
        if publico("padamala"):
            escribir(os.path.join(pre, "padamala", "index.html"), pagina_libro(l, "padamala"))
    escribir(os.path.join(SALIDA, "en", "saddaniti", "suttamala", "index.html"), pagina_libro("en", "suttamala"))
    print("introducción: " + ("hecha" if pagina_introduccion() else "no sale") +
          ("; en inglés también, en borrador" if pagina_introduccion("en") else ""))
    cabecera_js(todos_es, True)
    CAPITULO = next(c for c in CAPITULOS if c["slug"] == "sandhi")
    print("tabla del sandhi: " + ("copiada" if tabla_sandhi() else "no sale"))
    if not SITIO_MODO:
        print("página completa del sandhi y tabla breve: " +
              ("copiadas" if pagina_sandhi_completa() else "NO ESTÁN"))
    CAPITULO = None
    # la concordancia del borrador frente a la del sitio
    faltan = {}
    for n, s in todos_es.items():
        for k, cf in kacc_de(s):
            if not cf and k in conc and n not in expandir(conc[k].get("saddaniti_suttamala")):
                faltan.setdefault(k, []).append(n)
    print("{0} páginas de Kaccāyana con enlace de vuelta; {1} con números que sólo da Smith".format(
        enlazar_desde_kaccayana(conc, todos_es, faltan), len(faltan)))
    print("→ " + os.path.relpath(SALIDA, RAIZ))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Error as err:
        sys.exit("generar_saddaniti: " + str(err))
