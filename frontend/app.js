document.getElementById("busca").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const dados = new FormData(evento.target);
  const parametros = new URLSearchParams({ extensao: dados.get("extensao") });
  if (dados.get("termo")) parametros.set("termo", dados.get("termo"));
  const estado = document.getElementById("estado");
  const lista = document.getElementById("resultados");
  lista.replaceChildren();
  estado.textContent = "Buscando...";
  try {
    const resposta = await fetch(`/api/busca?${parametros}`);
    if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
    const caminhos = await resposta.json();
    for (const caminho of caminhos) {
      const linha = document.createElement("li");
      linha.textContent = caminho;
      lista.append(linha);
    }
    estado.textContent = `${caminhos.length} arquivo(s)`;
  } catch (erro) {
    estado.textContent = `Falha na busca: ${erro.message}`;
  }
});