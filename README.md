# Gramáticas pāḷi — traducciones al español y al inglés

Traducciones de las gramáticas clásicas de la lengua pāḷi, con glosario terminológico común y
concordancia entre las obras. Se leen en <https://gramaticas.buddha-dhamma.net>.

Traductor: Bhikkhu Nandisena (IEBH). Un proyecto del Instituto de Estudios Buddhistas Hispano (IEBH).

## Las obras

| Obra | Carpeta | Contenido | Estado | DOI |
| --- | --- | --- | --- | --- |
| **Kaccāyana-byākaraṇa** | `kaccayana/` | capítulos 1–6, §1–§523 | en curso | [10.5281/zenodo.21948010](https://doi.org/10.5281/zenodo.21948010) |
| **Padarūpasiddhi**, de Buddhappiya, con su **Ṭīkā** | `rupasiddhi/`, `rupasiddhi/tika/` | obra completa, Rū. §1–§684 | 1.1; inglés y español aprobados por el IEBH | [10.5281/zenodo.25879808](https://doi.org/10.5281/zenodo.25879808) |
| **Saddanīti**, de Aggavaṃsa | `saddaniti/padamala/`, `saddaniti/suttamala/` | Padamālā, I–XIV; Suttamālā, XX–XXVIII | 1.3; español aprobado por el IEBH, inglés en borrador | [10.5281/zenodo.25879672](https://doi.org/10.5281/zenodo.25879672) |

En cada carpeta, `nombre.md` es el español y `nombre.en.md` el inglés. La introducción de Padarūpasiddhi y la
de Saddanīti (`introduccion.md`) dicen de qué edición sale el texto, qué fuentes se han usado y cómo se lee
la traducción.

Obras previstas: Nyāsa y Niruttidīpanī.

## Lo demás

| Ruta | Contenido |
| --- | --- |
| `comun/` | glosario, convenciones, guía de estilo y concordancia |
| `recursos/` | datos de las herramientas de estudio: raíces, paradigmas, sandhi, compuestos, verbo |
| `herramientas/` | generadores del sitio y comprobaciones |
| `docs/` | documentos de trabajo |
| `site/` | el sitio publicado (HTML): **salida**, no fuente |

## Convenciones

El glosario es normativo: un término pāḷi se traduce siempre igual en todas las obras. Ver
`comun/convenciones.md`.

«§N» solo es un sutta de la obra que se lee; «Kacc. §N», de Kaccāyana; «Rū. §N», de Padarūpasiddhi. Saddanīti se cita
por la página de la edición de Helmer Smith. Las concordancias están en `comun/concordancia.json`.

## Cómo citar

Cada obra tiene su DOI, en la tabla de arriba; es el que remite siempre a la versión más reciente. Por ejemplo:

> Bhikkhu Nandisena (IEBH). *Padarūpasiddhi de Buddhappiya, con su Ṭīkā — traducción al
> inglés y al español*. Versión 1.1, 2027. <https://doi.org/10.5281/zenodo.25879808>

## Publicación

El sitio se sirve desde Cloudflare Workers, conectado a este repositorio: cada envío a `main` publica. Sólo se
publica `./site` (`wrangler.jsonc`).

## Licencia

Copyright © 2026–2027 Instituto de Estudios Buddhistas Hispano (IEBH).

Las traducciones, las notas y los documentos propios de este repositorio se publican bajo [Creative Commons
Atribución-NoComercial-SinDerivadas 4.0 Internacional](https://creativecommons.org/licenses/by-nc-nd/4.0/deed.es) (CC BY-NC-ND 4.0). El texto legal está en `LICENSE`.
Este material puede ser reproducido para uso personal y distribuido de forma gratuita.

- **Las marcas no van en la licencia.** Reproducir el texto no autoriza a usar el logotipo ni el nombre del IEBH.
- **Las obras ajenas conservan la suya.** El Digital Pāḷi Dictionary se publica bajo CC BY-NC-SA. Los textos de
  GRETIL (`docs/fuentes/gretil/`) conservan la atribución y las condiciones de su cabecera. Lo mismo vale para lo
  tomado de Ven. A. Thitzana y de otras obras, señalado en cada caso.

## Textos relacionados

Corpus del Sexto Concilio: <https://buddha-dhamma.net> · <https://github.com/bthar-mx/OSBCT>
