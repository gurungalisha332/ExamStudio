// SQL layer: run each query in an isolated, temporary database copy.
const references = {
    "sql-03": "SELECT COUNT(*) FROM Invoice WHERE Total > 10 AND Total < 20;",
    "sql-02": "SELECT COUNT(*) FROM Invoice WHERE Total > 20;"
};
const fixtures = [
    { name: "Original Chinook", totals: null },
    { name: "Controlled test A", totals: [9.99, 10, 15, 20, 20.01] },
    { name: "Controlled test B", totals: [10, 20, 12, 13, 14] }
];
function scalar(db, sql) {
    const statement = db.prepare(sql);
    try {
        if (!statement.step()) throw new Error("Return one row with a numerical count.");
        const row = statement.get();
        if (row.length !== 1 || typeof row[0] !== "number" || !Number.isSafeInteger(row[0]) || row[0] < 0 || statement.step()) {
            throw new Error("Return exactly one row and one non-negative integer, such as COUNT(*).");
        }
        return row[0];
    } finally { statement.free(); }
}
self.onmessage = async event => {
    try {
        const { database, query, taskId } = event.data;
        const reference = references[taskId];
        if (!reference || typeof query !== "string") throw new Error("Invalid question or query.");
        // Intentionally limited syntax for these beginner counting exercises.
        const sql = query.trim().replace(/;\s*$/, "").trim();
        if (sql.length > 5000 || !/^(SELECT|WITH)\b/i.test(sql) || sql.includes(";")) throw new Error("Use one SELECT query (WITH is allowed), with at most one final semicolon.");
        try { importScripts("vendor/sql-wasm.js"); } catch (error) { throw new Error("Missing vendor/sql-wasm.js. Download the SQL engine files first."); }
        const SQL = await initSqlJs({ locateFile: filename => new URL("vendor/" + filename, self.location.href).href });
        const tests = [];
        for (const fixture of fixtures) {
            const db = new SQL.Database(new Uint8Array(database.slice(0)));
            try {
                if (!fixture.totals) {
                    if (scalar(db, "SELECT COUNT(*) FROM Invoice") !== 412 || scalar(db, references["sql-02"]) !== 4 || scalar(db, references["sql-03"]) !== 60 || scalar(db, "SELECT COUNT(*) FROM Invoice WHERE InvoiceId BETWEEN 1 AND 5") !== 5) throw new Error("This database does not match the expected Chinook course data. Select the supplied original file.");
                } else {
                    fixture.totals.forEach((total, index) => db.run("UPDATE Invoice SET Total = ? WHERE InvoiceId = ?", [total, index + 1]));
                }
                db.run("PRAGMA query_only = ON");
                const expected = scalar(db, reference);
                const actual = scalar(db, sql);
                tests.push({ name: fixture.name, expected, actual, pass: actual === expected });
            } finally { db.close(); }
        }
        self.postMessage({ tests, reference });
    } catch (error) { self.postMessage({ error: error.message || String(error) }); }
};
