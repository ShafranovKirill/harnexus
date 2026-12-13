const $ = (s) => document.querySelector(s);
const paths = {
  box: "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M7.5 4.5l9 5",
  book: "M3 4h6l3 2 3-2h6v16h-6l-3 2-3-2H3z M12 6v16",
  hook: "M8 4h8 M12 4v11a5 5 0 1 1-10 0l3 2 M12 8h7l3 3-3 3",
  graph:
    "M10 5a3 3 0 1 0 0 .1 M8 18a3 3 0 1 0 0 .1 M22 16a3 3 0 1 0 0 .1 M7 8l-2 7 M10 7l7 7 M8 18l8-2",
  git: "M8 6a3 3 0 1 0 0 .1 M8 18a3 3 0 1 0 0 .1 M22 6a3 3 0 1 0 0 .1 M5 9v6 M8 18q11 0 11-9",
  refresh: "M20 5v6h-6 M4 19v-6h6 M20 11a8 8 0 0 0-15-3 M4 13a8 8 0 0 0 15 3",
  search: "M17 10a7 7 0 1 1 0-.1 M15 15l6 6",
  folder: "M2 5h8l2 3h10v12H2z",
  play: "M5 4l13 8-13 8z",
  code: "M7 6l-6 6 6 6 M17 6l6 6-6 6 M14 3l-4 18",
  layers: "M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5",
  pencil: "M3 21l1-5L17 3l4 4L8 20z M14 6l4 4",
  globe: "M21 12a9 9 0 1 1 0-.1 M3 12h18 M12 3q-8 9 0 18 8-9 0-18",
  plus: "M12 5v14 M5 12h14",
  send: "M2 10l20-8-8 20-4-8z M10 14L22 2",
};
const icon = (k) =>
  '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  paths[k] +
  '"/></svg>';
const esc = (v) =>
  String(v)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const page = location.pathname;
const skill = page === "/skills",
  hook = page === "/hooks";
const client =
  localStorage.getItem("harnexus-client") === "opencode" ? "opencode" : "codex";
const label = client === "codex" ? "Codex" : "OpenCode";
$("#client").value = client;
$("#client").onchange = (e) => {
  localStorage.setItem("harnexus-client", e.target.value);
  location.reload();
};
$("header span").textContent = "Рабочее пространство / " + label;
const meta = {
  "codebase-memory-mcp": [
    "Codebase Memory",
    "Граф и связи в коде",
    "graph",
    "",
  ],
  "context-mode": ["Context Mode", "Обработка логов и поиск", "layers", "blue"],
  context7: ["Context7", "Документация библиотек", "book", "green"],
  yaak: ["Yaak", "Работа с API", "send", "orange"],
  browse: ["Browse", "Браузер", "globe", "blue"],
  playwright: ["Playwright", "Автоматизация браузера", "play", "green"],
  pencil: ["Pencil", "Дизайн интерфейсов", "pencil", "pink"],
  node_repl: ["Node REPL", "Выполнение JavaScript", "code", "orange"],
};
const titles = skill
  ? [
      "Навыки",
      client === "codex"
        ? "Навыки из Codex и каталог Harnexus. Синхронизация добавляет навыки сборки только в Codex."
        : "Каталог Harnexus и его связи с OpenCode.",
    ]
  : hook
    ? [
        "Хуки",
        client === "codex"
          ? "Обработчики Codex. Подтвердить доверие можно в /hooks."
          : "В OpenCode используются плагины. Список хуков Codex здесь не применяется.",
      ]
    : [
        "Интеграции",
        client === "codex"
          ? "«Включён» означает, что плагин разрешён в Codex. Проверка MCP показывает соединение и число доступных инструментов."
          : "Плагины и серверы из настроек OpenCode. Статусы отражают конфигурацию.",
      ];
document.title = titles[0] + " · Harnexus";
$("h1").textContent = titles[0];
$("#intro").textContent = titles[1];
document
  .querySelectorAll("[data-icon]")
  .forEach((el) => el.insertAdjacentHTML("afterbegin", icon(el.dataset.icon)));
document.querySelector('nav a[href="' + page + '"]').classList.add("current");
let data,
  tab = 0,
  timer;
const empty = '<div class="card empty">Ничего не найдено</div>';
const cell = (label, text) =>
  '<div data-label="' + label + '">' + text + "</div>";
function tabs(names) {
  $("#tabs").innerHTML = names
    .map(
      (n, i) =>
        '<button aria-pressed="' +
        (i === tab) +
        '" class="' +
        (i === tab ? "selected" : "") +
        '">' +
        esc(n) +
        "</button>",
    )
    .join("");
  $("#tabs")
    .querySelectorAll("button")
    .forEach(
      (el, i) =>
        (el.onclick = () => {
          tab = i;
          render();
        }),
    );
}
const checks = new Map();
function matrix(match) {
  const entries = data.items;
  tabs([
    "Все · " + entries.length,
    "Плагины · " + entries.filter((i) => i.kind === "Плагин").length,
    "MCP · " + entries.filter((i) => i.kind === "MCP").length,
  ]);
  const rows = entries
    .filter((i) => !tab || i.kind === (tab === 1 ? "Плагин" : "MCP"))
    .sort(
      (a, b) =>
        Number(b.managed) - Number(a.managed) ||
        a.kind.localeCompare(b.kind) ||
        a.name.localeCompare(b.name),
    )
    .map((i) => {
      const [name, desc, key, color] = Object.hasOwn(meta, i.name)
        ? meta[i.name]
        : [
            i.name,
            "",
            i.kind === "MCP" ? "box" : "layers",
            i.kind === "MCP" ? "blue" : "",
          ];
      const origin = i.managed ? "Harnexus" : "В " + label;
      if (!match([name, desc, i.id, i.detail, origin].join(" "))) return "";
      const canCheck =
        client === "codex" && i.enabled && (i.mcp || i.kind === "MCP");
      const result = checks.get(i.id);
      let status = i.enabled
        ? i.kind === "MCP"
          ? "Настроен"
          : "Включён"
        : "Выключен";
      if (result)
        status =
          {
            connected: "На связи · " + result.count,
            failed: "Ошибка",
            authenticationRequired: "Нужен вход",
            disabled: "Отключён",
            starting: "Запускается",
            busy: "Проверяю…",
          }[result.status] || "Нет ответа";
      const css = !i.enabled
        ? "off"
        : result && result.status !== "connected"
          ? "wait"
          : i.kind === "MCP" && !result
            ? ""
            : "status";
      const action = canCheck
        ? '<button class="probe" data-id="' +
          esc(i.id) +
          '" data-name="' +
          esc(i.name) +
          '" aria-label="Проверить ' +
          esc(name) +
          '" ' +
          (result?.status === "busy" ? "disabled" : "") +
          ">" +
          icon("refresh") +
          " Проверить</button>"
        : "";
      return (
        '<div class="row inventory"><div class="item"><span class="tile ' +
        color +
        '">' +
        icon(key) +
        "</span><div><strong>" +
        esc(name) +
        "</strong><small>" +
        esc([i.kind, desc || i.detail].filter(Boolean).join(" · ")) +
        "</small></div></div>" +
        cell(
          "Источник",
          '<span class="' +
            (i.managed ? "owned" : "off") +
            '">' +
            esc(origin) +
            "</span>",
        ) +
        cell(
          "Состояние",
          '<span class="' + css + '">' + esc(status) + "</span>",
        ) +
        "<div>" +
        action +
        "</div></div>"
      );
    })
    .join("");
  return rows
    ? '<div class="card"><div class="row head inventory"><div>Интеграция</div><div>Источник</div><div>Состояние</div><div></div></div>' +
        rows +
        "</div>"
    : empty;
}
$("#list").onclick = async (e) => {
  const button = e.target.closest(".probe");
  if (!button) return;
  const { id, name } = button.dataset;
  checks.set(id, { status: "busy" });
  render();
  try {
    checks.set(id, await request("check", { name }));
  } catch {
    checks.set(id, { status: "unknown" });
  }
  render();
};
// Adapted from runkids/skillshare ui/src/lib/fileTree.ts (MIT, see Skillshare-LICENSE).
function folder(name) {
  return { name, count: 0, children: new Map(), skills: [] };
}
function catalog(match, searching) {
  const personal = folder("Личное"),
    bundle = folder("Harnexus");
  for (const s of data.skills) {
    let node = s.external ? personal : bundle;
    if (!match([node.name, s.path, s.name, s.description].join(" "))) continue;
    node.count++;
    const parts = s.path.split("/").slice(0, -1);
    if (s.external && parts[0] === "Личные") parts.shift();
    for (const part of parts) {
      if (!node.children.has(part)) node.children.set(part, folder(part));
      node = node.children.get(part);
      node.count++;
    }
    node.skills.push(s);
  }
  function renderSkill(s) {
    const tag = s.external
      ? s.linked
        ? "В " + label
        : "Выключен"
      : s.linked
        ? "Подключён"
        : "Не подключён";
    return (
      '<details class="skill-entry"><summary><span class="tags">' +
      esc(tag) +
      "</span><strong>" +
      esc(s.name) +
      '</strong></summary><div class="skill-info"><p>' +
      esc(s.description) +
      "</p>" +
      (s.body ? "<pre>" + esc(s.body) + "</pre>" : "") +
      "</div></details>"
    );
  }
  function renderFolder(node, root = false) {
    const content =
      Array.from(node.children.values(), (child) => renderFolder(child)).join(
        "",
      ) + node.skills.map(renderSkill).join("");
    return (
      '<details class="branch' +
      (root ? " card" : "") +
      '"' +
      (searching ? " open" : "") +
      "><summary>" +
      icon("folder") +
      "<strong>" +
      esc(node.name) +
      '</strong><span class="count">' +
      node.count +
      '</span></summary><div class="children">' +
      (content || '<div class="empty">Навыков пока нет</div>') +
      "</div></details>"
    );
  }
  return (
    [personal, bundle]
      .filter((node) => !searching || node.count)
      .map((node) => renderFolder(node, true))
      .join("") || empty
  );
}
function hooks(match) {
  const events = {
    preToolUse: "Перед вызовом инструмента",
    postToolUse: "После вызова инструмента",
    sessionStart: "Начало сессии",
    userPromptSubmit: "Отправка запроса",
  };
  if (client !== "codex") return "";
  const rows = data.hooks
    .map((h) => {
      const event = events[h.eventName] || h.eventName;
      if (!match([event, h.name, h.matcher, h.eventName].join(" "))) return "";
      const status = !h.enabled
        ? '<span class="off">Выключен</span>'
        : h.trustStatus === "trusted"
          ? '<span class="status">Доверенный</span>'
          : '<span class="wait">Нет доверия</span>';
      return (
        '<div class="row hooks"><strong>' +
        esc(h.name) +
        "</strong><div>" +
        esc(event) +
        "<br><small>" +
        esc(h.matcher || "Все события") +
        "</small></div>" +
        status +
        "</div>"
      );
    })
    .join("");
  return (
    (rows
      ? '<div class="card"><div class="row head hooks"><div>Обработчик</div><div>Событие и фильтр</div><div>Состояние</div></div>' +
        rows +
        "</div>"
      : empty) + ""
  );
}
function render() {
  if (!data) return;
  const q = $("input[type=search]").value.toLowerCase().trim();
  const match = (text) => text.toLowerCase().includes(q);
  $("#list").innerHTML = skill
    ? catalog(match, Boolean(q))
    : hook
      ? hooks(match)
      : matrix(match);
  $("#warning").textContent = data.warnings.join(" ");
}
async function request(path, obj) {
  const r = await fetch(
    "/api/" + path + (obj ? "" : "?client=" + client),
    obj
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ...obj, client }),
        }
      : {},
  );
  const result = await r.json();
  if (!r.ok) throw Error(result.error || "Ошибка запроса");
  return result;
}
function notify(text) {
  const n = $("#notice");
  n.textContent = text;
  n.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => (n.hidden = true), 4500);
}
async function reload() {
  $("#refresh").disabled = true;
  $("#refresh").lastChild.textContent = " Обновляю…";
  try {
    checks.clear();
    data = await request(hook ? "hooks" : skill ? "skills" : "state");
    if (skill)
      $("#folders").innerHTML = [
        ...new Set(
          data.skills
            .filter((s) => !s.external)
            .map((s) => s.path.split("/").slice(0, -1).join("/")),
        ),
      ]
        .map((f) => '<option value="' + esc(f) + '"></option>')
        .join("");
    render();
  } catch {
    $("#warning").textContent =
      "Не удалось обновить данные. Проверьте запуск панели.";
  } finally {
    $("#refresh").disabled = false;
    $("#refresh").lastChild.textContent = " Обновить";
  }
}
$("input[type=search]").oninput = render;
$("#refresh").onclick = reload;
if (skill) {
  $("#tabs").remove();
  $("#actions").insertAdjacentHTML(
    "beforeend",
    '<button id="sync">Синхронизировать</button><button class="primary" id="add">' +
      icon("plus") +
      "Новый навык</button>",
  );
  const dialog = $("dialog");
  $("#add").onclick = () => dialog.showModal();
  $("#close").onclick = () => dialog.close();
  $("#sync").onclick = async (e) => {
    const b = e.currentTarget;
    b.disabled = true;
    try {
      await request("sync", {});
      await reload();
      notify("Синхронизация завершена");
    } catch (e) {
      notify(e.message);
    } finally {
      b.disabled = false;
    }
  };
  $("#new").onsubmit = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    $("[role=alert]").textContent = "";
    $("form .primary").disabled = true;
    try {
      await request("create", Object.fromEntries(new FormData(form)));
      form.reset();
      dialog.close();
      $("input[type=search]").value = "";
      await reload();
      notify("Навык создан. Нажмите «Синхронизировать» для подключения.");
    } catch (e) {
      $("[role=alert]").textContent = e.message;
    } finally {
      $("form .primary").disabled = false;
    }
  };
} else if (hook) $("#tabs").remove();
reload();
