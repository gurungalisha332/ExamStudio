
import sqlite3
import json
from pathlib import Path

# Locate the original course database

path_text = input("Paste the database file path: ")
database = Path(path_text.strip().strip('"')).expanduser()

if not database.is_file():
    raise SystemExit(
        "Database not found. Check the path and try again."
    )


# Questions, SQL solutions and expected answers

questions = [
    (
        "sql-01",
        "How many rows are in the invoice table?",
        "SELECT COUNT(*) FROM Invoice;",
        412
    ),
    (
        "sql-02",
        "How many invoices have totals greater than $20?",
        "SELECT COUNT(*) FROM Invoice WHERE Total > 20;",
        4
    ),
    (
        "sql-03",
        "How many invoices have totals greater than $10 and less than $20?",
        "SELECT COUNT(*) FROM Invoice WHERE Total > 10 AND Total < 20;",
        60
    ),
    (
        "sql-04",
        "How many invoices have a billing country that starts with C?",
        "SELECT COUNT(*) FROM Invoice WHERE BillingCountry LIKE 'C%';",
        77
    ),
    (
        "sql-05",
        "How many customers list their company?",
        "SELECT COUNT(*) FROM Customer WHERE Company IS NOT NULL;",
        10
    ),
    (
        "sql-06",
        "How many distinct prices are there?",
        "SELECT COUNT(DISTINCT UnitPrice) FROM InvoiceLine;",
        2
    )
]


# Connect to the database in read-only mode

question_bank = []

connection = sqlite3.connect(
    database.resolve().as_uri() + "?mode=ro",
    uri=True
)


# Execute and verify each SQL query

try:
    for question_id, question, sql, expected in questions:

        result = connection.execute(sql).fetchone()[0]

        if result != expected:
            raise ValueError(
                f"{question_id}: Expected {expected}, got {result}"
            )

        print(f"PASS | {question_id} | {result}")

        question_bank.append({
            "id": question_id,
            "module": "SQL Part 1 - PwC Chinook",
            "question": question,
            "answer": result,
            "sql": sql,
            "source": "PWC SQL.docx"
        })

finally:
    connection.close()


# Export the verified question bank

output = Path(__file__).with_name("questions.json")

output.write_text(
    json.dumps(question_bank, indent=4),
    encoding="utf-8"
)

print("All six answers verified. questions.json created.")
