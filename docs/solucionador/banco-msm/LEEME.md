# Banco de junturas de Maṇisāramañjūsā (vol. I, pp. 137–146), para el solucionador

*Preparado el 2026-11-27 en el proyecto Abhidhamma (repositorio `bthar-mx/abhidhamma`), a pedido del IEBH, para que este proyecto lo evalúe. Nada de aquí está incorporado al solucionador: decidir si se usa, y cómo, corresponde al IEBH.*

## Qué es

Durante la prueba piloto de corrección de Maṇisāramañjūsā (Sexto Concilio, vol. I, 1964; páginas impresas 137–146 = PDF 146–155), el IEBH corrigió línea por línea, contra el ejemplar impreso, 288 líneas de texto corrido leídas por Claude. Cada línea está escrita de dos maneras: tal como la imprime la edición birmana (palabras unidas) y separada según la **edición moderna** (EM), con las convenciones que el IEBH fijó ese mismo día.

`banco-junturas-msm-I-137-146.tsv` recoge las **255 palabras impresas** que la edición moderna escribe como dos o más voces, cada una con su contexto. Es texto corrido de una ṭīkā del Sexto Concilio con la separación decidida por el IEBH: justamente lo que, según `CLAUDE.md`, le falta al solucionador para pasar de «puede recomponer» a «así se lee aquí».

## Columnas

| columna | contenido |
| --- | --- |
| `id` | `MSM.I.página.línea.n` (página impresa del vol. I) |
| `forma_impresa` | la palabra como la imprime la edición (sin comillas) |
| `forma_separada_EM` | la misma, separada según la edición moderna |
| `categoria` | el tipo de juntura, asignado **por patrón**, no adjudicado (véase abajo) |
| `pagina_pdf`, `pagina_impresa`, `linea` | ubicación en el PDF del Sexto Concilio |
| `estado` | «IEBH: línea corregida por él» (53) o «IEBH: aceptada sin corrección» (202) |
| `linea_completa_EM` | la línea entera, ya corregida, en edición moderna |

**Sobre el estado.** En las 53 líneas que el IEBH escribió de su mano, la separación es decisión suya expresa. En las otras 202 el IEBH leyó la línea y no la corrigió: es una aprobación más débil, que no equivale a una firma caso por caso.

## Convenciones de edición moderna aplicadas (IEBH, 2026-11-26/27)

Registradas en `glossary.md` del proyecto Abhidhamma. Los suttas citados se comprobaron en `kaccayana/01-sandhi-kappa.md`, cuyas secuencias de formación ya dan la forma «(EM)».

- **«ti» citativo siempre aparte**: *natthī ti*, *abhavo ti*, *“…” ti ādi*.
- **niggahīta + iti → *-n ti***, con la *n* dentro de las comillas: *ruppanan ti*, *“cittan” ti* (§31 *Vaggantaṃ vā vagge*: *tan niccutaṃ* (EM)).
- **niggahīta + vocal → *-m* + vocal, separado**: *dassetum āha*, *sabbam eva*, *ādim āha* (§34 *Ma-dā sare*: *tam ahaṃ* (EM)).
- **niggahīta + consonante del grupo → nasal del grupo, separado**: *mahantañ ca*, *Evañ hi* (§31).
- **Elisión entre palabras con apóstrofo**: *sandhāy’ āha*, *pan’ ettha*, *Ten’ eva*, *c’ assa*, *Vuttañ h’ etaṃ*.
- **u → v ante vocal, separado**: *nanv ayaṃ* (§18 *Vam od-udantānaṃ*, por su enunciado).
- ***iti eva* → *tv eva***; tras niggahīta, ***icc eva***; ***cc ādi***. En los dos casos de *tveva* del banco el sentido es *iti eva* (ambos tras una cita), en línea con `docs/solucionador/tveva-dos-lecturas.md`.
- **Enclíticos aparte**: *pi*, *yeva* (*samudāyo pi*, *so yeva*, *ñāṇam pi*); *eva* tras vocal elidida: *paṭhamen’ eva*; *eva* → *’va*: *chandarāgo ’va*.
- **Se mantienen unidas** las formas en que la vocal cambió (*kiñcāpi*, *ceti*) y, por supuesto, los compuestos.

## Cifras por categoría

| categoría (asignada por patrón) | palabras |
| --- | ---: |
| vocal larga + ti | 98 |
| ti citativo (otros) | 46 |
| niggahīta + iti → -n ti (§31) | 42 |
| pi enclítico | 27 |
| niggahīta → m ante vocal (§34) | 18 |
| niggahīta → ñ ante consonante (§31) | 18 |
| elisión con apóstrofo | 12 |
| yeva enclítico | 9 |
| iti + vocal (icc / cc) | 3 |
| u / i → v ante vocal | 3 |

Una palabra puede tener varias junturas de distinta categoría (*cittan” ti ādim āhā ti*), de modo que la suma supera 255.

## Para qué puede servir

1. **Banco de prueba de texto corrido.** La pregunta de siempre —«¿recupera la respuesta conocida?»— aplicada a frases enteras, no a formas sueltas.
2. **La clase de §34 que hoy calla.** `informe-niggahita-m.md` deja *ādimāha* (3.961 apariciones) en «calla (resguardo)». El banco trae esa clase en contexto: *ādim āha*, *dassetum āha*, *sabbam eva*, *tam atthaṃ*, *imam atthaṃ*, *vākyam apekkhitvā*…
3. **Elisiones y enclíticos** en contexto, con la forma moderna ya decidida.

## Salvedades

- **Maṇisāramañjūsā es una ṭīkā, no el Tipiṭaka.** Según el criterio de este proyecto («el Tipiṭaka es la fuente»), el banco muestra cómo escribe una edición del Sexto Concilio y cómo separa el IEBH; no prueba por sí solo lo que lee el canon.
- **No hay escaleras.** El banco da la forma separada, no los componentes restituidos (*pan’ ettha* no dice «pana + ettha») ni la secuencia de suttas. Toda escalera debe proponerse y verificarse con `S.combinar()`, como siempre.
- **La categoría es una etiqueta de trabajo**, deducida de la forma; no es una adjudicación.
- Se omiten las palabras partidas al final de línea y las de líneas cuyas letras no casan.

## Procedencia

Texto corregido: `treatises/abhidhammatthasangaha/msm/reference/msm-vol1-pp137-146.md` y `.tsv` (repositorio Abhidhamma, privado). Informe de la prueba: `docs/msm-pilot-report.md`. Hoja de corrección: https://claude.ai/artifact/G2kVK96xarQNLv5NUgwTBy.
