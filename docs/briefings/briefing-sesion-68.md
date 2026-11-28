# Briefing de la sesión 68 — EL SOLUCIONADOR ANTE TEXTO CORRIDO: EL BANCO DE LA MAṆISĀRAMAÑJŪSĀ

**Fecha:** 2026-11-27. Viene después del 67 (Ākhyāta, 2026-10-12). Tema único: probar el solucionador con el banco de
junturas de la Maṇisāramañjūsā que preparó el IEBH en el proyecto Abhidhamma
(`docs/solucionador/banco-msm/`). Leer antes `docs/solucionador/banco-msm/informe-prueba.md`.
**Nada se incorporó a los datos ni al sitio**: el IEBH lo pidió así y todo lo
de abajo espera su aprobación.

---

## 1. LO HECHO

1. **El banco.** 255 junturas de 288 renglones (MSM, Sexto Concilio, vol. I,
   pp. 137–146), impresa y separada según la edición moderna (EM), corregidas
   renglón por renglón por el IEBH. La prueba se hizo con el banco rehecho con
   `tools/export_sandhi_bank.py`; cotejado luego con el del IEBH
   (`docs/solucionador/banco-msm/`, copia local, sin commit): difieren sólo en
   la columna de contexto de dos filas (140.17, 140.19: espacio ante coma), y
   las columnas que usa la prueba son idénticas. El `LEEME.md` del banco se
   leyó y sus convenciones coinciden con las que supone la prueba; su
   «se omiten las palabras partidas al final de línea» no se cumple del todo
   (24 continuaciones de principio de renglón).
2. **La prueba**, en las dos direcciones (impresa → separada con `solucionar()`;
   separada → impresa con `combinar()`), en el modo de la página y en el de por
   defecto. **Sobre 210 junturas de palabra entera, la lectura de la EM es la
   primera en 187 (89 %) y está entre las lecturas en 193 (92 %)** en el modo de
   la página; 163 y 180 por defecto. Tabla por clase en el informe, §3.
3. **§34.** Con el piso firmado (159) la receta afirma 2 de 16 junturas; sin
   piso, 13, **y las 13 coinciden con la EM corregida por el IEBH (0 falsas)**.
   Es un testigo nuevo, no del DPD, para `informe-subpiso-34.md`; muestra
   pequeña y de una sola obra. «ādimāha» calla por el **resguardo** (*ādiṃ* 742
   < 3.961), no por el piso; está 0 veces en el canon, y la MSM (138.08) da
   *ādiṃ + āha*, que `combinar()` verifica.
4. **El canon (OSBCT, 40 volúmenes de la Pāḷi).** 53 de las 187 formas distintas
   están; 134, no. Tres homógrafas, donde la forma está y la juntura no:
   *bhavanti* (verbo), *sāti* (el bhikkhu Sāti), *tveva* («na tveva» = tu + eva).
   La frecuencia que pesa en el piso y en el resguardo de §34 es la de los
   comentarios (*tamatthaṃ* 1.073 frente a 8 en el canon).
5. **Las 53 líneas corregidas**: escaleras en
   `banco-msm/propuestas-escaleras-53.md`. 43 VERIFICADAS con `combinar()` (una
   de tres voces con `combinar_varias()`, tres de fragmentos con la palabra
   entera), 3 CON VOZ ADMITIDA (recomponen sólo si se admite en memoria una voz
   que no está en el léxico: *vuddhyattho*, *avatthābhūmi*, *vānani/vānanī*), 4
   PARCIALES, 2 NO VERIFICABLES HOY (*nanv ayaṃ*, *tv eva*) y 1 NO VERIFICADA
   (fragmento *sā-/mippāyam*).

## 2. HALLAZGOS SOBRE EL MOTOR (comprobados llamándolo, no leídos en el código)

- `_candidatas()` no enumera §14, §18, §19 (+ §28), Sad. Suttamālā 49 ni §35
  tras niggahīta. Por eso `combinar()` no construye *ceti*, *nanvayaṃ*,
  *icceva/iccādi*, *tveva* ni *imasmiṃyeva*, que `solucionar()` sí descompone.
- El filtro de `escrita_b` en `combinar()` descarta *puggalassapi* (acaba en
  «api») y todo «yeva» (acaba en «eva»).
- No hay lectura de cero pasos: «ti ādi» (§24, pakati) corta el plegado de
  `combinar_varias()` en 9 de las 23 formas de varias junturas.
- Segmentación: las 17 que el motor no encuentra tienen todas la primera voz
  fuera del léxico (compuestos de ṭīkā; *kāmīyati* tampoco está).
- Del **exportador** (`tools/export_sandhi_bank.py`, Abhidhamma): 24 filas son
  fragmentos de principio de renglón, cinco formas llevan la llamada de nota
  pegada (¹²³), y el «’» de la EM es a la vez comilla y apóstrofo.

## 3. PENDIENTE — DECISIONES DEL IEBH, UNA POR UNA

1. **Firmar o corregir las escaleras de las 53** (`propuestas-escaleras-53.md`).
   Elecciones razonadas que hay que mirar primero:
   - base breve para verbos e indeclinables (*natthi*, *carati*, *āha*,
     *ettha*…; la nota del IEBH a 137.01 lo apoya) y larga para los
     nominativos femeninos citados (*sā*, *rūpasaññā*, *kāmataṇhā*,
     *avatthā*). **El desempate adjudicado «la breve» erraría en *sā*.**
   - *uppannam pi*: segunda voz «api» (como los patrones) o «pi».
   - *c’ assa* = *ca*; *sandhāy’ āha* = *sandhāya*.
2. **«Vānani” ti» (137.13)**: *vānani* o *vānanī*. Las dos recomponen la impresa
   «vānaniti» (por §12, sin §15); la línea conserva el [?].
3. **«tv eva» (142.20, 146.14)**: *iti + eva* por Sad. Suttamālā 49, como lo
   adjudicó el IEBH el 2026-08-30. Falta fijar el § de la elisión de la ‘i’
   inicial de «iti» en la escalera (`<!-- DUDA -->` en la propuesta).
4. **§34 bajo el piso**: si este testigo (13 de 13) pesa para ampliar la licencia,
   y cómo tratar el resguardo que calla «ādimāha».
5. **Las cinco operaciones que faltan en `_candidatas()` y el filtro de
   `escrita_b`**: no se tocó el código. Cambiarlo es del IEBH, y cada cambio
   debe medirse contra el banco grande (las 2.045 junturas) antes.
6. **El exportador**: unir los fragmentos con el renglón anterior, quitar las
   llamadas de nota y distinguir comilla de apóstrofo antes de rehacer el banco.
7. **Fragmento «sā-/mippāyam atthaṃ» (140.03–04)**: mirar la imagen.

## 4. QUÉ HAY SIN COMMIT

Todo, fuera del repositorio, para que el IEBH lo coloque si lo aprueba:

- `docs/solucionador/banco-msm/informe-prueba.md`
- `docs/solucionador/banco-msm/propuestas-escaleras-53.md`
- `docs/solucionador/banco-msm/resultados-prueba.tsv`
- `docs/solucionador/banco-msm/guiones/` (`probar_banco_msm.py`,
  `casos_especiales.py`, `canon_msm.py`, `escribir_entregables.py`)
- este briefing

Los guiones esperan las rutas del entorno de la sesión (los repositorios
clonados y el OSBCT con sólo los 40 volúmenes de la Pāḷi); para correrlos en
este Mac hay que cambiar las rutas fijas de `escribir_entregables.py` y
`casos_especiales.py`.
