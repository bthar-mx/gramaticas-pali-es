#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera la página del solucionador de sandhis (etapa 4 del porte a JS).

    python3 herramientas/generar_solucionador.py

Junta tres cosas:

  nuestro/js/*.js                    EL MOTOR — la única copia que se edita;
                                     probado idéntico al Python por los
                                     arneses de las etapas 1-3
  recursos/sandhi/reglas.json        el banco (con las Tablas y las listas)
  recursos/solucionador/plantilla.html   el maquetado y la interfaz

y escribe site/recursos/solucionador/index.html. Los módulos CommonJS se
envuelven en un mini-require de tres líneas: nada de empaquetadores, la
salida es legible y el diff también.

El léxico fragmentado lo escribe aparte `generar_lexico_solucionador.py`
(site/recursos/solucionador/lexico/); la página lo pide por fetch.

La puerta de la etapa 4 la comprueba `node nuestro/js/arnes_pagina.js`:
evalúa el <script id="motor"> de la página YA GENERADA y exige que sus
secuencias sean byte-idénticas a las del Python en las 266 formas del banco.
"""

import hashlib
import json
import os
import re
import sys
import cabecera  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(RAIZ, "nuestro", "js")
REGLAS = os.path.join(RAIZ, "recursos", "sandhi", "reglas.json")
TABLAS = os.path.join(RAIZ, "recursos", "sandhi",
                      "tablas-nandisena-secuencias.json")
LISTAS = os.path.join(RAIZ, "recursos", "sandhi", "listas-cerradas.json")
CASOS = os.path.join(RAIZ, "recursos", "solucionador",
                     "casos-reportados.json")
BANCO = os.path.join(RAIZ, "banco.sha256")
PLANTILLA = os.path.join(RAIZ, "recursos", "solucionador", "plantilla.html")
DESTINO = os.path.join(RAIZ, "site", "recursos", "solucionador", "index.html")
LEXICO = os.path.join(RAIZ, "site", "recursos", "solucionador", "lexico")

# Los módulos del motor, en orden de dependencia (motor requiere a los tres).
MODULOS = ["normalizar", "operaciones", "derivar", "motor"]

VERSION = "2.5"
FECHA = "2026-12-22"
NOTA_EN = ("THE ORDER OF THE READINGS NOW TAKES ACCOUNT OF HOW OFTEN EACH "
           "WORD OCCURS in the edition. It used to depend on the dictionary, "
           "the list of nipātas and the number of the aphorism, so «honta + "
           "iti» came before «honti + iti», though the edition never has «honta» and has «honti» 9,505 times. "
           "The frequency of both words, the prefix and how usual each "
           "operation is now count as well. It is still an order of "
           "plausibility: where nobody has signed, the engine does not "
           "choose. Fourteen sequences of the Sandhi chapter that the engine "
           "could not perform have also been added, among them nikkhamati, "
           "byākāsi, dubbuttaṃ, manuññaṃ and cirappavāsiṃ; and before «iti», "
           "«api», «eva», «ca» and «iva» a long word that the edition does "
           "not have on its own is admitted, and the page says so. "
           "The modern edition form now follows one rule: an apostrophe "
           "where a vowel is lost, hyphens on both sides of an inserted "
           "consonant, and joined when the following vowel is lengthened or changed. "
           "Earlier: THE PASSAGE NOW TRAVELS WITH THE VERDICT. The exported .md did not "
           "say which text each verdict came from, and the page had it in front "
           "of it all along — the passage is in the box when the verdict is "
           "made. Recovering it afterwards is expensive: three batches in a row "
           "had to be traced by hand against the corpus, and two were never "
           "fully recovered, because the repository holds lists of forms and not "
           "the running text of the commentaries. It is stored PER VERDICT and "
           "not «whatever is in the box now», because the board deliberately "
           "outlives a change of passage: one export covered four of them, and "
           "stamping today's text on the older entries would be wrong with an "
           "air of authority, which is worse than silence. Each card keeps its "
           "own, just as it already keeps the signal and the first reading of "
           "the day it was registered. Distinct texts are stored once and the "
           "card points at the number. "
           "Earlier: THIRTY-TWO CASES FROM THE KHAGGAVISĀṆASUTTAVAṆṆANĀ, and one of them "
           "corrects the tool itself. «Kappeti» is not a juncture but a verb — "
           "«eko seyyaṁ kappeti», with «seyyaṁ» as its object, in a series with "
           "four other verbs — and the engine read it as «kappe + iti» WITH A "
           "SURE SIGNAL, by the enclitic pattern adjudicated on 2026-08-28. A "
           "false positive from a signed pattern is worse than an unlucky first "
           "reading, because the page displayed it under the IEBH's attribution; "
           "the pattern reaches 1,921 forms, 128 of them ending in «-eti», where "
           "a class-VII verb cannot be told from «X-e + iti». A student found it. "
           "Eight junctures the batch had passed over enter with it, two of which "
           "— «yaṃkiñci» and «dīghamaddhānasaṃsaraṃ» — the engine did not flag at "
           "all, because the joined form is itself attested in the edition and "
           "the lexical signal cannot see it. "
           "Earlier: THE FOOTER AND THE BACK LINK NOW SPEAK ENGLISH. They were the last "
           "things left in Spanish with the EN button on; they now go in both "
           "languages, and the wording of the licence is the same one the chapter "
           "pages use. The starting language is set by the reader's system until "
           "they choose, and their choice travels to the rest of the site. Earlier "
           "versions of this page are described in the Spanish note.")

NOTA = ("EL ORDEN DE LAS LECTURAS MIRA YA CUÁNTAS VECES APARECE CADA VOZ "
        "en la edición. Antes lo decidían el diccionario, la lista de "
        "nipāta y el número del aforismo, y por eso «honta + iti» salía "
        "delante de «honti + iti», aunque la edición no trae «honta» y trae «honti» 9.505 veces. "
        "Ahora cuentan además la frecuencia de las dos voces, el prefijo "
        "y lo habitual de cada operación. Sigue siendo un orden de "
        "verosimilitud: donde nadie ha firmado, el motor no elige. Entran "
        "también catorce cadenas del capítulo de Sandhi que el motor no "
        "sabía hacer, entre ellas nikkhamati, byākāsi, dubbuttaṃ, "
        "manuññaṃ y cirappavāsiṃ; y ante «iti», «api», «eva», «ca» e "
        "«iva» se admite una voz larga que la edición no trae suelta, y "
        "se dice. "
        "La forma de la edición moderna sigue ya una sola regla: apóstrofo "
        "donde se pierde una vocal, guiones a los dos lados de una "
        "consonante insertada, y todo junto cuando la vocal siguiente se "
        "alarga o cambia. "
        "Antes, en la 2.4: EL PASAJE VIAJA YA CON EL VEREDICTO. El .md exportado no decía de "
        "qué texto salía cada veredicto, y la página lo tenía delante: el "
        "pasaje está en la caja cuando se adjudica. Reconstruirlo después "
        "cuesta caro —tres lotes seguidos hubo que rastrearlos a mano contra "
        "el corpus, y dos no se recuperaron enteros—, y no siempre se puede, "
        "porque el repositorio tiene listas de formas y no el texto corrido "
        "de los comentarios. Se guarda POR VEREDICTO y no «lo que haya ahora "
        "en la caja», porque el tablero sobrevive al cambio de pasaje a "
        "propósito: un envío abarcó cuatro, y sellar a las fichas antiguas el "
        "texto de hoy sería equivocarse con aplomo, que es peor que callar. "
        "Cada ficha se queda con el suyo, igual que ya se queda con la señal "
        "y con la primera lectura del día en que se registró; los textos "
        "distintos se guardan una vez y la ficha apunta al número. "
        "Antes, en la 2.3: TREINTA Y DOS CASOS DEL KHAGGAVISĀṆASUTTAVAṆṆANĀ, y uno de ellos "
        "corrige a la propia herramienta. «Kappeti» no es juntura sino verbo "
        "—«eko seyyaṁ kappeti», con «seyyaṁ» por objeto y en serie con otros "
        "cuatro verbos—, y el motor la daba por «kappe + iti» CON SEÑAL "
        "SEGURA, por el patrón adjudicado de las enclíticas del 2026-08-28. "
        "Un falso positivo de un patrón firmado es peor que una primera "
        "lectura desafortunada, porque la página lo enseñaba con la "
        "atribución del IEBH encima; el patrón alcanza a 1.921 formas, 128 de "
        "ellas acabadas en «-eti», que es donde un verbo de la séptima no se "
        "distingue de «X-e + iti». Lo vio un estudiante. Entran con ello ocho "
        "junturas que el lote había dejado pasar, y dos de ellas —«yaṃkiñci» "
        "y «dīghamaddhānasaṃsaraṃ»— el motor no las señalaba siquiera, porque "
        "la forma unida está ella misma atestiguada en la edición y la señal "
        "por léxico no puede verla. "
        "Antes, en la 2.2: EL PIE Y EL ENLACE DE VUELTA YA HABLAN INGLÉS. Eran lo último que se quedaba en español con el botón EN puesto; van ahora en los dos idiomas, y la fórmula de la licencia es la misma que usan las páginas de capítulo. La lengua de arranque la pone el sistema del lector mientras no elija, y su elección viaja al resto del sitio. Antes, en la 2.1: LO REGISTRADO A MANO YA SE VE SIEMPRE. La 1.12 dio esto por hecho y "
        "lo cumplía a medias: el bloque de registradas preguntaba «¿está en "
        "el pasaje?» cuando la pregunta era «¿ya tiene tarjeta?». Las dos "
        "sólo coinciden si todo lo del pasaje recibe tarjeta, y no es así, "
        "porque la página sólo la da a lo que el motor señala. De modo que "
        "una voz presente en el pasaje y no señalada —el caso mismo para el "
        "que existe la caja: un sandhi que se ve leyendo y que el motor se "
        "saltó— no recibía tarjeta por ningún lado, y sin tarjeta no hay "
        "campo de nota, ni de escalera, ni botón de borrar: el veredicto "
        "viajaba al .md solo. LO ENCONTRÓ UN ESTUDIANTE LEYENDO EL CÓDIGO, "
        "después de que dos lotes suyos salieran así y de escribir a mano en "
        "el archivo exportado las escaleras que la página no le pedía. Con "
        "ello, el .md dice ahora de dónde sale cada veredicto: de la tarjeta "
        "del solucionador o de la caja del revisor, que antes no se "
        "distinguía. Las cuentas del encabezado no cambian —lo registrado a "
        "mano sigue fuera de ellas—, porque miden al detector y no al "
        "revisor. "
        "Antes, en la 2.0: EL MOTOR YA NO ES SÓLO KACCĀYANA, y por eso "
        "cambió el número entero. "
        "El 2026-08-30 entró en él la primera operación que Kaccāyana no "
        "enuncia: SADDANĪTI SUTTAMĀLĀ §49 —«evassekāre itissaññassa cissa "
        "vo»—, sin la cual «tveva» no ofrecía su lectura citativa. Hasta "
        "entonces la herramienta explicaba el canon con una sola gramática; "
        "desde entonces, con las que hagan falta, y lo dice en cada escalera "
        "que la cita. Lo demás de esa noche va con ello: «tveva» = ti + eva y "
        "«avijjāyatveva» = tu + eva, adjudicados después de RETIRAR una "
        "primera adjudicación que daba por única una voz de dos lecturas; y "
        "con el criterio que lo gobierna, que es del IEBH: hay formas de "
        "sandhi teóricamente plausibles que son inverosímiles en el Tipiṭaka "
        "— recomponer no basta, y atestiguar la pieza no atestigua la "
        "juntura. Del 2026-08-31: enviar a la cola pide identidad verificada, "
        "con dos papeles —revisor y aprendiz—, de modo que cada veredicto "
        "sabe de quién viene y la atribución deja de suponerse. "
        "Y en la 1.12: LO REGISTRADO A MANO SE EMPEZÓ A VER. Una voz dada de "
        "alta por el campo «sandhi no detectado» no aparecía por ninguna "
        "parte, porque la página sólo dibuja tarjeta para lo que el motor "
        "señala y una voz registrada a mano es, por definición, una sobre la "
        "que el motor calla. Desde entonces llevan su tarjeta, rotulada "
        "aparte y a la vista aunque se analice otro pasaje, con su campo de "
        "nota y de escalera — pero sólo las que NO estaban en el pasaje "
        "analizado, que es la mitad que faltaba y que corrige la 2.1.")

PRELUDIO = """\
/* Mini-require: los módulos de nuestro/js/ tal cual, envueltos. */
const __f = {};
const __m = {};
function __def(n, f){ __f[n] = f; }
function __req(p){
  const n = p.replace(/^\\.\\//, "");
  if(!(n in __m)){
    const module = { exports: {} };
    __m[n] = module.exports;
    __f[n](module, module.exports, __req);
    __m[n] = module.exports;
  }
  return __m[n];
}
"""


def huella():
    h = hashlib.sha256()
    with open(REGLAS, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    calculada = h.hexdigest()
    d = {"reglas.json": calculada, "coincide": None}
    if os.path.exists(BANCO):
        for l in open(BANCO, encoding="utf-8"):
            if l.strip() and not l.startswith("#") and "reglas.json" in l:
                d["guardada"] = l.split("  ")[0]
                d["coincide"] = d["guardada"] == calculada
                break
    return d


def empaquetar():
    partes = [PRELUDIO]
    for nombre in MODULOS:
        src = open(os.path.join(JS, nombre + ".js"), encoding="utf-8").read()
        partes.append('__def("{0}", function(module, exports, require) {{\n'
                      .format(nombre) + src + "\n});\n")
    return "\n".join(partes)


def inyectar(plantilla, marca_ini, marca_fin, contenido):
    m = re.search(re.escape(marca_ini) + r".*?" + re.escape(marca_fin),
                  plantilla, re.S)
    if not m:
        raise SystemExit("La plantilla no tiene el marcador {0}…{1}"
                         .format(marca_ini, marca_fin))
    return plantilla[:m.start()] + contenido + plantilla[m.end():]


def suttas_para_tooltip():
    """Los 51 aforismos para el tooltip de §N — los mismos que muestra
    /recursos/sandhi/, sin los campos pesados (ex, gloss). Se derivan del
    capítulo, vía el extractor de generar_sandhi.py: una sola fuente."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import generar_sandhi as GS
    return [{k: s[k] for k in ("kac", "ru", "sad", "pali", "es", "split")}
            for s in GS.suttas_desde_markdown()]


def main():
    reglas = json.load(open(REGLAS, encoding="utf-8"))
    tablas = json.load(open(TABLAS, encoding="utf-8"))
    listas = json.load(open(LISTAS, encoding="utf-8"))
    datos = {
        "suttas": suttas_para_tooltip(),
        "version": VERSION, "fecha": FECHA, "nota": NOTA, "nota_en": NOTA_EN,
        "huella": huella(),
        # El motor sólo consulta `reglas.ce`; el resto del archivo no viaja.
        "reglas": {"ce": reglas["ce"]},
        "tablas": tablas,
        "listas": listas,
        # Los casos adjudicados por lectores: cada fallo, un caso permanente.
        "casos": (json.load(open(CASOS, encoding="utf-8"))
                  if os.path.exists(CASOS) else {"casos": []}),
    }

    plantilla = open(PLANTILLA, encoding="utf-8").read()
    html = inyectar(plantilla, "/*__DATOS__*/", "/*__FIN__*/",
                    json.dumps(datos, ensure_ascii=False,
                               separators=(",", ":")))
    html = inyectar(html, "/*__MOTOR__*/", "/*__FIN_MOTOR__*/", empaquetar())

    os.makedirs(os.path.dirname(DESTINO), exist_ok=True)
    open(DESTINO, "w", encoding="utf-8").write(
        cabecera.insertar(html, "solucionador"))  # la barra común del sitio

    avisos = []
    if not os.path.exists(os.path.join(LEXICO, "indice.json")):
        avisos.append("falta el léxico fragmentado: "
                      "python3 herramientas/generar_lexico_solucionador.py")
    print("{0} formas del banco · {1} filas de Tablas · motor {2} módulos → {3}"
          .format(len(reglas["ce"]), len(tablas["filas"]), len(MODULOS),
                  os.path.relpath(DESTINO, RAIZ)))
    for a in avisos:
        print("  aviso — " + a)
    return 1 if avisos else 0


if __name__ == "__main__":
    sys.exit(main())
