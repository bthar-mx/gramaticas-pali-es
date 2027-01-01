#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera la referencia interactiva de sandhi.

    python3 herramientas/generar_sandhi.py

Junta estas cosas:

  kaccayana/01-sandhi-kappa.md   los 51 aforismos — se derivan del markdown,
                                 nunca se copian: corregir el markdown corrige
                                 también esta página
  recursos/sandhi/reglas.json    las reglas de combinación eufónica y las
                                 formas trabajadas — obra propia, se editan ahí
  recursos/sandhi/notas-combinacion-eufonica.json
                                 las 22 notas y los enunciados en prosa del
                                 documento de Bhikkhu Nandisena: cuándo se
                                 aplica cada regla y sus excepciones
  recursos/sandhi/condiciones.json
                                 los rótulos de las notas largas y las erratas
                                 que se corrigen al publicar
  recursos/sandhi/ingles.json    el inglés de las reglas y de las notas
                                 (borrador); los aforismos salen del capítulo
                                 inglés, 01-sandhi-kappa.en.md
  recursos/sandhi/saddaniti.json las reglas de Saddanīti (Suttamālā, capítulo XX) y
                                 los emergentes; salida de docs/privado/sandhi-pagina/
                                 lanzamiento/lanzar_sandhi.py, no se edita a mano
  recursos/sandhi/tabla-breve.html
                                 la tabla breve, de la misma procedencia: aquí sólo se
                                 le pone la barra (site/recursos/sandhi/tabla-breve/)
  recursos/sandhi/plantilla.html el maquetado y la lógica

Los catorce cambios de consonante de §20 (Suttavibhāgena) salen también del
markdown, y se cotejan con recursos/sandhi/suttavibhaga.json.

y escribe site/recursos/sandhi/index.html.
"""

import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

from generar_capitulo import parsear, partir_bloques, desescapar  # noqa: E402
import cabecera  # noqa: E402

MD = os.path.join(RAIZ, "kaccayana", "01-sandhi-kappa.md")
REGLAS = os.path.join(RAIZ, "recursos", "sandhi", "reglas.json")
NOTAS = os.path.join(RAIZ, "recursos", "sandhi", "notas-combinacion-eufonica.json")
CONDICIONES = os.path.join(RAIZ, "recursos", "sandhi", "condiciones.json")
VIBHAGA = os.path.join(RAIZ, "recursos", "sandhi", "suttavibhaga.json")
INGLES = os.path.join(RAIZ, "recursos", "sandhi", "ingles.json")
MD_EN = os.path.join(RAIZ, "kaccayana", "01-sandhi-kappa.en.md")
PLANTILLA = os.path.join(RAIZ, "recursos", "sandhi", "plantilla.html")
DESTINO = os.path.join(RAIZ, "site", "recursos", "sandhi", "index.html")
SADDANITI = os.path.join(RAIZ, "recursos", "sandhi", "saddaniti.json")
BREVE = os.path.join(RAIZ, "recursos", "sandhi", "tabla-breve.html")

RE_TITULO = re.compile(r'^\*\*(.+?)\*\*$')
RE_ITEM = re.compile(r'^\d+\.\s+(.*)$')
RE_CONTRA = re.compile(r'^(Contra ?ejemplos?|Counter-?\s?examples?)\b', re.I)
RE_EJEMPLO = re.compile(r'^(Ejemplos?|Examples?)\b', re.I)
# Encabezados que el documento pone en negrita pero que no son formas.
RE_ENCABEZADO = re.compile(r'^(Extensión por|Formación de palabras|Nota|Extension by|Formation of words|Note)', re.I)


def limpiar(t):
    """Quita marcadores de nota, glosas emergentes y escapes."""
    t = re.sub(r'\[\^\d+\]', '', t)
    t = re.sub(r'\{([^|{}]+)\|[^{}]*\}', r'\1', t)
    t = desescapar(t)
    return re.sub(r'\s+', ' ', t).strip()


# El markdown usa dos convenciones para las secuencias de formación:
#   hasta §30   **Título** / «Secuencia:» / lista numerada
#   desde §31   **Título**: paso; paso; paso.
RE_INLINE = re.compile(r'^\*\*(.+)$')


def secuencia_en_linea(t):
    """Devuelve (título, pasos) si la línea trae la forma compacta."""
    if not t.startswith("**"):
        return None
    plano = t.replace("**", "")
    if ":" not in plano:
        return None
    titulo, resto = plano.split(":", 1)
    if RE_ENCABEZADO.match(titulo.strip()):
        return None
    partes = [x.strip(" .") for x in resto.split(";") if x.strip(" .")]
    if len(partes) < 2 or len(titulo) > 60:
        return None
    return limpiar(titulo), [limpiar(x) for x in partes]


def secuencias(bloques):
    """Extrae las secuencias de formación en cualquiera de las dos formas.

    «Secuencia», no «derivación»: en gramática pāḷi la derivación es la
    formación de palabras (taddhita, kita), no la cadena de operaciones
    de sandhi que estas escaleras muestran.
    """
    salida, contra = [], False
    for bloque in bloques:
        titulo, pasos, ultima_negrita = None, [], None

        def cerrar():
            if titulo and pasos and not RE_ENCABEZADO.match(titulo):
                salida.append({"f": limpiar(titulo), "s": list(pasos), "ce": contra})

        for linea in bloque:
            t = linea.strip()
            if not t:
                continue
            if RE_CONTRA.match(t):
                cerrar(); titulo, pasos = None, []
                contra = True
                continue
            if RE_EJEMPLO.match(t):
                cerrar(); titulo, pasos = None, []
                contra = False
                continue
            if t.startswith(("Secuencia", "Sequence")):
                # el título es la negrita más cercana por encima
                if ultima_negrita:
                    cerrar(); titulo, pasos = ultima_negrita, []
                continue
            enlinea = secuencia_en_linea(t)
            if enlinea:
                cerrar(); titulo, pasos = None, []
                salida.append({"f": enlinea[0], "s": enlinea[1], "ce": contra})
                continue
            negritas = re.findall(r'\*\*(.+?)\*\*', t)
            if negritas:
                ultima_negrita = negritas[-1].strip(" .:*")
            mt = RE_TITULO.match(t)
            if mt:
                cerrar(); titulo, pasos = mt.group(1), []
                continue
            mi = RE_ITEM.match(t)
            if mi and titulo:
                pasos.append(limpiar(mi.group(1)))
                continue
        cerrar()
    return salida


def suttas_desde_markdown(md=None):
    cap = parsear(md or MD)
    fuera = []
    for s in cap["suttas"]:
        bloques = partir_bloques(s["cuerpo"])
        es = glosa = ""
        if len(bloques) > 1:
            lineas = [x.strip() for x in bloques[1] if x.strip()]
            if lineas:
                es = limpiar(lineas[0])
            # el vutti ampliado: la primera línea que no sea la lista de ejemplos
            for extra in lineas[1:]:
                if not RE_EJEMPLO.match(extra.strip()):
                    glosa = limpiar(extra)
                    break
        split = ""
        if s["desglose"]:
            split = "{0}, {1}".format(desescapar(s["desglose"]), s["voces"])
        fuera.append({
            "kac": s["n"],
            # `rup` es cadena desde la sesión 14 (admite «88, 308»); en el
            # Sandhi siempre es un número, y se conserva como tal.
            "ru": int(s["rup"]) if s["rup"].isdigit() else s["rup"],
            "sad": ", ".join(s["sadd"]) if s["sadd"] else None,
            "pali": limpiar(s["pali"]),
            "split": split,
            "es": es,
            "gloss": glosa,
            "ex": secuencias(bloques[2:]),
        })
    return fuera


def leer_json(ruta):
    with open(ruta, encoding="utf-8") as fh:
        return json.load(fh)


def corregir(valor, erratas):
    """Aplica las erratas a todas las cadenas de una estructura."""
    if isinstance(valor, str):
        for e in erratas:
            valor = valor.replace(e["de"], e["a"])
        return valor
    if isinstance(valor, list):
        return [corregir(v, erratas) for v in valor]
    if isinstance(valor, dict):
        return {k: corregir(v, erratas) for k, v in valor.items()}
    return valor


def condiciones(reglas):
    """Las notas y los enunciados del documento, por regla: {"sara 2": […]}.

    Cada pieza es {"t": texto} si es un enunciado, y lleva además "n" si es
    una nota y "r" si va plegada bajo un rótulo. Falla si una nota no tiene
    regla o se queda fuera."""
    doc, cond = leer_json(NOTAS), leer_json(CONDICIONES)
    # «ty “ c» → «ty → c»: errata del original, declarada en el propio JSON
    signo = [e["fragmento"] for e in doc["erratas_del_original"]]
    existen = {"{0} {1}".format(r["sec"], r["n"]) for r in reglas}
    fuera = {}
    for e in doc["enunciados"]:
        clave = "{0} {1}".format(e["sec"], e["regla"])
        if clave not in cond["omitidos"]:
            fuera.setdefault(clave, []).append({"t": e["texto"]})
    for n in doc["notas"]:
        clave = "{0} {1}".format(n["ancla"]["sec"], n["ancla"]["regla"])
        texto = n["texto"]
        for f in signo:
            texto = texto.replace(f, f.replace("“", "→"))
        pieza = {"n": n["n"], "t": texto}
        if str(n["n"]) in cond["rotulos"]:
            pieza["r"] = cond["rotulos"][str(n["n"])]
        fuera.setdefault(clave, []).append(pieza)
    perdidas = set(fuera) - existen
    if perdidas:
        raise SystemExit("Notas sin regla: {0}".format(sorted(perdidas)))
    cambios = cond["erratas"] + cond["grafias"]
    return corregir(fuera, cambios), cambios


RE_SUBSUTTA = re.compile(r"([A-ZĀĪŪṬṬHa-zāīūṃṅñṭḍṇḷ]+ [a-zāīūṃṅñṭḍṇḷ]+), yathā\? "
                         r"([^.(]+?)(?: \(([^)]+)\))?\.")
RE_CAMBIO = re.compile(r"‘([^’]+)’ (?:cambia )?a ‘([^’]+)’, como en “[^”]+” "
                       r"\((\S+) → (\S+)\)")


def division_de_20():
    """Los catorce cambios de §20 por división del sutta, del markdown."""
    texto = open(MD, encoding="utf-8").read()
    pali = re.search(r"(?m)^Suttavibhāgena bahudhā siyā: (.*)$", texto)
    es = re.search(r"(?m)^Dividiendo el sutta .*$", texto)
    subs = RE_SUBSUTTA.findall(pali.group(1)) if pali else []
    cambios = RE_CAMBIO.findall(es.group(0)) if es else []
    cotejo = leer_json(VIBHAGA)["yogavibhaga"]["subsuttas"]
    if not len(subs) == len(cambios) == len(cotejo):
        raise SystemExit("§20: {0} subsuttas, {1} cambios y {2} en suttavibhaga.json"
                         .format(len(subs), len(cambios), len(cotejo)))
    fuera = []
    for (sutta, forma, ref), (de, a, antes, despues), c in zip(subs, cambios, cotejo):
        if (sutta, de, a) != (c["subsutta"], c["de"], c["a"]):
            raise SystemExit("§20: no cuadra {0} con suttavibhaga.json".format(sutta))
        fuera.append({"su": sutta, "de": de, "a": a, "antes": antes,
                      "f": despues, "cita": forma, "ref": ref})
    return fuera


def citadas(texto):
    """Lo que va entre comillas en un texto: ha de ser lo mismo en las dos lenguas."""
    return sorted(x.replace("niggahīta", "niggahita")
                  for x in re.findall(r"“([^”]+)”", texto))


def ingles(datos):
    """El inglés de la página: {"suttas", "t": {español: inglés}, "cond"}.

    Se detiene si a una cadena le falta el inglés o si una nota no cita las
    mismas letras y palabras pāḷi que el español."""
    en = leer_json(INGLES)
    textos, fuera = en["textos"], {}
    pide = [r[k] for r in datos["rules"] for k in ("rule", "secSub")]
    pide += [r["secName"] for r in datos["rules"] if "NIGGAH" in r["secName"]]
    pide += [c["nota"] for c in datos["ce"] if c.get("nota")]
    pide += [x["r"] for v in datos["cond"].values() for x in v if x.get("r")]
    faltan = sorted({x for x in pide if x not in textos})
    if faltan:
        raise SystemExit("ingles.json: falta el inglés de {0}".format(faltan))
    for x in pide:
        fuera[x] = textos[x]
        if not re.search("[«‘]", x) and citadas(x) != citadas(textos[x]):
            raise SystemExit("ingles.json: no cita lo mismo: {0}".format(x))
    cond = {}
    for clave, piezas in datos["cond"].items():
        tr = en["cond"].get(clave, [])
        if len(tr) != len(piezas):
            raise SystemExit("ingles.json: {0} piezas en {1}, y no {2}".format(
                len(tr), clave, len(piezas)))
        cond[clave] = []
        for p, t in zip(piezas, tr):
            t = t.replace("@", p["t"].split(": ", 1)[-1])
            a, b = citadas(p["t"]), citadas(t)
            if a != b and not any(" " in x and x not in b for x in a):
                raise SystemExit("ingles.json: {0} no cita lo mismo: {1}".format(
                    clave, sorted(set(a) ^ set(b))))
            q = dict(p, t=t)
            if p.get("r"):
                q["r"] = textos[p["r"]]
            cond[clave].append(q)
    suttas = suttas_desde_markdown(MD_EN)
    for a, b in zip(datos["suttas"], suttas):
        if (a["kac"], a["pali"]) != (b["kac"], b["pali"]):
            print("  aviso: §{0}, el pāḷi del capítulo inglés no es el del español".format(a["kac"]))
        x, y = [[(e["f"], len(e["s"]), e["ce"]) for e in s["ex"]] for s in (a, b)]
        if x != y:
            print("  aviso: §{0}, las secuencias inglesas no son las españolas: {1}".format(
                a["kac"], [e for e in x if e not in y] + [e for e in y if e not in x]))
    if len(suttas) != len(datos["suttas"]):
        raise SystemExit("El capítulo inglés no tiene los mismos aforismos")
    return {"suttas": suttas, "t": fuera, "cond": cond}


def formas_em(formas, tabla):
    """Pone la forma de la edición moderna y su paso (EM) donde la fuente no los
    da. Las letras han de ser las mismas: sólo cambian espacios y signos."""
    solo = lambda x: re.sub(r"[ ’'\-]", "", x)
    vistas = set()
    for c in formas:
        em = tabla.get(c["f"])
        if not em:
            continue
        vistas.add(c["f"])
        if solo(em) != solo(c["f"]):
            raise SystemExit("formas_em: {0} no es {1}".format(em, c["f"]))
        c["s"] = c["s"] + [em + " (EM)"]
        c["f"] = em
    if vistas != set(tabla):
        raise SystemExit("formas_em sin forma: {0}".format(sorted(set(tabla) - vistas)))


def reunir():
    """Todos los datos de la página."""
    reglas = leer_json(REGLAS)
    cond, erratas = condiciones(reglas["rules"])
    reglas = corregir(reglas, erratas)
    formas_em(reglas["ce"], leer_json(CONDICIONES)["formas_em"])
    datos = {"suttas": suttas_desde_markdown(), "rules": reglas["rules"],
             "ce": reglas["ce"], "cond": cond, "div20": division_de_20()}
    datos["en"] = ingles(datos)
    return datos


def con_saddaniti(html):
    """Pone las reglas de Saddanīti y los emergentes en las marcas de la plantilla."""
    d = leer_json(SADDANITI)
    for marca, x in (("/*__SADDANITI__*/", {k: d[k] for k in ("reglas", "intro", "ley")}),
                     ("/*__EMERGENTES__*/", d["emergentes"])):
        if html.count(marca) != 1:
            raise SystemExit("La plantilla no tiene la marca " + marca)
        html = html.replace(marca, json.dumps(
            x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    return html


def tabla_breve():
    destino = os.path.join(os.path.dirname(DESTINO), "tabla-breve", "index.html")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    html = open(BREVE, encoding="utf-8").read()
    open(destino, "w", encoding="utf-8").write(cabecera.insertar(html, "sandhi-breve"))


def main():
    datos = reunir()
    suttas, reglas = datos["suttas"], datos

    plantilla = open(PLANTILLA, encoding="utf-8").read()
    marca = re.search(r'/\*__DATOS__\*/.*?/\*__FIN__\*/', plantilla, re.S)
    if not marca:
        print("La plantilla no tiene el marcador /*__DATOS__*/…/*__FIN__*/")
        return 1
    html = (plantilla[:marca.start()]
            + json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
            + plantilla[marca.end():])

    html = con_saddaniti(html)
    tabla_breve()

    os.makedirs(os.path.dirname(DESTINO), exist_ok=True)
    open(DESTINO, "w", encoding="utf-8").write(
        cabecera.insertar(html, "sandhi"))  # la barra común del sitio

    # ── auditoría de las secuencias ──────────────────────────────────
    # §10 separa la consonante de su vocal, §11 vuelve a unirlas. Si un paso
    # cita §10 y no separa, o §11 y no une, la anotación está mal. Y en
    # pakati-sandhi, donde por definición no ocurre nada, un paso único no
    # puede llevar referencia a ningún aforismo.
    def _texto(paso):
        return re.sub(r'\s*\(([^)]*)\)\s*$', '', paso).strip()

    def _refs(paso):
        m = re.search(r'\(([^)]*)\)\s*$', paso)
        return m.group(1) if m else ""

    fallos = []
    for c in reglas["ce"]:
        etiqueta = "{0} {1} · {2}".format(c["sec"], c["rule"], c["f"])
        if c["sec"] == "pakati" and len(c["s"]) == 1 and "§" in c["s"][0]:
            fallos.append("{0}: paso único con referencia en pakati".format(etiqueta))
        for a, b in zip(c["s"], c["s"][1:]):
            ta, tb, r = _texto(a), _texto(b), _refs(b)
            if not r:
                continue
            if ta == tb:
                fallos.append("{0}: «{1}» no cambia pero cita {2}".format(etiqueta, tb, r))
            if "§10" in r and tb.count(" ") <= ta.count(" "):
                fallos.append("{0}: cita §10 pero no separa".format(etiqueta))
            if "§11" in r and tb.count(" ") >= ta.count(" "):
                fallos.append("{0}: cita §11 pero no une".format(etiqueta))

    # avisos útiles
    sin_glosa = [s["kac"] for s in suttas if not s["es"]]
    sin_split = [s["kac"] for s in suttas if not s["split"]]
    existen = {(r["sec"], str(r["n"])) for r in reglas["rules"]}
    huerf = [c for c in reglas["ce"] if (c["sec"], str(c["rule"])) not in existen]
    sin_ej = [(r["sec"], r["n"]) for r in reglas["rules"]
              if not r.get("sub") and not any(
                  c["sec"] == r["sec"] and str(c["rule"]) == str(r["n"])
                  for c in reglas["ce"])
              and not any(x.get("parent") == str(r["n"]) and x["sec"] == r["sec"]
                          for x in reglas["rules"])]

    print("{0} aforismos · {1} con secuencia · {2} reglas · {3} formas → {4}".format(
        len(suttas), sum(1 for s in suttas if s["ex"]),
        len(reglas["rules"]), len(reglas["ce"]),
        os.path.relpath(DESTINO, RAIZ)))
    print("  {0} notas y enunciados en {1} reglas · {2} cambios de §20".format(
        sum(len(v) for v in datos["cond"].values()), len(datos["cond"]),
        len(datos["div20"])))
    if fallos:
        print("\n  SECUENCIAS SOSPECHOSAS:")
        for f in fallos[:12]:
            print("    ✗", f)
        if len(fallos) > 12:
            print("    … y {0} más".format(len(fallos) - 12))

    for etiqueta, lista in (("sin glosa española", sin_glosa),
                            ("sin desglose", sin_split),
                            ("formas huérfanas", huerf),
                            ("reglas sin ejemplo ni subreglas", sin_ej)):
        if lista:
            print("  aviso — {0}: {1}".format(etiqueta, lista[:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
