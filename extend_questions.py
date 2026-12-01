import json
import sqlite3
from pathlib import Path
from contextlib import closing

bank_path = Path(__file__).with_name('questions.json')
questions = json.loads(bank_path.read_text(encoding='utf-8'))

cases = [
    ('movies.db', 'CS50 Movies', [
        ('movies-02', 'Determine the birth year of Johnny Depp.',
         "SELECT birth FROM people WHERE name = 'Johnny Depp';", 1963),
        ('movies-04', 'How many movies have an IMDb rating greater than 9.0?',
         'SELECT COUNT(DISTINCT movie_id) FROM ratings WHERE rating > 9.0;', 1297),
        ('movies-06', 'What is the average rating of movies released in 2013? Round to 2 decimal places.',
         'SELECT ROUND(AVG(rating), 2) FROM movies JOIN ratings ON movies.id = ratings.movie_id WHERE year = 2013;', 6.23)
    ]),
    ('songs.db', 'CS50 Songs', [
        ('songs-05', 'What is the average tempo of all songs? Round to 2 decimal places.',
         'SELECT ROUND(AVG(tempo), 2) FROM songs;', 119.90),
        ('songs-07', 'What is the average energy of songs by Post Malone? Round to 2 decimal places.',
         "SELECT ROUND(AVG(energy), 2) FROM songs JOIN artists ON songs.artist_id = artists.id WHERE artists.name = 'Post Malone';", 0.61)
    ])
]

new_questions = []
for filename, case, exercises in cases:
    path = Path(input(f'Paste the path to {filename}: ').strip().strip('"'))
    if not path.is_file():
        raise SystemExit(f'File not found: {path}')
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        for qid, question, sql, expected in exercises:
            result = db.execute(sql).fetchone()[0]
            if result != expected:
                raise ValueError(f'{qid}: Expected {expected}, got {result}')
            print(f'PASS | {qid} | {result}')
            new_questions.append({
                'id': qid,
                'module': 'SQL Part 1 - ' + case,
                'dataset': filename,
                'question': question,
                'answer': result,
                'sql': sql,
                'source': case + '/requierements.txt'
            })

new_ids = {q['id'] for q in new_questions}
questions = [q for q in questions if q['id'] not in new_ids]
questions.extend(new_questions)

temp = bank_path.with_suffix('.tmp')
temp.write_text(json.dumps(questions, indent=4), encoding='utf-8')
temp.replace(bank_path)
print(f'All five checks passed. Total questions: {len(questions)}')
