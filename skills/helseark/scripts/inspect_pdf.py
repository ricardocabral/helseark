"""Inspect one PDF locally with Poppler. Print page metadata only."""
import argparse
import os
from pathlib import Path
import re
import selectors
import subprocess
import time

from pdf_quality import quality
from portable import MAX_JSON, MAX_SOURCE, Invalid, read_bytes, render, require, safe, sha256


def poppler(command: list[str], path: Path) -> str:
    """Bound each tool's runtime and retained output, excluding its diagnostics."""
    with subprocess.Popen(command + [str(path)] + (['-'] if command[0] == 'pdftotext' else []),
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env={'PATH': os.environ['PATH'], 'LC_ALL': 'C'}) as child:
        output = bytearray()
        deadline = time.monotonic() + 30
        try:
            with selectors.DefaultSelector() as watcher:
                watcher.register(child.stdout, selectors.EVENT_READ)
                watcher.register(child.stderr, selectors.EVENT_READ)
                while watcher.get_map():
                    remaining = deadline - time.monotonic()
                    ready = watcher.select(remaining)
                    require(remaining > 0 and ready, 'PDF_TIMEOUT')
                    for key, _ in ready:
                        data = os.read(key.fd, 65536)
                        if not data:
                            watcher.unregister(key.fd)
                            continue
                        # Poppler can omit a page's contents and still exit zero.
                        require(key.fileobj is child.stdout, 'PDF_READ_FAILED')
                        output.extend(data)
                        require(len(output) <= MAX_JSON, 'PDF_OUTPUT_LIMIT')
            require(child.wait(timeout=max(0, deadline - time.monotonic())) == 0, 'PDF_READ_FAILED')
        finally:
            if child.poll() is None:
                child.kill()
    return output.decode('utf-8')


def read_pdf(path: Path) -> tuple[dict, list[str]]:
    path = safe(path)
    source = read_bytes(path, MAX_SOURCE)
    require(source.startswith(b'%PDF-'), 'EXPECTED_PDF')
    info = poppler(['pdfinfo', '-f', '1', '-l', '500'], path)
    count = re.search(r'(?m)^Pages:\s+(\d+)', info)
    require(count and 0 < int(count[1]) <= 500, 'PAGE_LIMIT')
    require(re.search(r'(?m)^Encrypted:\s+no\b', info), 'ENCRYPTED_OR_UNKNOWN')
    rotations = {int(i): int(rot) for i, rot in re.findall(r'(?m)^Page\s+(\d+) rot:\s+(\d+)', info)}
    images = set()
    for row in poppler(['pdfimages', '-list'], path).splitlines()[2:]:
        cols = row.split()
        if cols and cols[0].isdigit() and cols[2] == 'image':
            images.add(int(cols[0]))
    texts = poppler(['pdftotext', '-layout', '-enc', 'UTF-8'], path).split('\f')
    require(texts.pop() == '' and len(texts) == int(count[1]), 'PAGE_COUNT_MISMATCH')
    pages = []
    for i, text in enumerate(texts, 1):
        require(rotations.get(i) in (0, 90, 180, 270), 'PAGE_ROTATION')
        require(len(text.encode()) <= 1024 * 1024, 'PAGE_TEXT_LIMIT')
        pages.append({'page': i, 'quality': quality(text, i in images),
                      'rotation': rotations[i], 'characters': len(text.strip())})
    require(sha256(read_bytes(path, MAX_SOURCE)) == sha256(source), 'SOURCE_CHANGED')
    return {'sourceSha256': sha256(source), 'pages': pages, 'humanReviewRequired': True}, texts


def inspect_pdf(path: Path) -> dict:
    return read_pdf(path)[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    args = parser.parse_args()
    try:
        print(render(inspect_pdf(args.pdf)))
    except (ValueError, OSError, subprocess.SubprocessError, IndexError) as exc:
        print(render({'error': str(exc) if isinstance(exc, Invalid) else 'PDF_OR_POPPLER_UNAVAILABLE'}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
