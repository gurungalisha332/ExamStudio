"""Connect the Excel dashboard without changing question banks or audit code."""
from pathlib import Path
from datetime import datetime
import re
import shutil

ROOT = Path(__file__).resolve().parent
PAGES = ('excel.html', 'etl.html', 'payroll.html', 'regression.html')
OLD = "window.location.href='excel.html'"
NEW = "window.location.href='excel-modules.html'"
LINK = ' &nbsp; | &nbsp; <a href="excel-modules.html" style="color:#bfdbfe">All Excel modules</a>'
HOME_LINK = re.compile(r'<a\b[^>]*\bhref\s*=\s*["\']index\.html["\'][^>]*>[^<]*Back to homepage[^<]*</a>', re.I)


def main():
    required = ('index.html', 'excel-modules.html', *PAGES, 'style.css')
    missing = [name for name in required if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit('Missing files: ' + ', '.join(missing) + '. Copy this script and excel-modules.html into your existing ExamStudio folder.')
    changes = {}
    path = ROOT / 'index.html'
    text = path.read_text(encoding='utf-8-sig')
    if text.count(OLD) == 1 and text.count(NEW) == 0:
        changes[path] = text.replace(OLD, NEW, 1)
    elif text.count(NEW) == 1 and text.count(OLD) == 0:
        pass
    else:
        raise SystemExit('Could not uniquely identify the Excel Practice button in index.html. No files changed.')
    for name in PAGES:
        path = ROOT / name
        text = path.read_text(encoding='utf-8-sig')
        if 'href="excel-modules.html"' in text or "href='excel-modules.html'" in text:
            continue
        matches = list(HOME_LINK.finditer(text))
        if len(matches) != 1:
            raise SystemExit(f'Could not uniquely find the homepage link in {name}. No files changed.')
        pos = matches[0].end()
        changes[path] = text[:pos] + LINK + text[pos:]
    if not changes:
        print('Navigation is already connected. No files changed.')
        return
    backup = ROOT.parent / ('ExamStudio_navigation_backup_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir()
    for path in changes:
        shutil.copy2(path, backup / path.name)
    try:
        for path, text in changes.items():
            path.write_text(text, encoding='utf-8')
            print('UPDATED | ' + path.name)
    except OSError:
        for path in changes:
            shutil.copy2(backup / path.name, path)
        raise
    print('Navigation connected successfully.')
    print('Backup saved outside your project: ' + str(backup))
    print('No question banks, Python verification programs, or audit files changed.')


if __name__ == '__main__':
    main()
