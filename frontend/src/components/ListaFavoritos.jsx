function ListaFavoritos({ favoritos }) {
    if (favoritos.length === 0) {
      return (
        <p className="lista-vazia">
          Nenhum favorito encontrado no arquivo.
        </p>
      )
    }
  
    return (
      <table className="lista-favoritos">
        <thead>
          <tr>
            <th>Título</th>
            <th>URL</th>
            <th>Pasta</th>
          </tr>
        </thead>
        <tbody>
          {favoritos.map((favorito, indice) => (
            <tr key={`${favorito.url}-${indice}`}>
              <td>{favorito.titulo || <em>(sem título)</em>}</td>
              <td>
                <a href={favorito.url} target="_blank" rel="noreferrer noopener">
                  {favorito.url}
                </a>
              </td>
              <td>
                {favorito.caminho_da_pasta.length === 0
                  ? <em>(raiz)</em>
                  : favorito.caminho_da_pasta.join(' / ')}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    )
  }
  
  export default ListaFavoritos
