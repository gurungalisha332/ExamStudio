# ExamStudio

An interactive examination preparation website developed for the Data Analytics in Accounting course at the University of Southern Denmark (SDU).

## Project purpose

ExamStudio helps students practise accounting and business data analytics using exercises based on the original course materials.

## Features

- 137 practice questions across six course sections.
- Four Excel practice modules.
- SQL practice covering Chinook, CS50 and Purchasing Cards.
- Timed and untimed mock examinations.
- Automatic scoring and revision recommendations.
- Worked solutions and analytical guidance.
- Audit Your Answer 2.0.

## Main improvement: Audit Your Answer 2.0

The SQL audit laboratory executes student queries against the original Chinook database and two controlled alternative datasets. It demonstrates how incorrect analytical methods can produce coincidentally correct answers.

Controlled experiments detected three deliberately flawed query variants and accepted three correct variants, with all 18 individual test outcomes matching expectations.

## Technologies

- HTML
- CSS
- JavaScript
- Python
- JSON
- SQLite
- sql.js and WebAssembly
- Git and GitHub

## Running locally

Install Python, open a terminal in the project directory and run:

```powershell
python -m http.server 8000 --bind 127.0.0.1
```

Open http://localhost:8000 in your browser.

## Quality assurance

The project includes Python verification programs for the original course datasets and an automated quality assurance program.

122 data-based answers were independently verified. An additional 15 conceptual questions are based on the course materials.

## Limitations

This website is a self-study tool, not a secure examination platform. Passing controlled SQL tests provides evidence of correctness for the tested scenarios, not proof of universal correctness.

The Excel modules assess short answers rather than complete spreadsheets. The mock examination format is not an official SDU grading system.

## AI assistance

ChatGPT assisted with software development, question preparation, debugging, statistical analysis and documentation. Generated outputs were checked using the original datasets, automated verification programs and manual browser testing.

## Acknowledgements

Developed as a student project for Data Analytics in Accounting at SDU.

Course materials remain subject to their respective owners' rights.

The project uses sql.js version 1.13.0 under the MIT licence. Copyright and licence information are included in the vendor folder.

https://github.com/sql-js/sql.js

This project is not an official SDU website.