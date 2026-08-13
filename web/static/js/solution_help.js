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
  return `SSC CGL ${q.subject_label || ""} ${q.topic || ""}: ${q.stem || ""} ${opts}.${ans} Explain step by step.`;
}

function solutionBlockHtml(q, opts) {
  const text = (q.solution || "").trim();
  if (text) {
    return `<div class="sol-have"><b>Solution:</b> ${escHtml(text)}</div>`;
  }
  const query = buildSolutionQuery(q);
  const g = "https://www.google.com/search?q=" + encodeURIComponent(query);
  const p = "https://www.perplexity.ai/search?q=" + encodeURIComponent(query);
  const c =
    "https://chatgpt.com/?q=" +
    encodeURIComponent(
      "You are an SSC CGL tutor. Explain this MCQ briefly and clearly.\n\n" + query
    );
  const aiBtn = `<button type="button" class="btn sm sol-ai-btn" data-qid="${q.id}">Generate AI solution here</button>`;
  return `
    <div class="sol-missing">
      <p><b>Solution is not available right now.</b></p>
      <p class="small muted">Search the web or ask AI for an explanation.</p>
      <div class="sol-actions">
        <a class="btn sm ghost" target="_blank" rel="noopener" href="${g}">Search on internet</a>
        <a class="btn sm ghost" target="_blank" rel="noopener" href="${p}">Ask AI (Perplexity)</a>
        <a class="btn sm ghost" target="_blank" rel="noopener" href="${c}">Ask AI (ChatGPT)</a>
        ${aiBtn}
      </div>
      <div class="sol-ai-out" id="ai_out_${q.id}"></div>
    </div>`;
}

async function requestAiSolution(qid, csrfToken, endpoint) {
  const out = document.getElementById("ai_out_" + qid);
  if (out) out.innerHTML = '<p class="small muted">Generating…</p>';
  try {
    const res = await fetch(endpoint, {
      method: "POST",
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
          escHtml(data.error || "AI not configured. Use Search / Perplexity / ChatGPT above.") +
          "</p>";
      }
      return;
    }
    if (out) {
      out.innerHTML =
        '<div class="sol-have"><b>AI solution:</b> ' + escHtml(data.solution) + "</div>";
    }
  } catch (err) {
    if (out) {
      out.innerHTML =
        '<p class="small">Could not reach AI. Use Search / Ask AI links above.</p>';
    }
  }
}
