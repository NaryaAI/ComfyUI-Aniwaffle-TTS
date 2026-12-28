import { api } from "../../scripts/api.js";
import { app } from "../../scripts/app.js";

const KEYS_URL = "https://aniwaffle.com/app/keys?utm_source=comfyui&utm_medium=referral&utm_campaign=integration-comfyui-app";

function keySetting() {
  const root = document.createElement("div");
  root.style.cssText = "display:flex;flex-direction:column;gap:6px;width:22rem;max-width:60vw";

  const row = document.createElement("div");
  row.style.cssText = "display:flex;gap:6px";
  const input = document.createElement("input");
  input.type = "password";
  input.autocomplete = "off";
  input.placeholder = "awp_...";
  input.setAttribute("aria-label", "Aniwaffle API key");
  input.style.cssText =
    "flex:1;min-width:0;padding:6px 8px;border-radius:6px;border:1px solid var(--border-color);background:var(--comfy-input-bg);color:var(--input-text)";
  const save = button("Save");
  const remove = button("Remove");
  row.append(input, save, remove);

  const note = document.createElement("div");
  note.setAttribute("role", "status");
  note.style.cssText = "font-size:12px;color:var(--descrip-text);overflow-wrap:anywhere";
  root.append(row, note);

  // The server never sends the key back, only where it comes from.
  function show({ source }) {
    const managed = source === "environment";
    input.disabled = save.disabled = managed;
    remove.hidden = source !== "saved";
    if (managed) note.textContent = "Using ANIWAFFLE_API_KEY from the environment.";
    else if (source === "saved") note.textContent = "A key is saved on this ComfyUI server.";
    else {
      const link = document.createElement("a");
      Object.assign(link, { href: KEYS_URL, target: "_blank", rel: "noreferrer", textContent: "Create an API key" });
      link.style.textDecoration = "underline";
      note.replaceChildren(link, " in Aniwaffle, then paste it here.");
    }
  }

  async function submit(key) {
    save.disabled = remove.disabled = true;
    note.textContent = key ? "Checking the key..." : "Removing the key...";
    try {
      const response = await api.fetchApi("/aniwaffle/key", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error);
      input.value = "";
      show(result);
      await app.refreshComboInNodes?.(); // load the workspace's own voices into the menus
    } catch (error) {
      note.textContent = error.message;
    } finally {
      save.disabled = remove.disabled = false;
    }
  }

  save.onclick = () => input.value.trim() && submit(input.value.trim());
  remove.onclick = () => submit("");
  input.onkeydown = (event) => {
    if (event.key !== "Escape") event.stopPropagation(); // keep canvas shortcuts such as R out of the field
    if (event.key === "Enter") save.click();
  };

  api
    .fetchApi("/aniwaffle/key")
    .then((response) => response.json())
    .then(show)
    .catch(() => (note.textContent = "Could not read the key status."));
  return root;
}

function button(label) {
  const element = document.createElement("button");
  element.type = "button";
  element.textContent = label;
  element.style.cssText =
    "padding:6px 12px;border-radius:6px;border:1px solid var(--border-color);background:var(--comfy-input-bg);color:var(--input-text);cursor:pointer";
  return element;
}

app.registerExtension({
  name: "Aniwaffle.TTS",
  settings: [
    {
      id: "Aniwaffle.ApiKey",
      category: ["Aniwaffle", "Text to Speech", "API key"],
      name: "API key",
      type: keySetting,
      defaultValue: "",
    },
  ],
});
