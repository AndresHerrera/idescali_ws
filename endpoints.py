# -*- coding: utf-8 -*-
"""Lee y guarda los endpoints IDESC en servicios_idesc.json."""

import json
import os

CONFIG_NAME = 'servicios_idesc.json'

DEFAULT_WMS = (
    'https://ws-idesc.cali.gov.co/geoserver/wms?service=WMS&version=1.1.0',
    'http://ws-idesc.cali.gov.co/geoserver/wms?service=WMS&version=1.1.0',
)
DEFAULT_WFS = (
    'https://ws-idesc.cali.gov.co/geoserver/wfs',
    'http://ws-idesc.cali.gov.co/geoserver/wfs',
)
DEFAULT_TREE = (
    'https://idesc.cali.gov.co/app/visorLiDAR/datos/arbol-geovisor.json',
)
DEFAULT_CATALOG = (
    'https://idesc.cali.gov.co/app/visorLiDAR/datos/catalogo-idesc.json',
)


def config_path(plugin_dir):
    return os.path.join(plugin_dir, CONFIG_NAME)


def _as_urls(value):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    urls = []
    for item in value:
        url = str(item).strip()
        if url:
            urls.append(url)
    return urls


def _defaults():
    return (
        list(DEFAULT_WMS),
        list(DEFAULT_WFS),
        list(DEFAULT_TREE),
        list(DEFAULT_CATALOG),
    )


def load_endpoints(plugin_dir):
    """Devuelve (wms, wfs, tree_url, catalog_url). Si el archivo no existe, lo crea."""
    path = config_path(plugin_dir)
    if not os.path.exists(path):
        values = _defaults()
        save_endpoints(plugin_dir, *values)
        return values
    try:
        with open(path, 'r', encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return _defaults()
    if not isinstance(data, dict):
        return _defaults()
    wms = _as_urls(data.get('wms')) or list(DEFAULT_WMS)
    wfs = _as_urls(data.get('wfs')) or list(DEFAULT_WFS)
    had_tree = 'tree_url' in data
    had_catalog = 'catalog_url' in data
    tree = _as_urls(data.get('tree_url')) or list(DEFAULT_TREE)
    catalog = _as_urls(data.get('catalog_url')) or list(DEFAULT_CATALOG)
    if not had_tree or not had_catalog:
        save_endpoints(plugin_dir, wms, wfs, tree, catalog)
    return wms, wfs, tree, catalog


def save_endpoints(plugin_dir, wms_urls, wfs_urls, tree_urls, catalog_urls):
    path = config_path(plugin_dir)
    payload = {
        'wms': list(wms_urls),
        'wfs': list(wfs_urls),
        'tree_url': list(tree_urls),
        'catalog_url': list(catalog_urls),
    }
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    return path
