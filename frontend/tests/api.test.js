import { describe, it, expect, vi, beforeEach } from 'vitest'
import axios from 'axios'
import { importarFavoritos } from '../src/services/api'

vi.mock('axios')

function arquivoFake(nome = 'bookmarks.html') {
  return new File(['<html/>'], nome, { type: 'text/html' })
}

describe('importarFavoritos', () => {
  beforeEach(() => {
    vi.mocked(axios.post).mockReset()
  })

  it('envia o arquivo e retorna os dados parseados', async () => {
    vi.mocked(axios.post).mockResolvedValue({
      data: { total: 2, bookmarks: [{ titulo: 'X', url: 'https://x', add_date: '', caminho_da_pasta: [] }] },
    })

    const resultado = await importarFavoritos(arquivoFake())

    expect(axios.post).toHaveBeenCalledOnce()
    const [urlChamada, corpoEnviado] = vi.mocked(axios.post).mock.calls[0]
    expect(urlChamada).toBe('/api/bookmarks/import')
    expect(corpoEnviado).toBeInstanceOf(FormData)
    const arquivoEnviado = corpoEnviado.get('file')
    expect(arquivoEnviado).toBeInstanceOf(File)
    expect(arquivoEnviado.name).toBe('bookmarks.html')
    expect(resultado.total).toBe(2)
    expect(resultado.bookmarks[0].titulo).toBe('X')
  })

  it('traduz erro 400 (arquivo inválido)', async () => {
    vi.mocked(axios.post).mockRejectedValue({
      response: { status: 400, data: { detail: "Arquivo deve ter extensão .html ou .htm" } },
    })

    await expect(importarFavoritos(arquivoFake())).rejects.toThrow(/arquivo inválido/i)
  })

  it('traduz erro 413 (arquivo grande)', async () => {
    vi.mocked(axios.post).mockRejectedValue({
      response: { status: 413, data: { detail: 'excede o limite' } },
    })

    await expect(importarFavoritos(arquivoFake())).rejects.toThrow(/arquivo muito grande/i)
  })

  it('traduz erro 422 (sem arquivo)', async () => {
    vi.mocked(axios.post).mockRejectedValue({
      response: { status: 422, data: { detail: 'Field required' } },
    })

    await expect(importarFavoritos(arquivoFake())).rejects.toThrow(/selecione um arquivo/i)
  })

  it('traduz erro de rede (sem response)', async () => {
    vi.mocked(axios.post).mockRejectedValue(new Error('Network Error'))

    await expect(importarFavoritos(arquivoFake())).rejects.toThrow(/conectar ao backend/i)
  })
})
