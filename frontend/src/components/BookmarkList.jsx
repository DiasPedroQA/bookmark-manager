function BookmarkList({ bookmarks }) {
    if (bookmarks.length === 0) {
      return (
        <p className="lista-vazia">
          Nenhum bookmark encontrado no arquivo.
        </p>
      )
    }
  
    return (
      <table className="bookmark-list">
        <thead>
          <tr>
            <th>Título</th>
            <th>URL</th>
            <th>Pasta</th>
          </tr>
        </thead>
        <tbody>
          {bookmarks.map((bookmark, indice) => (
            <tr key={`${bookmark.url}-${indice}`}>
              <td>{bookmark.titulo || <em>(sem título)</em>}</td>
              <td>
                <a href={bookmark.url} target="_blank" rel="noreferrer noopener">
                  {bookmark.url}
                </a>
              </td>
              <td>
                {bookmark.caminho_da_pasta.length === 0
                  ? <em>(raiz)</em>
                  : bookmark.caminho_da_pasta.join(' / ')}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    )
  }
  
  export default BookmarkList
