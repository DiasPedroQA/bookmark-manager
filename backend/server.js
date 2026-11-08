const express = require('express');

const app = express();

app.get('/', (req, res) => {
  res.json({
    status: 'ok'
  });
});

app.listen(3001, () => {
  console.log('Servidor iniciado');
});
