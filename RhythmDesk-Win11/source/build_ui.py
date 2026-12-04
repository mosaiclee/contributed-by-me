"""Assemble the editor. The Android host can supply its app module and six platform-specific help entries."""
import argparse
from base64 import b64encode
from pathlib import Path
import re

UI = Path(__file__).resolve().parent / 'ui'
MODULES = ('i18n', 'model', 'presets', 'user-recordings', 'audio', 'score-export', 'note-head', 'app', 'tempo-editor')


def render(*, online=False, android_app=None, guide_entries=None):
    page = (UI / 'index.html').read_text(encoding='utf-8')
    if online:
        page = page.replace('id="offlineLink" data-i18n="browse.offline" href="#guide-home"',
                            'id="offlineLink" data-i18n="browse.offline" href="./offline/"')
    help_dir = UI / 'help'
    guide = (help_dir / 'guide.html').read_text(encoding='utf-8')
    guide = guide.replace('{{english}}', (help_dir / 'guide.en.html').read_text(encoding='utf-8'))
    for label, value in (guide_entries or {}).items():
        pattern = re.escape('<dt>' + label + '</dt>') + r'<dd>.*?</dd>'
        guide, count = re.subn(pattern, lambda _: '<dt>' + label + '</dt><dd>' + value + '</dd>', guide)
        if count != 1:
            raise ValueError('Unknown or duplicate help entry: ' + label)
    for name in ('home', 'editor', 'swing', 'mix'):
        image = b64encode((help_dir / f'{name}.jpg').read_bytes()).decode('ascii')
        guide = guide.replace('{{' + name + '}}', 'data:image/jpeg;base64,' + image)
    logo = b64encode((help_dir / 'logo.png').read_bytes()).decode('ascii')
    footer = ('<footer class="guide-brand"><img alt="" src="data:image/png;base64,' + logo + '">'
              '<span><span class="brand-latin">Zebra Djembe</span><span class="brand-cn" lang="zh-CN">【斑马非洲鼓工作室】</span></span></footer>')
    style = (UI / 'style.css').read_text(encoding='utf-8')
    scripts = '\n'.join(android_app if name == 'app' and android_app is not None else
                        (UI / f'{name}.js').read_text(encoding='utf-8') for name in MODULES)
    return (page.replace('<!-- GUIDE -->', guide.replace('{{footer}}', footer))
            .replace('<!-- STYLE -->', '<style>\n' + style + '</style>')
            .replace('<!-- SCRIPTS -->', "<script>\n'use strict';\n" + scripts + '</script>'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, nargs='?', default=UI.parent.parent / 'RhythmDesk.html')
    parser.add_argument('--online', action='store_true')
    args = parser.parse_args()
    args.output.write_bytes(render(online=args.online).encode('utf-8'))
