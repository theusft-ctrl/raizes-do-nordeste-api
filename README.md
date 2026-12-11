# Raízes do Nordeste — API REST (Back-End)

Projeto Multidisciplinar 2026 — Trilha Back-End — UNINTER
Aluno: Matheus Vargas de Freitas — RU 5057317 — Polo Canoas

API que atende os canais de venda da rede (APP, TOTEM, BALCÃO, PICK-UP e WEB),
controla cardápio e estoque por unidade, registra pedidos, simula a cobrança em
um gateway externo (mock), credita pontos de fidelidade para quem autorizou o uso
dos dados e grava trilha de auditoria das operações sensíveis.

O fluxo que eu fechei de ponta a ponta (Fluxo A do roteiro) é:

```
POST /pedidos  ->  reserva de estoque  ->  POST /pagamentos/mock  ->  PATCH /pedidos/{id}/status
AGUARDANDO_PAGAMENTO -> EM_PREPARO -> PRONTO -> ENTREGUE (ou CANCELADO, com estorno de estoque e pontos)
```

Repositório: https://github.com/theusft-ctrl/raizes-do-nordeste-api

---

## 1. O que tem aqui dentro

```
raizes-do-nordeste-api/
├── database/
│   ├── schema.sql        DDL com PK, FK, UNIQUE e CHECK
│   ├── migrate.js        cria/atualiza as tabelas
│   └── seed.js           carga inicial (unidades, usuários, cardápio, estoque)
├── docs/
│   ├── openapi.json      contrato OpenAPI 3.0.3 exportado
│   └── diagramas/        casos de uso, DER, classes, sequência e camadas (PNG + fonte)
├── postman/
│   └── Raizes_do_Nordeste.postman_collection.json
├── src/
│   ├── domain/           entidade Pedido, enums e AppError
│   ├── application/      serviços de caso de uso
│   ├── infrastructure/   conexão SQLite, hash e JWT
│   ├── api/              rotas, middlewares e especificação OpenAPI
│   ├── app.js            servidor HTTP e tratamento de erro
│   └── server.js         ponto de entrada
└── tests/
    ├── run_tests.js      suíte com 14 cenários (T01 a T14)
    └── evidencia_execucao_testes.json
```

As camadas seguem a separação pedida no roteiro: o domínio não conhece HTTP nem
banco, os serviços orquestram repositório e transação, e a camada de API só
traduz requisição em chamada de caso de uso.

## 2. Requisitos

- Node.js 20 ou superior (o better-sqlite3 usa prebuilds a partir do 20; testei no 26)
- npm
- Nada de servidor de banco: o SQLite é um arquivo dentro de `database/`

Não é preciso ter Python instalado. A versão anterior do projeto usava um
script Python para falar com o SQLite; troquei pelo `better-sqlite3`, que é uma
dependência normal do npm e deixa o projeto rodando com `npm install`.

## 3. Como rodar

```bash
git clone https://github.com/theusft-ctrl/raizes-do-nordeste-api.git
cd raizes-do-nordeste-api
npm install
cp .env.example .env      # no Windows: copy .env.example .env
npm run setup             # migrations + seed
npm start
```

Endereços:

- API: http://localhost:3000
- Swagger UI: http://localhost:3000/api-docs
- Contrato JSON: http://localhost:3000/openapi.json

Observação: se você já tinha rodado o projeto antes e o banco antigo continuar
em `database/raizes_nordeste.sqlite`, apague o arquivo e rode `npm run setup` de
novo. O schema mudou (a tabela de histórico de fidelidade ganhou o tipo ESTORNO)
e o `CREATE TABLE IF NOT EXISTS` não altera tabela que já existe.

## 4. Testes

```bash
npm test
```

A suíte sobe o servidor numa porta de teste, recria o banco pelo seed e executa
os 14 cenários. O resultado também é gravado em
`tests/evidencia_execucao_testes.json`.

| Tipo | Cenários |
| :--- | :--- |
| Positivos | T01, T06, T07, T10, T11, T12, T14 |
| Negativos | T02 (401), T03 (403), T04 (422), T05 (422), T08 (404), T09 (409), T13 (403) |

## 5. Usuários criados pelo seed

| Perfil | E-mail | Senha |
| :--- | :--- | :--- |
| ADMIN | francisca.admin@raizesdonordeste.com.br | Admin@123 |
| GERENTE | carlos.gerente@raizesdonordeste.com.br | Gerente@123 |
| CLIENTE | maria.cliente@exemplo.com | Cliente@123 |
| COZINHA | severino.cozinha@raizesdonordeste.com.br | Cozinha@123 |

## 6. Endpoints

| Método | Rota | Quem acessa |
| :--- | :--- | :--- |
| POST | /auth/login | público |
| POST | /usuarios | público (sempre cria CLIENTE) |
| POST | /usuarios/funcionarios | ADMIN |
| POST | /usuarios/{id}/anonimizar | titular ou ADMIN |
| GET | /unidades | público |
| GET | /unidades/{id}/cardapio | público |
| GET | /produtos | público |
| POST | /estoque/movimentacoes | GERENTE, ADMIN |
| POST | /pedidos | CLIENTE, ATENDENTE, GERENTE, ADMIN |
| GET | /pedidos | todos os perfis (CLIENTE vê só os próprios) |
| GET | /pedidos/{id} | todos os perfis |
| PATCH | /pedidos/{id}/status | COZINHA, ATENDENTE, GERENTE, ADMIN |
| POST | /pagamentos/mock | CLIENTE, ATENDENTE, GERENTE, ADMIN |
| GET | /fidelidade/{clienteId} | titular, GERENTE, ADMIN |
| GET | /auditoria | GERENTE, ADMIN |

As listagens `GET /produtos`, `GET /pedidos` e `GET /auditoria` aceitam `page` e `limit`
(padrao 10, 10 e 20) e devolvem `page`, `limit`, `total` e `data`. `GET /pedidos` tambem
aceita os filtros `canalPedido`, `status` e `unidadeId`.

Todas as respostas de erro usam o mesmo formato:

```json
{
  "error": "ESTOQUE_INSUFICIENTE",
  "message": "Nao ha quantidade suficiente para um ou mais itens.",
  "details": [{ "field": "itens[0].quantidade", "issue": "Disponivel: 3" }],
  "timestamp": "2026-11-09T12:00:00.000Z",
  "path": "/pedidos",
  "requestId": "req-1a2b3c4d"
}
```

## 7. Coleção Postman

Importe `postman/Raizes_do_Nordeste.postman_collection.json` e rode primeiro
`T01 - Login (Cliente)` e `T01b - Login (Gerente)`: o script de pós-requisição
guarda os tokens nas variáveis `tokenCliente` e `tokenGerente`, que as outras
requisições usam.

## 8. Decisões que vale explicar na apresentação

- **Estoque**: a baixa é feita com `UPDATE ... WHERE quantidade_disponivel >= ?`
  dentro de uma transação. Se dois pedidos disputarem a última unidade, um
  recebe 201 e o outro 409, sem saldo negativo.
- **Pagamento**: o mock devolve aprovado ou recusado e grava o payload da
  transação. Recusa não cancela o pedido, só muda para `PAGAMENTO_RECUSADO`,
  porque o cliente pode tentar outro meio de pagamento.
- **Fidelidade**: só acumula quem marcou consentimento. O cancelamento de um
  pedido já pago devolve os pontos resgatados e retira os pontos ganhos.
- **LGPD**: CPF vai para o banco como hash SHA-256 com salt, senha com scrypt,
  e existe endpoint de anonimização que preserva os pedidos (obrigação fiscal).
- **Segurança**: cadastro aberto não aceita perfil interno. Funcionário só entra
  por `/usuarios/funcionarios`, com token de ADMIN.
