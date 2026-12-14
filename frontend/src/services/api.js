import axios from 'axios'

/**
 * Envia um arquivo HTML para o backend e retorna os bookmarks parseados.
 *
 * @param {File} arquivo
 * @returns {Promise<{total: number, bookmarks: Array<{titulo: string, url: string, add_date: string, caminho_da_pasta: string[]}>}>}
 * @throws {Error} mensagem amigável em caso de falha
 */
export async function importarFavoritos(arquivo) {
  const form = new FormData()
  form.append('file', arquivo)

  try {
    const resposta = await axios.post('/api/bookmarks/import', form)
    return resposta.data
  } catch (erro) {
    if (erro.response) {
      const detalhe = erro.response.data?.detail ?? `HTTP ${erro.response.status}`
      throw new Error(traduzirErro(erro.response.status, detalhe), { cause: erro })
    }
    throw new Error('Não foi possível conectar ao backend. Ele está rodando em :8000?', { cause: erro })
  }
}

function traduzirErro(status, detalhe) {
  if (status === 400) return `Arquivo inválido: ${detalhe}`
  if (status === 413) return `Arquivo muito grande: ${detalhe}`
  if (status === 422) return 'Selecione um arquivo HTML.'
  return `Erro ${status}: ${detalhe}`
}
