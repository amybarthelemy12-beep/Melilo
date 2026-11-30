"use strict";
const question = document.querySelector("#question");
const run = document.querySelector("#run");
const statusLine = document.querySelector("#status");
const answer = document.querySelector("#answer");
const meta = document.querySelector("#meta");

async function initialize() {
  try {
    const response = await fetch("/api/config");
    if (!response.ok) throw new Error("Could not load the demo configuration.");
    const config = await response.json();
    question.replaceChildren(...Object.entries(config.questions).map(([id, label]) => new Option(label, id)));
    question.disabled = false;
    run.disabled = false;
    statusLine.textContent = "Ready. Only the bundled evidence goes to your local Lemonade server.";
    meta.textContent = "Model: " + config.model;
  } catch (error) {
    statusLine.textContent = error.message;
  }
}

run.addEventListener("click", async () => {
  run.disabled = true;
  question.disabled = true;
  answer.hidden = true;
  answer.textContent = "";
  statusLine.textContent = "Lemonade is generating an answer. First run can take longer while the model loads.";
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question: question.value})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The local request failed.");
    answer.textContent = result.answer;
    answer.hidden = false;
    meta.textContent = result.model + " · " + result.durationSeconds + " s";
    statusLine.textContent = result.truncated ? "The answer reached the output limit. Check for missing evidence." : "Answer ready. Check its citations against the records.";
  } catch (error) {
    statusLine.textContent = error.message;
  } finally {
    question.disabled = false;
    run.disabled = false;
  }
});
initialize();
