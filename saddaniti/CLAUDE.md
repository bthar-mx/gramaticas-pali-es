# Saddanīti Pāḷi–Español — instrucciones de esta carpeta

Complementan el `CLAUDE.md` de la raíz, que sigue mandando en todo lo común
(idioma, glosario, convenciones, publicación, nada de git). Aquí, sólo lo que
es propio del Saddanīti.

## Qué se traduce

El *Saddanīti* de Aggavaṃsa (Pagan, 1154), sus dos partes gramaticales, al
español y al inglés:

| Parte | Capítulos (numeración de toda la obra) | Carpeta |
| --- | --- | --- |
| Padamālā | 1–14 | `saddaniti/padamala/` |
| Suttamālā | XX–XXVIII (1.347 suttas numerados en XX–XXVI; XXVII y XXVIII sin numerar) | `saddaniti/suttamala/` |

La Dhātumālā (15–19) queda fuera; se consulta a través de `/recursos/raices/`.
Público: estudiantes de pāḷi con formación buddhista, hispanohablantes y
anglohablantes.

## La edición inglesa

Como en Kaccāyana (sesión 45; memorando
`docs/ingles/memo-sandhi-en-glosario-y-desviaciones.md`):

- **Dos maestros por capítulo**, con la misma estructura: `NN-nombre.md`
  (español) y `NN-nombre.en.md` (inglés), en `saddaniti/padamala/` o
  `saddaniti/suttamala/`. Salen en `/saddaniti/…` y `/en/saddaniti/…`, con
  botón ES/EN y hreflang.
- **El español va primero y es la referencia**: se traduce del pāḷi al
  español, el IEBH lo aprueba, y el inglés se hace después siguiendo al
  español aprobado. Las dos ediciones dicen lo mismo: mismos ejemplos, mismas
  notas, misma numeración; una nota nueva o una corrección se lleva a las dos.
- **Glosario inglés fijo**: el de Kaccāyana (memorando citado, §2, y la
  terminología de los kāraka: starting point, recipient, place, instrument,
  object, subject, possessor; *kvaci / vā / navā* = sometimes / optionally /
  occasionally). Un término nuevo se propone y se añade, no se improvisa.
- Donde exista una traducción inglesa publicada de un pasaje, no se copia: se
  cita, y la nuestra sigue al español.
- Sin artículo ante títulos de obras también en inglés («according to
  Rūpasiddhi»).
- Mientras el IEBH no revise el inglés, la página lo dice: «The English is a
  draft translation of the Spanish».

## Las fuentes y su autoridad

1. **Suttamālā: la edición de Helmer Smith** (vol. III, Lund 1930; reimpr. PTS
   2001), pp. 603–928. Transcripción del IEBH, página por página, en
   `docs/fuentes/saddaniti/suttamala/` (un archivo por capítulo y `paginas/`),
   **primera pasada sin revisar**, con unas 730 marcas DUDA. Cada lectura que
   se traduzca se coteja antes con la imagen del escaneo
   (`docs/fuentes/saddaniti/Saddaniti-Suttamala-Smith-PTS2001.pdf`).
2. **Padamālā: el texto del Sexto Concilio** (VRI), en
   `docs/fuentes/saddaniti/Saddaniti-padamala.md` («[p. N]» = página del PDF
   de la VRI). Se coteja con Smith, vols. I–II
   (`recursos/saddaniti/saddaniti-smith-01.pdf`, `-02.pdf`).
3. **Página impresa ↔ hoja del PDF de Smith**: `python3 herramientas/pagina_saddaniti.py N`.
   No se calcula a mano (el desfase cambia de volumen a volumen).
4. **Cita**: «Sad. (Smith p. N)», y la línea cuando haga falta («p. 755,11–15»).
   El número de sutta de Smith va como «Sad. §N».
5. **El aparato de Smith** da la concordancia con Kaccāyana (`Kc`), Rūpasiddhi
   (`Rūp`) y Nyāsa (`Mmd`), y la referencia canónica de cada ejemplo. Se
   aprovecha; la concordancia existente está en
   `comun/concordancia-sadd-kac-sandhi.json` y `comun/concordancia.json`.
6. Las citas «ns:» del aparato son del nissaya birmano: se señalan como tales.
7. bhaddacak.github.io (/saddsut, /saddpad) sirve para ENCONTRAR, nunca para
   citar, y su texto no entra en el repositorio (CC BY-NC-ND).
8. Fuentes secundarias, siempre rotuladas: las clases de Sayadaw U Issariya
   sobre el Catupadavibhāga (cap. XXVII) — «según U Issariya (clase N)»; las de
   U Sīlānanda; Kaccāyana (traducción del IEBH), Rūpasiddhi, Niruttidīpanī,
   Moggallāna, Abhidhānappadīpikā. Lo de Ven. A. Thitzana, señalado como suyo.

## DERECHOS: NADA DE SMITH SE PUBLICA ANTES DEL 1-1-2027

La transcripción de Smith es de uso privado hasta el **1 de enero de 2027**
(`.gitignore` la excluye). Hasta esa fecha no se publica nada que reproduzca
su texto o su aparato. Lo que se prepare antes queda en esta carpeta sin
publicar, y se le recuerda al IEBH al proponer la primera publicación.

## La regla que va primero

El Tipiṭaka es la fuente; el Saddanīti, como Kaccāyana, es la autoridad que lo
EXPLICA, no la que lo autoriza. Cada ejemplo canónico se busca en el texto del
Sexto Concilio antes de publicarlo; si no aparece, se dice.

## Reglas propias

- Aggavaṃsa discute a menudo con Kaccāyana («amhākaṃ mate…»): su postura se
  traduce como suya, y se anota el sutta de Kaccāyana al que responde, con su
  § y enlace a la traducción del IEBH.
- Donde Smith y la VRI difieren, se informa la variante; no se elige en
  silencio.
- El pāḷi citado en el sitio, con los sandhis «según la edición moderna», como
  en Kaccāyana y Rūpasiddhi del IEBH; Smith imprime el circunflejo de sandhi
  (`câhaṃ`): en la transcripción se conserva, en la traducción no.
- Formato de la Suttamālā: un bloque por sutta — número y sutta en pāḷi
  (negrita), página de Smith, concordancia (Kacc. §, Rū. §), vutti y ejemplos
  en pāḷi con su traducción, referencias canónicas y notas.

## Estado

- **2026-12-19**: carpetas creadas; se añade la edición inglesa a la meta. Piloto acordado: **Suttamālā, cap. XX
  (Sandhikappa), Smith pp. 603–641, suttas 1–191**; el piloto, los primeros
  diez suttas. La transcripción de ese capítulo tiene 36 marcas DUDA.
