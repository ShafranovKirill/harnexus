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
const labels = ["Codex · Harnexus", "OpenCode", "Codex · основной"];
const clients = ["codex", "opencode", "personal"];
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
      "Общий каталог для Codex и OpenCode. Раскройте навык, чтобы прочитать инструкции.",
    ]
  : hook
    ? [
        "Хуки",
        "Обработчики Codex в Harnexus. Подтвердить доверие можно командой /hooks в Codex.",
      ]
    : [
        "MCP-серверы",
        "Интеграции из настроек Harnexus и ваших локальных клиентов.",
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
const badge = (s) =>
  !s
    ? '<span class="missing">—</span>'
    : s === "off"
      ? '<span class="off">Выключен</span>'
      : s === "plugin"
        ? '<span class="status plugin">Плагин</span>'
        : '<span class="status">' +
          (s === "http" ? "HTTP" : "stdio") +
          "</span>";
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
function matrix(match) {
  const entries = Object.entries(data.servers);
  tabs(["Все · " + entries.length, "Codex", "OpenCode", "Основной Codex"]);
  const rows = entries
    .sort(
      ([a], [b]) => Object.keys(meta).indexOf(a) - Object.keys(meta).indexOf(b),
    )
    .map(([id, c]) => {
      const [name, desc, key, color] = Object.hasOwn(meta, id)
        ? meta[id]
        : [id, "", "box", ""];
      if ((tab && !c[clients[tab - 1]]) || !match(id + " " + name + " " + desc))
        return "";
      return (
        '<div class="row"><div class="item" title="' +
        esc(id) +
        '"><span class="tile ' +
        color +
        '">' +
        icon(key) +
        "</span><div><strong>" +
        esc(name) +
        "</strong><small>" +
        esc(desc) +
        "</small></div></div>" +
        clients.map((k, i) => cell(labels[i], badge(c[k]))).join("") +
        "</div>"
      );
    })
    .join("");
  return (
    (rows
      ? '<div class="card"><div class="row head"><div>Интеграция</div><div>Codex<small>Harnexus</small></div><div>OpenCode<small>С учётом Harnexus</small></div><div>Codex<small>Основной ~/.codex</small></div></div>' +
        rows +
        "</div>"
      : empty) +
    '<p class="note">HTTP и stdio — способы подключения в настройках. Доступность серверов здесь не проверяется. Прочерк означает отсутствие записи. Облачные приложения ChatGPT в этот список не входят.</p>'
  );
}
// Adapted from runkids/skillshare ui/src/lib/fileTree.ts (MIT, see Skillshare-LICENSE).
function fileTree(paths) {
  const tree = [],
    seen = new Set();
  for (const path of paths) {
    const parts = path.split("/");
    for (let i = 0; i < parts.length - 1; i++) {
      const dir = parts.slice(0, i + 1).join("/");
      if (!seen.has(dir)) {
        seen.add(dir);
        tree.push({ path: dir, folder: true });
      }
    }
    tree.push({ path, folder: false });
  }
  return tree;
}
function catalog(match) {
  const skills = data.skills.filter((s) => match(s.path + " " + s.description));
  const map = new Map(skills.map((s) => [s.path, s]));
  return (
    fileTree([...map.keys()])
      .map((r) => {
        if (r.folder)
          return (
            '<div class="folder label">' +
            icon("folder") +
            esc(r.path) +
            "</div>"
          );
        const s = map.get(r.path);
        return (
          '<details class="card"><summary><span class="tags">' +
          (s.targets
            .map((c) => (c === "codex" ? "Codex" : "OpenCode"))
            .join(" · ") || "Нет ссылок") +
          "</span><strong>" +
          esc(s.name) +
          "</strong><p>" +
          esc(s.description) +
          "</p></summary><pre>" +
          esc(s.body) +
          "</pre></details>"
        );
      })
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
      : empty) +
    "<p>В сборке OpenCode Context Mode работает как плагин. RTK вызывается по инструкции агента.</p>"
  );
}
function render() {
  if (!data) return;
  const q = $("input[type=search]").value.toLowerCase().trim();
  const match = (text) => text.toLowerCase().includes(q);
  $("#list").innerHTML = skill
    ? catalog(match)
    : hook
      ? hooks(match)
      : matrix(match);
  $("#warning").textContent = data.warnings.join(" ");
}
async function request(path, obj) {
  const r = await fetch(
    "/api/" + path,
    obj
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(obj),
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
  try {
    data = await request(hook ? "hooks" : skill ? "skills" : "state");
    if (skill)
      $("#folders").innerHTML = [
        ...new Set(
          data.skills.map((s) => s.path.split("/").slice(0, -1).join("/")),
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
