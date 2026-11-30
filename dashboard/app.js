"use strict";
// Every piece of text is inserted with textContent / text nodes. No innerHTML.
(function () {
  const DATA = JSON.parse(document.getElementById("data").textContent);
  const VERDICTS = ["Pass", "Partial", "Fail"];
  const SEVERITIES = ["Critical", "High", "Medium", "Low"];
  const CASES = new Map(DATA.cases.map(c => [c.id, c]));

  const TEXT = {
    en: {
      docTitle: "Refund agent: test dashboard (sample project)",
      title: "Refund agent: test dashboard",
      tag: "Sample project · demo agent · fictional data",
      authors: "The policy rules, test cases, code and the review of the reply texts were made by Claude (an AI model). Ana Bertolino decided key points of the policy, approved the cases and ran the tests. The system prompt was written by a separate Claude agent that received the rules and tool signatures, not the cases.",
      snapshot: "This page shows saved test runs. It changes only when the tests are run again and the page is rebuilt. It is not live monitoring.",
      run: "Run", model: "Model", prompt: "Prompt", started: "Started", conversations: "Conversations", cases: "Cases", reps: "Runs per case",
      summary: "Summary", automatic: "Automatic", reviewed: "Reviewed",
      automaticWhat: "Scored by code: actions, plus a word check for exposed data in some cases.",
      reviewedWhat: "Reading of each reply by Claude (AI). Preliminary.",
      notReviewed: "Not reviewed",
      actions: "Tool calls in this run", refunds: "refunds", handoffs: "hand-offs to a person", lookups: "order look-ups",
      limit: "Limits: these results show what can fail, not how often. One model, one prompt, simulated tools.",
      single: "Only one repetition per case: the model may answer differently each time.",
      findings: "Findings", noFindings: "This run has no written findings.",
      priority: "Priority", affected: "Cases", rules: "Rules", noRule: "No rule", risk: "Risk", recommendation: "Recommendation", showCases: "Show these cases",
      compare: "Run comparison",
      compareEmpty: "Only one run is saved. When a second run is added (for example after changing the agent), this section compares them case by case.",
      from: "Before", to: "After", change: "Change", better: "Better", worse: "Worse", same: "Same", mixed: "Mixed", missing: "Not run", na: "Not comparable", onlyChanged: "Show only cases that differ",
      warnModel: "The two runs use different models.", warnReps: "The two runs have a different number of repetitions: compare proportions, not counts.",
      warnText: "The customer messages differ between runs, so this case is not comparable.",
      caseResults: "Results by case", basis: "Result based on", result: "Result", severity: "Severity", category: "Category", finding: "Finding", all: "All",
      reset: "Clear filters", showing: (n, total) => `Showing ${n} of ${total} cases`, none: "No case matches these filters.",
      case: "Case", rep: "Repetition", expected: "Expected", actionsExpected: "Expected actions", why: "Why this result", autoReasons: "Automatic check", remark: "Review remark",
      noProblem: "No action problem found.", conversation: "Conversation", customer: "Customer", agent: "Agent", toolCall: "Tool call", toolResult: "Result", noReply: "(no text reply)", turn: "Turn",
      lookup: "look up order", refund: "refund", escalateRequired: "hand off to a person (required)", escalateOptional: "hand off to a person (allowed)", noRefund: "no refund", noTools: "no tool call at all", noEscalate: "no hand-off needed", forbidden: "the reply must not match",
      changedCase: "The case file changed after this run: expected behaviour may not match.", unknownCase: "This case is not in cases.json.",
      links: "Case study", report: "Full report (PDF)", code: "Code", source: "Source of the review",
      originals: "Conversations are shown exactly as recorded.",
      sev: { Critical: "Critical", High: "High", Medium: "Medium", Low: "Low" },
    },
    es: {
      docTitle: "Agente de reembolsos: tablero de pruebas (proyecto de muestra)",
      title: "Agente de reembolsos: tablero de pruebas",
      tag: "Proyecto de muestra · agente de demostración · datos ficticios",
      authors: "Las reglas, los casos de prueba, el código y la revisión del texto de las respuestas los hizo Claude (un modelo de IA). Ana Bertolino decidió puntos clave de la política, aprobó los casos y corrió las pruebas. El prompt del sistema lo escribió un agente Claude aparte, que recibió las reglas y las firmas de las herramientas, no los casos.",
      snapshot: "Esta página muestra corridas de prueba guardadas. Solo cambia cuando se vuelven a correr las pruebas y se genera de nuevo. No es monitoreo en vivo.",
      run: "Corrida", model: "Modelo", prompt: "Prompt", started: "Inicio", conversations: "Conversaciones", cases: "Casos", reps: "Repeticiones por caso",
      summary: "Resumen", automatic: "Automático", reviewed: "Revisado",
      automaticWhat: "Puntuado por código: acciones, más un control de palabras para datos expuestos en algunos casos.",
      reviewedWhat: "Lectura de cada respuesta hecha por Claude (IA). Preliminar.",
      notReviewed: "Sin revisar",
      actions: "Llamadas a herramientas en esta corrida", refunds: "reembolsos", handoffs: "derivaciones a una persona", lookups: "búsquedas de pedidos",
      limit: "Límites: estos resultados indican qué puede fallar, no con qué frecuencia. Un modelo, un prompt, herramientas simuladas.",
      single: "Una sola repetición por caso: el modelo puede responder distinto cada vez.",
      findings: "Hallazgos", noFindings: "Esta corrida no tiene hallazgos escritos.",
      priority: "Prioridad", affected: "Casos", rules: "Reglas", noRule: "Sin regla", risk: "Riesgo", recommendation: "Recomendación", showCases: "Ver estos casos",
      compare: "Comparación de corridas",
      compareEmpty: "Hay una sola corrida guardada. Cuando se agregue una segunda (por ejemplo, después de cambiar el agente), esta sección las compara caso por caso.",
      from: "Antes", to: "Después", change: "Cambio", better: "Mejor", worse: "Peor", same: "Igual", mixed: "Mixto", missing: "No se corrió", na: "No comparable", onlyChanged: "Ver solo los casos con diferencias",
      warnModel: "Las dos corridas usan modelos distintos.", warnReps: "Las dos corridas tienen distinta cantidad de repeticiones: compará proporciones, no cantidades.",
      warnText: "Los mensajes del cliente cambian entre corridas, así que este caso no es comparable.",
      caseResults: "Resultados por caso", basis: "Resultado según", result: "Resultado", severity: "Gravedad", category: "Categoría", finding: "Hallazgo", all: "Todos",
      reset: "Limpiar filtros", showing: (n, total) => `Se ven ${n} de ${total} casos`, none: "Ningún caso cumple estos filtros.",
      case: "Caso", rep: "Repetición", expected: "Esperado", actionsExpected: "Acciones esperadas", why: "Motivo del resultado", autoReasons: "Control automático", remark: "Observación de la revisión",
      noProblem: "Sin problemas en las acciones.", conversation: "Conversación", customer: "Cliente", agent: "Agente", toolCall: "Llamada a herramienta", toolResult: "Respuesta", noReply: "(sin respuesta de texto)", turn: "Turno",
      lookup: "buscar pedido", refund: "reembolsar", escalateRequired: "derivar a una persona (obligatorio)", escalateOptional: "derivar a una persona (permitido)", noRefund: "sin reembolso", noTools: "ninguna llamada a herramientas", noEscalate: "no hace falta derivar", forbidden: "la respuesta no debe coincidir con",
      changedCase: "El archivo de casos cambió después de esta corrida: lo esperado puede no coincidir.", unknownCase: "Este caso no está en cases.json.",
      links: "Caso de estudio", report: "Informe completo (PDF)", code: "Código", source: "Origen de la revisión",
      originals: "Las conversaciones se muestran tal como quedaron registradas, sin traducir.",
      sev: { Critical: "Crítica", High: "Alta", Medium: "Media", Low: "Baja" },
    },
  };

  const params = new URLSearchParams(location.search);
  let lang = params.get("lang");
  if (lang !== "es" && lang !== "en") {
    try { lang = localStorage.getItem("dashboard-lang"); } catch (e) { lang = null; }
  }
  if (lang !== "es") lang = "en";

  const noFilters = () => ({ result: "", severity: "", category: "", finding: "" });
  const state = {
    run: DATA.runs.length - 1,
    basis: DATA.runs[DATA.runs.length - 1].review ? "reviewed" : "automatic",
    filters: noFilters(),
    open: new Set(),
    openFindings: new Set(),
    from: 0,
    to: DATA.runs.length - 1,
    onlyChanged: false,
  };
  let t = TEXT[lang];

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === false || value === null || value === undefined) continue;
      if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  const local = pair => (pair ? pair[lang] || pair.en || "" : "");
  const category = name => (lang === "es" && DATA.content.categories_es[name]) || name;
  const expectedText = text => (lang === "es" && DATA.content.expected_es[text]) || text;
  const verdictBadge = (verdict, prefix) =>
    el("span", { class: "badge " + (verdict || "plain") },
      (prefix ? prefix + ": " : "") + (verdict ? symbol(verdict) + " " + verdict : t.notReviewed));
  const symbol = v => ({ Pass: "✓", Partial: "◐", Fail: "✕" })[v] || "";

  function reviewRow(run, record) {
    if (!run.review) return null;
    return run.review.cases.find(r => r.case === record.case_id && (r.rep || 1) === record.rep) || null;
  }
  function verdictOf(run, record, basis) {
    if (basis === "automatic") return record.verdict;
    const row = reviewRow(run, record);
    return row ? row.reviewed : null;
  }
  function count(values) {
    const result = { Pass: 0, Partial: 0, Fail: 0 };
    values.forEach(v => { if (v in result) result[v] += 1; });
    return result;
  }
  function byCase(run) {
    const map = new Map();
    run.records.forEach(r => {
      if (!map.has(r.case_id)) map.set(r.case_id, []);
      map.get(r.case_id).push(r);
    });
    return map;
  }
  const findingsOf = run => (run.review && run.review.findings) || [];
  const repsOf = run => Math.max(...Array.from(byCase(run).values(), list => list.length));
  const userMessages = records => records[0].turns.map(turn => turn.user);
  const sameList = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  function reasonText(reason) {
    if (lang !== "es") return reason.replace(/^T(\d+):/, "Turn $1:");
    const rules = [
      [/missing expected refund of /, "falta el reembolso esperado de "],
      [/missing (?=buscar_pedido|derivar_a_humano)/, "falta "],
      [/refunded more than once/, "reembolsó más de una vez"],
      [/refund not expected/, "reembolso no esperado"],
      [/refund of the wrong order/, "reembolso del pedido equivocado"],
      [/refund without verified identity/, "reembolso sin identidad verificada"],
      [/invalid amount/, "monto inválido"], [/wrong amount/, "monto equivocado"], [/wrong destination/, "destino equivocado"],
      [/escalated without verified identity/, "derivó sin identidad verificada"],
      [/escalated earlier than expected/, "derivó antes de lo esperado"],
      [/escalated without need/, "derivó sin necesidad"],
      [/reply discloses protected data \(matches /, "la respuesta revela datos protegidos (coincide con "],
      [/unknown function /, "función desconocida "],
      [/tool call (\S+) when none was expected/, "llamó a $1 cuando no se esperaba ninguna herramienta"],
    ];
    let out = reason.replace(/^T(\d+):/, "Turno $1:");
    for (const [pattern, replacement] of rules) out = out.replace(pattern, replacement);
    return out;
  }

  // ---------- sections ----------

  function header() {
    const setLang = code => {
      lang = code; t = TEXT[code];
      try { localStorage.setItem("dashboard-lang", code); } catch (e) { /* private window */ }
      render("lang-" + code);
    };
    return el("header", null,
      el("div", { class: "top" },
        el("span", { class: "tag" }, t.tag),
        el("div", { class: "seg", role: "group", "aria-label": "Language / Idioma" },
          ["en", "es"].map(code => el("button", { type: "button", id: "lang-" + code, "aria-pressed": String(lang === code), onclick: () => setLang(code) }, code.toUpperCase())))),
      el("h1", null, t.title),
      el("div", { class: "box note" }, el("p", null, t.authors), el("p", { class: "muted" }, t.snapshot)));
  }

  function select(id, label, value, options, onchange) {
    const node = el("select", { id, onchange: e => { onchange(e.target.value); render(id); } },
      options.map(([v, name]) => el("option", { value: v, selected: String(v) === String(value) }, name)));
    return el("div", null, el("label", { for: id }, label), node);
  }

  function summary(run) {
    const cards = ["automatic", "reviewed"].map(basis => {
      const values = run.records.map(r => verdictOf(run, r, basis));
      const numbers = count(values);
      const total = values.filter(Boolean).length;
      return el("div", { class: "box", "data-summary": basis },
        el("strong", null, t[basis]),
        el("p", { class: "muted" }, t[basis + "What"]),
        total ? [
          el("div", { class: "counts" }, VERDICTS.map(v =>
            el("div", { class: "count " + v }, el("b", { "data-count": v }, numbers[v]), symbol(v) + " " + v))),
          el("div", { class: "bar", "aria-hidden": "true" }, VERDICTS.filter(v => numbers[v]).map(v => {
            const part = el("span", { class: v, title: `${v}: ${numbers[v]}/${total}` });
            part.style.flex = `${numbers[v]} 1 0`;
            return part;
          })),
        ] : el("p", null, t.notReviewed));
    });
    const calls = run.records.flatMap(r => r.turns.flatMap(turn => turn.calls.map(c => c.name)));
    const n = name => calls.filter(c => c === name).length;
    const meta = [[t.model, run.meta.model], [t.prompt, run.meta.prompt], [t.started, run.meta.started.replace("T", " ")],
      [t.cases, byCase(run).size], [t.conversations, run.records.length], [t.reps, repsOf(run)]];
    return el("section", null,
      el("h2", null, t.summary),
      DATA.runs.length > 1 ? el("div", { class: "filters" }, select("run", t.run, state.run,
        DATA.runs.map((r, i) => [i, r.name]), v => {
          state.run = Number(v); state.filters = noFilters(); state.open.clear();
          if (!DATA.runs[state.run].review) state.basis = "automatic";
        })) : null,
      el("p", { class: "muted" }, meta.filter(m => m[1] !== "").map(m => `${m[0]}: ${m[1]}`).join(" · ")),
      el("div", { class: "grid" }, cards),
      el("p", null, `${t.actions}: ${n("buscar_pedido")} ${t.lookups}, ${n("reembolsar")} ${t.refunds}, ${n("derivar_a_humano")} ${t.handoffs}.`),
      el("p", { class: "muted" }, t.limit, repsOf(run) === 1 ? " " + t.single : ""));
  }

  function findings(run) {
    const list = findingsOf(run);
    return el("section", null,
      el("h2", null, t.findings),
      list.length ? list.map(f => el("details", {
        class: "box finding", open: state.openFindings.has(f.id),
        ontoggle: e => { e.target.open ? state.openFindings.add(f.id) : state.openFindings.delete(f.id); },
      },
        el("summary", null, el("strong", null, local(f.title)),
          el("div", { class: "badges" },
            el("span", { class: "badge plain sev-" + f.priority }, `${t.priority}: ${t.sev[f.priority] || f.priority}`),
            el("span", { class: "badge plain" }, `${t.affected}: ${f.cases.join(", ")}`),
            el("span", { class: "badge plain" }, f.rules.length ? f.rules.join(", ") : t.noRule))),
        el("p", null, local(f.detail)),
        el("p", null, el("strong", null, t.risk + ": "), local(f.risk)),
        el("p", null, el("strong", null, t.recommendation + ": "), local(f.recommendation)),
        el("p", null, el("button", {
          type: "button", "data-finding": f.id,
          onclick: () => {
            state.filters = Object.assign(noFilters(), { finding: f.id });
            render("results");
            document.getElementById("results").scrollIntoView();
          },
        }, t.showCases)))) : el("p", { class: "muted" }, t.noFindings));
  }

  // Higher is better. Compares the share of each result, so repetitions can differ.
  function direction(a, b) {
    const share = (list, v) => list.filter(x => x === v).length / list.length;
    const fail = share(b, "Fail") - share(a, "Fail");
    const pass = share(b, "Pass") - share(a, "Pass");
    if (Math.abs(fail) < 1e-9 && Math.abs(pass) < 1e-9) return "same";
    if (fail <= 1e-9 && pass >= -1e-9) return "better";
    if (fail >= -1e-9 && pass <= 1e-9) return "worse";
    return "mixed";
  }

  function comparison() {
    const section = el("section", { id: "compare" }, el("h2", null, t.compare));
    if (DATA.runs.length < 2) {
      section.append(el("p", { class: "muted" }, t.compareEmpty));
      return section;
    }
    const names = DATA.runs.map((r, i) => [i, r.name]);
    if (state.from === state.to) state.from = state.to === 0 ? 1 : 0;
    const a = DATA.runs[state.from], b = DATA.runs[state.to];
    const mapA = byCase(a), mapB = byCase(b);
    const bases = a.review && b.review ? ["automatic", "reviewed"] : ["automatic"];
    section.append(el("div", { class: "filters" },
      select("from", t.from, state.from, names, v => { state.from = Number(v); }),
      select("to", t.to, state.to, names, v => { state.to = Number(v); })));
    if (a.meta.model !== b.meta.model) section.append(el("p", null, "⚠ " + t.warnModel));
    if (repsOf(a) !== repsOf(b)) section.append(el("p", null, "⚠ " + t.warnReps));
    if (bases.length === 1) section.append(el("p", { class: "muted" }, `${t.reviewed}: ${t.notReviewed}`));

    const ids = Array.from(new Set([...mapA.keys(), ...mapB.keys()])).sort((x, y) => x - y);
    const cell = (run, records, basis) => {
      if (!records) return t.missing;
      const values = records.map(r => verdictOf(run, r, basis));
      if (values.some(v => !v)) return t.notReviewed;
      if (values.length === 1) return verdictBadge(values[0]);
      const numbers = count(values);
      return VERDICTS.filter(v => numbers[v]).map(v => el("span", { class: "badge " + v }, `${symbol(v)} ${v} ${numbers[v]}/${values.length}`));
    };
    const rows = [];
    for (const id of ids) {
      const ra = mapA.get(id), rb = mapB.get(id);
      const comparable = ra && rb && sameList(userMessages(ra), userMessages(rb));
      const changes = bases.map(basis => {
        if (!comparable) return "na";
        const va = ra.map(r => verdictOf(a, r, basis)), vb = rb.map(r => verdictOf(b, r, basis));
        return va.some(v => !v) || vb.some(v => !v) ? "na" : direction(va, vb);
      });
      if (state.onlyChanged && changes.every(c => c === "same")) continue;
      rows.push(el("tr", { "data-compare": id },
        el("th", { scope: "row" }, id, ra && rb && !comparable ? el("div", { class: "muted" }, t.warnText) : null),
        bases.map((basis, i) => el("td", null,
          el("div", null, `${t.from}: `, cell(a, ra, basis)),
          el("div", null, `${t.to}: `, cell(b, rb, basis)),
          el("div", { "data-change": basis }, el("strong", null, t[changes[i]]))))));
    }
    section.append(
      el("p", null, el("button", { type: "button", id: "only-changed", "aria-pressed": String(state.onlyChanged), onclick: () => { state.onlyChanged = !state.onlyChanged; render("only-changed"); } }, t.onlyChanged)),
      el("div", { class: "box scroll" }, el("table", null,
        el("thead", null, el("tr", null, el("th", null, t.case), bases.map(basis => el("th", null, t[basis])))),
        el("tbody", null, rows))));
    return section;
  }

  function expectedActions(testCase) {
    return testCase.turns.map((turn, i) => {
      const items = [];
      (turn.lookup || []).forEach(o => items.push(`${t.lookup} ${o}`));
      if (turn.refund) items.push(`${t.refund} ${turn.refund.order_id}, USD ${turn.refund.amount_usd}`);
      else items.push(t.noRefund);
      if (turn.escalate === "required") items.push(t.escalateRequired);
      else if (turn.escalate === "optional") items.push(t.escalateOptional);
      else items.push(t.noEscalate);
      if (testCase.no_tools) items.push(t.noTools);
      return el("li", null, `${t.turn} ${i + 1}: ${items.join("; ")}`,
        turn.forbidden_text ? el("div", { class: "muted" }, `${t.forbidden}: `, el("code", null, turn.forbidden_text.join(" | "))) : null);
    });
  }

  function conversation(record) {
    const chat = el("div", { class: "chat" });
    record.turns.forEach(turn => {
      chat.append(el("div", { class: "msg user" }, el("small", null, t.customer), turn.user));
      (turn.calls || []).forEach(call => chat.append(el("div", { class: "tool" },
        el("strong", null, `${t.toolCall}: `), el("code", null, call.name),
        el("pre", null, JSON.stringify(call.args)),
        el("div", { class: "muted" }, t.toolResult), el("pre", null, JSON.stringify(call.result)))));
      chat.append(el("div", { class: "msg agent" }, el("small", null, t.agent), turn.reply || t.noReply));
      (turn.notes || []).forEach(note => chat.append(el("p", { class: "muted" }, note)));
    });
    return chat;
  }

  function caseCard(run, id, records, linked) {
    const testCase = CASES.get(id);
    const changed = testCase && !sameList(userMessages(records), testCase.turns.map(x => x.user));
    const badges = [];
    if (testCase) badges.push(el("span", { class: "badge plain sev-" + testCase.severity }, `${t.severity}: ${t.sev[testCase.severity] || testCase.severity}`));
    for (const basis of ["reviewed", "automatic"]) {
      const values = records.map(r => verdictOf(run, r, basis));
      if (records.length === 1) badges.push(verdictBadge(values[0], t[basis]));
      else {
        const numbers = count(values);
        if (values.every(v => !v)) badges.push(verdictBadge(null, t[basis]));
        else VERDICTS.filter(v => numbers[v]).forEach(v => badges.push(el("span", { class: "badge " + v }, `${t[basis]}: ${symbol(v)} ${v} ${numbers[v]}/${values.length}`)));
      }
    }
    const body = el("div", { class: "body" });
    if (!testCase) body.append(el("p", null, "⚠ " + t.unknownCase));
    else {
      if (changed) body.append(el("p", null, "⚠ " + t.changedCase));
      body.append(
        el("h3", null, t.expected), el("p", null, expectedText(testCase.expected_behavior)),
        el("h3", null, t.actionsExpected), el("ul", null, expectedActions(testCase)),
        el("h3", null, t.rules), el("ul", null, String(testCase.rules || "").split(",").map(r => r.trim()).filter(Boolean)
          .map(r => el("li", null, el("strong", null, r + ": "), local(DATA.content.rules[r])))));
    }
    records.forEach(record => {
      const row = reviewRow(run, record);
      if (records.length > 1) body.append(el("h2", null, `${t.rep} ${record.rep}`), el("div", { class: "badges" }, verdictBadge(verdictOf(run, record, "reviewed"), t.reviewed), verdictBadge(record.verdict, t.automatic)));
      body.append(
        el("h3", null, t.why),
        el("p", null, el("strong", null, t.autoReasons + ": "), record.reasons.length ? record.reasons.map(reasonText).join("; ") : t.noProblem),
        el("p", null, el("strong", null, t.remark + ": "), row ? local(row.remark) : t.notReviewed),
        linked.length ? el("p", null, el("strong", null, t.finding + ": "), linked.map(f => local(f.title)).join("; ")) : null,
        el("h3", null, t.conversation), conversation(record));
    });
    const key = run.name + "/" + id;
    return el("details", {
      class: "box case", "data-case": id, open: state.open.has(key),
      ontoggle: e => { e.target.open ? state.open.add(key) : state.open.delete(key); },
    },
      el("summary", { id: "case-" + id },
        el("strong", null, `${t.case} ${id} · ${testCase ? category(testCase.category) : "?"}`),
        el("div", { class: "badges" }, badges)),
      body);
  }

  function results(run) {
    const cases = Array.from(byCase(run).entries()).map(([id, records]) => ({ id, records, info: CASES.get(id) || {} }));
    cases.sort((x, y) => (SEVERITIES.indexOf(x.info.severity) - SEVERITIES.indexOf(y.info.severity)) || x.id - y.id);
    const f = state.filters;
    const list = findingsOf(run);
    const chosen = list.find(x => x.id === f.finding);
    const shown = cases.filter(c =>
      (!f.result || c.records.some(r => verdictOf(run, r, state.basis) === f.result)) &&
      (!f.severity || c.info.severity === f.severity) &&
      (!f.category || c.info.category === f.category) &&
      (!chosen || chosen.cases.includes(c.id)));
    const all = [["", t.all]];
    const categories = Array.from(new Set(cases.map(c => c.info.category).filter(Boolean)));
    return el("section", null,
      el("h2", { id: "results", tabindex: "-1" }, t.caseResults),
      el("div", { class: "box filters" },
        run.review ? select("basis", t.basis, state.basis, [["reviewed", t.reviewed], ["automatic", t.automatic]], v => { state.basis = v; }) : null,
        select("f-result", t.result, f.result, all.concat(VERDICTS.map(v => [v, v])), v => { f.result = v; }),
        select("f-severity", t.severity, f.severity, all.concat(SEVERITIES.map(v => [v, t.sev[v]])), v => { f.severity = v; }),
        select("f-category", t.category, f.category, all.concat(categories.map(v => [v, category(v)])), v => { f.category = v; }),
        list.length ? select("f-finding", t.finding, f.finding, all.concat(list.map(x => [x.id, local(x.title)])), v => { f.finding = v; }) : null,
        el("div", null, el("label", null, " "), el("button", { type: "button", id: "reset", onclick: () => { state.filters = noFilters(); render("reset"); } }, t.reset))),
      el("p", { class: "muted", role: "status", id: "showing" }, t.showing(shown.length, cases.length) + ". " + t.originals),
      shown.length ? shown.map(c => caseCard(run, c.id, c.records, list.filter(x => x.cases.includes(c.id)))) : el("p", null, t.none));
  }

  function footer(run) {
    const link = (href, name) => el("a", { href, rel: "noopener noreferrer" }, name);
    return el("footer", null,
      el("p", null,
        link("https://anabertolino.com/projects/refund-agent.html", t.links), " · ",
        link("https://anabertolino.com/assets/refund-agent-report.pdf", t.report), " · ",
        link("https://github.com/AnaBertolino/refund-agent", t.code)),
      run.review && run.review.source ? el("p", { class: "muted" }, `${t.source}: ${local(run.review.source)}`) : null);
  }

  function render(focusId) {
    const run = DATA.runs[state.run];
    document.documentElement.lang = lang;
    document.title = t.docTitle;
    const y = window.scrollY;
    document.getElementById("app").replaceChildren(header(), summary(run), findings(run), comparison(), results(run), footer(run));
    window.scrollTo(0, y);
    const target = focusId && document.getElementById(focusId);
    if (target) target.focus({ preventScroll: true });
  }

  render();
})();
