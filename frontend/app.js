const visitCountEl = document.getElementById("visit-count");
const statusMsgEl = document.getElementById("status-message");
const containerHostEl = document.getElementById("container-host");
const redisHostEl = document.getElementById("redis-host");
const apiLatencyEl = document.getElementById("api-latency");
const healthPillEl = document.getElementById("health-pill");
const healthTextEl = document.getElementById("health-text");
const requestLogEl = document.getElementById("request-log");

const btnIncrement = document.getElementById("btn-increment");
const btnHealth = document.getElementById("btn-health");
const btnReset = document.getElementById("btn-reset");

function addLog(method, path, status, latencyMs, detail) {
  const time = new Date().toLocaleTimeString("pt-BR");
  const item = document.createElement("li");
  const isOk = status >= 200 && status < 300;
  const statusClass = isOk ? "log-ok" : "log-err";

  item.innerHTML = `
    <span>[${time}] <strong>${method}</strong> ${path} — ${detail}</span>
    <span class="${statusClass}">${status} · ${latencyMs} ms</span>
  `;

  requestLogEl.prepend(item);
  while (requestLogEl.children.length > 6) {
    requestLogEl.removeChild(requestLogEl.lastChild);
  }
}

function animateCounter(value) {
  visitCountEl.textContent = value;
  visitCountEl.classList.remove("bump");
  void visitCountEl.offsetWidth;
  visitCountEl.classList.add("bump");
}

function setHealthBadge(healthy, text) {
  healthPillEl.classList.remove("checking", "healthy", "unhealthy");
  healthPillEl.classList.add(healthy ? "healthy" : "unhealthy");
  healthTextEl.textContent = text;
}

async function checkHealth() {
  const start = performance.now();
  try {
    const res = await fetch("/health");
    const latency = Math.round(performance.now() - start);
    const data = await res.json();

    apiLatencyEl.textContent = `${latency} ms`;
    if (data.hostname) containerHostEl.textContent = data.hostname;

    if (res.ok) {
      setHealthBadge(true, "Redis Online · Healthy");
      addLog("GET", "/health", res.status, latency, "stack saudável");
    } else {
      setHealthBadge(false, "Redis Offline · 503");
      addLog("GET", "/health", res.status, latency, "falha no Redis");
    }
  } catch (err) {
    const latency = Math.round(performance.now() - start);
    setHealthBadge(false, "API Indisponível");
    addLog("GET", "/health", 0, latency, "erro de rede");
  }
}

async function registerVisit() {
  btnIncrement.disabled = true;
  const start = performance.now();
  try {
    const res = await fetch("/api/visits");
    const latency = Math.round(performance.now() - start);
    const data = await res.json();

    apiLatencyEl.textContent = `${latency} ms`;

    if (res.ok) {
      animateCounter(data.visits);
      containerHostEl.textContent = data.hostname;
      redisHostEl.textContent = data.redis_host;
      statusMsgEl.textContent = "Acesso registrado com persistência AOF no Redis.";
      setHealthBadge(true, "Redis Online · Healthy");
      addLog("GET", "/api/visits", res.status, latency, `visitas=${data.visits}`);
    } else {
      statusMsgEl.textContent = data.error || "Erro ao consultar o Redis.";
      setHealthBadge(false, "Redis Offline · 503");
      addLog("GET", "/api/visits", res.status, latency, "erro no Redis");
    }
  } catch (err) {
    const latency = Math.round(performance.now() - start);
    statusMsgEl.textContent = "Não foi possível conectar à API.";
    setHealthBadge(false, "API Indisponível");
    addLog("GET", "/api/visits", 0, latency, "erro de rede");
  } finally {
    btnIncrement.disabled = false;
  }
}

async function resetCounter() {
  btnReset.disabled = true;
  const start = performance.now();
  try {
    const res = await fetch("/api/reset", { method: "POST" });
    const latency = Math.round(performance.now() - start);
    const data = await res.json();

    apiLatencyEl.textContent = `${latency} ms`;

    if (res.ok) {
      animateCounter(data.visits);
      statusMsgEl.textContent = data.message;
      addLog("POST", "/api/reset", res.status, latency, "contador zerado");
    } else {
      statusMsgEl.textContent = data.error || "Não foi possível zerar o contador.";
      addLog("POST", "/api/reset", res.status, latency, "falha ao zerar");
    }
  } catch (err) {
    const latency = Math.round(performance.now() - start);
    statusMsgEl.textContent = "Erro de conexão ao tentar zerar o contador.";
    addLog("POST", "/api/reset", 0, latency, "erro de rede");
  } finally {
    btnReset.disabled = false;
  }
}

btnIncrement.addEventListener("click", registerVisit);
btnHealth.addEventListener("click", checkHealth);
btnReset.addEventListener("click", resetCounter);

window.addEventListener("DOMContentLoaded", () => {
  registerVisit();
});
