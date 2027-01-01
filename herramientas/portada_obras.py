# -*- coding: utf-8 -*-
"""
Las obras en la portada (rediseño aprobado por el IEBH, 2027-01-01): la misma
caja para las tres, en el orden Kaccāyana, Rūpasiddhi, Saddanīti, con enlaces
a sus capítulos, y las previstas en una línea. Lo llama generar_indices.py.

El texto está aquí, en OBRAS_HTML; los capítulos, los § y las versiones salen
de los generadores de cada obra y de sus páginas ya escritas.
"""
import os
import re

import generar_rupasiddhi as GR
import generar_saddaniti as GS

SITIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
OBRAS_HTML = """<section class="ini-sec" aria-labelledby="t-obras">
<div class="ini-sec-cab"><h2 id="t-obras"><span class="i-es">Obras</span><span class="i-en">Works</span></h2></div>
<article class="ini-obra">
<div class="ini-obra-cab"><h3><a href="kaccayana/">Kacc<span class="dia">ā</span>yana-By<span class="dia">ā</span>kara<span class="dia">ṇ</span>a<span class="dia">ṃ</span></a></h3><span class="ini-estado"><span class="i-es">@KN@ de @KT@ capítulos · @KR@</span><span class="i-en">@KN@ of @KT@ chapters · @KR@</span></span></div>
<p class="ini-obra-d"><span class="i-es">Gramática de Kaccāyana. La más antigua de las gramáticas pāḷi. Edición base: Bhikkhu Nandisena.</span><span class="i-en">Kaccāyana's grammar, the oldest of the Pāḷi grammars. Base edition: Bhikkhu Nandisena.</span></p>
<ul class="ini-caps n8">@KACC@</ul>
</article>
<article class="ini-obra">
<div class="ini-obra-cab"><h3><a href="rupasiddhi/">Padar<span class="dia">ū</span>pasiddhi <span class="i-es">y su</span><span class="i-en">and its</span> <span class="dia">Ṭī</span>k<span class="dia">ā</span></a></h3><span class="ini-estado"><span class="i-es">@RN@ capítulos · @RR@ · versión @RV@</span><span class="i-en">@RN@ chapters · @RR@ · version @RV@</span></span></div>
<p class="ini-obra-d"><span class="i-es">De Buddhappiya (siglos XII–XIII). Reordena por temas el material de Kaccāyana y forma cada palabra paso a paso. La Ṭīkā, del mismo autor, explica lo que el texto deja implícito. <a href="rupasiddhi/introduccion/">Introducción →</a></span><span class="i-en">By Buddhappiya (12th–13th century). It rearranges Kaccāyana's material by topic and forms each word step by step. The Ṭīkā, by the same author, explains what the text leaves implicit. <a href="en/rupasiddhi/introduccion/">Introduction →</a></span></p>
<ul class="ini-caps n7">@RUP@</ul>
</article>
<article class="ini-obra">
<div class="ini-obra-cab"><h3><a href="saddaniti/">Saddan<span class="dia">ī</span>ti</a></h3><span class="ini-estado"><span class="i-es">@SN@ capítulos · versión @SV@</span><span class="i-en">@SN@ chapters · version @SV@ <span class="borrador">draft</span></span></span></div>
<p class="ini-obra-d"><span class="i-es">De Aggavaṃsa (siglo XII). La gramática pāḷi más extensa. Traducción de sus dos partes gramaticales, con ayuda del nissaya de Sayadaw U Budh. <a href="saddaniti/introduccion/">Introducción →</a></span><span class="i-en">By Aggavaṃsa (12th century). The most extensive of the Pāḷi grammars. Translation of its two grammatical parts, with the help of Sayadaw U Budh's nissaya. <a href="en/saddaniti/introduccion/">Introduction →</a></span></p>
<h4 class="ini-libro"><a href="saddaniti/padamala/">Padamālā</a> <span><span class="i-es">la serie de las formas</span><span class="i-en">the series of forms</span></span></h4>
<ul class="ini-caps n1"><li><a class="ini-cap ancha" href="saddaniti/padamala/"><span class="ini-cap-n">I–XIV</span><span class="ini-cap-t"><span class="i-es">Los verbos y los paradigmas nominales</span><span class="i-en">The verbs and the nominal paradigms</span></span><span class="ini-cap-r"><span class="i-es">@PN@ capítulos</span><span class="i-en">@PN@ chapters</span></span></a></li></ul>
<h4 class="ini-libro"><a href="saddaniti/suttamala/">Suttamālā</a> <span><span class="i-es">los aforismos, @SR@</span><span class="i-en">the aphorisms, @SR@</span></span></h4>
<ul class="ini-caps n9">@SAD@</ul>
</article>
<p class="ini-previstas"><span class="i-es"><b>Previstas:</b> Nyāsa, atribuido a Vimalabuddhi, el comentario clásico de Kaccāyana; y Nirutti-dīpanī, de Ledi Sayadaw.</span><span class="i-en"><b>Planned:</b> Nyāsa, attributed to Vimalabuddhi, the classical commentary on Kaccāyana; and Nirutti-dīpanī, by Ledi Sayadaw.</span></p>
</section>
"""


def celda(href, n, nombre, rango):
    return ('<li><a class="ini-cap" href="{0}"><span class="ini-cap-n">{1}</span>'
            '<span class="ini-cap-t">{2}</span><span class="ini-cap-r">{3}</span></a></li>\n').format(
                href, n, nombre, rango)


def rango_de(slug):
    """Los § de un capítulo de la Suttamālā, de las anclas de su página; None si no tiene."""
    html = open(os.path.join(SITIO, "saddaniti", "suttamala", slug, "index.html"), encoding="utf-8").read()
    ns = sorted({int(n) for n in re.findall(r'\bid="s(\d+)"', html)})
    return (ns[0], ns[-1]) if ns else None


def corto(pali):
    """«Kārakavibhāga» → «Kāraka»: el nombre que cabe en la casilla."""
    especiales = {"Vācogadhapadavibhatti": "Catupada", "Pāḷinayādisaṅgaha": "Pāḷinaya"}
    return especiales.get(pali) or re.sub(r"(kappa|vibhāga)$", "", pali)


def seccion(bi, kacc, n_pub, n_kacc, rango_kacc):
    caps = GS.catalogo()
    pada = [c for c in caps if c["libro"] == "padamala"]
    sutta = [c for c in caps if c["libro"] == "suttamala"]
    filas, todos = "", []
    for c in sutta:
        r = rango_de(c["slug"])
        todos += r or []
        filas += celda("saddaniti/suttamala/{0}/".format(c["slug"]), c["num"], corto(c["pali"]),
                       "§{0}–§{1}".format(*r) if r else bi("sin §", "no §"))
    rupa = ""
    for c in GR.CAP.values():
        rupa += celda("rupasiddhi/{0}/".format(c["slug"]), c["num"], c["corto"], c["rango"]).strip().replace(
            "<li>", '<li><div class="ini-cap-doble">').replace("</li>", "") + (
            '<a class="ini-tika" href="rupasiddhi/tika/{0}/" aria-label="Ṭīkā: {1}">Ṭīkā</a></div></li>\n'.format(
                c["slug"], c["corto"]))
    rr = [x for c in GR.CAP.values() for x in re.findall(r"\d+", c["rango"])]
    html = OBRAS_HTML
    for clave, valor in (
            ("@KACC@", kacc), ("@RUP@", rupa), ("@SAD@", filas),
            ("@KN@", n_pub), ("@KT@", n_kacc), ("@KR@", rango_kacc),
            ("@RN@", len(GR.CAP)), ("@RR@", "§{0}–§{1}".format(rr[0], rr[-1])), ("@RV@", GR.VERSIONES[-1][0]),
            ("@SN@", len(caps)), ("@SR@", "§{0}–§{1}".format(min(todos), max(todos))),
            ("@SV@", GS.VERSIONES[-1][0]), ("@PN@", len(pada))):
        if clave not in html:
            raise SystemExit("portada_obras: falta " + clave)
        html = html.replace(clave, str(valor))
    return html
