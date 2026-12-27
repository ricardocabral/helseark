"""Local, read-only primitives shared by Helseark's plain-file tools."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from functools import cache
from pathlib import Path
from urllib.parse import unquote

SKILL_ROOT = Path(__file__).resolve().parents[1]
MAX_JSON = 32 * 1024 * 1024
MAX_SOURCE = 100 * 1024 * 1024
UUID = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')


class Invalid(ValueError):
    """Only stable diagnostic codes belong in error output."""


def require(condition, code: str) -> None:
    if not condition:
        raise Invalid(code)


def safe(path: Path) -> Path:
    """No symlinks or traversal in the selected, single-writer local tree."""
    require('..' not in path.parts, 'UNSAFE_PATH')
    path = path.absolute()
    for item in (*reversed(path.parents), path):
        require(not item.is_symlink(), 'UNSAFE_PATH')
    return path


def read_bytes(path: Path, limit: int = MAX_JSON) -> bytes:
    path = safe(path)
    require(path.is_file(), 'FILE_REQUIRED')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size <= limit, 'FILE_LIMIT')
        data = stream.read(limit + 1)
        require(len(data) == info.st_size, 'FILE_CHANGED')
        return data


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _object(pairs: list) -> dict:
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'DUPLICATE_KEY')
    return obj


def _number(token: str) -> Decimal:
    require(len(token) <= 512, 'NUMERIC_LIMIT')
    n = Decimal(token)
    require(n.is_finite() and abs(n.as_tuple().exponent) <= 512, 'NUMERIC_LIMIT')
    return n


def decode(data: bytes):
    try:
        value = json.loads(data.decode('utf-8'), parse_float=_number, parse_constant=_number,
                           object_pairs_hook=_object)
        for pointer, item in walk(value):
            require(pointer.count('/') <= 64, 'DEPTH_LIMIT')
            pointer.encode('utf-8')
            if isinstance(item, str):
                item.encode('utf-8')
        return value
    except Invalid:
        raise
    except (ValueError, RecursionError, ArithmeticError):
        raise Invalid('INVALID_JSON') from None


def read_json(path: Path) -> dict:
    value = decode(read_bytes(path))
    require(isinstance(value, dict), 'OBJECT_REQUIRED')
    return value


def render(value) -> str:
    """Write Decimal as a number, preserving trailing zeros without binary floats."""
    if isinstance(value, Decimal):
        require(value.is_finite(), 'INVALID_NUMBER')
        return str(value)
    if isinstance(value, list):
        return '[' + ','.join(render(x) for x in value) + ']'
    if isinstance(value, dict):
        return '{' + ','.join(json.dumps(k) + ':' + render(v) for k, v in value.items()) + '}'
    require(type(value) in (int, bool, str, type(None)), 'UNSUPPORTED_TYPE')
    return json.dumps(value, ensure_ascii=False)


def walk(value, path=''):
    yield path, value
    if isinstance(value, (list, dict)):
        for k, v in (enumerate(value) if isinstance(value, list) else value.items()):
            yield from walk(v, path + '/' + str(k).replace('~', '~0').replace('/', '~1'))


def at(value, pointer: str):
    require(isinstance(pointer, str) and pointer.startswith('/') and not re.search(r'~(?![01])', pointer),
            'INVALID_POINTER')
    for key in pointer[1:].split('/'):
        key = key.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            require(bool(re.fullmatch(r'0|[1-9][0-9]{0,8}', key)) and int(key) < len(value), 'INVALID_POINTER')
            value = value[int(key)]
        else:
            require(isinstance(value, dict) and key in value, 'INVALID_POINTER')
            value = value[key]
    return value


@dataclass(frozen=True)
class ObservationTarget:
    """An original Observation node and its location within the resource."""

    node: dict
    component_index: int | None

    @property
    def pointer(self) -> str:
        return '' if self.component_index is None else f'/component/{self.component_index}'

    @property
    def code_pointer(self) -> str:
        return self.pointer + '/code'


def observation_targets(observation: dict) -> Iterator[ObservationTarget]:
    """Yield the root followed by its inline components in their original order."""
    yield ObservationTarget(observation, None)
    for index, component in enumerate(observation.get('component', [])):
        yield ObservationTarget(component, index)


@cache
def schema(name: str):
    from jsonschema import Draft202012Validator, FormatChecker
    path = ('0.1.0' if name == 'evidence' else 'portable') + '/' + name + '.schema.json'
    checker = FormatChecker(formats=['date']) if name == 'acceptance' else None
    return Draft202012Validator(read_json(SKILL_ROOT / 'schemas' / path), format_checker=checker)


def source_path(directory: Path, url: str) -> Path:
    prefix = '../../sources/'
    require(isinstance(url, str) and url.startswith(prefix), 'SOURCE_PATH')
    name = unquote(url[len(prefix):], errors='strict')
    require(name not in ('', '.', '..') and not re.search(r'[/\\\x00-\x1f]', name)
            and '?' not in url and '#' not in url, 'SOURCE_PATH')
    return safe(directory.parent.parent / 'sources' / name)


def profile(root: Path, person: str) -> dict:
    patient = read_json(root / 'profile.fhir.json')
    require(bool(UUID.fullmatch(person)) and patient.get('resourceType') == 'Patient'
            and patient.get('id') == person, 'PERSON_MISMATCH')
    return patient


@dataclass
class Record:
    directory: Path
    person: str
    bundle: dict
    resources: dict[str, dict]  # keyed only by exact Bundle fullUrl
    evidence: dict | None
    manifest: dict | None

    @property
    def version(self) -> str:
        return self.directory.name


def load_record(directory: Path, person: str) -> Record:
    directory = safe(directory)
    require(directory.parent.name in ('drafts', 'records'), 'RECORD_LOCATION')
    if directory.parent.name == 'drafts':
        require(not safe(directory / 'acceptance.json').exists(), 'DRAFT_ACCEPTANCE')
    patient = profile(directory.parent.parent, person)
    bundle = read_json(directory / 'bundle.fhir.json')
    require(bundle.get('resourceType') == 'Bundle' and bundle.get('type') == 'collection'
            and isinstance(bundle.get('entry'), list) and 1 <= len(bundle['entry']) <= 10000,
            'COLLECTION_REQUIRED')
    resources = {}
    for entry in bundle['entry']:
        require(isinstance(entry, dict) and isinstance(entry.get('resource'), dict), 'INVALID_ENTRY')
        resource = entry['resource']
        rid = resource.get('id')
        require(isinstance(rid, str) and UUID.fullmatch(rid) and entry.get('fullUrl') == 'urn:uuid:' + rid
                and entry['fullUrl'] not in resources, 'INVALID_ID')
        resources[entry['fullUrl']] = resource
    subject = 'urn:uuid:' + person
    require([r for r in resources.values() if r.get('resourceType') == 'Patient'] == [patient],
            'PERSON_MISMATCH')
    for resource in resources.values():
        kind = resource.get('resourceType')
        require(isinstance(kind, str) and kind not in ('Bundle', 'Parameters')
                and 'contained' not in resource, 'UNSUPPORTED_RESOURCE')
        people = [resource[k] for k in ('subject', 'patient') if k in resource]
        if kind not in ('Patient', 'Provenance', 'Organization', 'Practitioner', 'Device', 'Questionnaire'):
            require(people, 'PERSON_MISMATCH')
        context = resource.get('context')
        if kind == 'DocumentReference' and isinstance(context, dict) and 'sourcePatientInfo' in context:
            people.append(context['sourcePatientInfo'])
        for who in people:
            require(isinstance(who, dict) and who.get('reference') == subject, 'PERSON_MISMATCH')
    # Include references outside entry resources, such as Bundle.signature.who.
    for _, item in walk(bundle):
        if isinstance(item, dict) and isinstance(item.get('reference'), str):
            require(item['reference'] in resources, 'UNRESOLVED_REFERENCE')
            if 'type' in item:
                target = resources[item['reference']]['resourceType']
                require(item['type'] in (target, f'http://hl7.org/fhir/StructureDefinition/{target}'),
                        'REFERENCE_TYPE')

    def optional(name: str) -> dict | None:
        path = safe(directory / (name + '.json'))
        if not path.exists():
            return None
        obj = read_json(path)
        require(schema(name).is_valid(obj), 'INVALID_' + name.upper())
        require(obj['personId'] == person, 'PERSON_MISMATCH')
        return obj

    return Record(directory, person, bundle, resources, optional('evidence'), optional('import'))
