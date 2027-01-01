#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cómo se presentan las páginas en los buscadores y al compartir un enlace.

Lo usa generar_seo.py, la última pasada de generar_todo.py: por la ruta de cada
página da su <title>, su descripción o las dos cosas. Lo que no está aquí
conserva lo que escribió su generador (los recursos, los índices, las páginas
de sutta de Kaccāyana).

Los nombres de las obras van una vez sin diacríticos, entre paréntesis, porque
mucha gente los busca así. La traducción se acredita a Bhikkhu Nandisena (IEBH)
(CLAUDE.md, «La atribución pública»). El inglés de Saddanīti es un borrador, y
se dice: BORRADOR_EN se cambia cuando el IEBH lo apruebe.
"""
import html
import re

BORRADOR_EN = {"saddaniti"}

TRAD = {"es": "Traducción: Bhikkhu Nandisena (IEBH).",
        "en": "Translation: Bhikkhu Nandisena (IEBH)."}
BORR = " Draft, not yet reviewed."

# clave: (nombre en el título, cómo se dice en la descripción)
OBRAS = {
    "kaccayana": {
        "es": ("Kaccāyana", "de Kaccāyana (Kaccayana), la más antigua de las gramáticas pāḷi (pali)"),
        "en": ("Kaccāyana", "of Kaccāyana (Kaccayana), the oldest of the Pāḷi (Pali) grammars")},
    "rupasiddhi": {
        "es": ("Padarūpasiddhi", "de Padarūpasiddhi (Rupasiddhi), la gramática pāḷi (pali) de Buddhappiya"),
        "en": ("Padarūpasiddhi", "of Padarūpasiddhi (Rupasiddhi), Buddhappiya's Pāḷi (Pali) grammar")},
    "tika": {
        "es": ("Padarūpasiddhiṭīkā", "de Padarūpasiddhiṭīkā (Rupasiddhi-tika), la Ṭīkā de Buddhappiya a su gramática pāḷi (pali)"),
        "en": ("Padarūpasiddhiṭīkā", "of Padarūpasiddhiṭīkā (Rupasiddhi-tika), Buddhappiya's Ṭīkā on his Pāḷi (Pali) grammar")},
    "padamala": {
        "es": ("Saddanīti", "de la Padamālā, primera parte de Saddanīti (Saddaniti), la gramática pāḷi (pali) de Aggavaṃsa"),
        "en": ("Saddanīti", "of the Padamālā, the first part of Saddanīti (Saddaniti), Aggavaṃsa's Pāḷi (Pali) grammar")},
    "suttamala": {
        "es": ("Saddanīti", "de la Suttamālā, los aforismos de Saddanīti (Saddaniti), la gramática pāḷi (pali) de Aggavaṃsa"),
        "en": ("Saddanīti", "of the Suttamālā, the aphorisms of Saddanīti (Saddaniti), Aggavaṃsa's Pāḷi (Pali) grammar")},
}

# Las páginas principales de cada obra, una por una.
FIJAS = {
    "/rupasiddhi/": (
        "Padarūpasiddhi de Buddhappiya y su Ṭīkā: traducción al español y al inglés",
        "Padarūpasiddhi (Rupasiddhi), la gramática pāḷi (pali) de Buddhappiya, y su Ṭīkā, en sus siete "
        "capítulos: texto pāḷi con traducción al español. " + TRAD["es"]),
    "/en/rupasiddhi/": (
        "Padarūpasiddhi of Buddhappiya and its Ṭīkā: English and Spanish translation",
        "Padarūpasiddhi (Rupasiddhi), Buddhappiya's Pāḷi (Pali) grammar, and its Ṭīkā, in their seven "
        "chapters: Pāḷi text with English translation. " + TRAD["en"]),
    "/rupasiddhi/introduccion/": (
        "Introducción a Padarūpasiddhi y su Ṭīkā",
        "La obra y su autor, Buddhappiya, el texto pāḷi, las fuentes y cómo leer la traducción de "
        "Padarūpasiddhi (Rupasiddhi) y de su Ṭīkā."),
    "/en/rupasiddhi/introduccion/": (
        "Introduction to Padarūpasiddhi and its Ṭīkā",
        "The work and its author, Buddhappiya, the Pāḷi text, the sources, and how to read the translation "
        "of Padarūpasiddhi (Rupasiddhi) and its Ṭīkā."),
    "/saddaniti/": (
        "Saddanīti de Aggavaṃsa: traducción al español y al inglés",
        "Saddanīti (Saddaniti), la gramática pāḷi (pali) de Aggavaṃsa (Bagan, 1154): Padamālā y Suttamālā, "
        "texto pāḷi con traducción al español. " + TRAD["es"]),
    "/en/saddaniti/": (
        "Saddanīti of Aggavaṃsa: English and Spanish translation",
        "Saddanīti (Saddaniti), Aggavaṃsa's Pāḷi (Pali) grammar (Bagan, 1154): Padamālā and Suttamālā, "
        "Pāḷi text with English translation. " + TRAD["en"] + BORR),
    "/saddaniti/introduccion/": (
        "Introducción a Saddanīti de Aggavaṃsa",
        "La obra y su autor, Aggavaṃsa, el texto pāḷi, las fuentes y cómo leer la traducción de "
        "Saddanīti (Saddaniti)."),
    "/en/saddaniti/introduccion/": (
        "Introduction to Saddanīti of Aggavaṃsa",
        "The work and its author, Aggavaṃsa, the Pāḷi text, the sources, and how to read the translation "
        "of Saddanīti (Saddaniti). English draft, not yet reviewed."),
    "/saddaniti/padamala/": (
        "Padamālā de Saddanīti: traducción al español",
        "Los catorce capítulos de la Padamālā, sobre los verbos y los paradigmas nominales, primera parte de "
        "Saddanīti (Saddaniti), la gramática pāḷi (pali) de Aggavaṃsa. " + TRAD["es"]),
    "/en/saddaniti/padamala/": (
        "Padamālā of Saddanīti: English translation (draft)",
        "The fourteen chapters of the Padamālā, on the verbs and the nominal paradigms, the first part of "
        "Saddanīti (Saddaniti), Aggavaṃsa's Pāḷi (Pali) grammar. " + TRAD["en"] + BORR),
    "/saddaniti/suttamala/": (
        "Suttamālā de Saddanīti: traducción al español",
        "Índice de la Suttamālā: los 1.347 aforismos de Saddanīti (Saddaniti), la gramática pāḷi (pali) de "
        "Aggavaṃsa, y sus dos capítulos finales. " + TRAD["es"]),
    "/en/saddaniti/suttamala/": (
        "Suttamālā of Saddanīti: English translation (draft)",
        "Index of the Suttamālā: the 1,347 aphorisms of Saddanīti (Saddaniti), Aggavaṃsa's Pāḷi (Pali) "
        "grammar, and its two closing chapters. " + TRAD["en"] + BORR),
    "/saddaniti/suttamala/sandhi/tabla/": (
        "Tabla general del sandhi pāḷi, según Saddanīti",
        "Las reglas del sandhi pāḷi (pali) en una tabla, según la Suttamālā de Saddanīti (Saddaniti) de Aggavaṃsa."),
}

CAP = re.compile(r"^/(en/)?(?:(kaccayana)|(rupasiddhi)(/tika)?|saddaniti/(padamala|suttamala))/[a-z]+/$")
SUT = re.compile(r"^/(en/)?saddaniti/s/")


def _texto(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()


def _capitulo(ruta, s, m):
    l = "en" if m.group(1) else "es"
    obra = m.group(2) or ("tika" if m.group(4) else m.group(3)) or m.group(5)
    h = re.search(r'<div class="hdr-chapter">(.*?)</div>', s, re.S)
    if not h:
        raise ValueError("presentacion: {0} no tiene título de capítulo".format(ruta))
    pali, _, glosa = _texto(h.group(1)).partition(" · ")
    # «6-Ākhyāta-Kappa · 6-Capítulo del verbo» (Kaccāyana)
    pali = re.sub(r"^(\d+)-", r"\1. ", pali)
    glosa = re.sub(r"^\d+-", "", glosa)
    if re.search("sadd?an[iī]ti", glosa, re.I):      # el I de la Padamālā: es el título del tratado
        glosa = ""
    borr = l == "en" and obra in ("padamala", "suttamala") and "saddaniti" in BORRADOR_EN
    nombre, frase = OBRAS[obra][l]
    titulo = "{0} {1} · {2}".format(nombre, pali, {"es": "traducción al español",
                                                    "en": "English translation"}[l])
    sin_num = re.sub(r"^[\dIVX]+\. ", "", pali)
    desc = "{0}{1}: {2} {3}, {4}. {5}".format(
        sin_num, " ({0})".format(glosa) if glosa else "",
        "capítulo" if l == "es" else "chapter", frase,
        "con el texto pāḷi" if l == "es" else "with the Pāḷi text", TRAD[l])
    return titulo + (" (draft)" if borr else ""), desc + (BORR if borr else "")


def presentar(ruta, s):
    """(título, descripción) de la página; None en lo que no cambia."""
    if ruta in FIJAS:
        return FIJAS[ruta]
    m = CAP.match(ruta)
    if m:
        return _capitulo(ruta, s, m)
    m = SUT.match(ruta)
    if m:
        d = re.search(r'<meta content="([^"]*)" name="description"/?>|<meta name="description" content="([^"]*)"/?>', s)
        if not d:
            raise ValueError("presentacion: {0} no tiene descripción".format(ruta))
        d = html.unescape(d.group(1) or d.group(2))
        cola = (" Saddanīti of Aggavaṃsa, English translation" + (" (draft)." if "saddaniti" in BORRADOR_EN else ".")
                if m.group(1) else " Saddanīti de Aggavaṃsa, traducción al español.")
        return None, d if d.endswith(cola) else d + cola
    return None, None
