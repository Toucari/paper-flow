import os
import re
import sys

import pymupdf


def main():
    if len(sys.argv) not in (3, 4):
        print('usage: extract_figures.py <pdf> <outdir> [scale=4]')
        return 2
    pdf, outdir = sys.argv[1], sys.argv[2]
    scale = float(sys.argv[3]) if len(sys.argv) == 4 else 4.0
    os.makedirs(outdir, exist_ok=True)
    try:
        d = pymupdf.open(pdf)
    except Exception as e:
        print('ERROR open pdf: %s' % e.__class__.__name__)
        return 1
    total = 0
    for pno in range(len(d)):
        page = d[pno]
        blocks = page.get_text('blocks')
        header_bottom = 60.0
        for b in blocks:
            if 'Published as a conference paper' in b[4] or 'Proceedings of' in b[4]:
                header_bottom = max(header_bottom, b[3])
        caps = []
        for b in blocks:
            m = re.match(r'\s*(?:Figure|Fig\.)\s*(\d+)\s*[:.\uFF0E]', b[4])
            if m:
                caps.append((int(m.group(1)), b))
        if not caps:
            continue
        caps.sort(key=lambda c: c[1][1])
        gfx = [dr['rect'] for dr in page.get_drawings()]
        try:
            gfx += [pymupdf.Rect(i['bbox']) for i in page.get_image_info()]
        except Exception:
            pass
        prev_bottom = header_bottom + 2
        for figno, cap in caps:
            cap_top, cap_bottom = cap[1], cap[3]
            cand = [r for r in gfx if r.y1 <= cap_top + 2 and r.y0 >= prev_bottom and r.height > 3]
            top = min((r.y0 for r in cand), default=cap_top - 200)
            x0, x1 = cap[0], cap[2]
            for b in blocks:
                if b[1] >= top - 2 and b[3] <= cap_bottom + 2:
                    x0 = min(x0, b[0])
                    x1 = max(x1, b[2])
            for r in cand:
                x0 = min(x0, r.x0)
                x1 = max(x1, r.x1)
            clip = pymupdf.Rect(x0 - 4, top - 4, x1 + 4, cap_bottom + 2)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip)
            pix.save(os.path.join(outdir, 'fig%02d.png' % figno))
            print('fig %d page %d clip %dx%d' % (figno, pno + 1, round(clip.width), round(clip.height)))
            total += 1
            prev_bottom = cap_bottom + 4
    print('ok figures=%d' % total)
    return 0


sys.exit(main())
