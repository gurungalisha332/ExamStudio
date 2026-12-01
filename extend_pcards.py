"""Verify six PCard exercises and extend the existing ExamStudio bank."""
import json
import sqlite3
from pathlib import Path
from contextlib import closing

BANK = Path(__file__).with_name('questions.json')
SOURCE = 'Analytics_mindset_case_studies_PCard.docx'
EXERCISES = [
    ('pcard-t4-05', 'How many P-card transactions are in the database?',
     'SELECT COUNT(*) AS TotalTrans FROM pcards;', 489178, 'Task 4, question 5'),
    ('pcard-t4-06', 'How many P-card transactions in the database have amounts greater than or equal to $5,000?',
     'SELECT COUNT(*) AS TotalTransGT5k FROM pcards WHERE Amount >= 5000;', 1187, 'Task 4, question 6'),
    ('pcard-t4-07', 'What is the total dollar value of returned transactions from January to March 2014? Enter a positive amount rounded to two decimal places.',
     'SELECT ROUND(-SUM(Amount), 2) AS TotalReturns2014Q1\nFROM pcards\nWHERE Year = 2014 AND Month BETWEEN 1 AND 3 AND Amount < 0;', 157882.08, 'Task 4, question 7 (positive magnitude)'),
    ('pcard-t5-01', 'How many OSU cardholder name groups exceeded $50,000 in net spending during 2014? Group by FullName and include signed amounts (returns reduce spending).',
     'SELECT COUNT(*) FROM (\n    SELECT FullName FROM pcards\n    WHERE AgencyNumber = 1000 AND Year = 2014\n    GROUP BY FullName\n    HAVING SUM(Amount) > 50000\n);', 127, 'Task 5, control 1 (count adaptation)'),
    ('pcard-t5-02', 'How many OSU cardholder-month combinations exceeded $10,000 in net spending during 2014? Group by FullName and Month, including signed amounts.',
     'SELECT COUNT(*) FROM (\n    SELECT FullName, Month FROM pcards\n    WHERE AgencyNumber = 1000 AND Year = 2014\n    GROUP BY FullName, Month\n    HAVING SUM(Amount) > 10000\n);', 457, 'Task 5, control 2 (count adaptation)'),
    ('pcard-t5-03', 'How many OSU P-card transactions in 2014 exceeded the $5,000 single transaction limit?',
     'SELECT COUNT(*) FROM pcards\nWHERE AgencyNumber = 1000 AND Year = 2014 AND Amount > 5000;', 33, 'Task 5, control 3 (count adaptation)'),
]

def main():
    if not BANK.is_file():
        raise SystemExit('questions.json not found. Put this script in your ExamStudio folder.')
    questions = json.loads(BANK.read_text(encoding='utf-8-sig'))
    if not isinstance(questions, list) or not all(isinstance(q, dict) and 'id' in q for q in questions):
        raise SystemExit('Invalid question bank. No changes made.')
    required = {f'sql-{i:02}' for i in range(1, 7)} | {'movies-02', 'movies-04', 'movies-06', 'songs-05', 'songs-07'}
    if not required.issubset({q['id'] for q in questions}):
        raise SystemExit('The original 11 questions are not all present. No changes made.')
    if len({q['id'] for q in questions}) != len(questions):
        raise SystemExit('Duplicate IDs already present. No changes made.')
    path = Path(input('Paste the path to pcards.db: ').strip().strip('"')).expanduser()
    if not path.is_file():
        raise SystemExit('Database not found. Check the path and try again.')
    additions = []
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('PRAGMA query_only = ON;')
        for qid, question, sql, expected, task in EXERCISES:
            actual = db.execute(sql).fetchone()[0]
            if actual != expected:
                raise SystemExit(f'FAIL | {qid} | Expected {expected}, got {actual}. No changes made.')
            print(f'PASS | {qid} | {actual}')
            additions.append(dict(id=qid, module='SQL Part 2 - Purchasing Cards', dataset='pcards.db', question=question, answer=actual, sql=sql, source=f'{SOURCE} | {task}'))
    new_ids = {q['id'] for q in additions}
    merged = [q for q in questions if q['id'] not in new_ids] + additions
    temp = BANK.with_suffix('.tmp')
    temp.write_text(json.dumps(merged, indent=4), encoding='utf-8')
    temp.replace(BANK)
    print(f'All six PCard checks passed. Total questions: {len(merged)}')

if __name__ == '__main__':
    main()
