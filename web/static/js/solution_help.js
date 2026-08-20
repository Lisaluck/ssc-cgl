/* Shared solution UI: show text, or Search / Ask AI when missing. */
function escHtml(s) {
  return (s || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function buildSolutionQuery(q) {
  const opts = ["A", "B", "C", "D"]
    .filter((k) => q.options && q.options[k])
    .map((k) => `(${k}) ${q.options[k]}`)
    .join(" ");
  const ans = q.answer ? ` Correct option: (${q.answer}).` : "";
  return `SSC CGL ${q.subject_label || ""} ${q.topic || ""}: ${q.stem || ""} ${opts}.${ans} Explain in simple English. Give a short exam trick, then a detailed step-by-step solution.`;
}

function nlHtml(s) {
  return escHtml(s).replace(/\n/g, "<br>");
}

function formatAiHtml(data) {
  const trick = (data && data.trick) || "";
  const solution = (data && data.solution) || "";
  if (!trick && !solution) return "";
  let html = '<div class="sol-ai">';
  if (trick) {
    html += `<div class="sol-trick"><b>Short trick</b><p>${nlHtml(trick)}</p></div>`;
  }
  if (solution) {
    html += `<div class="sol-detail"><b>Detailed solution</b><p>${nlHtml(solution)}</p></div>`;
  }
  html += "</div>";
  return html;
}

function solutionBlockHtml(q) {
  const text = (q.solution || "").trim();
  if (text) {
    return `<div class="sol-have"><b>Solution:</b> ${nlHtml(text)}</div>`;
  }
  const query = buildSolutionQuery(q);
  const g = "https://www.google.com/search?q=" + encodeURIComponent(query);
  const p = "https://www.perplexity.ai/search?q=" + encodeURIComponent(query);
  const c =
    "https://chatgpt.com/?q=" +
    encodeURIComponent(
      "You are an SSC CGL tutor. Use simple English. Give: 1) Short trick 2) Detailed step-by-step solution.\n\n" +
        query
    );
  const aiBtn = `<button type="button" class="btn sm sol-ai-btn" data-qid="${q.id}">Explain with AI</button>`;
  return `
    <div class="sol-missing">
      <p><b>No saved solution.</b> Get a short trick and a simple detailed solution.</p>
      <div class="sol-actions">
        ${aiBtn}
        <a class="btn sm ghost" target="_blank" rel="noopener" href="${g}">Search</a>
        <a class="btn sm ghost" target="_blank" rel="noopener" href="${p}">Perplexity</a>
        <a class="btn sm ghost" target="_blank" rel="noopener" href="${c}">ChatGPT</a>
      </div>
      <div class="sol-ai-out" id="ai_out_${q.id}"></div>
    </div>`;
}

async function requestAiSolution(qid, csrfToken, endpoint) {
  const out = document.getElementById("ai_out_" + qid);
  if (out) out.innerHTML = '<p class="small muted">Writing a simple explanation…</p>';
  try {
    const res = await fetch(endpoint, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken || "",
      },
      body: JSON.stringify({ question_id: qid }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      if (out) {
        out.innerHTML =
          '<p class="small">' +
          escHtml(data.error || "AI is not configured. Use Search / Perplexity / ChatGPT.") +
          "</p>";
      }
      return;
    }
    if (out) {
      out.innerHTML = formatAiHtml(data) || '<div class="sol-have">' + nlHtml(data.solution || "") + "</div>";
    }
  } catch (err) {
    if (out) {
      out.innerHTML = '<p class="small">Could not reach AI. Use Search / ChatGPT instead.</p>';
    }
  }
}
