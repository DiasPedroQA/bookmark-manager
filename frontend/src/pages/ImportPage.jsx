import { useState } from 'react'
import UploadForm from '../components/UploadForm'
import BookmarkList from '../components/BookmarkList'
import { importBookmarks } from '../services/api'
import './ImportPage.css'

function ImportPage() {
  const [resultado, setResultado] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState('')

  async function handleUpload(arquivo) {
    setEnviando(true)
    setErro('')
    try {
      const dados = await importBookmarks(arquivo)
      setResultado(dados)
    } catch (e) {
      setErro(e.message)
      setResultado(null)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <main className="import-page">
      <h1>Importar Bookmarks</h1>
      <p className="subtitulo">
        Selecione o arquivo HTML exportado do seu navegador.
      </p>

      <UploadForm onUpload={handleUpload} enviando={enviando} />

      {erro && (
        <p className="erro" role="alert">{erro}</p>
      )}

      {resultado && (
        <>
          <h2 role="status">
            {resultado.total === 1
              ? '1 bookmark encontrado'
              : `${resultado.total} bookmarks encontrados`}
          </h2>
          <BookmarkList bookmarks={resultado.bookmarks} />
        </>
      )}
    </main>
  )
}

export default ImportPage
