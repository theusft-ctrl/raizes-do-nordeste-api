const fs = require('fs');
const path = require('path');

// os arquivos do swagger-ui-dist vem do proprio npm. deixei local porque
// na hora de apresentar a internet do predio sempre cai
const DIST_DIR = path.dirname(require.resolve('swagger-ui-dist/package.json'));

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml'
};

function paginaHtml() {
  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <title>Swagger UI - API Raizes do Nordeste</title>
  <link rel="stylesheet" href="/api-docs/swagger-ui.css" />
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="/api-docs/swagger-ui-bundle.js"></script>
  <script src="/api-docs/swagger-ui-standalone-preset.js"></script>
  <script>
    window.onload = function () {
      window.ui = SwaggerUIBundle({
        url: '/openapi.json',
        dom_id: '#swagger-ui',
        deepLinking: true,
        presets: [SwaggerUIBundle.presets.apis, SwaggerUIStandalonePreset],
        layout: 'BaseLayout'
      });
    };
  </script>
</body>
</html>`;
}

function servirAsset(pathname, res) {
  const nomeArquivo = decodeURIComponent(pathname.replace(/^\/api-docs\/?/, ''));
  const caminho = path.resolve(DIST_DIR, nomeArquivo);

  // se nao travar isso aqui da pra sair da pasta com ../../ e ler o projeto inteiro
  if (!caminho.startsWith(DIST_DIR) || !fs.existsSync(caminho) || fs.statSync(caminho).isDirectory()) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Arquivo do Swagger UI nao encontrado.');
    return;
  }

  const extensao = path.extname(caminho).toLowerCase();
  res.writeHead(200, { 'Content-Type': MIME_TYPES[extensao] || 'application/octet-stream' });
  res.end(fs.readFileSync(caminho));
}

module.exports = { paginaHtml, servirAsset };
