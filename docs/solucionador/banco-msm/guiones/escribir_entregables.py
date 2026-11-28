#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Escribe resultados-prueba.tsv y propuestas-escaleras-53.md a partir de los
resultados verificados (res-pagina.json, casos-especiales.json, canon.json)."""
import csv, json, re, sys, os
T = "/home/claude/trabajo"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, "/home/claude/bthar-mx/gramaticas-pali-es/nuestro")
from normalizar import cotejo

d = json.load(open(f"{T}/res-pagina.json"))
REF = "/home/claude/abhidhamma/treatises/abhidhammatthasangaha/msm/reference/msm-vol1-pp137-146.tsv"
_filas = [r for r in csv.DictReader(open(REF, encoding="utf-8"), delimiter="\t") if r["line"].isdigit()]
_idx = {(r["printed_page"], str(int(r["line"]))): i for i, r in enumerate(_filas)}
def palabra_entera(f):
    if not f["fragmento"]:
        return ""
    _, _, p, l, _k = f["id"].split(".")
    i = _idx[(p, str(int(l)))]
    prev = _filas[i - 1]["final"].split()[-1].replace("*", "").strip("“‘")
    return prev.rstrip("-") + "/" + _filas[i]["final"].split()[0].replace("*", "")
dd = {f["id"]: f for f in json.load(open(f"{T}/res-defecto.json"))}
can = json.load(open(f"{T}/canon.json"))
esp = json.load(open(f"{T}/casos-especiales.json"))

# Homógrafas vistas en el contexto del canon (la forma está, la juntura no).
HOMOGRAFAS = {
    "bhavanti": "en el canon es el verbo (3.ª pl.), no bhavaṃ + iti",
    "sāti": "en el canon es el nombre del bhikkhu Sāti (M), no sā + iti",
    "tveva": "en el canon empieza por «na tveva» (tu + eva, §18); aquí es iti + eva (Sad. Suttamālā 49)",
}


def ref_canon(c):
    v = can.get(c, {})
    if not v.get("canon"):
        return 0, ""
    r = v["refs"][0]
    return v["canon"], f"{r['vol']} p. {r['pagina']} ({r['id']})"


with open(f"{OUT}/resultados-prueba.tsv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, delimiter="\t", lineterminator="\n")
    w.writerow(["id", "forma_impresa", "forma_separada_EM", "categoria", "estado", "fragmento",
                "junturas", "A_estado_pagina", "A_rango_pagina", "A_rango_defecto",
                "A_primera_pagina", "B_recompone", "B_componentes", "B_escalera",
                "canon_n", "canon_primera", "nota", "palabra_entera_si_fragmento"])
    for f in d:
        c = cotejo(re.sub("[¹²³]", "", f["impresa"]))
        n, r1 = ref_canon(c)
        b = f["B_derivaciones"]
        w.writerow([f["id"], f["impresa"], f["em"], f["categoria"], f["estado_iebh"],
                    "sí" if f["fragmento"] else "", f["n_junturas"], f["A_estado"],
                    f["A_rango"] or "", dd[f["id"]]["A_rango"] or "",
                    " + ".join(f["A_primera"] or []), "sí" if b else "no",
                    " | ".join(" + ".join(x["componentes"]) for x in b),
                    " · ".join(b[0]["pasos"]) if b else "", n, r1, HOMOGRAFAS.get(c, ""),
                    palabra_entera(f)])

# --- Las 53 ---------------------------------------------------------------
# Elección de la escalera cuando recomponen varias: la razón va escrita.
ELECCION = {
    "natthi": "verbo (atthi): la ‘ī’ es producto de §15; la nota del IEBH a la línea lo dice: la separación «natthī ti» de las ediciones modernas es técnicamente incorrecta",
    "voharīyati": "verbo: base breve; la ‘ī’ la da §15",
    "saṃsibbati": "verbo: base breve; la ‘ī’ la da §15",
    "nibbāti": "verbo: base breve; la ‘ī’ la da §15",
    "carati": "verbo: base breve; la ‘ī’ la da §15",
    "gatigandhanesu": "locativo plural en -su: base breve; la ‘ū’ la da §16",
    "āha": "verbo (āha): base breve; la ‘ā’ la da §16",
    "labheyya": "optativo 3.ª sg.: base breve; la ‘ā’ la da §16",
    "ettha": "indeclinable ettha: base breve; la ‘ā’ la da §16",
    "rūpasaññā": "nominativo femenino en -ā: la ‘ā’ es de la voz",
    "kāmataṇhā": "nominativo femenino en -ā: la ‘ā’ es de la voz",
    "sā": "se cita la palabra «sā» (pronombre femenino): la ‘ā’ es de la voz. OJO: el desempate adjudicado «la breve» elegiría aquí «sa», y sería un error",
    "avatthā": "nominativo femenino en -ā: la ‘ā’ es de la voz",
    "sandhāya": "absolutivo sandhāya; las otras vocales recomponen pero no dan voz con sentido aquí",
    "ca": "partícula «ca»; la edición escribe «c’» y no dice la vocal: las demás (ce, ci, co, cu, cā) recomponen igual",
    "uppannaṃ+api": "segunda voz «api», como en los patrones adjudicados (ye + api); con «pi» recompone también: uppannaṃ pi · uppannam pi (§31) · uppannampi (§11)",
}
ESPECIALES = {
    "MSM.I.137.09.3": ("CON VOZ ADMITIDA",
        "vuddhyattho api · vuddhyatth o api (§10) · vuddhyatth o pi (§13) · vuddhyatthopi (§11) · vuddhyattho pi (EM)",
        "«vuddhyattho» no está en el léxico del corpus (0 en los 118 volúmenes; 0 en el canon). La escalera recompone sólo admitiendo la voz en memoria: prueba la mecánica, no atestigua la voz. Es la misma escalera que la fila 3 (samudāyo pi), que sí se verifica."),
    "MSM.I.137.13.2": ("CON VOZ ADMITIDA · DUDA",
        "vānani iti · vānan i iti (§10) · vānan iti (§12) · vānaniti (§11) · “vānani” ti (EM)\n   — o bien —\n   vānanī iti · vānan ī iti (§10) · vānan iti (§12) · vānaniti (§11)",
        "La nota del IEBH a la línea deja la duda abierta («vānani or vānanī?») y la línea conserva «[?]». Las dos bases recomponen la forma impresa admitiéndolas en memoria; las dos pasan por §12 SIN el alargamiento de §15, porque lo impreso es «-niti» con ‘i’ breve. La forma impresa no decide entre ellas. <!-- DUDA: la base de «vānaniti»; la decide el IEBH. -->"),
    "MSM.I.138.07.1": ("PARCIAL",
        "somanassasahagataṃ iti ādiṃ eva · somanassasahagataṃ ti (§40) · somanassasahagatan ti (§31) · somanassasahagatanti (§11) ✓ · … ti ādiṃ (§24, sin operación) · ādim eva (§34) ✓ · ādimeva (§11) · “somanassasahagatan” ti ādim eva (EM)",
        "Verificados con combinar() los dos tramos con operación: somanassasahagataṃ + iti y ādiṃ + eva. La juntura «ti ādi» no tiene operación (la ‘i’ queda ante vocal: §24, «Sare kvaci», pakati), y el motor no devuelve lecturas sin operación, de modo que ese tramo no se puede verificar hoy."),
    "MSM.I.138.08.2": ("PARCIAL",
        "cittaṃ iti ādiṃ āha iti · cittaṃ ti (§40) · cittan ti (§31) · cittanti (§11) ✓ · … ti ādiṃ (§24, sin operación) · ādim āha (§34) ✓ · ādimāha (§11) · ādimāh a ti (§13) · ādimāh ā ti (§16) · ādimāhāti (§11) ✓ · “cittan” ti ādim āhā ti (EM)",
        "Tres tramos verificados con combinar(): cittaṃ + iti, ādiṃ + āha (§34) y ādimāha + iti. El de «ti ādi», igual que en la fila anterior. «ādimāha» es la segunda forma del informe-niggahita-m (3.961 fichas, «calla (resguardo)»); en el canon no aparece ni una vez: es fórmula de comentario, y esta línea de la MSM es el testigo de la lectura ādiṃ + āha."),
    "MSM.I.138.10.1": ("PARCIAL",
        "cittaṃ iti ādinā · cittaṃ ti (§40) · cittan ti (§31) · cittanti (§11) ✓ · cittanti ādinā (§24, sin operación) · cittantiādinā (§11) · “cittan” ti ādinā (EM)",
        "Verificado cittaṃ + iti. El tramo «ti ādinā», como en las dos filas anteriores."),
    "MSM.I.138.20.1": ("CON VOZ ADMITIDA",
        "avatthābhūmi eva · avatthābhūmi y eva (§35) · avatthābhūmiyeva (§11) · avatthābhūmi yeva (EM)",
        "«avatthābhūmi» no está en el léxico del corpus. Con la voz admitida recompone, con la misma escalera que «so yeva» (verificada). Ojo a la grafía: el motor rotula el último paso «so-y-eva (EM)»; la edición moderna escribe «so yeva»."),
    "MSM.I.140.04.1": ("NO VERIFICADA · FRAGMENTO",
        "—",
        "La forma del banco empieza tras guion: el renglón anterior acaba en «sā-». La palabra entera sería «sāmippāyam atthaṃ», y esa reconstrucción es dudosa. No recompone ni así. <!-- DUDA: la palabra entera de 140.03–04; mirar la imagen. -->"),
    "MSM.I.140.19.1": ("VERIFICADA (tres voces)",
        "duvidho api esa · duvidh o api (§10) · duvidh o pi (§13) · duvidhopi (§11) · duvidhop i esa (§10) · duvidhop esa (§12) · duvidhopesa (§11) · duvidho p’ esa (EM)",
        "combinar_varias(['duvidho', 'api', 'esa']) recompone. Es verso (nota del IEBH: «Verse. Last word unclear»); la escalera es la del plegado: una derivación válida, no necesariamente la que firmaría el IEBH."),
    "MSM.I.141.06.1": ("NO VERIFICABLE HOY",
        "nanu ayaṃ · nan u ayaṃ (§10) · nan v ayaṃ (§18) · nanvayaṃ (§11) · nanv ayaṃ (EM)",
        "Copiada de la forma de las secuencias de §18 en el capítulo 1 («Bahv ābādho»: bah u ābādho (§10) · bah v ābādho (§18) · bahvābādho (§11) · bahv ābādho (EM)). combinar() no la construye porque _candidatas() no enumera §18 (u → v ante vocal). Es PROPUESTA sin verificación. «nanvayaṃ» no está en el canon."),
    "MSM.I.142.20.1": ("NO VERIFICABLE HOY",
        "iti eva · t i eva (elisión de la ‘i’ inicial) · tv eva (Sad. Suttamālā 49) · tveva (§11) · ‘tiracchāno’ tv eva (EM)",
        "Contexto (142.19–20): «‘tiracchāno’ tv eva vuccati»: citativo, iti + eva, la lectura adjudicada por el IEBH el 2026-08-30 con la autoridad de Saddanīti Suttamālā 49 («itiss’ … issa vo»; Smith, p. 617), que Kaccāyana no tiene (docs/solucionador/tveva-dos-lecturas.md). Kacc. §18 explica la OTRA lectura (tu + eva), que es la del canon en «na tveva». El primer paso no lo pongo con §N: el documento de «tveva» dice que tveva es «itveva» con la ‘i’ inicial elidida, y no fija el sutta de esa elisión. <!-- DUDA: el § de la elisión de la ‘i’ inicial de «iti» ante esta escalera; lo fija el IEBH. --> combinar() no la construye (_candidatas() no enumera la sustitución por ‘v’)."),
    "MSM.I.142.21.1": ("PARCIAL",
        "kāmāvacaraṃ iti eva · kāmāvacaram iti (§34) ✓ · kāmāvacaram ic eva (§19) · kāmāvacaram icc eva (§28) · kāmāvacaramicceva (§11) · ‘kāmāvacaram’ icc eva (EM)",
        "Verificado kāmāvacaraṃ + iti (§34). El tramo iti + eva sigue la secuencia de «Icc etaṃ» del capítulo 1 (iti etaṃ · ic etaṃ (§19) · icc etaṃ (§28) · iccetaṃ (§11) · icc etaṃ (EM)), pero combinar() no la construye: _candidatas() no enumera §19 ni la duplicación tras él."),
    "MSM.I.146.10.1": ("VERIFICADA · FRAGMENTO",
        "rūpāvacarādināmaṃ api · rūpāvacarādināmaṃ pi (§40) · rūpāvacarādināmam pi (§31) · rūpāvacarādināmampi (§11) · rūpāvacarādināmam pi (EM)",
        "La forma del banco empieza tras guion: renglón anterior «rūpāvacarā-». Verificada con la palabra entera; la primera voz no está suelta en el léxico, y aun así combinar() recompone."),
    "MSM.I.143.22.1": ("VERIFICADA · FRAGMENTO",
        "ālambitabbadhammavasena iti · ālambitabbadhammavasen a iti (§10) · ālambitabbadhammavasen a ti (§13) · ālambitabbadhammavasen ā ti (§16) · ālambitabbadhammavasenāti (§11) · “ālambitabbadhammavasenā” ti (EM)",
        "La forma del banco («nāti») es el final de «ālambitabbadhammavase-/nā” ti». Derivar «na + iti» sería derivar un pedazo de palabra. Con la palabra entera recompone, y sólo con la base breve (la larga no está en el léxico)."),
    "MSM.I.144.08.1": ("VERIFICADA · FRAGMENTO",
        "kāmāvacarādināmāvatthānaṃ iti · kāmāvacarādināmāvatthānaṃ ti (§40) · kāmāvacarādināmāvatthānan ti (§31) · kāmāvacarādināmāvatthānanti (§11) · kāmāvacarādināmāvatthānan ti (EM)",
        "La forma del banco («vatthānanti») es el final de «kāmāvacarādināmā-/vatthānan ti». Verificada con la palabra entera."),
}

# ¿qué base elegir entre varias derivaciones?
def elegir(f):
    b = f["B_derivaciones"]
    if len(b) <= 1:
        return b[0] if b else None, ""
    for x in b:
        a = x["componentes"][0]
        if a in ELECCION:
            return x, ELECCION[a]
        k = "+".join(x["componentes"])
        if k in ELECCION:
            return x, ELECCION[k]
    return b[0], "<!-- DUDA: varias recomponen y no hay razón escrita para elegir -->"


L = []
L.append("# Las 53 líneas corregidas por el IEBH: escaleras propuestas\n")
L.append("*Banco `banco-junturas-msm-I-137-146.tsv` (Maṇisāramañjūsā, Sexto Concilio, vol. I, pp. 137–146), filas con estado «IEBH: línea corregida por él». Generado el 2026-11-27. **Nada de esto está firmado ni incorporado**: son PROPUESTAS, cada una con su grado de verificación. Firmarlas es del IEBH; lo que él escriba entra como `escalera_iebh`.*\n")
L.append("**Grados.** VERIFICADA: `S.combinar()` (modo de la página, solo-canon + dpd-filtro) la recompone exactamente desde las dos voces. CON VOZ ADMITIDA: recompone sólo si se admite en memoria una voz que no está en el léxico del corpus; prueba la mecánica, no la voz. PARCIAL: se verifican los tramos con operación; el resto no lo construye `combinar()` hoy. NO VERIFICABLE HOY: escalera copiada de la forma de una secuencia del capítulo 1 o del documento de «tveva», sin verificación. FRAGMENTO: la forma del banco empieza tras guion de fin de renglón; se deriva la palabra entera.\n")
L.append("**Canon.** «canon: N» = veces que la forma impresa aparece como ficha en los 40 volúmenes de la Pāḷi del OSBCT (`site/*.json`), con la primera referencia. Que aparezca atestigua la FORMA, no la juntura: se señala cuando el contexto del canon es otra palabra.\n")
cuenta = {}
for n, f in enumerate([x for x in d if "corregida" in x["estado_iebh"]], 1):
    c = cotejo(re.sub("[¹²³]", "", f["impresa"]))
    cn, r1 = ref_canon(c)
    ni = f["nota_iebh"]
    L.append(f"## {n}. {f['id']} — {f['impresa']} → {f['em']}\n")
    cab = f"*{f['categoria']}*"
    if ni.get("note"):
        cab += f" · nota del IEBH a la línea: «{ni['note'].strip()}»"
    L.append(cab + "\n")
    if f["id"] in ESPECIALES:
        g, esc, nota = ESPECIALES[f["id"]]
        cuenta[g.split(" ·")[0]] = cuenta.get(g.split(" ·")[0], 0) + 1
        L.append(f"**{g}**\n\n   {esc}\n\n{nota}\n")
    else:
        x, por = elegir(f)
        if x:
            cuenta["VERIFICADA"] = cuenta.get("VERIFICADA", 0) + 1
            L.append(f"**VERIFICADA** — {' + '.join(x['componentes'])}\n\n   {' · '.join(x['pasos'])} · {f['em'].strip()} (EM)\n")
            otras = [y for y in f["B_derivaciones"] if y is not x]
            if por:
                L.append(f"Elección: {por}.\n")
            if otras and not por.startswith("partícula") and not por.startswith("absolutivo"):
                for y in otras:
                    L.append(f"   También recompone: {' + '.join(y['componentes'])}: {' · '.join(y['pasos'])}\n")
        else:
            cuenta["SIN"] = cuenta.get("SIN", 0) + 1
            L.append("**SIN ESCALERA** <!-- DUDA -->\n")
    hom = HOMOGRAFAS.get(c)
    L.append(f"Canon: {cn}{' — ' + r1 if r1 else ''}{' — **' + hom + '**' if hom else ''}.\n")
L.insert(4, "**Recuento.** " + " · ".join(f"{k}: {v}" for k, v in sorted(cuenta.items())) + ".\n")
open(f"{OUT}/propuestas-escaleras-53.md", "w", encoding="utf-8").write("\n".join(L))
print(cuenta)
