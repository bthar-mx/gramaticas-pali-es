# El solucionador ante texto corrido: el banco de la Maṇisāramañjūsā

*2026-11-27. Banco `banco-junturas-msm-I-137-146.tsv`: 255 junturas de 288 renglones de la Maṇisāramañjūsā (Sexto Concilio, vol. I, pp. 137–146), cada una como va impresa y como la separa la edición moderna (EM), tras la corrección renglón por renglón del IEBH. **Este informe mide; no adjudica nada ni toca datos ni sitio.***

**Procedencia del banco usado.** La prueba se hizo con el banco rehecho con `tools/export_sandhi_bank.py` (repositorio Abhidhamma) sobre `treatises/abhidhammatthasangaha/msm/reference/msm-vol1-pp137-146.tsv`. Cotejado después con el del IEBH (`docs/solucionador/banco-msm/banco-junturas-msm-I-137-146.tsv`, copia local): **difieren sólo en dos filas, y sólo en la columna de contexto `linea_completa_EM`** (140.17 y 140.19: un espacio de más ante coma o comilla en la copia del IEBH, que se exportó antes de un retoque del texto de referencia). Las columnas que usa la prueba —`forma_impresa`, `forma_separada_EM`, `categoria`, `estado`— son idénticas, de modo que los resultados valen para el banco del IEBH. El exportador, corrido en el Mac del IEBH sobre el mismo texto, da exactamente el banco rehecho (huella 5a1555f8…).

**Una salvedad del `LEEME.md` que el banco no cumple.** Dice «Se omiten las palabras partidas al final de línea». Se omite la mitad que termina en guion, pero no la continuación al principio del renglón siguiente: 24 filas son esa continuación (§2).

## 1. Cómo se midió

Dos direcciones por fila, con el motor en los dos modos:

- **A, impresa → separada.** `solucionar(forma_impresa)`: ¿hay una lectura cuyos componentes son los que se siguen de la separación de la EM? ¿Es la primera?
- **B, separada → impresa.** `combinar(a, b, escrita_a, escrita_b)` con esos componentes: ¿recompone exactamente la forma impresa? Se mide también sin pasar lo escrito (`escrita_a`, `escrita_b`), para aislar lo que hace ese filtro.

«Modo de la página» = `SOLO_CANON` + `DPD_FILTRO`, como `volcar_referencia_pagina.py`; «defecto» = el módulo tal cual.

Los componentes esperados se deducen de la EM con reglas mecánicas, declaradas en `probar_banco_msm.py`: la consonante desnuda ante vocal o consonante (‘m’, ‘n’, ‘ñ’) vuelve a ser niggahīta; «ti» es «iti»; «pi» es «api» o «pi»; «yeva» es «eva» o «yeva»; el apóstrofo final deja abierta la vocal elidida; la vocal larga ante «ti» admite la base breve y la larga. **No son firma de nadie**: dicen qué lecturas cuentan como acierto.

## 2. Lo que no es del motor y hay que separar antes

| | filas |
| --- | ---: |
| **fragmentos**: la forma del banco empieza tras guion de fin de renglón («lo-**/**kuttaran” ti», «kāma-/taṇhā” ti») | 24 |
| varias junturas en una forma («cittan” ti ādim āhā ti») | 23 (2 de ellas, fragmentos) |
| una juntura, palabra entera | **210** |

Los 24 fragmentos son un defecto del **exportador**, no del motor: toma la primera ficha del renglón sin unirla a la última del anterior. «nā” ti» no es *na + iti*: es el final de «ālambitabbadhammavasenā” ti». El renglón anterior que acaba en «-**» (negrita tras el guion) escapa además a la comprobación más simple. Cada fragmento lleva su palabra entera en `resultados-prueba.tsv`, columna `palabra_entera_si_fragmento`.

Dos defectos menores del banco, también del exportador: cinco formas impresas llevan la llamada de nota pegada (`vuttanti¹`, `kāmāvacarāti²`, `kāmāvacaranti³`, `kāmāvacaranti¹`, `anusetīti¹`), y en la EM el «’» sirve a la vez de comilla de cierre y de apóstrofo de elisión (`‘kāmāvacaram’ icc eva`).

## 3. Resultados por clase (210 filas de una juntura, palabra entera)

| categoría | filas | 1.ª lectura (página) | entre las lecturas (página) | 1.ª lectura (defecto) | `combinar()` recompone | sin el filtro de lo escrito |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vocal larga + ti | 83 | 78 | 78 | 64 | 78 | 78 |
| ṃ + iti → -n ti (§31) | 34 | 33 | 33 | 33 | 33 | 33 |
| ti citativo | 31 | 26 | 27 | 20 | 27 | 27 |
| pi enclítico | 21 | 17 | 19 | 16 | 18 | 19 |
| ṃ → m ante vocal (§34) | 13 | 10 | 11 | 8 | 11 | 11 |
| ṃ → ñ ante consonante (§31) | 11 | 10 | 10 | 10 | 10 | 10 |
| yeva enclítico | 7 | 6 | 6 | 6 | 0 | 4 |
| elisión (apóstrofo) | 5 | 4 | 5 | 4 | 5 | 5 |
| elisión + eva (apóstrofo) | 3 | 2 | 2 | 2 | 2 | 2 |
| i/u → v ante vocal | 2 | 1 | 2 | 0 | 0 | 0 |
| **total** | **210** | **187** | **193** | **163** | **184** | **189** |

En el modo de la página, la lectura de la EM es la primera del motor en **187 de 210 (89 %)** y está entre las lecturas en 193 (92 %). En el modo por defecto, 163 y 180. Las 44 líneas corregidas por el IEBH (sin fragmentos) dan 37 primeras; las 166 aceptadas, 150.

## 4. La clase de §34 (niggahīta → ‘m’ ante vocal)

En el banco hay **16 junturas de §34** que se pueden medir: 13 filas de una juntura (sin el fragmento «sā-/mippāyam atthaṃ») y tres dentro de formas de varias junturas (*ādim āha*, *ādim eva*, *niddisitum ārabhanto*). Para cada una se corrió la receta firmada (`_patron_niggahita_m`, IEBH 2026-08-29) con el piso firmado de 159 y sin piso:

| | con piso (159) | sin piso |
| --- | ---: | ---: |
| afirma | 2 | 13 |
| acierta (= EM del IEBH) | 2 | **13** |
| yerra | 0 | **0** |
| calla | 14 | 3 |

Con piso afirma sólo *ayam attho* (632) y *tam atthaṃ* (1.073). Las demás formas tienen frecuencia 0–154 en los 118 volúmenes: casi todas son de ṭīkā. **Sin piso, las 13 afirmaciones coinciden con la EM corregida por el IEBH.** Es un testigo distinto del DPD, el único que tenía `informe-subpiso-34.md` («el piso suprime del orden de tres lecturas correctas por cada una falsa»), y en esta muestra no aparece ninguna falsa. Es una muestra pequeña y de una sola obra: **prepara** la decisión de ampliar la licencia de §34, no la toma.

Las tres que callan aun sin piso, cada una por su motivo, y el fragmento:

- **sappaṭigharūpānam eva**, **etthakam eva**: la primera voz no está suelta en el léxico; el motor corta en otro sitio (*sappaṭighā + rūpānameva*, *ettha + ekameva*).
- **ādim āha** (frec. 3.961): no es el piso, es el **resguardo de dos lados**: *ādiṃ* (742) es menos frecuente que la forma entera. Es la segunda forma de `informe-niggahita-m.md`, la del «calla (resguardo)». **En el canon aparece 0 veces**: es fórmula de comentario, y el canon no la puede adjudicar. La línea de la MSM corregida por el IEBH («“tattha cittan” ti ādim āhā ti», p. 138, l. 8) da *ādiṃ + āha*, y `combinar("ādiṃ", "āha")` lo verifica: ādim āha (§34) · ādimāha (§11).
- **mippāyam atthaṃ** (fuera de la cuenta): fragmento; la palabra entera, «sā-/mippāyam», está por verificar en la imagen.

## 5. Lo que el motor no hace, comprobado una por una

Cada punto se comprobó llamando al motor, no deduciéndolo del código (`casos_especiales.py`, `casos-especiales.json`).

1. **`_candidatas()` no enumera cinco operaciones**, y por eso `combinar()` no puede construir formas que `solucionar()` sí descompone:
   - §14 «Kvac’ āsavaṇṇaṃ lutte»: *ca + iti → ceti*. Afecta a «lokuttarañ ce” ti» ×4 y «kāmāvacarañ ce” ti».
   - §18 «Vam od-udantānaṃ»: *nanu + ayaṃ → nanvayaṃ*.
   - §19 «Sabbo caṃ ti» con la duplicación de §28: *iti + eva → icceva*, *iti + ādi → iccādi* (‘kāmāvacaram’ icc eva, “idāni” cc ādi, vacaram” icc eva).
   - Saddanīti Suttamālā 49: *iti + eva → tveva* («‘tiracchāno’ tv eva», «“saṅgāmāvacaro” tv eva»).
   - §35 tras niggahīta: *imasmiṃ + eva → imasmiṃyeva*, *ārammaṇabhāvaṃ + eva*. Hoy sólo se enumera tras vocal.
2. **El filtro de `escrita_b` descarta formas buenas.** Exige que la forma unida acabe en lo escrito y **no** en la segunda voz entera. Falla cuando las dos cosas coinciden: «puggalassa pi» (*puggalassapi* acaba en «api») y todo «yeva» (*soyeva* acaba en «eva»). Medido: `combinar("puggalassa", "api", escrita_b="pi")` sólo devuelve *puggalassāpi*; `combinar("so", "eva", escrita_b="yeva")`, nada. Sin el filtro, las dos recomponen. Es justo la puerta de las junturas que la edición ya separó.
3. **Las junturas sin operación no tienen lectura.** «ti ādi», «ti ādinā», «ti vacanaṃ»: la ‘i’ de «ti» queda en pie (§24 «Sare kvaci», pakati; ante consonante, §23). `solucionar()` no devuelve lecturas de cero pasos, así que el plegado de `combinar_varias()` se corta ahí. Afecta a 9 de las 23 formas de varias junturas.
4. **La segmentación, como siempre.** 17 de las 210 no tienen la lectura de la EM entre las del motor, y en todas la primera voz no está suelta en el léxico del corpus: compuestos de ṭīkā (*vaṇṇavipariyayo*, *pavattippasaṅgo*, *catupaññāsacittuppādasabbarūpe*, *Abhidhammāvatāraṭīkāyañ*), y *kāmīyatī* ×3, que tampoco está. Es el cuello de botella de siempre (CLAUDE.md, «El cuello de botella es la segmentación»). En texto de ṭīkā pesa más que en el canon.

## 6. El canon, antes que la lectura

Regla del proyecto: el Tipiṭaka es la fuente, y el banco viene de una ṭīkā. Se contó cada forma impresa como ficha en los **40 volúmenes de la Pāḷi** del OSBCT (`site/*.json`, sin aṭṭhakathā ni ṭīkā), con la misma normalización del motor (`canon_msm.py`, `canon.json`):

- **53 de las 187 formas distintas están en el canon; 134, no.** Para esas 134, el canon no puede confirmar ni negar la lectura: la MSM es el testigo.
- **Que la forma esté no atestigua la juntura.** El canon da *bhavanti* 243 veces, y es el verbo, no *bhavaṃ + iti*. *Sāti* aparece 21 veces y es el nombre del bhikkhu Sāti (M), no *sā + iti*. *Tveva* sale 200 veces, empezando por «na tveva» (*tu + eva*, §18), mientras que las dos de la MSM son citativas (*iti + eva*, Sad. Suttamālā 49). Las tres van señaladas en `resultados-prueba.tsv`, columna `nota`.
- **La frecuencia que licencia §34 no es la del canon.** *Tamatthaṃ*: 1.073 en los 118 volúmenes, 8 en el canon. *Ādimāha*: 3.961 frente a 0. Lo que pesa en el piso y en el resguardo son los comentarios. No es un error; es un dato que conviene tener a la vista al decidir la licencia.

## 7. Archivos

| archivo | qué |
| --- | --- |
| `resultados-prueba.tsv` | una fila por juntura: categoría, fragmento y palabra entera, lo que dice el motor en los dos modos, la escalera verificada, el canon |
| `propuestas-escaleras-53.md` | las escaleras de las 53 líneas corregidas, con su grado de verificación |
| `guiones/probar_banco_msm.py` | la prueba A/B |
| `guiones/casos_especiales.py` | las comprobaciones dirigidas (fragmentos, voces admitidas, tramos) |
| `guiones/canon_msm.py` | el recuento en el canon |
