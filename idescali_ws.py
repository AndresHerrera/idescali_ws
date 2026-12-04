# -*- coding: utf-8 -*-
"""
/***************************************************************************
 IDESCaliWebServices
 Este plugin abre el catálogo WMS/WFS de la Infraestructura de Datos
 Espaciales de Santiago de Cali (IDESC).
 Code based in Bhuvan ISRO's Geoportal QGIS plugin: https://github.com/brenykurien/bhuvan_web_services
        -------------------
        begin                : 2020-01-10
        git sha              : $Format:%H$
        copyright            : (C) 2020 by Andres Herrera
        email                : fandresherrera@hotmail.com
 ***************************************************************************/

/***************************************************************************
 *                                                                         *
 *   This program is free software; you can redistribute it and/or modify  *
 *   it under the terms of the GNU General Public License as published by  *
 *   the Free Software Foundation; either version 2 of the License, or     *
 *   (at your option) any later version.                                   *
 *                                                                         *
 ***************************************************************************/
"""
from qgis.PyQt.QtCore import QSettings, QTranslator, QCoreApplication, Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QAction, QMessageBox, QHeaderView, QProgressBar, QTreeWidgetItem
)
from qgis.core import (
    Qgis, QgsApplication, QgsCsException, QgsRasterLayer, QgsVectorLayer,
    QgsProject, QgsMessageLog, QgsDataSourceUri, QgsRectangle,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform
)
from .info_dialog import InfoDialog
from .com.map.ServiceUrlMap import service_url_map
from .com.enum.Service import Service
from .com.enum.ServiceType import ServiceType
from .com.map.ServiceTextMap import service_text_map
from .com.map.ServiceTypeMap import service_type_map
from .com.catalog.layer_groups import (
    load_catalog, load_geovisor_tree, fetch_wfs_names,
    organize_wms_layers
)
from .endpoints import (
    DEFAULT_CATALOG, DEFAULT_TREE, DEFAULT_WFS, DEFAULT_WMS,
    config_path, load_endpoints, save_endpoints
)
from .endpoints_dialog import EndpointsDialog
from . import resources

resources.qInitResources()
from .idescaliws_dialog import IDESCaliWebServicesDialog
import os.path
from owslib.wms import WebMapService
from owslib.wmts import WebMapTileService

ROLE_NAME = Qt.ItemDataRole.UserRole
ROLE_GROUP = Qt.ItemDataRole.UserRole + 1


class IDESCaliWebServices:

    def __init__(self, iFace):
        self.iFace = iFace
        self.plugin_dir = os.path.dirname(__file__)
        locale_value = QSettings().value('locale/userLocale')
        if locale_value:
            locale = locale_value[0:2] if len(locale_value) >= 2 else 'es'
        else:
            locale = 'es'

        locale_path = os.path.join(
            self.plugin_dir,
            'i18n',
            'IDESCaliWebServices_{}.qm'.format(locale))

        if os.path.exists(locale_path):
            self.translator = QTranslator()
            self.translator.load(locale_path)
            QCoreApplication.installTranslator(self.translator)

        self.locale = locale

        self.dlg = IDESCaliWebServicesDialog()
        self.dlginfo = InfoDialog()
        self._translate_ui()
        self.generatedService = None
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.setGeometry(950, 500, 200, 25)
        self.actions = []
        self.first_start = None
        self.geovisor = {'themes': [], 'layers': []}
        self.catalog_by_name = {}
        (
            self.wms_urls, self.wfs_urls, self.tree_urls, self.catalog_urls
        ) = load_endpoints(self.plugin_dir)
        self.service_meta = {'wfs': self.wfs_urls[0]}
        self.wfs_names = set()
        self.wfs_error = ''
        self.layer_details = {}
        self.placement_by_name = {}

    def tr(self, message):
        """Traduce un mensaje usando el sistema de traducción de Qt o traducciones manuales"""
        translated = QCoreApplication.translate('IDESCaliWebServices', message)

        locale = getattr(self, 'locale', None)
        if translated == message and locale == 'en':
            translations = {
                "Servicios WMS y WFS - Geoportal IDESC - v0.3": "WMS and WFS Services - IDESC Geoportal - v0.3",
                "Filtrar por grupo:": "Filter by group:",
                "Buscar capa:": "Search layer:",
                "Solo capas con WFS": "Only layers with WFS",
                "Capa(s) seleccionadas:": "Selected layer(s):",
                "Limpiar selección": "Clear selection",
                "Localizar": "Locate",
                "Cancelar": "Cancel",
                "&Agregar WMS": "&Add WMS",
                "Agregar &WFS": "Add &WFS",
                "Capas disponibles: 0": "Available layers: 0",
                "Capas: ": "Layers: ",
                " · Visibles: ": " · Visible: ",
                " · Con WFS: ": " · With WFS: ",
                " · WFS no disponible": " · WFS unavailable",
                "Acerca de": "About",
                "Este plugin de QGIS permite acceder a los servicios WMS y WFS de la Infraestructura de Datos Espaciales de Santiago de Cali (IDESC) para consultar su información normativa y cartográfica. Ante dudas, inquietudes o posibles imprecisiones, y para expedir conceptos normativos o documentos oficiales, se debe usar y citar la fuente oficial: el Acuerdo 0373 de 2014, su cartografía oficial y sus documentos anexos.":
                    "This QGIS plugin provides access to the WMS and WFS services of the Spatial Data Infrastructure of Santiago de Cali (IDESC) in order to consult its regulatory and cartographic information. If there are doubts, concerns or possible inaccuracies, and when issuing official opinions or documents, the official source must be used and cited: Agreement 0373 of 2014, its official cartography and its annexes.",
                "Para más información, escriba a": "For more information, write to",
                "Aceptar": "OK",
                "Capa": "Layer",
                "Nombre técnico": "Technical name",
                "Datos": "Data",
                "Todos": "All",
                "ERROR:": "ERROR:",
                "Localizar": "Locate",
                "No se puede cargar este servicio en este momento.": "Cannot load this service at this time.",
                "No se puede acceder a este servicio en este momento.": "Cannot access this service at this time.",
                "Imposible cargar las capas ": "Unable to load layers ",
                "en este momento.": "at this time.",
                "Mensaje:": "Message:",
                "Se agregaron las capas WMS.": "WMS layers were added.",
                "Se agregaron las capas WFS. Use la tabla de atributos para consultar los datos.":
                    "WFS layers were added. Use the attribute table to query the data.",
                "Ya estaban en el proyecto: ": "Already in the project: ",
                "Estas capas ya están en el proyecto: ": "These layers are already in the project: ",
                "No selecciono ninguna capa para cargar": "No layer selected to load",
                "Seleccione al menos una capa.": "Select at least one layer.",
                "Seleccione una capa o un grupo para localizar.": "Select a layer or a group to locate.",
                "Las capas seleccionadas no publican una extensión geográfica.":
                    "The selected layers do not publish a geographic extent.",
                "Extensión localizada en el mapa.": "Extent located on the map.",
                "Estas capas no tienen servicio WFS: ": "These layers have no WFS service: ",
                "Ninguna capa seleccionada tiene servicio WFS.": "None of the selected layers has a WFS service.",
                "WFS indica que la capa se puede cargar como datos vectoriales.":
                    "WFS means the layer can be loaded as vector data.",
                "IDESC": "IDESC",
                "Servicios WMS y WFS": "WMS and WFS Services",
                "Configurar": "Configure",
                "Configurar endpoints IDESC": "Configure IDESC endpoints",
                "Endpoints WMS": "WMS endpoints",
                "Endpoints WFS": "WFS endpoints",
                "Árbol de capas (tree_url)": "Layer tree (tree_url)",
                "Catálogo (catalog_url)": "Catalog (catalog_url)",
                "Un endpoint por línea. El plugin prueba cada uno, en orden, hasta que responda.":
                    "One endpoint per line. The plugin tries each one, in order, until one responds.",
                "Archivo: ": "File: ",
                "Guardar": "Save",
                "Restaurar predeterminados": "Restore defaults",
                "Indique al menos un endpoint WMS, uno WFS, el árbol y el catálogo.":
                    "Enter at least one WMS endpoint, one WFS endpoint, the layer tree and the catalog.",
                "Cada endpoint debe comenzar por http:// o https://.":
                    "Each endpoint must start with http:// or https://.",
                "Endpoints guardados. El catálogo se actualizó.":
                    "Endpoints saved. The catalog was updated.",
                "Sin datos WFS": "No WFS data",
                "\nWFS: datos vectoriales disponibles": "\nWFS: vector data available",
                "\nSin servicio WFS": "\nNo WFS service",
            }
            return translations.get(message, message)

        return translated

    def _translate_ui(self):
        """Traduce los textos de la interfaz de usuario"""
        self.dlg.setWindowTitle(self.tr("Servicios WMS y WFS - Geoportal IDESC - v0.3"))
        self.dlg.workspace_label.setText(self.tr("Filtrar por grupo:"))
        self.dlg.search_label.setText(self.tr("Buscar capa:"))
        self.dlg.wfs_only_check.setText(self.tr("Solo capas con WFS"))
        self.dlg.layer_label.setText(self.tr("Capa(s) seleccionadas:"))
        self.dlg.clear_button.setText(self.tr("Limpiar selección"))
        self.dlg.locate_button.setText(self.tr("Localizar"))
        self.dlg.close_button.setText(self.tr("Cancelar"))
        self.dlg.add_button.setText(self.tr("&Agregar WMS"))
        self.dlg.add_wfs_button.setText(self.tr("Agregar &WFS"))
        self.dlg.label_conteo.setText(self.tr("Capas disponibles: 0"))
        self.dlg.tree_widget.setHeaderLabels([
            self.tr("Capa"), self.tr("Nombre técnico"), self.tr("Datos")
        ])
        self.dlg.tree_widget.headerItem().setToolTip(
            2, self.tr("WFS indica que la capa se puede cargar como datos vectoriales.")
        )

        self.dlginfo.setWindowTitle(self.tr("Acerca de"))
        about_text = self.tr(
            "Este plugin de QGIS permite acceder a los servicios WMS y WFS de la Infraestructura de Datos Espaciales de Santiago de Cali (IDESC) para consultar su información normativa y cartográfica. Ante dudas, inquietudes o posibles imprecisiones, y para expedir conceptos normativos o documentos oficiales, se debe usar y citar la fuente oficial: el Acuerdo 0373 de 2014, su cartografía oficial y sus documentos anexos."
        )
        contact_text = self.tr("Para más información, escriba a")
        self.dlginfo.label_2.setText(
            '<html><head/><body><p>' + about_text + '</p>'
            '<p>' + contact_text +
            ' <a href="mailto:idesc@cali.gov.co">'
            '<span style=" text-decoration: underline; color:#0000ff;">idesc@cali.gov.co</span></a>.</p>'
            '<p><a href="https://idesc.cali.gov.co/">'
            '<span style=" text-decoration: underline; color:#0000ff;">https://idesc.cali.gov.co/</span></a></p>'
            '</body></html>'
        )
        self.dlginfo.label_2.setOpenExternalLinks(True)
        self.dlginfo.ok_dialog.setText(self.tr("Aceptar"))

    def add_action(
            self,
            icon_path,
            text,
            callback,
            enabled_flag=True,
            add_to_menu=True,
            add_to_toolbar=True,
            status_tip=None,
            whats_this=None,
            parent=None):

        icon = icon_path if isinstance(icon_path, QIcon) else QIcon(icon_path)
        action = QAction(icon, text, parent)
        action.triggered.connect(callback)
        action.setEnabled(enabled_flag)

        if status_tip is not None:
            action.setStatusTip(status_tip)

        if whats_this is not None:
            action.setWhatsThis(whats_this)

        if add_to_toolbar:
            self.iFace.addToolBarIcon(action)

        if add_to_menu:
            self.iFace.addPluginToWebMenu(self.tr("IDESC"), action)

        self.actions.append(action)

        return action

    def initGui(self):
        self.add_all_action()
        self.dlg.help_button.clicked.connect(self.openDlgInfo)
        self.dlg.close_button.clicked.connect(self.closeDlg)
        self.dlg.search_box.textEdited.connect(self.apply_filters)
        self.dlg.workspace_combo.currentTextChanged.connect(self.apply_filters)
        self.dlg.wfs_only_check.stateChanged.connect(self.apply_filters)
        self.dlg.tree_widget.itemChanged.connect(self._on_item_changed)
        self.dlg.tree_widget.itemDoubleClicked.connect(self.locateItem)
        self.dlg.add_button.clicked.connect(self.loadWebService)
        self.dlg.add_wfs_button.clicked.connect(self.loadWfsService)
        self.dlg.locate_button.clicked.connect(self.locateChecked)
        self.dlg.clear_button.clicked.connect(self.clearSelectedLayers)
        self.dlg.finished.connect(self._cleanup_dialog)
        self.dlginfo.ok_dialog.released.connect(self.closeAbout)
        self._configure_tree()
        self.first_start = True

    def _theme_icon(self, name):
        icon = QgsApplication.getThemeIcon('/' + name)
        if icon.isNull():
            icon = QIcon(':/images/themes/default/' + name)
        return icon

    def _mark_idesc_menu(self):
        title = self.tr("IDESC")
        for action in self.iFace.webMenu().actions():
            menu = action.menu()
            if menu is not None and menu.title() == title:
                menu.setIcon(QIcon(':/plugins/idescali_ws/icon.png'))
                return

    def unload(self):
        """Removes the plugin menu item and icon from QGIS GUI."""
        menu_name = self.tr("IDESC")
        for action in self.actions:
            self.iFace.removePluginWebMenu(menu_name, action)
            self.iFace.removeToolBarIcon(action)

    def run(self):
        if self.generatedService is None or self.generatedService.web_map_service is None:
            return
        self.dlg.search_box.blockSignals(True)
        self.dlg.search_box.clear()
        self.dlg.search_box.blockSignals(False)
        self.dlg.wfs_only_check.blockSignals(True)
        self.dlg.wfs_only_check.setChecked(False)
        self.dlg.wfs_only_check.blockSignals(False)
        self.fill_tree(self.generatedService.web_map_service.contents)
        self.dlg.show()
        self.dlg.exec()

    def run_0(self):
        self.loadServiceList(Service.IDESCaliDataset.value)
        self.run()

    def add_all_action(self):
        icon_path = ':/plugins/idescali_ws/icon.png'
        parent = self.iFace.mainWindow()

        self.add_action(icon_path,
                        text=self.tr("Servicios WMS y WFS"),
                        callback=self.run_0,
                        whats_this=str(Service.IDESCaliDataset.value),
                        parent=parent)
        self.add_action(self._theme_icon('mActionOptions.svg'),
                        text=self.tr("Configurar"),
                        callback=self.configure_endpoints,
                        add_to_toolbar=False,
                        parent=parent)
        self.add_action(self._theme_icon('mIconInfo.svg'),
                        text=self.tr("Acerca de"),
                        callback=self.openDlgInfo,
                        add_to_toolbar=False,
                        parent=parent)
        self._mark_idesc_menu()

    def loadServiceList(self, service_id: int):
        self.generatedService = WebMapServiceClass(service_id)
        if self.wms_urls:
            self.generatedService.service_url = self.wms_urls[0]
        self.bar.show()
        QCoreApplication.processEvents()
        loaded = False
        if self.generatedService.service_type == ServiceType.WebMapService.value:
            last_error = None
            for url in self.wms_urls:
                try:
                    wms = WebMapService(url)
                    self.generatedService.service_url = url
                    self.generatedService.setWebMapService(wms)
                    loaded = True
                    break
                except Exception as exc:
                    last_error = exc
            if not loaded:
                QMessageBox.information(
                    None, self.tr("ERROR:"),
                    self.tr('No se puede cargar este servicio en este momento.') + ' ' + str(last_error)
                )
        elif self.generatedService.service_type == ServiceType.WebMapTileService.value:
            try:
                wmts = WebMapTileService(self.generatedService.service_url)
                self.generatedService.setWebMapService(wmts)
                loaded = True
            except Exception as exc:
                QMessageBox.information(
                    None, self.tr("ERROR:"),
                    self.tr('No se puede acceder a este servicio en este momento.') + ' ' + str(exc)
                )
        if loaded and self.generatedService.service_type == ServiceType.WebMapService.value:
            self._load_catalog()
            self._load_wfs_names()
        self.bar.close()

    def _load_catalog(self):
        try:
            self.geovisor = load_geovisor_tree(self.plugin_dir, self.tree_urls)
            self.service_meta, self.catalog_by_name = load_catalog(self.plugin_dir, self.catalog_urls)
            if self.wfs_urls:
                self.service_meta['wfs'] = self.wfs_urls[0].split('?', 1)[0]
            if self.wms_urls:
                self.service_meta['wms'] = self.wms_urls[0].split('?', 1)[0]
        except Exception as exc:
            self.geovisor = {'themes': [], 'layers': []}
            self.catalog_by_name = {}
            fallback = self.wfs_urls[0] if self.wfs_urls else DEFAULT_WFS[0]
            self.service_meta = {'wfs': fallback}
            QgsMessageLog.logMessage('Catalogo IDESC: {}'.format(exc), 'IDESCali')

    def _load_wfs_names(self):
        self.wfs_names = set()
        self.wfs_error = ''
        last_error = None
        for url in self.wfs_urls:
            try:
                self.wfs_names = fetch_wfs_names(url)
                self.service_meta['wfs'] = url.split('?', 1)[0]
                return
            except Exception as exc:
                last_error = exc
        self.wfs_error = str(last_error) if last_error else ''
        QgsMessageLog.logMessage('WFS IDESC: {}'.format(self.wfs_error), 'IDESCali')

    def configure_endpoints(self):
        parent = self.dlg if self.dlg.isVisible() else self.iFace.mainWindow()
        dialog = EndpointsDialog(parent)
        dialog.setWindowTitle(self.tr("Configurar endpoints IDESC"))
        dialog.hint_label.setText(self.tr(
            "Un endpoint por línea. El plugin prueba cada uno, en orden, hasta que responda."
        ))
        dialog.wms_label.setText(self.tr("Endpoints WMS"))
        dialog.wfs_label.setText(self.tr("Endpoints WFS"))
        dialog.tree_label.setText(self.tr("Árbol de capas (tree_url)"))
        dialog.catalog_label.setText(self.tr("Catálogo (catalog_url)"))
        dialog.path_label.setText(self.tr("Archivo: ") + config_path(self.plugin_dir))
        dialog.save_button.setText(self.tr("Guardar"))
        dialog.reset_button.setText(self.tr("Restaurar predeterminados"))
        dialog.cancel_button.setText(self.tr("Cancelar"))
        dialog.wms_edit.setPlainText('\n'.join(self.wms_urls))
        dialog.wfs_edit.setPlainText('\n'.join(self.wfs_urls))
        dialog.tree_edit.setPlainText('\n'.join(self.tree_urls))
        dialog.catalog_edit.setPlainText('\n'.join(self.catalog_urls))
        dialog.save_button.clicked.connect(lambda: self._save_endpoints_from(dialog))
        dialog.reset_button.clicked.connect(lambda: self._restore_endpoint_defaults(dialog))
        dialog.cancel_button.clicked.connect(dialog.reject)
        dialog.exec()
        if self.generatedService is None and self.dlg.isVisible():
            self._reload_open_catalog()

    def _reload_open_catalog(self):
        self.loadServiceList(Service.IDESCaliDataset.value)
        if self.generatedService is None or self.generatedService.web_map_service is None:
            return
        self.dlg.search_box.blockSignals(True)
        self.dlg.search_box.clear()
        self.dlg.search_box.blockSignals(False)
        self.dlg.wfs_only_check.blockSignals(True)
        self.dlg.wfs_only_check.setChecked(False)
        self.dlg.wfs_only_check.blockSignals(False)
        self.fill_tree(self.generatedService.web_map_service.contents)

    def _endpoint_lines(self, text):
        return [line.strip() for line in text.splitlines() if line.strip()]

    def _restore_endpoint_defaults(self, dialog):
        dialog.wms_edit.setPlainText('\n'.join(DEFAULT_WMS))
        dialog.wfs_edit.setPlainText('\n'.join(DEFAULT_WFS))
        dialog.tree_edit.setPlainText('\n'.join(DEFAULT_TREE))
        dialog.catalog_edit.setPlainText('\n'.join(DEFAULT_CATALOG))

    def _save_endpoints_from(self, dialog):
        wms = self._endpoint_lines(dialog.wms_edit.toPlainText())
        wfs = self._endpoint_lines(dialog.wfs_edit.toPlainText())
        tree = self._endpoint_lines(dialog.tree_edit.toPlainText())
        catalog = self._endpoint_lines(dialog.catalog_edit.toPlainText())
        if not wms or not wfs or not tree or not catalog:
            QMessageBox.warning(
                dialog, self.tr("ERROR:"),
                self.tr("Indique al menos un endpoint WMS, uno WFS, el árbol y el catálogo.")
            )
            return
        invalid = [url for url in wms + wfs + tree + catalog if not url.lower().startswith(('http://', 'https://'))]
        if invalid:
            QMessageBox.warning(
                dialog, self.tr("ERROR:"),
                self.tr("Cada endpoint debe comenzar por http:// o https://.")
            )
            return
        save_endpoints(self.plugin_dir, wms, wfs, tree, catalog)
        self.wms_urls = wms
        self.wfs_urls = wfs
        self.tree_urls = tree
        self.catalog_urls = catalog
        self.generatedService = None
        dialog.accept()
        self.iFace.messageBar().pushMessage(
            self.tr("Mensaje:"),
            self.tr("Endpoints guardados. El catálogo se actualizó."),
            level=Qgis.MessageLevel.Success,
            duration=5
        )

    def openDlgInfo(self):
        self.dlginfo.show()

    def closeDlg(self):
        self.dlg.close()
        if self.dlginfo:
            self.dlginfo.close()

    def closeAbout(self):
        if self.dlginfo:
            self.dlginfo.close()

    def _cleanup_dialog(self, _result):
        self.dlg.tree_widget.clear()
        self.dlg.layer_name_box.clear()
        self.layer_details = {}
        self.placement_by_name = {}

    def _configure_tree(self):
        tree = self.dlg.tree_widget
        header = tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        tree.setTextElideMode(Qt.TextElideMode.ElideRight)

    def _has_wfs(self, name):
        if name in self.wfs_names:
            return True
        lowered = name.lower()
        for candidate in self.wfs_names:
            if candidate.lower() == lowered:
                return True
        return False

    def _wfs_typename(self, name):
        if name in self.wfs_names:
            return name
        lowered = name.lower()
        for candidate in self.wfs_names:
            if candidate.lower() == lowered:
                return candidate
        return name

    def _as_bbox(self, values):
        try:
            nums = [float(values[i]) for i in range(4)]
        except (TypeError, ValueError, IndexError):
            return None
        if nums[2] <= nums[0] or nums[3] <= nums[1]:
            return None
        return tuple(nums)

    def _is_geographic(self, box):
        return max(abs(box[0]), abs(box[2])) <= 180 and max(abs(box[1]), abs(box[3])) <= 90

    def _layer_bbox(self, layer):
        wgs84 = self._as_bbox(getattr(layer, 'boundingBoxWGS84', None))
        if wgs84 and self._is_geographic(wgs84):
            return wgs84, 'EPSG:4326'
        raw = getattr(layer, 'boundingBox', None)
        candidates = []
        if raw:
            if isinstance(raw, (list, tuple)) and raw and not isinstance(raw[0], (list, tuple)):
                candidates = [raw]
            else:
                candidates = list(raw)
        geographic = None
        for item in candidates:
            if not item or len(item) < 4:
                continue
            box = self._as_bbox(item)
            if not box:
                continue
            crs = str(item[4]) if len(item) > 4 else 'EPSG:4326'
            if '4326' in crs or self._is_geographic(box):
                geographic = (box, 'EPSG:4326' if self._is_geographic(box) else crs)
                break
        if geographic:
            return geographic
        if candidates:
            item = candidates[0]
            box = self._as_bbox(item)
            if box:
                crs = str(item[4]) if len(item) > 4 else 'EPSG:4326'
                return box, crs
        return None, None

    def fill_tree(self, content_ordered_dict):
        layers = list(content_ordered_dict.values())
        self.layer_details = {}
        for layer in layers:
            if not getattr(layer, 'name', None):
                continue
            bbox, bbox_crs = self._layer_bbox(layer)
            abstract = getattr(layer, 'abstract', '') or ''
            if not isinstance(abstract, str):
                abstract = str(abstract)
            crs_options = list(getattr(layer, 'crsOptions', None) or [])
            self.layer_details[layer.name] = {
                'abstract': abstract,
                'bbox': bbox,
                'bbox_crs': bbox_crs,
                'crs': crs_options,
                'wfs': self._has_wfs(layer.name),
            }

        placements = organize_wms_layers(layers, self.catalog_by_name, self.geovisor)
        self.placement_by_name = {}
        tree = self.dlg.tree_widget
        tree.blockSignals(True)
        tree.clear()
        nodes = {}
        groups_in_order = []
        for placement in placements:
            self.placement_by_name[placement.name] = placement
            parent = tree.invisibleRootItem()
            built = []
            for part in placement.parts:
                built.append(part)
                key = tuple(built)
                if key not in nodes:
                    node = QTreeWidgetItem(parent, [part, '', ''])
                    node.setData(0, ROLE_GROUP, part)
                    node.setFlags(node.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                    node.setCheckState(0, Qt.CheckState.Unchecked)
                    font = node.font(0)
                    font.setBold(True)
                    node.setFont(0, font)
                    nodes[key] = node
                    if len(built) == 1:
                        groups_in_order.append(part)
                parent = nodes[key]
            details = self.layer_details.get(placement.name, {})
            wfs_text = 'WFS' if details.get('wfs') else ''
            leaf = QTreeWidgetItem(parent, [placement.label, placement.name, wfs_text])
            leaf.setData(0, ROLE_NAME, placement.name)
            leaf.setFlags(leaf.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            leaf.setCheckState(0, Qt.CheckState.Unchecked)
            tip_parts = [details.get('abstract') or placement.label]
            if details.get('wfs'):
                tip_parts.append(self.tr("\nWFS: datos vectoriales disponibles").strip())
            else:
                tip_parts.append(self.tr("\nSin servicio WFS").strip())
            leaf.setToolTip(0, '\n'.join(tip_parts))
            leaf.setToolTip(1, placement.name)
            details['path'] = placement.path_key
            details['label'] = placement.label
            details['parts'] = list(placement.parts)
        tree.blockSignals(False)
        self._populate_groups(groups_in_order)
        self._configure_tree()
        self.dlg.layer_name_box.clear()
        self.apply_filters()

    def _populate_groups(self, names):
        combo = self.dlg.workspace_combo
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(self.tr("Todos"))
        seen = set()
        for name in names:
            if name not in seen:
                combo.addItem(name)
                seen.add(name)
        combo.setCurrentIndex(0)
        combo.blockSignals(False)

    def _iter_items(self, item=None):
        if item is None:
            item = self.dlg.tree_widget.invisibleRootItem()
        for index in range(item.childCount()):
            child = item.child(index)
            yield child
            for descendant in self._iter_items(child):
                yield descendant

    def _iter_leaves(self, item=None):
        for child in self._iter_items(item):
            if child.data(0, ROLE_NAME):
                yield child

    def _filter_item(self, item, text, wfs_only):
        name = item.data(0, ROLE_NAME)
        if name:
            details = self.layer_details.get(name, {})
            visible = True
            if wfs_only and not details.get('wfs'):
                visible = False
            if visible and text:
                haystack = ' '.join([
                    item.text(0),
                    name,
                    details.get('abstract') or '',
                    details.get('path') or '',
                ]).lower()
                visible = text in haystack
            item.setHidden(not visible)
            return 1 if visible else 0

        visible_count = 0
        for index in range(item.childCount()):
            visible_count += self._filter_item(item.child(index), text, wfs_only)
        item.setHidden(visible_count == 0)
        group_name = item.data(0, ROLE_GROUP) or ''
        item.setText(0, '{} ({})'.format(group_name, visible_count))
        if text and visible_count:
            item.setExpanded(True)
        return visible_count

    def apply_filters(self, *_args):
        if not self.placement_by_name:
            return
        text = self.dlg.search_box.text().strip().lower()
        selected = self.dlg.workspace_combo.currentText()
        todos = self.tr("Todos")
        wfs_only = self.dlg.wfs_only_check.isChecked()
        tree = self.dlg.tree_widget
        tree.blockSignals(True)
        visible = 0
        try:
            root = tree.invisibleRootItem()
            for index in range(root.childCount()):
                top = root.child(index)
                group_name = top.data(0, ROLE_GROUP)
                if selected and selected != todos and group_name != selected:
                    top.setHidden(True)
                    continue
                visible += self._filter_item(top, text, wfs_only)
        finally:
            tree.blockSignals(False)
        self._update_count_label(visible)

    def _update_count_label(self, visible):
        total = len(self.placement_by_name)
        wfs_total = sum(1 for name in self.placement_by_name if self.layer_details.get(name, {}).get('wfs'))
        text = (
            self.tr("Capas: ") + str(total) +
            self.tr(" · Visibles: ") + str(visible) +
            self.tr(" · Con WFS: ") + str(wfs_total)
        )
        if self.wfs_error:
            text += self.tr(" · WFS no disponible")
        self.dlg.label_conteo.setText(text)

    def _checked_leaves(self):
        return [item for item in self._iter_leaves() if item.checkState(0) == Qt.CheckState.Checked]

    def _set_branch_check(self, item, state):
        for index in range(item.childCount()):
            child = item.child(index)
            child.setCheckState(0, state)
            if child.childCount():
                self._set_branch_check(child, state)

    def _sync_parent(self, item):
        while item is not None:
            states = [item.child(index).checkState(0) for index in range(item.childCount())]
            if states and all(state == Qt.CheckState.Checked for state in states):
                item.setCheckState(0, Qt.CheckState.Checked)
            elif not states or all(state == Qt.CheckState.Unchecked for state in states):
                item.setCheckState(0, Qt.CheckState.Unchecked)
            else:
                item.setCheckState(0, Qt.CheckState.PartiallyChecked)
            item = item.parent()

    def _on_item_changed(self, item, column):
        if column != 0:
            return
        tree = self.dlg.tree_widget
        tree.blockSignals(True)
        try:
            state = item.checkState(0)
            if item.childCount():
                if state == Qt.CheckState.PartiallyChecked:
                    state = Qt.CheckState.Checked
                    item.setCheckState(0, state)
                self._set_branch_check(item, state)
            self._sync_parent(item.parent())
        finally:
            tree.blockSignals(False)
        self._refresh_selected_label()

    def _refresh_selected_label(self):
        names = [item.data(0, ROLE_NAME) for item in self._checked_leaves()]
        self.dlg.layer_name_box.setReadOnly(True)
        self.dlg.layer_name_box.setText(', '.join(names))

    def clearSelectedLayers(self):
        tree = self.dlg.tree_widget
        tree.blockSignals(True)
        try:
            for item in self._iter_items():
                item.setCheckState(0, Qt.CheckState.Unchecked)
        finally:
            tree.blockSignals(False)
        self.dlg.layer_name_box.clear()

    def _target_items(self, preferred=None):
        if preferred is not None:
            if preferred.data(0, ROLE_NAME):
                return [preferred]
            return list(self._iter_leaves(preferred))
        checked = self._checked_leaves()
        if checked:
            return checked
        current = self.dlg.tree_widget.currentItem()
        if current is None:
            return []
        if current.data(0, ROLE_NAME):
            return [current]
        return list(self._iter_leaves(current))

    def locateChecked(self):
        self._locate(None)

    def locateItem(self, item, _column):
        self._locate(item)

    def _locate(self, preferred):
        items = self._target_items(preferred)
        if not items:
            QMessageBox.information(
                self.dlg, self.tr("Localizar"),
                self.tr("Seleccione una capa o un grupo para localizar.")
            )
            return
        located = self._zoom_to_items(items)
        if not located:
            QMessageBox.information(
                self.dlg, self.tr("Localizar"),
                self.tr("Las capas seleccionadas no publican una extensión geográfica.")
            )
            return
        self.iFace.messageBar().pushMessage(
            self.tr("Mensaje:"),
            self.tr("Extensión localizada en el mapa."),
            level=Qgis.MessageLevel.Success,
            duration=3
        )

    def _zoom_to_items(self, items):
        canvas = self.iFace.mapCanvas()
        destination = canvas.mapSettings().destinationCrs()
        union = None
        for item in items:
            name = item.data(0, ROLE_NAME)
            details = self.layer_details.get(name) or {}
            bbox = details.get('bbox')
            if not bbox:
                continue
            rect = QgsRectangle(bbox[0], bbox[1], bbox[2], bbox[3])
            source = QgsCoordinateReferenceSystem(details.get('bbox_crs') or 'EPSG:4326')
            if not source.isValid():
                source = QgsCoordinateReferenceSystem('EPSG:4326')
            if destination.isValid() and source != destination:
                transform = QgsCoordinateTransform(source, destination, QgsProject.instance())
                rect = self._transform_extent(transform, rect)
                if rect is None:
                    continue
            if union is None:
                union = QgsRectangle(rect)
            else:
                union.combineExtentWith(rect)
        if union is None or union.isEmpty():
            return False
        union.scale(1.08)
        canvas.setExtent(union)
        canvas.refresh()
        return True

    def _transform_extent(self, transform, rect):
        try:
            return transform.transformBoundingBox(rect)
        except QgsCsException:
            return None

    def _checked_layer_names(self):
        return [item.data(0, ROLE_NAME) for item in self._checked_leaves()]

    def _uri_param(self, source, key):
        source = source or ''
        value = ''
        try:
            uri = QgsDataSourceUri()
            uri.setEncodedUri(source)
            value = uri.param(key) or ''
        except (TypeError, ValueError, AttributeError):
            value = ''
        if value:
            return value
        try:
            return QgsDataSourceUri(source).param(key) or ''
        except (TypeError, ValueError, AttributeError):
            return ''

    def _project_service_names(self):
        found = {'wms': set(), 'wfs': set()}
        for layer in QgsProject.instance().mapLayers().values():
            marker = layer.customProperty('idesc_layer_key', '') or ''
            if isinstance(marker, str) and ':' in marker:
                kind, technical = marker.split(':', 1)
                if kind in found and technical:
                    found[kind].add(technical)
            provider = (layer.providerType() or '').lower()
            source = layer.source() or ''
            if provider == 'wms':
                for technical in self._uri_param(source, 'layers').split(','):
                    technical = technical.strip()
                    if technical:
                        found['wms'].add(technical)
            elif provider == 'wfs':
                technical = self._uri_param(source, 'typename').strip()
                if technical:
                    found['wfs'].add(technical)
        return found

    def _preview_labels(self, labels):
        preview = ', '.join(labels[:8])
        if len(labels) > 8:
            preview += '…'
        return preview

    def _finish_load(self, added, skipped, success_message):
        if added or skipped:
            self.clearSelectedLayers()
        if added:
            text = self.tr(success_message)
            if skipped:
                text += ' ' + self.tr("Ya estaban en el proyecto: ") + self._preview_labels(skipped)
            self.iFace.messageBar().pushMessage(
                self.tr("Mensaje:"),
                text,
                level=Qgis.MessageLevel.Success,
                duration=5
            )
            return
        if skipped:
            QMessageBox.information(
                self.dlg, self.tr("Mensaje:"),
                self.tr("Estas capas ya están en el proyecto: ") + self._preview_labels(skipped)
            )

    def _ensure_groups(self, parts):
        node = QgsProject.instance().layerTreeRoot()
        for name in parts:
            found = node.findGroup(name)
            if found is None:
                found = node.addGroup(name)
            found.setExpanded(True)
            node = found
        return node

    def _place_layer(self, layer, parts):
        QgsProject.instance().addMapLayer(layer, False)
        self._ensure_groups(parts).addLayer(layer)

    def _wms_base_url(self):
        url = ''
        if self.generatedService is not None and self.generatedService.service_url:
            url = self.generatedService.service_url
        elif self.wms_urls:
            url = self.wms_urls[0]
        return url.split('?', 1)[0]

    def _wms_data_source(self, layer_name, crs_options):
        epsg_4326 = 'EPSG:4326'
        url = 'contextualWMSLegend=0'
        chosen = epsg_4326
        if crs_options:
            if epsg_4326 in crs_options:
                chosen = epsg_4326
            else:
                chosen = crs_options[0]
        url += '&crs=' + chosen
        if self.generatedService.service_type == ServiceType.WebMapTileService.value:
            url += '&tileMatrixSet=' + chosen
        url += '&dpiMode=7&featureCount=10&format=image/png&styles'
        url += '&layers=' + layer_name
        url += '&url=' + self._wms_base_url()
        return url

    def loadWebService(self):
        names = self._checked_layer_names()
        if not names:
            QMessageBox.information(self.dlg, self.tr("ERROR:"), self.tr("Seleccione al menos una capa."))
            return
        self.bar.show()
        QCoreApplication.processEvents()
        added = 0
        skipped = []
        present = self._project_service_names()
        try:
            for name in names:
                details = self.layer_details.get(name, {})
                label = details.get('label') or name
                if name in present['wms']:
                    skipped.append(label)
                    continue
                url = self._wms_data_source(name, details.get('crs') or [])
                layer = QgsRasterLayer(url, label, 'wms')
                if not layer.isValid():
                    QMessageBox.information(
                        self.dlg, self.tr("ERROR:"),
                        self.tr('Imposible cargar las capas ') + label + ' ' + self.tr('en este momento.')
                    )
                    continue
                abstract = details.get('abstract') or ''
                if abstract and hasattr(layer, 'setAbstract'):
                    layer.setAbstract(abstract)
                layer.setCustomProperty('idesc_layer_key', 'wms:' + name)
                self._place_layer(layer, details.get('parts') or [])
                present['wms'].add(name)
                added += 1
        finally:
            self.bar.close()
        self._finish_load(added, skipped, "Se agregaron las capas WMS.")

    def _wfs_uri(self, type_name, crs):
        uri = QgsDataSourceUri()
        configured = self.wfs_urls[0] if self.wfs_urls else DEFAULT_WFS[0]
        base = (self.service_meta.get('wfs') or configured).split('?', 1)[0]
        uri.setParam('url', base)
        uri.setParam('typename', type_name)
        uri.setParam('version', 'auto')
        uri.setParam('srsname', crs)
        uri.setParam('restrictToRequestBBOX', '1')
        uri.setParam('pagingEnabled', 'true')
        uri.setParam('maxNumFeatures', '10000')
        return uri.uri()

    def _candidate_crs(self, crs_options):
        candidates = ['EPSG:4326']
        for crs in crs_options or []:
            if crs and crs not in candidates:
                candidates.append(crs)
        return candidates[:2]

    def loadWfsService(self):
        names = self._checked_layer_names()
        if not names:
            QMessageBox.information(self.dlg, self.tr("ERROR:"), self.tr("Seleccione al menos una capa."))
            return
        available = [name for name in names if self.layer_details.get(name, {}).get('wfs')]
        missing = [name for name in names if name not in available]
        if not available:
            QMessageBox.information(
                self.dlg, self.tr("ERROR:"),
                self.tr("Ninguna capa seleccionada tiene servicio WFS.")
            )
            return
        if missing:
            preview = ', '.join(missing[:8])
            if len(missing) > 8:
                preview += '…'
            QMessageBox.information(
                self.dlg, self.tr("Mensaje:"),
                self.tr("Estas capas no tienen servicio WFS: ") + preview
            )
        self.bar.show()
        QCoreApplication.processEvents()
        added = 0
        skipped = []
        present = self._project_service_names()
        try:
            for name in available:
                details = self.layer_details.get(name, {})
                label = details.get('label') or name
                technical = self._wfs_typename(name)
                if name in present['wfs'] or technical in present['wfs']:
                    skipped.append(label)
                    continue
                layer = None
                for crs in self._candidate_crs(details.get('crs') or []):
                    candidate = QgsVectorLayer(
                        self._wfs_uri(technical, crs),
                        label + ' (WFS)',
                        'WFS'
                    )
                    if candidate.isValid():
                        layer = candidate
                        break
                if layer is None:
                    QMessageBox.information(
                        self.dlg, self.tr("ERROR:"),
                        self.tr('Imposible cargar las capas ') + label + ' ' + self.tr('en este momento.')
                    )
                    continue
                abstract = details.get('abstract') or ''
                if abstract and hasattr(layer, 'setAbstract'):
                    layer.setAbstract(abstract)
                layer.setCustomProperty('idesc_layer_key', 'wfs:' + technical)
                self._place_layer(layer, details.get('parts') or [])
                present['wfs'].add(technical)
                present['wfs'].add(name)
                added += 1
        finally:
            self.bar.close()
        self._finish_load(
            added, skipped,
            "Se agregaron las capas WFS. Use la tabla de atributos para consultar los datos."
        )


class WebMapServiceClass:
    def __init__(self, service_id):
        self.service_id = service_id
        self.service_type = service_type_map[service_id]
        self.service_text = service_text_map[service_id]
        self.service_url = service_url_map[service_id]
        self.web_map_service = None

    def setWebMapService(self, map_service):
        self.web_map_service = map_service
