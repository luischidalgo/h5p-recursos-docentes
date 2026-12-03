const player = document.querySelector("#h5p-player");
const typeNode = document.querySelector("#content-type");
const statusNode = document.querySelector("#player-status");
const timeoutMs = 30000;
let timer;
function fail(message) {
  clearTimeout(timer);
  statusNode.textContent = message;
  statusNode.hidden = false;
  statusNode.classList.add("is-error");
  statusNode.setAttribute("role", "alert");
  statusNode.setAttribute("aria-live", "assertive");
}
function ready() {
  clearTimeout(timer);
  statusNode.textContent = "";
  statusNode.hidden = true;
}
function sameOrigin(value) {
  try { return new URL(value, location.href).origin === location.origin; }
  catch { return false; }
}
async function start() {
  timer = setTimeout(() => fail("El reproductor no respondió dentro del tiempo esperado."), timeoutMs);
  try {
    await import("/vendor/player/dist/h5p-player.js");
    const response = await fetch("/api/config", { cache: "no-store", credentials: "same-origin" });
    if (!response.ok) throw new Error("CONFIG_HTTP_" + response.status);
    const config = await response.json();
    const urls = [
      config.runtime.frameJs, config.runtime.frameCss, config.runtime.bootJs,
      config.runtime.l10nJs, ...(config.runtime.fonts || []).map(item => item.url),
      ...(config.pack?.libraries || []).map(item => item.url)
    ];
    if (!urls.every(sameOrigin)) throw new Error("REMOTE_DEPENDENCY_BLOCKED");
    if (config.player?.trust_mode !== "untrusted" || config.live_verified !== false ||
        config.publish_allowed !== false || !/^[0-9a-f]{64}$/i.test(config.candidate?.sha256 || "")) {
      throw new Error("PLAYER_SAFETY_STATE_MISMATCH");
    }
    typeNode.textContent = (config.content_type?.label || "Actividad H5P") + " · " + (config.content_type?.machine_name || "");
    player.untrusted = true;
    player.runtime = config.runtime;
    player.pack = config.pack;
    player.setAttribute("libraries", "pack");
    player.resume = "off";
    player.preload = "none";
    player.addEventListener("ready", ready, { once: true });
    player.addEventListener("error", event => {
      console.error("H5P player error", event.detail?.code || "PLAYER_ERROR");
      fail("No se pudo cargar esta actividad H5P. Revise el archivo y las bibliotecas compatibles.");
    });
    player.setAttribute("src", "/candidate.h5p");
  } catch (error) {
    console.error("H5P viewer startup error", error?.message || "START_ERROR");
    fail("No se pudo iniciar el visor H5P local.");
  }
}
start();
