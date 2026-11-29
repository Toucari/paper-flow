import os
import sys
from html.parser import HTMLParser


class V(HTMLParser):
    VOID = {'meta', 'img', 'br', 'hr', 'link', 'input'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.imgs = []
        self.anchors = set()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            for k, v in attrs:
                if tag == 'img' and k == 'src':
                    self.imgs.append(v)
            return
        self.stack.append(tag)
        for k, v in attrs:
            if k == 'id':
                self.anchors.add(v)
            if k == 'href' and v and v.startswith('#'):
                self.hrefs.append(v[1:])

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            top = self.stack[-1] if self.stack else 'none'
            self.errors.append('%s@line%d(top=%s)' % (tag, self.getpos()[0], top))
        else:
            self.stack.pop()


def main():
    if len(sys.argv) != 2:
        print('usage: validate_html.py <html>')
        return 2
    path = sys.argv[1]
    base = os.path.dirname(os.path.abspath(path))
    src = open(path, encoding='utf-8').read()
    v = V()
    v.feed(src)
    v.close()
    missing = [i for i in v.imgs if not os.path.exists(os.path.join(base, i.replace('/', os.sep)))]
    broken = [h for h in v.hrefs if h not in v.anchors]
    print('unclosed_tags=%d' % len(v.stack))
    print('mismatch_errors=%d' % len(v.errors))
    print('imgs=%d missing=%d' % (len(v.imgs), len(missing)))
    print('anchors_broken=%d' % len(broken))
    if v.errors:
        print('detail %s' % ','.join(v.errors[:5]))
    if missing:
        print('missing_detail %s' % ','.join(missing[:5]))
    if broken:
        print('broken_detail %s' % ','.join(broken[:5]))
    ok = not v.stack and not v.errors and not missing and not broken
    print('RESULT %s' % ('OK' if ok else 'FAIL'))
    return 0 if ok else 1


sys.exit(main())
