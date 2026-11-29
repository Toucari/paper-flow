import sys

import pymupdf


def main():
    if len(sys.argv) != 4:
        print('usage: dump_pdf_text.py <pdf> <pages e.g. 1-10,19> <outfile>')
        return 2
    pdf, spec, out = sys.argv[1], sys.argv[2], sys.argv[3]
    pages = []
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-')
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    try:
        d = pymupdf.open(pdf)
    except Exception as e:
        print('ERROR open pdf: %s' % e.__class__.__name__)
        return 1
    with open(out, 'w', encoding='utf-8') as f:
        for p in pages:
            f.write('===== PDF page %d =====\n' % p)
            f.write(d[p - 1].get_text('text'))
            f.write('\n')
    print('ok pages=%d' % len(pages))
    return 0


sys.exit(main())
