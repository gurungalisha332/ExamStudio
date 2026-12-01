"""Connect mock exams to the homepage; preserve all other files."""
from pathlib import Path
from datetime import datetime
import re, shutil
root = Path(__file__).resolve().parent
index = root / 'index.html'
required = ['index.html','mock.html','mock.js','questions.json','film_questions.json','etl_questions.json','payroll_questions.json','regression_questions.json']
missing = [f for f in required if not (root/f).is_file()]
if missing:
    raise SystemExit('Missing files: '+', '.join(missing)+'. No changes made.')
text = index.read_text(encoding='utf-8-sig')
old = '''onclick="startPractice('Mock Exams')"'''
new = '''onclick="window.location.href='mock.html'"'''
if text.count(new)==1 and old not in text:
    print('Already connected. No changes made.')
elif text.count(old)==1 and new not in text:
    backup = root.parent / ('ExamStudio-mock-backup-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir()
    shutil.copy2(index,backup/'index.html')
    tmp=index.with_suffix('.mock.tmp')
    tmp.write_text(text.replace(old,new,1),encoding='utf-8')
    tmp.replace(index)
    print('UPDATED | index.html')
    print('Mock Exams connected successfully.')
    print('Backup saved outside your project: '+str(backup))
else:
    raise SystemExit('Could not identify exactly one Mock Exams button. No changes made.')
print('No question banks or other modules changed.')
