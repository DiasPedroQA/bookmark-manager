import { useState } from 'react'
import FormularioEnvio from '../components/FormularioEnvio'
import ListaFavoritos from '../components/ListaFavoritos'
import { importarFavoritos } from '../services/api'
import './PaginaImportacao.css'

function PaginaImportacao() {
  const [resultado, setResultado] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState('')

  async function tratarEnvio(arquivo) {
    setEnviando(true)
    setErro('')
    try {
      const dados = await importarFavoritos(arquivo)
      setResultado(dados)
    } catch (e) {
      setErro(e.message)
      setResultado(null)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <main className="pagina-importacao">
      <h1>Importar Bookmarks</h1>
      <p className="subtitulo">
        Selecione o arquivo HTML exportado do seu navegador.
      </p>

      <FormularioEnvio aoEnviar={tratarEnvio} enviando={enviando} />

      {erro && (
        <p className="erro" role="alert">{erro}</p>
      )}

      {resultado && (
        <>
          <h2 role="status">
            {resultado.total === 1
              ? '1 favorito encontrado'
              : `${resultado.total} favoritos encontrados`}
          </h2>
          <ListaFavoritos favoritos={resultado.bookmarks} />
        </>
      )}
    </main>
  )
}

export default PaginaImportacao
