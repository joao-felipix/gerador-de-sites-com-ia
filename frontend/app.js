const $ = (id) => document.getElementById(id);
let codigoAtual = "";

function mostrarPreview() {
  $("preview").style.display = "block";
  $("editor").style.display = "none";
  $("abaVisualizar").classList.add("ativa");
  $("abaEditar").classList.remove("ativa");
  $("preview").srcdoc = $("editor").value || codigoAtual;
}

function mostrarEditor() {
  $("preview").style.display = "none";
  $("editor").style.display = "block";
  $("abaEditar").classList.add("ativa");
  $("abaVisualizar").classList.remove("ativa");
}

async function carregarSalvos() {
  try {
    const r = await fetch("/api/saved");
    const d = await r.json();
    $("salvos").innerHTML = d.saved.length
      ? d.saved.map((f) => `<li><a href="/api/saved/${encodeURIComponent(f.replace(/\.html$/, ""))}" target="_blank">${f}</a></li>`).join("")
      : "<li>Nenhuma criação salva ainda.</li>";
  } catch {
    $("salvos").innerHTML = "<li>Não consegui carregar as criações salvas.</li>";
  }
}

$("abaVisualizar").onclick = mostrarPreview;
$("abaEditar").onclick = mostrarEditor;
$("editor").addEventListener("input", () => { codigoAtual = $("editor").value; });

$("gerar").onclick = async () => {
  const prompt = $("prompt").value.trim();
  if (prompt.length < 3) { $("status").textContent = "Descreva o site primeiro."; return; }
  $("gerar").disabled = true;
  $("status").textContent = "Gerando...";
  try {
    const r = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt,
        style: $("style").value,
        provider: $("provider").value,
        api_key: $("apiKey").value.trim() || null,
      }),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Erro ao gerar");
    codigoAtual = d.html;
    $("editor").value = d.html;
    mostrarPreview();
    $("status").textContent = `Pronto! Gerado com: ${d.provider_used}. Salvo como ${d.saved_as}`;
    carregarSalvos();
  } catch (e) {
    $("status").textContent = "Erro: " + e.message;
  } finally {
    $("gerar").disabled = false;
  }
};

$("salvar").onclick = async () => {
  const html = $("editor").value.trim();
  if (!html) { $("status").textContent = "Gere um site primeiro."; return; }
  const name = prompt("Nome para salvar (ex: barbearia-recife):", "meu-site");
  if (!name) return;
  const r = await fetch("/api/save", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, html }),
  });
  const d = await r.json();
  $("status").textContent = r.ok ? `Salvo como ${d.saved_as}` : "Erro ao salvar.";
  carregarSalvos();
};

$("baixar").onclick = () => {
  const html = $("editor").value.trim();
  if (!html) { $("status").textContent = "Gere um site primeiro."; return; }
  const blob = new Blob([html], { type: "text/html" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "site-gerado.html";
  a.click();
};

carregarSalvos();
