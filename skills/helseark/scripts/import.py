"""Retain one source and start a private draft. Never infer identity or approve it."""
import argparse
import os
from pathlib import Path
import re
from subprocess import TimeoutExpired
from uuid import uuid4

from inspect_pdf import inspect_pdf
from portable import (MAX_SOURCE, ROOT, Invalid, profile, read_bytes, render, require,
                      safe, schema, sha256)

MEDIA = {'.pdf': 'application/pdf', '.txt': 'text/plain', '.csv': 'text/csv',
         '.json': 'application/json', '.md': 'text/markdown'}


def new_file(path: Path, data: bytes) -> None:
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as stream:
        stream.write(data)


def start(source: Path, root: Path, person: str, name: str) -> dict:
    root = safe(root)
    require(not root.resolve().is_relative_to(ROOT), 'PRIVATE_FOLDER_REQUIRED')
    patient = profile(root, person)
    require(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}', name), 'INVALID_NAME')
    draft = safe(root / 'drafts' / name)
    require(not draft.exists() and not safe(root / 'records' / name).exists(), 'NAME_IN_USE')
    ext = source.suffix.lower()
    require(ext in MEDIA, 'UNSUPPORTED_SOURCE')
    data = read_bytes(source, MAX_SOURCE)
    require(data and data.startswith(b'%PDF-') == (ext == '.pdf'), 'SOURCE_FORMAT')
    digest = sha256(data)
    original = safe(root / 'sources' / (digest + ext))
    url = '../../sources/' + original.name
    manifest = dict(version=1, personId=person, sourceUrl=url, sourceSha256=digest,
                    mediaType=MEDIA[ext], extraction='manual', pages=[], issues=[])
    if ext == '.pdf':
        report = inspect_pdf(source)
        require(report['sourceSha256'] == digest, 'SOURCE_CHANGED')
        manifest.update(extraction='Poppler layout inspection',
                        pages=[dict(page=p['page'], quality=p['quality'], coverage='pending')
                               for p in report['pages']])
    else:
        data.decode('utf-8-sig')
    require(schema('import').is_valid(manifest), 'INVALID_IMPORT')
    document = dict(resourceType='DocumentReference', id=str(uuid4()), status='current',
                    subject={'reference': 'urn:uuid:' + person},
                    content=[{'attachment': {'contentType': MEDIA[ext], 'url': url}}])
    bundle = dict(resourceType='Bundle', type='collection', entry=[
        {'fullUrl': 'urn:uuid:' + r['id'], 'resource': r} for r in (patient, document)])
    for folder in ('sources', 'drafts', 'records'):
        safe(root / folder).mkdir(mode=0o700, exist_ok=True)
    if original.exists():
        require(read_bytes(original, MAX_SOURCE) == data, 'SOURCE_MISMATCH')
    else:
        new_file(original, data)
    draft.mkdir(mode=0o700)
    new_file(draft / 'bundle.fhir.json', (render(bundle) + '\n').encode())
    new_file(draft / 'import.json', (render(manifest) + '\n').encode())
    new_file(draft / 'evidence.md', b'# Citations pending\n\nAdd source, page/row, exact quote and target fields.\n')
    new_file(draft / 'review.md', b'# Unreviewed draft\n\nVerify source identity, page coverage and every field. '
                                  b'No clinical facts have been extracted by this tool.\n')
    return {'draft': name, 'pages': len(manifest['pages']), 'clinicalFactsExtracted': 0,
            'humanReviewRequired': True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--person', required=True)
    parser.add_argument('--name', required=True)
    args = parser.parse_args()
    try:
        print(render(start(args.source, args.root, args.person, args.name)))
    except (ValueError, OSError, IndexError, TimeoutExpired) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'IMPORT_FAILED'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
