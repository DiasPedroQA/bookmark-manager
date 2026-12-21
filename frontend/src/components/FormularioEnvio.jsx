import { useState } from 'react'

function FormularioEnvio({ aoEnviar, enviando }) {
  const [arquivo, setArquivo] = useState(null)
  const [erroLocal, setErroLocal] = useState('')

// sourcery skip: avoid-function-declarations-in-blocks
  function handleChange(evento) {
    const escolhido = evento.target.files?.[0] ?? null
    if (escolhido && !ehHtml(escolhido.name)) {
      setErroLocal('Selecione um arquivo .html ou .htm.')
      setArquivo(null)
      return
    }
    setErroLocal('')
    setArquivo(escolhido)
  }

  async function enviarFormulario(evento) {
    evento.preventDefault()
    if (!arquivo) {
      setErroLocal('Selecione um arquivo.')
      return
    }
    setErroLocal('')
    await aoEnviar(arquivo)
  }

  return (
    <form onSubmit={enviarFormulario} className="formulario-envio">
      <label htmlFor="arquivo-input" className="upload-label">
        {arquivo ? `📄 ${arquivo.name}` : '📁 Escolher arquivo HTML'}
      </label>
      <input
        id="arquivo-input"
        type="file"
        accept=".html,.htm,text/html"
        onChange={handleChange}
        disabled={enviando}
      />
      <button type="submit" disabled={enviando || !arquivo}>
        {enviando ? 'Importando…' : 'Importar'}
      </button>
      {erroLocal && (
        <p className="erro" role="alert">{erroLocal}</p>
      )}
    </form>
  )
}

function ehHtml(nome) {
  const minusculo = nome.toLowerCase()
  return minusculo.endsWith('.html') || minusculo.endsWith('.htm')
}

export default FormularioEnvio
