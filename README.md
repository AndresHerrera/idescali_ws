# IDESCali WMS/WFS - QGIS Plugin v0.3

Plugin de QGIS para consultar y cargar los servicios WMS y WFS de la Infraestructura de Datos Espaciales de Santiago de Cali (IDESC).

QGIS plugin to browse and load WMS and WFS services from the Spatial Data Infrastructure of Santiago de Cali (IDESC).

https://idesc.cali.gov.co/

## Captura / Screenshot

![Captura pantalla 1](screenshot.png)

## Español

El complemento se abre desde **Web → IDESC**:

- **Servicios WMS y WFS**: catálogo de capas, con el icono de IDESC y un botón en la barra de herramientas
- **Configurar**: direcciones de los servicios
- **Acerca de**: aviso de uso y contacto de IDESC

Con el catálogo usted puede:

- Recorrer las capas agrupadas por tema
- Buscar por nombre, tema o nombre técnico
- Ver solo las capas que publican WFS
- Localizar la extensión de una capa o de un grupo
- Agregar la capa como imagen WMS o, cuando existe, como datos vectoriales WFS

### Configuración de servicios

**Configurar** guarda las direcciones en `servicios_idesc.json`, en la carpeta del plugin. Puede indicar una dirección por línea; el plugin prueba cada una, en orden, hasta que responda.

- `wms`: servicios WMS
- `wfs`: servicios WFS
- `tree_url`: JSON del árbol de capas
- `catalog_url`: JSON del catálogo

Si el árbol o el catálogo no responden, se usa la copia incluida en `data/`.

### Idioma

La interfaz sigue el idioma de QGIS. Los textos están en español y en inglés.

### Aviso

La información facilita la consulta normativa y cartográfica del municipio. Ante dudas, imprecisiones o para conceptos y documentos oficiales, use y cite la fuente oficial: el Acuerdo 0373 de 2014, su cartografía oficial y sus documentos anexos.

Más información: idesc@cali.gov.co — https://idesc.cali.gov.co/

### Requerimientos

- QGIS 3.x


## English

Open the plugin from **Web → IDESC**:

- **WMS and WFS Services**: layer catalog, with the IDESC icon and a toolbar button
- **Configure**: service addresses
- **About**: usage notice and IDESC contact

From the catalog you can:

- Browse layers grouped by theme
- Search by name, theme or technical name
- Show only layers that publish WFS
- Locate the extent of a layer or a group
- Add the layer as a WMS image or, when available, as WFS vector data

### Service configuration

**Configure** stores the addresses in `servicios_idesc.json`, inside the plugin folder. Enter one address per line; the plugin tries each one, in order, until one responds.

- `wms`: WMS services
- `wfs`: WFS services
- `tree_url`: layer-tree JSON
- `catalog_url`: catalog JSON

If the tree or the catalog does not respond, the copy shipped in `data/` is used.

### Language

The interface follows the QGIS language. Texts are available in Spanish and English.

### Notice

The information makes the municipality's regulatory and cartographic data easier to consult. If there are doubts, inaccuracies, or when issuing official opinions or documents, use and cite the official source: Agreement 0373 of 2014, its official cartography and its annexes.

More information: idesc@cali.gov.co — https://idesc.cali.gov.co/

### Requirements

- QGIS 3.x

## Créditos / Credits

Code based on the [Bhuvan ISRO's Geoportal QGIS plugin](https://github.com/brenykurien/bhuvan_web_services).

Desarrollado por / Developed by: Andres Herrera - fandresherrera@hotmail.com
