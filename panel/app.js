const folders = document.querySelectorAll("details");
const search = document.querySelector("input");
function filter() {
  const query = search.value.trim().toLowerCase();
  let total = 0;
  for (const folder of folders) {
    const title = folder
      .querySelector("summary")
      .firstChild.textContent.toLowerCase();
    let count = 0;
    for (const row of folder.querySelectorAll("article")) {
      row.hidden = !(
        title.includes(query) || row.textContent.toLowerCase().includes(query)
      );
      if (!row.hidden) count++;
    }
    folder.hidden = !count;
    folder.open = Boolean(count && query);
    folder.querySelector("small").textContent = count;
    total += count;
  }
  document.querySelector("#empty").hidden = Boolean(total);
}
search.oninput = filter;
filter();

const status = document.querySelector("output");
let timer;
for (const button of document.querySelectorAll("button")) {
  button.onclick = async () => {
    const command = button.querySelector("code").textContent;
    try {
      await navigator.clipboard.writeText(command);
      status.textContent = "Скопировано " + command;
    } catch {
      status.textContent = "Скопируй вручную " + command;
    }
    clearTimeout(timer);
    timer = setTimeout(() => (status.textContent = ""), 2300);
  };
}
