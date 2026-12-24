"""Retain one source and start a private draft. Never infer identity or approve it."""
import argparse
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4

from inspect_pdf import read_pdf
from portable import (MAX_JSON, MAX_SOURCE, SKILL_ROOT, Invalid, profile, read_bytes, render, require,
                      safe, schema, sha256)

MEDIA = {'.pdf': 'application/pdf', '.txt': 'text/plain', '.csv': 'text/csv',
         '.json': 'application/json', '.md': 'text/markdown'}


def new_file(path: Path, data: bytes) -> None:
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as stream:
        stream.write(data)


def page_artifact(report: dict, texts: list[str]) -> bytes:
    info = subprocess.run(['pdftotext', '-v'], capture_output=True, timeout=5, check=True)
    version = re.search(rb'pdftotext version (\S+)', info.stderr)
    require(version, 'PDF_VERSION_UNKNOWN')
    extraction = dict(provenanceVersion='1', status='known', method='layout -enc UTF-8',
                      tool='pdftotext', version=version[1].decode('ascii'), model=None, preprocessing=[])
    pages = [dict(page=p['page'], rotation=p['rotation'], text=text)
             for p, text in zip(report['pages'], texts, strict=True)]
    artifact = dict(sourceSha256=report['sourceSha256'], extraction=extraction, pages=pages)
    data = (render(artifact) + '\n').encode()
    require(len(data) <= MAX_JSON, 'PDF_OUTPUT_LIMIT')
    return data


def private_folder(root: Path) -> Path:
    """Reject destinations within the installed skill or its source checkout."""
    root = safe(root)
    checkout = SKILL_ROOT.parent.parent
    # A source checkout can omit the optional runtime. Installed skills may
    # live in another Git project whose private sibling folders are valid.
    in_checkout = (SKILL_ROOT.parent.name.casefold() == 'skills'
                   and SKILL_ROOT.name.casefold() == 'helseark'
                   and (checkout / 'SCOPE.md').is_file()
                   and (checkout / 'pyproject.toml').is_file())
    protected = checkout if in_checkout else SKILL_ROOT
    # Compare directory identity even on case-insensitive filesystems.
    for folder in (root, *root.parents):
        if folder.exists():
            require(not folder.samefile(protected), 'PRIVATE_FOLDER_REQUIRED')
    return root


def start(source: Path, root: Path, person: str, name: str, retain_pages: bool = False) -> dict:
    root = private_folder(root)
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
    artifact = None
    require(not retain_pages or ext == '.pdf', 'EXPECTED_PDF')
    if ext == '.pdf':
        report, texts = read_pdf(source)
        if retain_pages:
            artifact = page_artifact(report, texts)
            manifest['extractionSha256'] = sha256(artifact)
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
    result = {'draft': name, 'pages': len(manifest['pages']), 'clinicalFactsExtracted': 0,
              'humanReviewRequired': True}
    if artifact:
        new_file(draft / 'pages.json', artifact)
        result['extractionSha256'] = manifest['extractionSha256']
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--person', required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--retain-pages', action='store_true',
                        help='Keep extracted PDF text in a private pages.json for citation checks.')
    args = parser.parse_args()
    try:
        print(render(start(args.source, args.root, args.person, args.name, args.retain_pages)))
    except (ValueError, OSError, IndexError, subprocess.SubprocessError) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'IMPORT_FAILED'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
