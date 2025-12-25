/* Minimal, modular UI logic using modern JS and JSDoc for types. */

const $ = (sel) => document.querySelector(sel);

/**
 * @typedef {Object} AnalyzeResponse
 * @property {Array} issues
 * @property {Object} complexity
 * @property {Object} security
 * @property {Object} ml_prediction
 * @property {Object} scores
 */

/** Set or toggle dark mode and persist preference */
function applyTheme(pref) {
  if (pref === undefined) {
    const current = document.documentElement.classList.toggle("dark");
    localStorage.setItem("theme", document.documentElement.classList.contains("dark") ? "dark" : "light");
    return;
  }
  if (pref === "dark") document.documentElement.classList.add("dark");
  else document.documentElement.classList.remove("dark");
  localStorage.setItem("theme", pref);
}

/** Display the suggested fix code in the panel */
function showSuggestedFix(code) {
  const panel = $("#suggested-fix");
  const pre = $("#suggested-fix-code");
  if (!code) {
    panel.classList.add("hidden");
    pre.textContent = "";
    return;
  }
  pre.textContent = code;
  panel.classList.remove("hidden");
}

/** Copy text to clipboard and show temporary feedback on the button */
async function copyText(text, button) {
  try {
    await navigator.clipboard.writeText(text);
    const original = button.innerHTML;
    button.innerHTML = "Copied";
    setTimeout(() => (button.innerHTML = original), 1200);
  } catch (e) {
    // fallback
    alert("Copy failed: " + e);
  }
}

// attach copy original and copy fix handlers
function attachClipboardHandlers() {
  $("#copy-code").addEventListener("click", () => copyText($("#code").value, $("#copy-code")));
  $("#copy-fix").addEventListener("click", () => copyText($("#suggested-fix-code").textContent || "", $("#copy-fix")));
  $("#close-fix").addEventListener("click", () => showSuggestedFix(null));
}

/** Render results into #results */
function renderResults(data) {
  const res = /** @type {AnalyzeResponse} */ (data);
  const root = $("#results");
  const scoresEl = $("#scores");
  root.innerHTML = "";

  scoresEl.innerHTML = `Quality: <span class="font-semibold">${res.scores.quality}</span> · Maintainability: <span class="font-semibold">${res.scores.maintainability}</span> · Risk: <span class="font-semibold">${res.scores.risk_level}</span>`;

  // Issues
  const issuesWrap = document.createElement("div");
  issuesWrap.innerHTML = `<h3 class="font-medium">Issues</h3>`;
  if (!res.issues || res.issues.length === 0) {
    const p = document.createElement("p");
    p.className = "text-sm text-green-300";
    p.textContent = "No issues found.";
    issuesWrap.appendChild(p);
  } else {
    const ul = document.createElement("ul");
    ul.className = "list-disc ml-5 space-y-2";
    res.issues.forEach((i, idx) => {
      const li = document.createElement("li");
      const container = document.createElement("div");
      container.className = "flex items-start justify-between gap-3";
      const left = document.createElement("div");
      left.innerHTML = `<strong class="text-yellow-300">${escapeHtml(i.type)}</strong> (${escapeHtml(i.severity)}) at line ${escapeHtml(String(i.line))}: ${escapeHtml(i.message)} <div class="text-xs text-gray-400 mt-1">Suggestion: ${escapeHtml(i.suggestion)}</div>`;
      container.appendChild(left);
      const right = document.createElement("div");
      if (i.fixed_code) {
        const btn = document.createElement("button");
        // add right margin to ensure spacing from scrollbar
        btn.className = "px-2 py-1 mr-4 bg-green-600 hover:bg-green-500 rounded text-xs text-white";
        btn.textContent = "Show Fix";
        btn.addEventListener("click", () => {
          showSuggestedFix(i.fixed_code);
        });
        right.appendChild(btn);
      } else {
        const span = document.createElement("span");
        span.className = "text-xs text-gray-400";
        span.textContent = "No automatic fix";
        right.appendChild(span);
      }
      container.appendChild(right);
      li.appendChild(container);
      ul.appendChild(li);
    });
    issuesWrap.appendChild(ul);
  }
  root.appendChild(issuesWrap);

  // ML
  const ml = document.createElement("div");
  ml.className = "mt-4";
  ml.innerHTML = `<h3 class="font-medium">ML Prediction</h3>
    <p class="text-sm">Bug probability: <strong>${(res.ml_prediction.bug_probability * 100).toFixed(1)}%</strong></p>`;
  const expl = res.ml_prediction.explanation?.summary || [];
  if (expl.length) {
    const ul = document.createElement("ul");
    ul.className = "list-disc ml-5 text-sm text-gray-300";
    expl.forEach((s) => {
      const li = document.createElement("li");
      li.textContent = `${s.feature}: ${Number(s.contribution).toFixed(3)}`;
      ul.appendChild(li);
    });
    ml.appendChild(ul);
  }
  root.appendChild(ml);

  // Security
  const sec = document.createElement("div");
  sec.className = "mt-4";
  sec.innerHTML = `<h3 class="font-medium">Security Findings (Bandit)</h3>`;
  if (!res.security.issues || res.security.issues.length === 0) {
    const p = document.createElement("p");
    p.className = "text-sm text-green-300";
    p.textContent = "No security issues.";
    sec.appendChild(p);
  } else {
    const ul = document.createElement("ul");
    ul.className = "list-disc ml-5 text-sm text-gray-300";
    res.security.issues.forEach((s) => {
      const li = document.createElement("li");
      li.textContent = `${s.test_name} (${s.issue_severity}) line ${s.line_number}: ${s.text}`;
      ul.appendChild(li);
    });
    sec.appendChild(ul);
  }
  root.appendChild(sec);

  attachClipboardHandlers();
}

/** Escape text for innerHTML */
function escapeHtml(str) {
  if (typeof str !== "string") return String(str);
  return str.replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

/** Handle analyze request */
async function analyzeCode() {
  const code = $("#code").value;
  const language = $("#language") ? $("#language").value : "python";
  const status = $("#status");
  status.textContent = "Analyzing…";
  status.classList.remove("text-red-400");
  try {
    const res = await fetch("/analyze-code", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code, language }),
    });
    if (!res.ok) {
      const txt = await res.text();
      status.textContent = "Error";
      status.classList.add("text-red-400");
      $("#results").innerHTML = `<pre class="text-sm text-red-300">${escapeHtml(txt)}</pre>`;
      return;
    }
    const data = await res.json();
    renderResults(data);
    status.textContent = "Done";
  } catch (err) {
    status.textContent = "Network error";
    status.classList.add("text-red-400");
    $("#results").innerHTML = `<pre class="text-sm text-red-300">${escapeHtml(String(err))}</pre>`;
  }
}

const SAMPLES = {
  python: `def badName():\n    data = 0\n    while True:\n        data += 1\n`,
  javascript: `function logicalErrorExample(){\n  const numbers = [10,20,30,40,50];\n  let sum = 0;\n  for (let i=0;i<numbers.length;i++){\n    sum += numbers[i];\n  }\n  let average = sum / numbers.length;\n  console.log("Average:", average);\n}\n`,
  java: `public class LogicalErrorExample {\n  public static void main(String[] args) {\n    int[] numbers = {10, 20, 30, 40, 50};\n    int sum = 0;\n    for (int i=0; i <= numbers.length; i++) {\n      sum += numbers[i];\n    }\n    int average = sum / numbers.length;\n    System.out.println("Average: " + average);\n  }\n}\n`,
  go: `package main\nimport "fmt"\nfunc main() {\n    numbers := []int{10,20,30,40,50}\n    sum := 0\n    for i := 0; i <= len(numbers); i++ {\n        sum += numbers[i]\n    }\n    fmt.Println(sum)\n}\n`,
  c: `#include <stdio.h>\nint main(){\n  int numbers[] = {10,20,30,40,50};\n  int sum = 0;\n  for (int i=0; i<=5; i++){\n    sum += numbers[i];\n  }\n  printf(\"Average: %d\\n\", sum/5);\n  return 0;\n}\n`,
  cpp: `#include <iostream>\nusing namespace std;\nint main(){\n  int numbers[] = {10,20,30,40,50};\n  int sum = 0;\n  for (int i=0;i<=5;i++) sum += numbers[i];\n  cout << \"Average: \" << sum/5 << endl;\n  return 0;\n}\n`,
  rust: `fn main() {\n    let numbers = [10,20,30,40,50];\n    let mut sum = 0;\n    for i in 0..=numbers.len() {\n        sum += numbers[i];\n    }\n    println!(\"Average: {}\", sum / numbers.len());\n}\n`,
  other: `// Paste code in any language. The service will provide generic checks for non-Python languages.\n`,
};

/** Capitalize human label */
function cap(s){ return s ? s.charAt(0).toUpperCase()+s.slice(1) : s; }

/** Update editor label and placeholder for language */
function updateEditorLabel(lang){
  const label = $("#editor-label");
  const code = $("#code");
  const human = lang === "other" ? "Plain Text" : cap(lang);
  label.textContent = `Code (${human})`;
  code.placeholder = `Paste ${human} code here`;
}

/** Load a sample snippet for the selected language */
function loadSample(){
  const lang = $("#language") ? $("#language").value : "python";
  $("#code").value = SAMPLES[lang] || SAMPLES.other;
  updateEditorLabel(lang);
}

/** Setup event listeners and initial theme */
function setup() {
  $("#analyze").addEventListener("click", analyzeCode);
  $("#sample").addEventListener("click", loadSample);
  $("#toggle-theme").addEventListener("click", () => applyTheme());
  $("#language").addEventListener("change", (e) => updateEditorLabel(e.target.value));
  // Keyboard shortcut Ctrl/Cmd + Enter
  $("#code").addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      analyzeCode();
    }
  });
  // Apply persisted theme
  const t = localStorage.getItem("theme") || "dark";
  applyTheme(t);
  // initialize editor label and focus
  updateEditorLabel($("#language").value || "python");
  $("#code").focus();
  attachClipboardHandlers();
}

// Initialize
document.addEventListener("DOMContentLoaded", setup);
