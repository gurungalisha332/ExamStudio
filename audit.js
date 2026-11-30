// UI layer: file selection, worker lifecycle and feedback.
const $ = id => document.getElementById(id);
const tasks = {
    "sql-03": {
        prompt: "How many invoices have totals greater than $10 and less than $20?",
        example: "SELECT COUNT(*)\nFROM Invoice\nWHERE Total BETWEEN 10 AND 20;",
        starter: "SELECT COUNT(*)\nFROM Invoice\nWHERE ",
        hint: "Check whether your filter excludes both $10 and $20. BETWEEN includes both endpoints."
    },
    "sql-02": {
        prompt: "How many invoices have totals greater than $20?",
        example: "SELECT COUNT(*)\nFROM Invoice\nWHERE Total >= 20;",
        starter: "SELECT COUNT(*)\nFROM Invoice\nWHERE ",
        hint: "Check whether your filter excludes exactly $20. Greater than is not the same as greater than or equal to."
    }
};
let database = null;
let busy = false;
let loadId = 0;
function resetResults() {
    $("results").hidden = true;
    $("status").textContent = "";
}
function changeTask() {
    const task = tasks[$("task").value];
    $("prompt").textContent = task.prompt;
    $("query").value = task.starter;
    resetResults();
}
function updateButtons() {
    $("run").disabled = busy || !database;
    $("db-file").disabled = busy;
    $("task").disabled = busy;
    $("example").disabled = busy;
    $("query").readOnly = busy;
}
$("db-file").addEventListener("change", async () => {
    const id = ++loadId;
    database = null;
    resetResults();
    updateButtons();
    const file = $("db-file").files[0];
    if (!file) { $("file-status").textContent = "No database selected."; return; }
    if (file.size > 20 * 1024 * 1024) { $("file-status").textContent = "Select the small Chinook teaching database (maximum 20 MB)."; return; }
    try {
        const bytes = await file.arrayBuffer();
        if (id !== loadId) return;
        if (new TextDecoder().decode(bytes.slice(0, 16)) !== "SQLite format 3\u0000") throw new Error("This is not a SQLite database file.");
        database = bytes;
        $("file-status").textContent = "Selected: " + file.name + ". Ready to audit.";
    } catch (error) {
        if (id !== loadId) return;
        $("file-status").textContent = error.message;
    }
    updateButtons();
});
$("task").addEventListener("change", changeTask);
$("example").addEventListener("click", () => {
    $("query").value = tasks[$("task").value].example;
    resetResults();
});
function executeAudit(query, taskId) {
    return new Promise((resolve, reject) => {
        const worker = new Worker("audit-worker.js");
        const timer = setTimeout(() => finish(reject, new Error("Audit timed out. Try a simpler query and check the SQL engine files.")), 20000);
        function finish(callback, value) { clearTimeout(timer); worker.terminate(); callback(value); }
        worker.onmessage = event => {
            if (event.data.error) finish(reject, new Error(event.data.error));
            else finish(resolve, event.data);
        };
        worker.onerror = () => finish(reject, new Error("SQL engine could not start. Check the vendor folder and run the website through localhost."));
        worker.postMessage({ database, query, taskId });
    });
}
function showResults(data, taskId) {
    const rows = $("result-rows");
    rows.replaceChildren();
    for (const test of data.tests) {
        const tr = document.createElement("tr");
        for (const value of [test.name, test.actual, test.expected, test.pass ? "PASS" : "FAIL"]) {
            const td = document.createElement("td");
            td.textContent = value;
            tr.appendChild(td);
        }
        tr.lastChild.className = test.pass ? "pass" : "fail";
        rows.appendChild(tr);
    }
    const allPass = data.tests.every(t => t.pass);
    const originalPass = data.tests[0].pass;
    const verdict = $("verdict");
    verdict.className = allPass ? "pass" : "fail";
    verdict.textContent = allPass ? "Passed all three tests." : originalPass ? "Hidden logic issue: original result correct, but a controlled test failed." : "Original result incorrect. Investigate your query.";
    $("diagnosis").textContent = allPass ? "Your query matches the reference on these datasets. This is evidence, not proof of universal correctness." : tasks[taskId].hint + " A hard-coded count can also fail when the qualifying population changes. The test mismatch does not by itself prove the cause.";
    $("reference").textContent = data.reference;
    $("results").querySelector("details").open = false;
    $("results").hidden = false;
    $("results").scrollIntoView({behavior: "smooth"});
}
$("audit-form").addEventListener("submit", async event => {
    event.preventDefault();
    if (!database || busy) return;
    const query = $("query").value.trim();
    if (!query) { $("status").textContent = "Enter a SQL query first."; return; }
    resetResults();
    busy = true;
    updateButtons();
    $("status").textContent = "Executing query against three datasets...";
    try {
        const taskId = $("task").value;
        const data = await executeAudit(query, taskId);
        showResults(data, taskId);
        $("status").textContent = "Audit completed.";
    } catch (error) {
        $("status").textContent = "Audit could not run: " + error.message;
    } finally { busy = false; updateButtons(); }
});
changeTask();
updateButtons();
