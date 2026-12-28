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

function criarItem(favorito) {
  const linha = document.createElement("li");
  // Só vira link o que é endereço web: um "javascript:" no arquivo não pode ser clicável.
  const ehWeb = /^https?:\/\//i.test(favorito.url);
  const titulo = document.createElement(ehWeb ? "a" : "span");
  titulo.textContent = favorito.titulo;
  if (ehWeb) {
    titulo.href = favorito.url;
    titulo.target = "_blank";
    titulo.rel = "noopener noreferrer";
  }
  linha.append(titulo);
  if (favorito.pasta.length) linha.append(` (${favorito.pasta.join(" > ")})`);
  return linha;
}

document.getElementById("importacao").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const estado = document.getElementById("estado-importacao");
  const lista = document.getElementById("favoritos");
  lista.replaceChildren();
  estado.textContent = "Importando...";
  try {
    const resposta = await fetch("/api/importar", { method: "POST", body: new FormData(evento.target) });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.detail);
    lista.append(...dados.map(criarItem));
    estado.textContent = `${dados.length} favorito(s)`;
  } catch (erro) {
    estado.textContent = `Falha na importação: ${erro.message}`;
  }
});
