# -*- coding: utf-8 -*-
"""Agrupa capas WMS por espacio de trabajo de GeoServer.
"""
from __future__ import unicode_literals

import json
import os
import re
import unicodedata

try:
    from urllib.request import Request, urlopen
except ImportError:
    from urllib2 import Request, urlopen


TREE_URL = 'https://idesc.cali.gov.co/app/visorLiDAR/datos/arbol-geovisor.json'
CATALOG_URL = 'https://idesc.cali.gov.co/app/visorLiDAR/datos/catalogo-idesc.json'
WMS_URL = 'https://ws-idesc.cali.gov.co/geoserver/wms'
WFS_URL = 'https://ws-idesc.cali.gov.co/geoserver/wfs'

WORKSPACE_THEME = {
    'pot_2014': 'POT 2014',
    'dapm': 'Departamento Admin. Planeación',
    'dagma': 'DAGMA',
    'cultura': 'Secretaría de Cultura',
    'salud': 'Secretaría de Salud Pública',
    'uaesp': 'Unidad Adm. Esp. Servicios Públicos',
    'infraestructura': 'Secretaría de Infraestructura',
    'desarrollo_territorial_pc': 'Secretaría de Desarrollo Territorial y Participación Ciudadana',
    'expediente_municipal': 'Expediente Municipal',
    'emru': 'Empresa de Desarrollo y Renovación Urbana',
    'deporte_recreacion': 'Secretaría del Deporte y la Recreación',
    'educacion': 'Secretaría de Educación',
    'gestion_riesgo': 'Secretaría de Gestión del Riesgo de Emergencias y Desastres',
    'turismo': 'Secretaría de Turismo',
    'seguridad_justicia': 'Secretaría de Seguridad y Justicia',
    'idesc': 'Cartografía base',
    'movilidad': 'Secretaría de Movilidad',
    'dapm_movilidad': 'Secretaría de Movilidad',
    'bienestar_social': 'Secretaría de Bienestar Social',
    'vivienda': 'Secretaría de Vivienda Social y Hábitat',
    'metrocali': 'Sistema Integ. Transporte Masivo MIO',
    'desarrollo_economico': 'Secretaría de Desarrollo Económico',
    'catastro': 'Catastro',
    'raster': 'Imágenes',
}

HINT_THEME = {
    'planeacion': 'Departamento Admin. Planeación',
    'pot': 'POT 2014',
    'pot 2014': 'POT 2014',
    'dagma': 'DAGMA',
    'cultura': 'Secretaría de Cultura',
    'salud': 'Secretaría de Salud Pública',
    'movilidad': 'Secretaría de Movilidad',
    'educacion': 'Secretaría de Educación',
    'turismo': 'Secretaría de Turismo',
    'vivienda': 'Secretaría de Vivienda Social y Hábitat',
    'catastro': 'Catastro',
    'uaesp': 'Unidad Adm. Esp. Servicios Públicos',
    'emru': 'Empresa de Desarrollo y Renovación Urbana',
    'idesc': 'Cartografía base',
    'exmu': 'Expediente Municipal',
    'expediente municipal': 'Expediente Municipal',
    'expediente_municipal': 'Expediente Municipal',
}

HINT_ALIAS = {
    'sitm': 'Sistema Integrado Transporte Masivo',
    'mio': 'Sistema Integ. Transporte Masivo MIO',
}

OTHERS = 'Otras capas'


class LayerPlacement(object):
    """Ubicación de una capa dentro del árbol de capas."""

    def __init__(self, name, label, parts, index, catalogued):
        self.name = name
        self.label = label
        self.parts = list(parts) if parts else [OTHERS]
        self.index = index
        self.catalogued = catalogued

    @property
    def path_key(self):
        return ' > '.join(self.parts)


def _hg(text):
    value = unicodedata.normalize('NFD', text or '')
    value = ''.join(ch for ch in value if unicodedata.category(ch) != 'Mn')
    value = value.lower().replace('anno', 'ano')
    value = re.sub(r'\bano\b', ' ', value)
    return value


def _ni(text):
    return re.sub(r'[^a-z0-9]', '', _hg(text))


def _stem(token):
    if token.endswith('es') and len(token) > 5:
        return token[:-2]
    if token.endswith('s') and len(token) > 4:
        return token[:-1]
    return token


def _tokens(text):
    return [_stem(part) for part in re.split(r'[^a-z0-9]+', _hg(text)) if len(part) > 2]


def _jaccard(left, right):
    if not left or not right:
        return 0
    a = set(left)
    b = set(right)
    union = len(a | b)
    if not union:
        return 0
    return float(len(a & b)) / float(union)


def _overlap(left_text, right_text):
    left = set(_tokens(left_text))
    right = set(_tokens(right_text))
    if not left or not right:
        return 0
    return float(len(left & right)) / float(min(len(left), len(right)))


def _workspace(name):
    if name and ':' in name:
        return name.split(':', 1)[0]
    return ''


def _local_name(name):
    if name and ':' in name:
        return name.split(':', 1)[1]
    return name or ''


def _after_colon(title):
    match = re.search(r':\s*(.+)$', title or '')
    if match:
        return match.group(1).strip()
    return (title or '').strip()


def _split_title(title):
    match = re.match(r'^(.*?)\s*:\s+(.+)$', (title or '').strip())
    if not match:
        return [], (title or '').strip()
    hints = [part.strip() for part in re.split(r'\s+-\s+', match.group(1)) if part.strip()]
    return hints, match.group(2).strip()


def _map_hint(text):
    folded = re.sub(r'\s+', ' ', _hg(text)).strip()
    if folded in HINT_THEME:
        return HINT_THEME[folded]
    compact = _ni(text)
    if compact in HINT_THEME:
        return HINT_THEME[compact]
    return text


def _canonical_theme(name, themes):
    if not themes:
        return name
    target = _ni(name)
    for theme in themes:
        if _ni(theme) == target:
            return theme
    return OTHERS


def _hint_variants(text):
    folded = _hg(text)
    compact = _ni(text)
    alias = HINT_ALIAS.get(folded) or HINT_ALIAS.get(compact)
    if alias:
        return [text, alias]
    return [text]


def _score_name(node_name, hint):
    best = 0
    for variant in _hint_variants(hint):
        mapped = _map_hint(variant)
        left = _ni(node_name)
        right = _ni(mapped)
        if left and right and left == right:
            return 1
        if len(left) >= 8 and len(right) >= 8 and (right in left or left in right):
            best = max(best, 0.86)
        best = max(best, _jaccard(_tokens(node_name), _tokens(mapped)), _overlap(node_name, mapped))
    return best


class _Node(object):
    def __init__(self, path, index):
        self.path = path
        self.first_index = index
        self.last_index = index
        self.children = {}
        self.leaves = []


def _build_tree(layers):
    root = _Node([], 0)
    root.last_index = max(0, len(layers) - 1)
    for index, leaf in enumerate(layers):
        cursor = root
        built = []
        for part in (leaf.get('path') or [])[:-1]:
            built.append(part)
            key = _ni(part)
            child = cursor.children.get(key)
            if child is None:
                child = _Node(list(built), index)
                cursor.children[key] = child
            child.last_index = index
            cursor = child
        cursor.leaves.append({'leaf': leaf, 'index': index})
    return root


def _all_leaves(node):
    found = list(node.leaves)
    for child in node.children.values():
        found.extend(_all_leaves(child))
    return found


def _best_node(node, hint):
    state = {'winner': None, 'score': 0}

    def walk(current):
        for child in current.children.values():
            value = _score_name(child.path[-1] if child.path else '', hint)
            if value > state['score']:
                state['winner'] = child
                state['score'] = value
            walk(child)

    walk(node)
    if state['score'] >= 0.55:
        return state['winner']
    return None


def _resolve_branch(root, theme, hints):
    branch = root.children.get(_ni(theme)) or _best_node(root, theme)
    if branch is None:
        return None
    cursor = branch
    for hint in hints:
        mapped = _map_hint(hint)
        if _ni(mapped) == _ni(branch.path[0] if branch.path else '') or _ni(hint) == _ni(theme):
            continue
        found = _best_node(cursor, hint)
        if found is not None:
            cursor = found
    return cursor


def _exact_value(layer, layers):
    target = _ni(_local_name(layer.get('name')))
    if not target:
        return None
    for index, leaf in enumerate(layers):
        if _ni(leaf.get('value')) == target:
            return {'leaf': leaf, 'index': index}
    return None


def _score_leaf(layer, leaf, label):
    local = _ni(_local_name(layer.get('name')))
    value = _ni(leaf.get('value'))
    label_key = _ni(label)
    title_key = _ni(leaf.get('title'))
    if local and value and local == value:
        return 1
    if label_key and title_key and label_key == title_key:
        return 0.98
    if len(label_key) >= 8 and len(title_key) >= 8 and (title_key in label_key or label_key in title_key):
        return 0.9
    return max(
        _overlap(label, leaf.get('title') or '') * 0.95,
        _jaccard(_tokens(label), _tokens(leaf.get('title') or '')),
        _jaccard(_tokens(_local_name(layer.get('name'))), _tokens(leaf.get('value') or '')),
    )


def _best_leaf(leaves, layer, label):
    winner = None
    score = 0
    for item in leaves:
        value = _score_leaf(layer, item['leaf'], label)
        if value > score:
            winner = item
            score = value
    if score >= 0.72:
        return winner
    return None


def _unique_title(label, layers):
    target = _ni(label)
    if len(target) < 8:
        return None
    exact = []
    prefix = []
    for index, leaf in enumerate(layers):
        title = _ni(leaf.get('title'))
        if not title:
            continue
        if title == target:
            exact.append({'leaf': leaf, 'index': index})
        elif len(target) >= 10 and title.startswith(target):
            prefix.append({'leaf': leaf, 'index': index})
    if len(exact) == 1:
        return exact[0]
    if len(exact) == 0 and len(prefix) == 1:
        return prefix[0]
    return None


def _clean_parts(parts):
    return [part.replace('_', ' ') for part in parts]


def _from_leaf(item, label):
    leaf = item['leaf']
    path = list(leaf.get('path') or [])
    groups = path[:-1]
    if not groups:
        groups = path[:1]
    return {
        'parts': _clean_parts(groups),
        'label': leaf.get('title') or label,
        'index': item['index'],
    }


def _from_node(node, label):
    return {
        'parts': _clean_parts(node.path),
        'label': label,
        'index': node.last_index + 0.5,
    }


def _theme_for(layer, themes):
    workspace = _workspace(layer.get('name'))
    if workspace and workspace in WORKSPACE_THEME:
        return _canonical_theme(WORKSPACE_THEME[workspace], themes)
    hints, _label = _split_title(layer.get('title') or '')
    if hints:
        mapped = _map_hint(hints[0])
        folded = re.sub(r'\s+', ' ', _hg(hints[0])).strip()
        if mapped != hints[0] or folded in HINT_THEME or _ni(hints[0]) in HINT_THEME:
            return _canonical_theme(mapped, themes)
    group = layer.get('group') or ''
    if group:
        return _canonical_theme(_map_hint(group), themes)
    return OTHERS


def _fallback(layer, root, layers, themes):
    hints, label = _split_title(layer.get('title') or '')
    label = label or _after_colon(layer.get('title') or layer.get('name') or '')
    theme = _theme_for(layer, themes)
    if not layers:
        extra = []
        for hint in hints:
            mapped = _map_hint(hint)
            if _ni(mapped) != _ni(theme):
                extra.append(mapped)
        return {'parts': _clean_parts([theme] + extra), 'label': label, 'index': 10 ** 8}
    branch = None
    if root is not None:
        branch = _resolve_branch(root, theme, hints) or root.children.get(_ni(theme))
    if branch is not None:
        return _from_node(branch, label)
    return {'parts': [theme], 'label': label, 'index': 10 ** 8}


def place_layer(layer, geovisor):
    """Devuelve parts, label e index para una capa del catálogo o del WMS."""
    layers = geovisor.get('layers') or []
    themes = geovisor.get('themes') or []
    root = geovisor.get('_root')
    if root is None and layers:
        root = _build_tree(layers)
        geovisor['_root'] = root
    if not layers:
        return _fallback(layer, root, layers, themes)

    hints, label = _split_title(layer.get('title') or '')
    label = label or _after_colon(layer.get('title') or '')
    exact = _exact_value(layer, layers)
    if exact:
        return _from_leaf(exact, label)

    theme = _theme_for(layer, themes)
    branch = _resolve_branch(root, theme, hints) or root.children.get(_ni(theme))
    if branch is not None:
        match = _best_leaf(_all_leaves(branch), layer, label)
        if match:
            return _from_leaf(match, label)
    by_title = _unique_title(label, layers)
    if by_title:
        return _from_leaf(by_title, label)
    if branch is not None:
        return _from_node(branch, label)
    return _fallback(layer, root, layers, themes)


def place_uncatalogued(name, title, geovisor):
    """Capas publicadas en el WMS que no están en el catálogo.

    Solo heredan la carpeta del árbol cuando el nombre coincide exactamente.
    El resto queda en Otras capas, para no mezclarlas con el árbol oficial.
    """
    layer = {'name': name, 'title': title or name, 'group': ''}
    layers = geovisor.get('layers') or []
    exact = _exact_value(layer, layers)
    if exact:
        hints, label = _split_title(title or '')
        label = label or title or name
        placed = _from_leaf(exact, label)
        return LayerPlacement(name, placed['label'], placed['parts'], placed['index'], False)
    workspace = _workspace(name)
    folder = WORKSPACE_THEME.get(workspace) or workspace or 'Sin espacio de trabajo'
    return LayerPlacement(name, title or name, [OTHERS, folder], 10 ** 8, False)


def organize_wms_layers(wms_layers, catalog_by_name, geovisor):
    """Ordena las capas WMS según el árbol de capas.

    wms_layers: iterable de objetos con .name y .title.
    catalog_by_name: dict nombre técnico -> {'title', 'group'}.
    """
    placements = []
    seen = set()
    for layer in wms_layers:
        name = layer.name
        if not name or name in seen:
            continue
        seen.add(name)
        meta = catalog_by_name.get(name)
        if meta:
            source = {
                'name': name,
                'title': meta.get('title') or layer.title or name,
                'group': meta.get('group') or '',
            }
            placed = place_layer(source, geovisor)
            placements.append(LayerPlacement(
                name,
                placed['label'] or source['title'],
                placed['parts'],
                placed['index'],
                True,
            ))
        else:
            placements.append(place_uncatalogued(name, layer.title or name, geovisor))
    placements.sort(key=lambda item: (item.index, item.path_key, item.label.lower(), item.name))
    return placements


def _read_json(path):
    with open(path, 'r', encoding='utf-8') as handle:
        return json.load(handle)


def _download_json(url, timeout):
    request = Request(url, headers={'User-Agent': 'IDESCaliQGIS'})
    with urlopen(request, timeout=timeout) as response:
        payload = response.read()
    return json.loads(payload.decode('utf-8'))


def _bundled(plugin_dir, filename):
    return os.path.join(plugin_dir, 'data', filename)


def _download_json_or_none(url, timeout):
    try:
        return _download_json(url, timeout)
    except (OSError, ValueError):
        return None


def load_json_resource(plugin_dir, filename, urls, timeout=12):
    """Lee el JSON publicado y, si ninguno responde, la copia local."""
    if isinstance(urls, str):
        urls = [urls]
    for url in urls or []:
        data = _download_json_or_none(url, timeout)
        if isinstance(data, dict):
            return data
    path = _bundled(plugin_dir, filename)
    if os.path.exists(path):
        return _read_json(path)
    raise IOError('No se pudo leer {}'.format(filename))


def load_geovisor_tree(plugin_dir, tree_urls=None, timeout=12):
    data = load_json_resource(plugin_dir, 'arbol-geovisor.json', tree_urls or [TREE_URL], timeout)
    data.setdefault('themes', [])
    data.setdefault('layers', [])
    data['_root'] = _build_tree(data['layers'])
    return data


def load_catalog(plugin_dir, catalog_urls=None, timeout=12):
    """Devuelve (metadatos del servicio, capas por nombre técnico)."""
    data = load_json_resource(
        plugin_dir, 'catalogo-idesc.json', catalog_urls or [CATALOG_URL], timeout
    )
    by_name = {}
    for group in data.get('groups') or []:
        group_title = group.get('title') or ''
        for layer in group.get('layers') or []:
            name = layer.get('name')
            if not name or ':' not in name:
                continue
            by_name[name] = {
                'title': layer.get('title') or name,
                'group': group_title,
                'id': layer.get('id') or '',
            }
    meta = {
        'title': data.get('title') or 'Servicios IDESC',
        'wms': data.get('wms') or WMS_URL,
        'wfs': WFS_URL,
        'portal': data.get('portal') or 'https://idesc.cali.gov.co/',
    }
    return meta, by_name


def _decode_xml(payload):
    if payload.startswith(b'\xef\xbb\xbf'):
        payload = payload[3:]
    encoding = 'utf-8'
    head = payload[:240].lower()
    marker = b'encoding="'
    start = head.find(marker)
    if start >= 0:
        rest = head[start + len(marker):]
        end = rest.find(b'"')
        if end > 0:
            encoding = rest[:end].decode('ascii', 'ignore') or encoding
    return payload.decode(encoding, 'replace')


def _feature_type_names(payload):
    """Nombres workspace:capa. No usa un parser XML: rechaza DTD y entidades."""
    text = _decode_xml(payload)
    folded = text.lower()
    if '<!doctype' in folded or '<!entity' in folded:
        raise ValueError('WFS capabilities contain a DTD')
    names = set()
    blocks = re.findall(
        r'<(?:\w+:)?FeatureType\b[^>]*>.*?</(?:\w+:)?FeatureType>',
        text,
        re.DOTALL | re.IGNORECASE,
    )
    name_pattern = re.compile(
        r'<(?:\w+:)?Name\b[^>]*>\s*([^<]*:[^<]*?)\s*</(?:\w+:)?Name>',
        re.IGNORECASE,
    )
    for block in blocks:
        match = name_pattern.search(block)
        if match:
            names.add(match.group(1).strip())
    return names


def fetch_wfs_names(wfs_url, timeout=40):
    """Nombres workspace:capa publicados en el WFS de GeoServer."""
    request_url = wfs_url
    if 'request=' not in request_url.lower():
        joiner = '&' if '?' in request_url else '?'
        request_url = '{}{}service=WFS&version=1.1.0&request=GetCapabilities'.format(request_url, joiner)
    request = Request(request_url, headers={'User-Agent': 'IDESCaliQGIS'})
    with urlopen(request, timeout=timeout) as response:
        payload = response.read()
    return _feature_type_names(payload)
