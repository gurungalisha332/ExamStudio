
// Store the question bank and current position

let questions = [];
let currentQuestion = 0;
let moduleRequest = 0;


// Load verified questions from the JSON file

async function loadQuestions() {

    if (questions.length > 0) {
        return;
    }

    const response = await fetch("questions.json", { cache: "no-store" });

    if (!response.ok) {
        throw new Error("Could not load questions.json");
    }

    const data = await response.json();

    if (!Array.isArray(data) || data.length === 0) {
        throw new Error("The question bank is empty or invalid.");
    }

    questions = data;
}


// Open the selected practice module

async function startPractice(moduleName) {

    const request = ++moduleRequest;

    const practiceArea =
        document.getElementById("practice-area");

    const message =
        document.getElementById("message");

    practiceArea.hidden = true;

    if (
        moduleName !== "SQL Practice" &&
        moduleName !== "Audit Your Answer"
    ) {
        message.textContent =
            moduleName + " is currently under development.";

        return;
    }

    message.textContent = "Loading verified questions...";

    try {

        await loadQuestions();

        if (request !== moduleRequest) {
            return;
        }

        currentQuestion = 0;

        if (moduleName === "Audit Your Answer") {

            const index = questions.findIndex(
                question => question.id === "sql-02"
            );

            if (index >= 0) {
                currentQuestion = index;
            }
        }

        message.textContent = "";

        practiceArea.hidden = false;

        displayQuestion();

        practiceArea.scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        if (request !== moduleRequest) {
            return;
        }

        message.textContent =
            "Unable to load the question bank. " +
            "Check that questions.json exists and " +
            "the Python server is running.";

        console.error(error);
    }
}


// Display the current question

function displayQuestion() {

    const question = questions[currentQuestion];

document.getElementById("dataset-name").textContent =
    "Dataset: " +
    (question.dataset || "Chinook_Sqlite.sqlite");
    document.getElementById("module-name")
        .textContent = question.module;

    document.getElementById("question-title")
        .textContent = "Question " + (currentQuestion + 1);

    document.getElementById("question-text")
        .textContent = question.question;

    document.getElementById("question-counter")
        .textContent =
            "Question " + (currentQuestion + 1) +
            " of " + questions.length;

    const progress =
        document.getElementById("question-progress");

    progress.max = questions.length;
    progress.value = currentQuestion + 1;

    document.getElementById("student-answer").value = "";

    const feedback =
        document.getElementById("feedback");

    feedback.textContent = "";
    feedback.className = "";

    document.getElementById("previous-button")
        .disabled = currentQuestion === 0;

    document.getElementById("next-button")
        .disabled = currentQuestion === questions.length - 1;

    createNavigation();
}


// Create numbered question buttons

function createNavigation() {

    const navigation =
        document.getElementById("question-navigation");

    navigation.textContent = "";

    questions.forEach((question, index) => {

        const button = document.createElement("button");

        button.type = "button";
        button.textContent = index + 1;
        button.className = "question-number";

        if (index === currentQuestion) {

            button.classList.add("active");

            button.setAttribute("aria-current", "true");
        }

        button.addEventListener("click", () => {

            currentQuestion = index;

            displayQuestion();

        });

        navigation.appendChild(button);

    });
}


// Evaluate the student's answer

function auditAnswer(event) {

    event.preventDefault();

    const input =
        document.getElementById("student-answer");

    if (input.value.trim() === "" || !input.checkValidity()) {
        return;
    }

    const answer = Number(input.value);

    const question = questions[currentQuestion];

    const feedback =
        document.getElementById("feedback");

    if (answer === question.answer) {

        feedback.className = "correct";

        feedback.textContent =
            "Correct! Your answer matches the verified result." +
            "\n\nVerified SQL solution:\n" +
            question.sql;

    } else {

        feedback.className = "incorrect";

        feedback.textContent =
            getDiagnosticFeedback(question.id, answer);

    }
}


// Investigate known analytical errors

function getDiagnosticFeedback(questionId, answer) {

    if (questionId === "sql-02") {

        if (answer === 412) {

            return "Your result matches the total number of invoices. Check whether you applied the required filter using WHERE.";

        }

        if (answer === 56) {

            return "Your result matches a known join-related counting error. Are you counting invoices or individual invoice lines?";

        }

        if (answer === 2240) {

            return "Your result matches the total number of invoice lines. Check whether you selected the correct table.";

        }

    }

    return "Your answer does not match the verified result. Review your selected table, counting method and filter conditions, then try again.";
}


// Move to the next question

function nextQuestion() {

    if (currentQuestion < questions.length - 1) {

        currentQuestion++;

        displayQuestion();

    }
}


// Move to the previous question

function previousQuestion() {

    if (currentQuestion > 0) {

        currentQuestion--;

        displayQuestion();

    }
}


// Return to the homepage

function closePractice() {

    moduleRequest++;

    document.getElementById("practice-area").hidden = true;

    document.getElementById("message").textContent = "";

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });

}


// Listen for student interactions

document.getElementById("answer-form")
    .addEventListener("submit", auditAnswer);

document.getElementById("next-button")
    .addEventListener("click", nextQuestion);

document.getElementById("previous-button")
    .addEventListener("click", previousQuestion);
