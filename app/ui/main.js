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

/** Display the corrected code in the panel */
function showCorrectedCode(code) {
  const content = $("#corrected-code-content");
  const noCode = $("#no-corrected-code");
  if (!code || code.trim() === "") {
    content.textContent = "";
    noCode.classList.remove("hidden");
    return;
  }
  content.textContent = code;
  noCode.classList.add("hidden");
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
  $("#copy-corrected-code").addEventListener("click", () => copyText($("#corrected-code-content").textContent || "", $("#copy-corrected-code")));
}

/** Render results into #results */
function renderResults(data) {
  const res = /** @type {AnalyzeResponse} */ (data);
  const root = $("#results");
  const scoresEl = $("#scores");
  root.innerHTML = "";

  scoresEl.innerHTML = `Quality: <span class="font-semibold">${res.scores.quality}</span> · Maintainability: <span class="font-semibold">${res.scores.maintainability}</span> · Risk: <span class="font-semibold">${res.scores.risk_level}</span>`;

  // Display corrected code if available
  if (res.corrected_code) {
    showCorrectedCode(res.corrected_code);
  } else {
    showCorrectedCode(null);
  }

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
    const res = await fetch("/analyze-code?t=" + Date.now(), {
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
    console.log("Analysis response:", data);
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

/** Switch between tabs */
function switchTab(tabName) {
  const analyzeTab = $("#analyze-tab");
  const convertTab = $("#convert-tab");
  const analyzeBtn = $("#tab-analyze");
  const convertBtn = $("#tab-convert");

  if (tabName === "analyze") {
    analyzeTab.classList.remove("hidden");
    convertTab.classList.add("hidden");
    analyzeBtn.classList.add("border-blue-500", "text-blue-400");
    analyzeBtn.classList.remove("border-transparent", "text-gray-400");
    convertBtn.classList.remove("border-blue-500", "text-blue-400");
    convertBtn.classList.add("border-transparent", "text-gray-400");
  } else {
    convertTab.classList.remove("hidden");
    analyzeTab.classList.add("hidden");
    convertBtn.classList.add("border-blue-500", "text-blue-400");
    convertBtn.classList.remove("border-transparent", "text-gray-400");
    analyzeBtn.classList.remove("border-blue-500", "text-blue-400");
    analyzeBtn.classList.add("border-transparent", "text-gray-400");
  }
}

/** Display converted code in the panel */
function showConvertedCode(code) {
  const content = $("#converted-code-content");
  const noCode = $("#no-converted-code");
  if (!code || code.trim() === "") {
    content.textContent = "";
    noCode.classList.remove("hidden");
    return;
  }
  content.textContent = code;
  noCode.classList.add("hidden");
}

/** Convert code handler */
async function convertCode() {
  const sourceCode = $("#convert-source-code").value;
  const sourceLang = $("#convert-source-lang").value;
  const targetLang = $("#convert-target-lang").value;
  const status = $("#convert-status");
  const infoDiv = $("#convert-info");

  if (!sourceCode.trim()) {
    infoDiv.innerHTML = '<p class="text-red-400">Please paste code to convert</p>';
    return;
  }

  status.textContent = "Converting...";
  status.classList.remove("text-red-400");

  try {
    const res = await fetch("/convert-code", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        code: sourceCode,
        source_language: sourceLang,
        target_language: targetLang,
      }),
    });

    if (!res.ok) {
      const err = await res.text();
      status.textContent = "Error";
      status.classList.add("text-red-400");
      infoDiv.innerHTML = `<pre class="text-red-300 text-xs">${escapeHtml(err)}</pre>`;
      return;
    }

    const data = await res.json();
    console.log("Conversion response:", data);

    // Display conversion info
    infoDiv.innerHTML = `
      <div class="space-y-2">
        <div class="bg-gray-900 p-2 rounded">
          <p class="text-sm font-medium text-purple-300">Conversion: ${escapeHtml(data.source_language)} → ${escapeHtml(data.target_language)}</p>
        </div>
        <div class="bg-gray-900 p-2 rounded">
          <p class="text-xs text-gray-300"><strong>Notes:</strong></p>
          <p class="text-xs text-gray-400 mt-1">${escapeHtml(data.notes)}</p>
        </div>
        <div class="bg-gray-900 p-2 rounded">
          <p class="text-xs text-gray-300"><strong>Status:</strong> ${data.success ? '<span class="text-green-400">✓ Success</span>' : '<span class="text-red-400">✗ Failed</span>'}</p>
        </div>
      </div>
    `;

    // Display converted code
    showConvertedCode(data.converted_code);
    status.textContent = "Done";
  } catch (err) {
    status.textContent = "Network error";
    status.classList.add("text-red-400");
    infoDiv.innerHTML = `<pre class="text-red-300 text-xs">${escapeHtml(String(err))}</pre>`;
  }
}

/** Setup event listeners and initial theme */
function setup() {
  $("#analyze").addEventListener("click", analyzeCode);
  $("#sample").addEventListener("click", loadSample);
  $("#toggle-theme").addEventListener("click", () => applyTheme());
  $("#language").addEventListener("change", (e) => updateEditorLabel(e.target.value));
  
  // Tab switching
  $("#tab-analyze").addEventListener("click", () => switchTab("analyze"));
  $("#tab-convert").addEventListener("click", () => switchTab("convert"));
  
  // Conversion
  $("#convert-btn").addEventListener("click", convertCode);
  $("#copy-converted-code").addEventListener("click", () => copyText($("#converted-code-content").textContent || "", $("#copy-converted-code")));
  
  // Keyboard shortcut Ctrl/Cmd + Enter
  $("#code").addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      analyzeCode();
    }
  });
  
  $("#convert-source-code").addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      convertCode();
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

// Folder Upload Handler
function setupFolderUpload() {
  const uploadBtn = $("#folder-upload-btn");
  const modal = $("#folder-upload-modal");
  const cancelBtn = $("#folder-cancel-btn");
  const analyzeBtn = $("#folder-analyze-btn");
  const folderInput = $("#folder-input");

  if (!uploadBtn) {
    console.warn("Folder upload button not found");
    return;
  }

  uploadBtn.addEventListener("click", () => {
    modal.classList.remove("hidden");
  });

  cancelBtn.addEventListener("click", () => {
    modal.classList.add("hidden");
    folderInput.value = "";
  });

  analyzeBtn.addEventListener("click", async () => {
    console.log("Analyze button clicked");
    const files = Array.from(folderInput.files);
    console.log("Files selected:", files.length);
    
    if (files.length === 0) {
      alert("Please select a folder");
      return;
    }

    modal.classList.add("hidden");
    const status = $("#status");
    status.textContent = "Uploading and analyzing folder…";
    status.classList.remove("text-red-400");

    try {
      // Create FormData to send multiple files
      const formData = new FormData();
      files.forEach((file) => {
        formData.append("files", file);
      });

      console.log("Sending request to /analyze-folder");
      const res = await fetch("/analyze-folder", {
        method: "POST",
        body: formData,
      });

      console.log("Response status:", res.status);

      if (!res.ok) {
        const txt = await res.text();
        status.textContent = "Error";
        status.classList.add("text-red-400");
        console.error("Error response:", txt);
        alert("Error analyzing folder: " + txt);
        return;
      }

      const data = await res.json();
      console.log("Folder analysis response:", data);
      renderFolderResults(data);
      status.textContent = "Folder analysis complete";
    } catch (err) {
      status.textContent = "Error";
      status.classList.add("text-red-400");
      console.error("Folder analysis error:", err);
      alert("Error: " + String(err));
    } finally {
      folderInput.value = "";
    }
  });

  // Close modal on outside click
  modal.addEventListener("click", (e) => {
    if (e.target === modal) {
      modal.classList.add("hidden");
      folderInput.value = "";
    }
  });
}

/** Render folder analysis results */
function renderFolderResults(data) {
  const root = $("#results");
  root.innerHTML = "";

  const summary = document.createElement("div");
  summary.className = "bg-gradient-to-r from-green-900 to-green-800 p-4 rounded border border-green-700";
  summary.innerHTML = `
    <h2 class="text-lg font-semibold mb-2">📁 Folder Analysis Results</h2>
    <div class="grid grid-cols-3 gap-4 mb-3">
      <div>
        <p class="text-sm text-gray-300">Files Analyzed</p>
        <p class="text-2xl font-bold text-green-300">${data.total_files_analyzed}</p>
      </div>
      <div>
        <p class="text-sm text-gray-300">Overall Quality</p>
        <p class="text-2xl font-bold text-green-300">${(data.overall_quality_score || 0).toFixed(1)}/100</p>
      </div>
      <div>
        <p class="text-sm text-gray-300">Risk Level</p>
        <p class="text-2xl font-bold ${data.overall_risk_level === "High" ? "text-red-400" : data.overall_risk_level === "Medium" ? "text-yellow-400" : "text-green-400"}">${data.overall_risk_level}</p>
      </div>
    </div>
    <p class="text-sm text-gray-200 mb-4">${data.summary || ""}</p>
    ${
      data.download_available
        ? `<div class="flex gap-2">
            <button class="download-folder-btn px-4 py-2 bg-blue-600 hover:bg-blue-500 rounded text-sm flex items-center gap-2 font-semibold" data-folder-id="${data.folder_id}">
              <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" /></svg>
              Download Corrected Folder
            </button>
            <button class="copy-folder-btn px-4 py-2 bg-purple-600 hover:bg-purple-500 rounded text-sm flex items-center gap-2 font-semibold" data-folder-id="${data.folder_id}">
              <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" /></svg>
              Copy All Corrected Code
            </button>
          </div>`
        : ""
    }
  `;
  root.appendChild(summary);

  // Render each file analysis
  if (data.file_analyses && data.file_analyses.length > 0) {
    const filesDiv = document.createElement("div");
    filesDiv.className = "mt-4";
    filesDiv.innerHTML = `<h3 class="font-medium mb-3">Files</h3>`;

    data.file_analyses.forEach((fileData) => {
      const fileCard = document.createElement("div");
      fileCard.className = "bg-gray-800 border border-gray-700 rounded p-3 mb-2 cursor-pointer hover:border-gray-600";

      const header = document.createElement("div");
      header.className = "flex items-center justify-between";

      const info = document.createElement("div");
      info.innerHTML = `
        <p class="font-mono text-sm">${fileData.file_name}</p>
        <p class="text-xs text-gray-400">${fileData.language} • Quality: <span class="text-green-300 font-semibold">${fileData.analysis.scores.quality}</span>/100</p>
      `;

      const arrow = document.createElement("span");
      arrow.textContent = "▼";
      arrow.className = "text-gray-400 transition-transform";

      header.appendChild(info);
      header.appendChild(arrow);
      fileCard.appendChild(header);

      const details = document.createElement("div");
      details.className = "hidden mt-3 pt-3 border-t border-gray-700 text-sm space-y-2";

      // Issues
      if (fileData.analysis.issues && fileData.analysis.issues.length > 0) {
        const issuesDiv = document.createElement("div");
        issuesDiv.innerHTML = `<strong class="text-yellow-300">Issues (${fileData.analysis.issues.length}):</strong>`;
        fileData.analysis.issues.slice(0, 3).forEach((issue) => {
          const issueEl = document.createElement("div");
          issueEl.className = "text-xs text-gray-300 ml-2 mt-1";
          issueEl.textContent = `• Line ${issue.line}: ${issue.message.substring(0, 60)}...`;
          issuesDiv.appendChild(issueEl);
        });
        details.appendChild(issuesDiv);
      }

      // Corrected Code Preview with Copy button
      if (fileData.analysis.corrected_code) {
        const codeDiv = document.createElement("div");
        codeDiv.innerHTML = `<strong class="text-green-300">Corrected Code Preview:</strong>`;
        const codeContainer = document.createElement("div");
        codeContainer.className = "relative mt-1";
        const pre = document.createElement("pre");
        pre.className = "bg-gray-900 p-2 rounded text-xs overflow-auto max-h-40 text-green-300";
        pre.textContent = fileData.analysis.corrected_code.substring(0, 300);
        const copyBtn = document.createElement("button");
        copyBtn.className = "copy-file-code-btn absolute top-1 right-1 px-2 py-1 bg-green-700 hover:bg-green-600 rounded text-xs";
        copyBtn.textContent = "Copy";
        copyBtn.dataset.code = fileData.analysis.corrected_code;
        copyBtn.dataset.filename = fileData.file_name;
        codeContainer.appendChild(pre);
        codeContainer.appendChild(copyBtn);
        codeDiv.appendChild(codeContainer);
        details.appendChild(codeDiv);
      }

      fileCard.appendChild(details);

      // Toggle details on click
      fileCard.addEventListener("click", () => {
        details.classList.toggle("hidden");
        arrow.style.transform = details.classList.contains("hidden")
          ? "rotate(0deg)"
          : "rotate(180deg)";
      });

      filesDiv.appendChild(fileCard);
    });

    root.appendChild(filesDiv);
  }

  // Attach event listeners for download and copy buttons
  setTimeout(() => {
    document.querySelectorAll(".download-folder-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        downloadCorrectedFolder(data.folder_id);
      });
    });

    document.querySelectorAll(".copy-folder-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        copyAllCorrectedCode(data.file_analyses);
      });
    });

    document.querySelectorAll(".copy-file-code-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        copyText(btn.dataset.code, btn);
      });
    });
  }, 0);
}

/** Download corrected folder as ZIP */
async function downloadCorrectedFolder(folderId) {
  try {
    const response = await fetch(`/download-corrected-folder/${folderId}`);
    if (!response.ok) {
      alert("Failed to download folder");
      return;
    }
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "corrected_code.zip";
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  } catch (err) {
    console.error("Download error:", err);
    alert("Error downloading folder: " + String(err));
  }
}

/** Copy all corrected code to clipboard */
async function copyAllCorrectedCode(fileAnalyses) {
  let allCode = "# ALL CORRECTED CODE FILES\n\n";
  fileAnalyses.forEach((fileData) => {
    allCode += `\n${"=".repeat(60)}\n# FILE: ${fileData.file_name}\n${"=".repeat(60)}\n\n`;
    allCode += fileData.analysis.corrected_code || "// No corrections available";
  });
  
  try {
    await navigator.clipboard.writeText(allCode);
    alert(`✓ Copied corrected code for ${fileAnalyses.length} files to clipboard`);
  } catch (err) {
    console.error("Copy error:", err);
    alert("Error copying to clipboard: " + String(err));
  }
}

// Initialize
document.addEventListener("DOMContentLoaded", () => {
  setup();
  setupFolderUpload();
});
