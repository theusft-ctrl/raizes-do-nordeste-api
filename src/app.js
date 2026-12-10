const http = require('http');
const crypto = require('crypto');
const JwtProvider = require('./infrastructure/security/JwtProvider');
const AppError = require('./domain/errors/AppError');
const AuthService = require('./application/services/AuthService');
const CatalogoEstoqueService = require('./application/services/CatalogoEstoqueService');
const PedidoService = require('./application/services/PedidoService');
const PagamentoMockService = require('./application/services/PagamentoMockService');
const AuditoriaService = require('./application/services/AuditoriaService');
const openapiSpec = require('./api/swagger/openapiSpec');
const swaggerUi = require('./api/swagger/swaggerUi');

function parseBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', chunk => {
      raw += chunk;
    });
    req.on('end', () => {
      if (!raw) return resolve({});
      try {
        resolve(JSON.parse(raw));
      } catch (e) {
        reject(new AppError(400, 'JSON_MALFORMADO', 'O corpo da requisicao nao e um JSON valido.'));
      }
    });
    req.on('error', reject);
  });
}

function sendJson(res, statusCode, data) {
  const payload = JSON.stringify(data, null, 2);
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, PUT, PATCH, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization'
  });
  res.end(payload);
}

function parseRequestUrl(req) {
  const base = `http://${req.headers.host || 'localhost'}`;
  const parsed = new URL(req.url, base);
  return {
    pathname: parsed.pathname,
    query: Object.fromEntries(parsed.searchParams.entries())
  };
}

function sendError(res, req, err, requestId) {
  const parsedUrl = parseRequestUrl(req);
  const statusCode = err instanceof AppError ? err.statusCode : 500;
  const errorCode = err instanceof AppError ? err.errorCode : 'ERRO_INTERNO_SERVIDOR';
  const message = err.message || 'Erro inesperado no servidor.';
  const details = err instanceof AppError ? err.details : [];

  sendJson(res, statusCode, {
    error: errorCode,
    message,
    details,
    timestamp: new Date().toISOString(),
    path: parsedUrl.pathname,
    requestId
  });
}

function authenticate(req, allowedRoles = null) {
  const authHeader = req.headers['authorization'];
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    throw new AppError(401, 'NAO_AUTENTICADO', 'Token de autenticacao JWT ausente ou malformado.');
  }
  const token = authHeader.slice(7).trim();
  let decoded;
  try {
    decoded = JwtProvider.verify(token);
  } catch (err) {
    throw new AppError(401, 'TOKEN_INVALIDO', `Falha na validacao do token JWT: ${err.message}`);
  }
  if (allowedRoles && !allowedRoles.includes(decoded.perfil)) {
    throw new AppError(
      403,
      'PERMISSAO_INSUFICIENTE',
      `O perfil '${decoded.perfil}' nao possui permissao para acessar este recurso. Perfis exigidos: ${allowedRoles.join(', ')}.`
    );
  }
  return decoded;
}

const server = http.createServer(async (req, res) => {
  const requestId = `req-${crypto.randomBytes(4).toString('hex')}`;
  const parsedUrl = parseRequestUrl(req);
  const pathname = parsedUrl.pathname.replace(/\/+$/, '') || '/';
  const method = req.method.toUpperCase();
  const ip = req.socket.remoteAddress || '127.0.0.1';

  if (method === 'OPTIONS') {
    res.writeHead(204, {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, PUT, PATCH, DELETE, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization'
    });
    return res.end();
  }

  try {
    // Health & Root
    if (method === 'GET' && (pathname === '/' || pathname === '/health')) {
      return sendJson(res, 200, {
        status: 'UP',
        service: 'raizes-do-nordeste-api',
        version: '1.0.0',
        docs: '/api-docs',
        openapi: '/openapi.json',
        timestamp: new Date().toISOString()
      });
    }

    // OpenAPI JSON & Swagger UI
    if (method === 'GET' && pathname === '/openapi.json') {
      return sendJson(res, 200, openapiSpec);
    }
    if (method === 'GET' && pathname === '/api-docs') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      return res.end(swaggerUi.paginaHtml());
    }
    if (method === 'GET' && pathname.startsWith('/api-docs/')) {
      return swaggerUi.servirAsset(pathname, res);
    }

    // 1. /auth/login
    if (method === 'POST' && pathname === '/auth/login') {
      const body = await parseBody(req);
      const result = AuthService.login({ ...body, ip });
      return sendJson(res, 200, result);
    }

    // 2. /usuarios (Cadastro) - cadastro aberto cria somente CLIENTE
    if (method === 'POST' && pathname === '/usuarios') {
      const body = await parseBody(req);
      const result = AuthService.cadastrarUsuario({ ...body, ip });
      return sendJson(res, 201, result);
    }

    // 2a. /usuarios/funcionarios (somente ADMIN)
    if (method === 'POST' && pathname === '/usuarios/funcionarios') {
      const admin = authenticate(req, ['ADMIN']);
      const body = await parseBody(req);
      const result = AuthService.cadastrarUsuario({ ...body, solicitante: admin, ip });
      return sendJson(res, 201, result);
    }

    // 2b. /usuarios/:id/anonimizar (LGPD)
    const matchAnon = pathname.match(/^\/usuarios\/(\d+)\/anonimizar$/);
    if (method === 'POST' && matchAnon) {
      const user = authenticate(req);
      const result = AuthService.anonimizarTitular({
        targetUserId: Number(matchAnon[1]),
        solicitante: user,
        ip
      });
      return sendJson(res, 200, result);
    }

    // 3. /unidades
    if (method === 'GET' && pathname === '/unidades') {
      const unidades = CatalogoEstoqueService.listarUnidades();
      return sendJson(res, 200, { data: unidades });
    }

    // 3b. /unidades/:id/cardapio
    const matchCardapio = pathname.match(/^\/unidades\/(\d+)\/cardapio$/);
    if (method === 'GET' && matchCardapio) {
      const result = CatalogoEstoqueService.consultarCardapioUnidade(Number(matchCardapio[1]), {
        apenasDisponiveis: parsedUrl.query.apenasDisponiveis === 'true'
      });
      return sendJson(res, 200, result);
    }

    // 4. /produtos
    if (method === 'GET' && pathname === '/produtos') {
      const result = CatalogoEstoqueService.listarProdutos(parsedUrl.query);
      return sendJson(res, 200, result);
    }

    // 5. /estoque/movimentacoes
    if (method === 'POST' && pathname === '/estoque/movimentacoes') {
      const user = authenticate(req, ['GERENTE', 'ADMIN']);
      const body = await parseBody(req);
      const result = CatalogoEstoqueService.movimentarEstoque({ ...body, usuario: user, ip });
      return sendJson(res, 200, result);
    }

    // 6. /pedidos (POST criar, GET listar com filtro ?canalPedido=)
    if (method === 'POST' && pathname === '/pedidos') {
      const user = authenticate(req, ['CLIENTE', 'ATENDENTE', 'GERENTE', 'ADMIN']);
      const body = await parseBody(req);
      const result = PedidoService.criarPedido(body, user, ip);
      return sendJson(res, 201, result);
    }

    if (method === 'GET' && pathname === '/pedidos') {
      const user = authenticate(req);
      const result = PedidoService.listarPedidos(parsedUrl.query, user);
      return sendJson(res, 200, result);
    }

    const matchPedidoId = pathname.match(/^\/pedidos\/(\d+)$/);
    if (method === 'GET' && matchPedidoId) {
      const user = authenticate(req);
      const result = PedidoService.obterPedidoPorId(Number(matchPedidoId[1]), user);
      return sendJson(res, 200, result);
    }

    const matchPedidoStatus = pathname.match(/^\/pedidos\/(\d+)\/status$/);
    if (method === 'PATCH' && matchPedidoStatus) {
      const user = authenticate(req, ['COZINHA', 'ATENDENTE', 'GERENTE', 'ADMIN']);
      const body = await parseBody(req);
      const result = PedidoService.atualizarStatusPedido(
        Number(matchPedidoStatus[1]),
        { novoStatus: body.status, motivo: body.motivo },
        user,
        ip
      );
      return sendJson(res, 200, result);
    }

    // 7. /pagamentos/mock
    if (method === 'POST' && pathname === '/pagamentos/mock') {
      const user = authenticate(req, ['CLIENTE', 'ATENDENTE', 'GERENTE', 'ADMIN']);
      const body = await parseBody(req);
      const result = PagamentoMockService.processarPagamentoMock(body, user, ip);
      return sendJson(res, 200, result);
    }

    // 8. /fidelidade/:clienteId
    const matchFidelidade = pathname.match(/^\/fidelidade\/(\d+)$/);
    if (method === 'GET' && matchFidelidade) {
      const user = authenticate(req);
      const result = PagamentoMockService.consultarSaldoFidelidade(Number(matchFidelidade[1]), user);
      return sendJson(res, 200, result);
    }

    // 9. /auditoria
    if (method === 'GET' && pathname === '/auditoria') {
      authenticate(req, ['GERENTE', 'ADMIN']);
      const result = AuditoriaService.listar(parsedUrl.query);
      return sendJson(res, 200, result);
    }

    throw new AppError(404, 'ROTA_NAO_ENCONTRADA', `O endpoint '${method} ${pathname}' nao existe nesta API.`);
  } catch (err) {
    return sendError(res, req, err, requestId);
  }
});

module.exports = server;
