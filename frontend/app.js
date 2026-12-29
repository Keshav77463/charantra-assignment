"use strict";

const paths = {
  layers: ["m12 3 9 5-9 5-9-5 9-5Z", "m3 12 9 5 9-5", "m3 16 9 5 9-5"],
  plus: ["M12 5v14M5 12h14"],
  message: ["M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l-2 2v-10A8.5 8.5 0 0 1 10.5 3h2A8.5 8.5 0 0 1 21 11.5Z", "M7 9h9M7 13h6"],
  folder: ["M3 7V5a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"],
  checklist: ["M9 5h11M9 12h11M9 19h11M3 5l1 1 2-3M3 12l1 1 2-3M3 19l1 1 2-3"],
  shield: ["m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z", "m8 12 3 3 5-6"],
  chevron: ["m9 5 7 7-7 7"],
  down: ["m6 9 6 6 6-6"],
  up: ["m6 15 6-6 6 6"],
  help: ["M9 9a3 3 0 1 1 4.5 2.6c-1 .5-1.5 1-1.5 2.4M12 17h.01", "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Z"],
  arrow: ["M4 12h16m-6-6 6 6-6 6"],
  arrowUp: ["M7 17 17 7M7 7h10v10"],
  back: ["M20 12H4m6-6-6 6 6 6"],
  document: ["M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Z", "M14 2v6h6M8 13h8M8 17h6"],
  book: ["M12 6c-3-3-7-3-10-2v15c4-1 7-1 10 2 3-3 6-3 10-2V4c-3-1-7-1-10 2Zm0 0v15"],
  search: ["M21 21l-5-5", "M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z"],
  check: ["m5 12 4 4L19 6"],
  close: ["m6 6 12 12M6 18 18 6"],
  copy: ["M9 9h12v12H9zM5 15H3V3h12v2"],
  download: ["M12 3v12m-5-5 5 5 5-5M5 16v5h14v-5"],
  refresh: ["M20 7v5h-5M4 17v-5h5", "M6 7a7 7 0 0 1 12-1l2 6M4 12l2 6a7 7 0 0 0 12-1"],
  clock: ["M12 7v5l3 2", "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Z"],
  chart: ["M4 3v18h17M8 16v-5M13 16V7M18 16V4"],
  people: ["M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M22 21v-2a4 4 0 0 0-3-3.87", "M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM17 3a4 4 0 0 1 0 8"],
  flag: ["M4 22V3c5-5 11 5 16 0v12c-5 5-11-5-16 0"],
  info: ["M12 11v6M12 7h.01", "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Z"],
  lock: ["M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4"],
};

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  for (const [key, value] of Object.entries({viewBox:"0 0 24 24", fill:"none", stroke:"currentColor", "stroke-width":"1.7", "stroke-linecap":"round", "stroke-linejoin":"round", "aria-hidden":"true"})) svg.setAttribute(key, value);
  for (const d of paths[name] || paths.document) {
    const path = document.createElementNS(svg.namespaceURI, "path");
    path.setAttribute("d", d);
    svg.append(path);
  }
  return svg;
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || (value === false && !key.startsWith("aria-"))) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2).toLowerCase(), value);
    else if (key === "class") node.className = value;
    else if (["value", "disabled", "selected", "checked"].includes(key)) node[key] = value;
    else node.setAttribute(key, String(value));
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function button(text, handler, cls = "secondary-button", glyph = null) {
  return el("button", {class:cls, type:"button", onclick:handler, "data-focus-key":`${cls}:${glyph}:${text}`, "aria-label":text || (glyph === "close" ? "Close help" : "Open")}, glyph ? icon(glyph) : null, text);
}

const main = document.querySelector("#main");
const state = {
  route:"ask", status:null, documents:[], question:"", documentId:"", backend:"local",
  answer:null, busy:false, error:null, history:[], evidenceMode:"cited", activeSource:null,
  openSources:new Set(), help:false, docSearch:"", docType:"all", docSort:"name",
  detail:null, detailLoading:false, passageSearch:"", suite:"development", job:null,
  testStarting:false, testTimer:null, openChecks:new Set(),
};

function captureFocus() {
  const active = document.activeElement;
  if (!active || active === document.body || active === document.documentElement) return null;
  const key = active.dataset.focusKey;
  const selector = active.id ? `#${CSS.escape(active.id)}` : key ? `[data-focus-key="${CSS.escape(key)}"]` : active.getAttribute("aria-label") ? `${active.tagName.toLowerCase()}[aria-label="${CSS.escape(active.getAttribute("aria-label"))}"]` : null;
  if (!selector) return null;
  return {selector, index:[...document.querySelectorAll(selector)].indexOf(active), start:active.selectionStart, end:active.selectionEnd};
}

function restoreFocus(saved) {
  if (!saved) return;
  const target = document.querySelectorAll(saved.selector)[Math.max(0, saved.index)];
  if (!target || target.disabled) return;
  target.focus({preventScroll:true});
  if (typeof saved.start === "number" && typeof target.setSelectionRange === "function") target.setSelectionRange(saved.start, saved.end);
}

async function api(path, body) {
  let response;
  try {response = await fetch(path, body === undefined ? {} : {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});}
  catch {throw new Error("Could not reach the local server. Start it and try again.");}
  let data;
  try { data = await response.json(); } catch { throw new Error("The local server returned an unexpected response. Restart it and try again."); }
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "The request could not be completed. Check your inputs and retry.");
  return data;
}

function notify(message) {
  const node = document.querySelector("#toast");
  node.textContent = message;
  node.classList.add("visible");
  clearTimeout(notify.timer);
  notify.timer = setTimeout(() => node.classList.remove("visible"), 3000);
}

function prettyName(name) {
  return name.replace(/^.*\//, "").replace(/\.\w+$/, "").replace(/^lumora_/, "").replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase()).replaceAll("Fy", "FY");
}

function formatDate(date) {
  return date ? new Date(date + "T12:00:00").toLocaleDateString("en-GB", {day:"2-digit", month:"short", year:"numeric"}) : "Date not provided";
}

function badge(text, tone = "", glyph = null) {
  return el("span", {class:`badge ${tone}`}, glyph ? icon(glyph) : null, text);
}

function changeRoute(route) {
  location.hash = route;
  state.route = route;
  render();
}

function heading(title, subtitle, trailing = true) {
  return el("div", {class:"page-heading"}, el("div", {}, el("h1", {}, title), el("p", {}, subtitle)), trailing ? el("div", {class:"deal-tag"}, el("span", {class:"deal-avatar"}, (state.status?.deal_name || "Deal")[0]), el("div", {}, el("strong", {}, state.status?.deal_name || "Deal workspace"), el("small", {}, "Fictional interview dataset"))) : null);
}

function errorBox(text) { return el("div", {class:"inline-error", role:"alert"}, icon("info"), el("span", {}, text)); }

function helpNotice() {
  if (!state.help) return null;
  return el("div", {class:"notice"}, icon("info"), el("div", {}, el("strong", {}, "A workspace for checking the evidence"), el("ul", {class:"help-list"}, el("li", {}, "Ask: search the permitted documents and inspect the passages behind an answer. Each question is searched independently."), el("li", {}, "Documents: browse extracted text and use a single document as your search scope."), el("li", {}, "Test suite: run the actual sample questions and compare their outputs with expected facts."), el("li", {}, "Local extraction is the default. Model generation is available only when configured on the server."))), button("", () => {state.help = false; render();}, "icon-button", "close"));
}

function readinessNotice() {
  if (state.status?.ready) return null;
  const error = state.status?.error;
  return el("div", {class:`notice ${error ? "amber" : ""}`, role:"status"}, icon(error ? "info" : "clock"), el("div", {}, el("strong", {}, error ? "Index unavailable" : "Preparing your deal room"), el("p", {}, error || "Loading the document index. A fresh build can take a few minutes; this screen updates automatically.")), error ? button("Retry", reindex) : null);
}

function render() {
  const focused = captureFocus();
  const labels = {ask:"Ask the deal room", documents:"Documents", tests:"Test suite"};
  document.querySelector("#route-name").textContent = labels[state.route];
  document.title = `${labels[state.route]} — Dealroom`;
  for (const a of document.querySelectorAll("[data-route]")) {
    a.classList.toggle("active", a.dataset.route === state.route);
    if (a.dataset.route === state.route) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  document.querySelector("#new-question").disabled = state.busy;
  main.replaceChildren();
  const help = helpNotice(), readiness = readinessNotice();
  if (help) main.append(help);
  if (readiness) main.append(readiness);
  if (state.route === "documents") renderDocuments();
  else if (state.route === "tests") renderTests();
  else renderAsk();
  renderHistory();
  restoreFocus(focused);
}

function renderAsk() {
  main.append(heading("Ask the deal room", "Explore the deal. Check the evidence."));
  const left = el("section", {"aria-label":"Question and answer"});
  const field = el("textarea", {id:"question", placeholder:"What would you like to know about this deal?", maxlength:12000, readonly:state.busy, rows:3, oninput:event => {state.question = event.target.value;}, onkeydown:event => {if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {event.preventDefault(); submitQuestion();}}});
  field.value = state.question;
  const scope = el("select", {id:"document-scope", "aria-label":"Search scope", disabled:state.busy, onchange:event => {state.documentId = event.target.value;}});
  scope.append(el("option", {value:""}, "All permitted documents"));
  for (const doc of state.documents) scope.append(el("option", {value:doc.id}, doc.name));
  scope.value = state.documentId;
  const ask = el("button", {class:"primary-button", type:"submit", disabled:!state.status?.ready, "aria-disabled":state.busy, id:"ask-button"}, state.busy ? "Searching…" : "Ask question", icon("arrow"));
  const form = el("form", {class:"question-panel", onsubmit:event => {event.preventDefault(); submitQuestion();}}, el("div", {class:"question-body"}, el("label", {for:"question"}, "Your question"), field), el("div", {class:"question-footer"}, el("div", {class:"scope-control"}, icon("folder"), scope), ask));
  left.append(form);
  const mode = el("select", {class:"mode-select", id:"answer-mode", "aria-label":"Answer mode", disabled:state.busy, onchange:event => {state.backend = event.target.value;}});
  mode.append(el("option", {value:"local"}, "Local extraction · no API key needed"), el("option", {value:"groq", disabled:!state.status?.groq_available}, state.status?.groq_available ? "Groq generation · uses configured API" : "Groq generation · run local setup"), el("option", {value:"openai", disabled:!state.status?.model_available}, state.status?.model_available ? "OpenAI generation · uses configured API" : "OpenAI generation · not configured"));
  mode.value = state.backend;
  left.append(el("div", {class:"form-hints"}, mode, el("span", {class:"keyboard-hint"}, "Ctrl + Enter to ask")));
  if (state.error) left.append(errorBox(state.error));
  if (state.busy) {
    left.append(el("section", {class:"answer-section", "aria-live":"polite", "aria-busy":"true"}, el("div", {class:"loading-message"}, icon("search"), "Finding relevant passages and checking sources…"), el("div", {class:"loading-shell"}, ...Array.from({length:4}, () => el("div", {class:"skeleton"})))));
  } else if (state.answer) left.append(renderAnswer(state.answer));
  else {
    const examples = [
      ["chart", "What was Lumora's FY26 net revenue?"],
      ["flag", "What is the current pre-money valuation?"],
      ["people", "What percentage do the founders hold together before the round?"],
      ["shield", "What fee is Charantra charging Lumora?"],
    ];
    left.append(el("section", {class:"examples", "aria-label":"Suggested questions"}, el("h2", {}, "A few questions to get started"), el("div", {class:"example-list"}, examples.map(([glyph, text]) => el("button", {class:"example-button", type:"button", disabled:!state.status?.ready, onclick:() => submitQuestion(text)}, icon(glyph), el("span", {}, text), icon("arrowUp"))))));
  }
  main.append(el("div", {class:"workspace-grid"}, left, renderEvidence()));
}

function renderAnswer(answer) {
  const status = answer.answerable ? badge("Source-supported", "green", "check") : badge(answer.refused ? "Request refused" : "Not answerable", "amber", "shield");
  const sourceChips = answer.citations.map((c, i) => {
    const key = c.doc + c.locator;
    return el("button", {class:`source-chip ${state.activeSource === key ? "active" : ""}`, "data-focus-key":`citation:${key}`, type:"button", title:`${c.doc} · ${c.locator}`, onclick:() => {
      state.evidenceMode = "cited"; state.activeSource = key; state.openSources.add(key); render();
      document.querySelector("#evidence-panel")?.scrollIntoView({behavior:"smooth", block:"nearest"});
    }}, el("span", {class:"source-number"}, String(i + 1)), el("span", {}, prettyName(c.doc)), icon("arrowUp"));
  });
  return el("section", {class:"answer-section", id:"answer-section", tabindex:"-1", "aria-label":"Answer", "aria-live":"polite"}, el("div", {class:"answer-header"}, el("h2", {}, "Answer"), el("div", {class:"answer-state"}, status, el("span", {}, `${answer.elapsed_seconds.toFixed(2)}s`))), el("div", {class:"answer-body"}, el("p", {class:"answer-text"}, answer.answer), sourceChips.length ? el("div", {class:"source-chips", "aria-label":"Answer citations"}, sourceChips) : null), el("div", {class:"answer-actions"}, el("span", {}, answer.backend === "local" ? "Extracted from permitted sources" : "Generated from retrieved evidence"), el("div", {class:"action-group"}, button("Copy", async () => {try {await navigator.clipboard.writeText(answer.answer); notify("Answer copied");} catch {notify("Copy is unavailable in this browser. Select the answer text to copy it.");}}, "text-button", "copy"), button("Save JSON", () => download("answer.json", {id:answer.id, answer:answer.answer, answerable:answer.answerable, citations:answer.citations.map(c => ({doc:c.doc, locator:c.locator}))}), "text-button", "download"))));
}

function renderEvidence() {
  const answer = state.answer;
  const panel = el("aside", {class:"evidence-panel", id:"evidence-panel", "aria-label":"Source evidence"}, el("div", {class:"panel-heading"}, el("h2", {}, icon("book"), "Evidence"), el("span", {class:"count-badge"}, answer?.citations.length || 0)));
  if (!answer || state.busy || answer.refused) {
    panel.append(el("div", {class:"evidence-empty"}, el("div", {class:"document-graphic"}, icon(answer?.refused ? "lock" : "document")), el("h3", {}, answer?.refused ? "Access rules respected" : "Inspect the supporting passages"), el("p", {}, answer?.refused ? "This request was refused. No document passages were returned." : "Ask a question, then open a citation to inspect the exact passage behind the answer.")));
  } else {
    panel.append(el("div", {class:"evidence-tabs", "aria-label":"Evidence views"}, ...["cited", "retrieved"].map(type => button(`${type === "cited" ? "Cited" : "Retrieved"} (${type === "cited" ? answer.citations.length : answer.evidence.length})`, () => {state.evidenceMode = type; render();}, state.evidenceMode === type ? "active" : ""))));
    const sources = state.evidenceMode === "cited" ? answer.citations.map(c => ({document:c.doc, locator:c.locator, document_id:c.document_id, passages:c.passages})) : answer.evidence.map(p => ({document:p.document, locator:p.locator, document_id:p.document_id, passages:[p]}));
    if (!sources.length) panel.append(el("div", {class:"evidence-empty"}, el("h3", {}, "No supporting citations"), el("p", {}, "There is not enough evidence for a supported answer. You can inspect the retrieved passages instead.")));
    for (let i = 0; i < sources.length; i++) {
      const source = sources[i], key = source.document + source.locator;
      const open = state.openSources.has(key) || (i === 0 && !state.openSources.size);
      const first = source.passages[0];
      const entry = el("div", {class:`source-entry ${state.activeSource === key ? "selected" : ""}`});
      entry.append(el("button", {class:"source-entry-header", "data-focus-key":`source:${key}`, type:"button", "aria-expanded":open, onclick:() => {
        if (open) {state.openSources.delete(key); state.openSources.add("__collapsed__");} else state.openSources.add(key);
        state.activeSource = key; render();
      }}, el("span", {class:"source-icon"}, icon("document")), el("span", {}, el("span", {class:"source-title"}, prettyName(source.document)), el("span", {class:"source-date"}, `${formatDate(first.date)}${first.version ? " · v" + first.version : ""}`)), el("span", {class:"source-toggle"}, icon(open ? "up" : "down"))));
      if (open) {
        entry.append(el("div", {class:"source-locator"}, icon("search"), source.locator));
        if (first.superseded) entry.append(badge("Earlier draft", "amber"));
        if (first.method === "ocr") entry.append(badge("Scanned source · OCR", "blue"));
        entry.append(el("p", {class:"source-text"}, source.passages.map(p => p.text).join("\n\n")), button("View document", () => openDocument(source.document_id), "text-button", "arrowUp"));
      }
      panel.append(entry);
    }
    if (state.evidenceMode === "retrieved") panel.append(el("p", {class:"evidence-disclaimer"}, "Retrieved passages are search results. They are not necessarily evidence for the answer."));
  }
  panel.append(el("div", {class:"policy-note"}, icon("shield"), el("div", {}, el("strong", {}, "Permitted sources only"), el("p", {}, "Restricted documents are excluded before search. Missing evidence stays missing."))));
  panel.append(el("div", {class:"corpus-note"}, el("i"), state.status?.ready ? `${state.documents.length} documents ready to search` : "Preparing document index"));
  return panel;
}

async function submitQuestion(text) {
  if (state.busy || !state.status?.ready) return;
  const question = (typeof text === "string" ? text : state.question).trim();
  if (!question) {notify("Enter a question first"); document.querySelector("#question")?.focus(); return;}
  state.question = question; state.route = "ask"; location.hash = "ask";
  state.busy = true; state.error = null; state.answer = null; state.openSources.clear(); render();
  try {
    const result = await api("/api/ask", {question, document_id:state.documentId || null, backend:state.backend});
    state.answer = result;
    state.evidenceMode = result.citations.length ? "cited" : "retrieved";
    state.activeSource = result.citations.length ? result.citations[0].doc + result.citations[0].locator : null;
    state.history.unshift(result); state.history = state.history.slice(0, 12);
  } catch (error) {state.error = error.message;}
  finally {state.busy = false; render();}
}

function showResponse(response) {
  if (state.busy) return;
  state.answer = response; state.question = response.question; state.error = null;
  state.evidenceMode = response.citations.length ? "cited" : "retrieved";
  state.activeSource = response.citations.length ? response.citations[0].doc + response.citations[0].locator : null;
  state.openSources.clear(); changeRoute("ask"); window.scrollTo({top:0, behavior:"smooth"});
  document.querySelector("#answer-section")?.focus({preventScroll:true});
}

function renderHistory() {
  const list = document.querySelector("#history-list");
  list.replaceChildren();
  if (!state.history.length) list.append(el("p", {class:"history-empty"}, "Your questions stay here", el("br"), "during this session."));
  for (const response of state.history.slice(0, 6)) list.append(el("button", {class:"history-item", "data-focus-key":`history:${response.id}`, type:"button", title:response.question, onclick:() => showResponse(response)}, response.question));
}

function renderDocuments() {
  if (state.detailLoading) {main.append(heading("Opening document", "Loading permitted source passages…", false), el("div", {class:"loading-shell"}, ...Array.from({length:4}, () => el("div", {class:"skeleton"})))); return;}
  if (state.detail) {renderDocumentDetail(); return;}
  main.append(heading("Deal documents", "Browse the permitted sources behind your answers."));
  const search = el("input", {type:"search", placeholder:"Find a document…", value:state.docSearch, "aria-label":"Find a document", oninput:event => {state.docSearch = event.target.value; renderDocumentRows();}});
  const type = el("select", {class:"filter-select", "aria-label":"File type", onchange:event => {state.docType = event.target.value; renderDocumentRows();}}, el("option", {value:"all"}, "All file types"), [...new Set(state.documents.map(d => d.type))].sort().map(t => el("option", {value:t}, t)));
  type.value = state.docType;
  const sort = el("select", {class:"filter-select", "aria-label":"Sort documents", onchange:event => {state.docSort = event.target.value; renderDocumentRows();}}, el("option", {value:"name"}, "Name A–Z"), el("option", {value:"date"}, "Newest first"));
  sort.value = state.docSort;
  const refresh = button("Refresh index", reindex, "secondary-button", "refresh");
  refresh.disabled = !state.status?.ready || state.job?.status === "running";
  main.append(el("div", {class:"toolbar"}, el("div", {class:"search-field"}, icon("search"), search), type, sort, refresh), el("div", {class:"document-table", id:"document-list"}), el("p", {class:"table-caption", id:"document-caption"}), el("p", {class:"test-notes"}, "This browser displays indexed text from permitted documents. Restricted sources are not listed. To test new files, add them to the local deal_pack folder and refresh the index."));
  renderDocumentRows();
}

function renderDocumentRows() {
  const list = document.querySelector("#document-list");
  if (!list) return;
  const docs = state.documents.filter(d => (state.docType === "all" || d.type === state.docType) && `${d.name} ${prettyName(d.name)}`.toLowerCase().includes(state.docSearch.toLowerCase())).sort((a,b) => state.docSort === "date" ? b.date.localeCompare(a.date) : a.name.localeCompare(b.name));
  list.replaceChildren();
  if (!docs.length) list.append(el("div", {class:"empty-results"}, el("p", {}, "No documents match these filters."), button("Clear filters", () => {state.docSearch = ""; state.docType = "all"; render();}, "text-button", "refresh")));
  else {
    const tbody = el("tbody");
    for (const doc of docs) tbody.append(el("tr", {}, el("td", {}, el("button", {class:"document-name", type:"button", onclick:() => openDocument(doc.id)}, el("span", {class:`file-type ${doc.type.toLowerCase()}`}, doc.type), el("span", {}, el("strong", {}, prettyName(doc.name)), el("small", {}, doc.name)))), el("td", {}, formatDate(doc.date)), el("td", {class:"desktop-only"}, doc.version ? `v${doc.version}` : "—"), el("td", {}, doc.superseded ? badge("Earlier draft", "amber") : doc.ocr ? badge("OCR", "blue") : badge("Available", "green")), el("td", {}, el("button", {class:"icon-button", type:"button", "aria-label":`Open ${doc.name}`, onclick:() => openDocument(doc.id)}, icon("arrowUp")))));
    list.append(el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Document"), el("th", {}, "Document date"), el("th", {class:"desktop-only"}, "Version"), el("th", {}, "Status"), el("th", {}, el("span", {class:"small"}, "Open")))), tbody));
  }
  document.querySelector("#document-caption").textContent = `${docs.length} of ${state.documents.length} permitted documents`;
}

async function openDocument(id) {
  state.detail = null; state.detailLoading = true; state.passageSearch = ""; changeRoute("documents");
  try {state.detail = await api("/api/documents/" + encodeURIComponent(id));}
  catch (error) {notify(error.message);}
  finally {state.detailLoading = false; render(); window.scrollTo({top:0, behavior:"smooth"}); document.querySelector(".document-detail-title")?.focus({preventScroll:true});}
}

function renderDocumentDetail() {
  const {document:doc} = state.detail;
  main.append(button("All documents", () => {state.detail = null; render();}, "text-button back-button", "back"));
  main.append(el("div", {class:"page-heading"}, el("div", {}, el("h1", {class:"document-detail-title", tabindex:"-1"}, prettyName(doc.name)), el("p", {}, doc.name), el("div", {class:"detail-metadata"}, badge(doc.type, "blue"), formatDate(doc.date), doc.version ? badge(`Version ${doc.version}`) : null, doc.superseded ? badge("Earlier draft", "amber") : null, `${doc.chunks} indexed passages`)), button("Ask this document", () => {state.documentId = doc.id; state.question = ""; state.answer = null; state.error = null; changeRoute("ask"); document.querySelector("#question")?.focus();}, "primary-button", "message")));
  if (doc.ocr) main.append(el("div", {class:"notice"}, icon("document"), "This is a scanned document. These passages were extracted with OCR; check the original when verifying exact characters."));
  const search = el("input", {type:"search", placeholder:"Search within these passages…", "aria-label":"Search document passages", value:state.passageSearch, oninput:event => {state.passageSearch = event.target.value; renderPassages();}});
  main.append(el("div", {class:"toolbar"}, el("div", {class:"search-field"}, icon("search"), search)), el("div", {class:"passages-list", id:"passages-list"}));
  renderPassages();
}

function renderPassages() {
  const list = document.querySelector("#passages-list");
  if (!list) return;
  const passages = state.detail.passages.filter(p => `${p.text} ${p.locator}`.toLowerCase().includes(state.passageSearch.toLowerCase()));
  list.replaceChildren();
  if (!passages.length) list.append(el("p", {class:"empty-results"}, "No passages match this search."));
  for (const p of passages) list.append(el("section", {class:"passage-block"}, el("h3", {}, p.locator), el("p", {}, p.text)));
}

function renderTests() {
  main.append(heading("Test the answers", "Run real questions. Inspect the results."));
  const running = state.testStarting || state.job?.status === "running";
  const suite = el("select", {class:"filter-select", id:"suite-select", "aria-label":"Question set", disabled:running, onchange:event => {state.suite = event.target.value;}}, el("option", {value:"development"}, "Supplied questions · 20"), el("option", {value:"additional"}, "Additional questions · 26"));
  suite.value = state.suite;
  const run = button(running ? "Running checks…" : "Run questions", runTests, "primary-button", "checklist");
  run.id = "run-tests-button";
  run.disabled = !state.status?.ready;
  run.setAttribute("aria-disabled", String(running));
  const stop = running && state.job ? button("Stop", stopTests, "secondary-button", "close") : null;
  main.append(el("div", {class:"test-intro"}, el("div", {}, el("h2", {}, "Check your local Q&A service"), el("p", {}, "Each question runs through the same backend as the Ask screen. Expected facts are used only after an answer is returned.")), el("div", {class:"test-controls"}, suite, run, stop)));
  const job = state.job;
  if (job) {
    const completed = job.status === "completed", score = job.completed ? Math.round(job.passed / job.completed * 100) : 0;
    const headline = job.status === "running" ? "Testing the deal room" : completed ? "Run complete" : job.status === "stopped" ? "Run stopped" : "Run interrupted";
    main.append(el("section", {class:"test-progress", "aria-live":"polite"}, el("div", {class:"test-progress-head"}, el("h2", {}, headline), badge(`${job.completed} / ${job.total}`, completed ? "green" : "blue", completed ? "check" : "clock")), el("progress", {class:"native-progress", max:job.total, value:job.completed, "aria-label":"Questions completed"}), el("div", {class:"test-summary"}, el("span", {}, `${job.passed} passed${job.completed ? ` · ${score}% of completed checks` : ""}`), el("span", {}, job.elapsed_seconds ? `${job.elapsed_seconds.toFixed(2)}s · Local extraction` : "Local extraction · no API calls"))));
    if (job.error) main.append(errorBox(job.error));
    if (job.results.length) {
      const tbody = el("tbody");
      for (const item of job.results) {
        const details = el("details", {class:"check-detail", open:state.openChecks.has(item.id), ontoggle:event => {if (event.target.open) state.openChecks.add(item.id); else state.openChecks.delete(item.id);}}, el("summary", {"data-focus-key":`check:${item.id}`}, item.pass ? badge("Passed", "green", "check") : badge("Needs review", "amber", "info"), icon("down")), el("div", {}, el("strong", {}, "Expected checks"), el("p", {}, item.expected_answerable ? item.expected.join(" · ") : "Not answerable; no citations"), item.reasons.length ? el("p", {}, "Review: " + item.reasons.join(", ")) : el("p", {}, "All development checks passed.")));
        tbody.append(el("tr", {}, el("td", {class:"test-row-id"}, item.id), el("td", {}, el("button", {class:"test-row-question", "data-focus-key":`test:${item.id}`, type:"button", onclick:() => showResponse(item.response)}, item.question)), el("td", {}, details), el("td", {}, `${item.response.elapsed_seconds.toFixed(2)}s`), el("td", {}, el("button", {class:"icon-button", type:"button", "aria-label":`Inspect answer ${item.id}`, onclick:() => showResponse(item.response)}, icon("arrowUp")))));
      }
      main.append(el("div", {class:"document-table"}, el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "ID"), el("th", {}, "Question · select to inspect the answer"), el("th", {}, "Check"), el("th", {}, "Time"), el("th", {}, "View"))), tbody)));
      if (job.status !== "running") main.append(button("Download test results", () => download("test-results.json", job), "text-button", "download"));
    }
  } else main.append(el("div", {class:"notice"}, icon("checklist"), el("div", {}, el("strong", {}, "Ready when you are"), el("p", {}, "Choose a question set and run it to see live progress. You can open any result to inspect its answer and supporting passages."))));
  main.append(el("p", {class:"test-notes"}, "These are development checks, not held-out accuracy. Scoring checks answerability, expected fact strings, source locators and conflict language. A passing check does not prove that every claim is correct. Test runs always use local extraction."));
}

async function runTests() {
  if (state.testStarting || state.job?.status === "running") return;
  state.testStarting = true; state.openChecks.clear(); render();
  try {
    const job = await api("/api/tests", {suite:state.suite});
    state.job = {id:job.id, status:"running", completed:0, passed:0, total:state.suite === "development" ? 20 : 26, results:[]};
    clearInterval(state.testTimer);
    state.testTimer = setInterval(() => pollTests(job.id), 650);
    await pollTests(job.id);
  } catch (error) {notify(error.message);}
  finally {state.testStarting = false; if (state.route === "tests") render();}
}

async function pollTests(id) {
  if (pollTests.busy) return;
  pollTests.busy = true;
  try {
    state.job = await api("/api/tests/" + id);
    if (state.job.status !== "running") {clearInterval(state.testTimer); notify(state.job.status === "completed" ? "Test run complete" : "Test run stopped");}
    if (state.route === "tests") render();
  } catch (error) {clearInterval(state.testTimer); notify(error.message);}
  finally {pollTests.busy = false;}
}

async function stopTests() {
  try {await api(`/api/tests/${state.job.id}/stop`, {}); notify("Stopping after the current question");} catch (error) {notify(error.message);}
}

function download(name, data) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type:"application/json"}));
  const a = el("a", {href:url, download:name});
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function reindex() {
  try {await api("/api/reindex", {}); state.status.ready = false; state.status.loading = true; state.detail = null; state.answer = null; state.documents = []; render(); notify("Refreshing the document index");}
  catch (error) {notify(error.message);}
}

async function pollStatus() {
  try {
    const oldReady = state.status?.ready;
    const oldGroq = state.status?.groq_available;
    const oldOpenAI = state.status?.model_available;
    state.status = await api("/api/status");
    const connection = document.querySelector("#connection");
    connection.replaceChildren(el("i"), state.status.ready ? "Local · Ready" : state.status.error ? "Index unavailable" : "Loading index");
    connection.className = `connection ${state.status.ready ? "ready" : state.status.error ? "error" : ""}`;
    if (state.status.ready && !oldReady) {
      state.documents = (await api("/api/documents")).documents;
      document.querySelector("#doc-count").textContent = state.documents.length;
      render();
    } else if (!state.status.ready && oldReady !== false) render();
    else if (oldGroq !== state.status.groq_available || oldOpenAI !== state.status.model_available) render();
  } catch {
    const connection = document.querySelector("#connection");
    connection.replaceChildren(el("i"), "Server offline"); connection.className = "connection error";
    if (state.status?.ready) {state.status.ready = false; render();}
  }
  setTimeout(pollStatus, state.status?.ready ? 6000 : 1200);
}

document.querySelectorAll("[data-icon]").forEach(node => {node.append(icon(node.dataset.icon)); node.removeAttribute("data-icon");});
document.querySelector("#new-question").addEventListener("click", () => {
  state.question = ""; state.answer = null; state.error = null; state.documentId = "";
  state.openSources.clear(); changeRoute("ask"); document.querySelector("#question")?.focus();
});
document.querySelector("#help-button").addEventListener("click", () => {state.help = !state.help; render();});
window.addEventListener("hashchange", () => {
  const route = location.hash.slice(1);
  state.route = ["ask", "documents", "tests"].includes(route) ? route : "ask";
  if (state.route !== "documents") state.detail = null;
  render();
});
document.addEventListener("keydown", event => {
  if (event.key.toLowerCase() === "n" && !event.ctrlKey && !event.metaKey && !event.altKey && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName) && !state.busy) {event.preventDefault(); document.querySelector("#new-question").click();}
});
state.route = ["ask", "documents", "tests"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "ask";
render(); pollStatus();
