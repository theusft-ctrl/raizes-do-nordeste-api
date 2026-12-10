const path = require('path');
const fs = require('fs');
const Database = require('better-sqlite3');

const DB_PATH = process.env.DB_PATH
  ? path.resolve(process.cwd(), process.env.DB_PATH)
  : path.resolve(__dirname, '../../../database/raizes_nordeste.sqlite');

let conexao = null;

function abrirConexao() {
  if (conexao) return conexao;

  const diretorio = path.dirname(DB_PATH);
  if (!fs.existsSync(diretorio)) {
    fs.mkdirSync(diretorio, { recursive: true });
  }

  conexao = new Database(DB_PATH);
  conexao.pragma('foreign_keys = ON');
  conexao.pragma('busy_timeout = 5000');
  conexao.pragma('journal_mode = WAL');
  return conexao;
}

// O driver nao aceita undefined: troca por null antes de enviar os parametros
function normalizarParametros(params) {
  const lista = Array.isArray(params) ? params : [params];
  return lista.map(valor => (valor === undefined ? null : valor));
}

class SqliteConnection {
  static execScript(sql) {
    abrirConexao().exec(sql);
    return { ok: true };
  }

  static run(sql, params = []) {
    const info = abrirConexao().prepare(sql).run(...normalizarParametros(params));
    return {
      ok: true,
      lastID: Number(info.lastInsertRowid),
      changes: info.changes
    };
  }

  static get(sql, params = []) {
    return abrirConexao().prepare(sql).get(...normalizarParametros(params)) || null;
  }

  static all(sql, params = []) {
    return abrirConexao().prepare(sql).all(...normalizarParametros(params));
  }

  // Executa o callback dentro de uma transacao. Se qualquer excecao subir,
  // tudo o que foi gravado (estoque, pontos, pedido, auditoria) e desfeito.
  static transaction(callback) {
    return abrirConexao().transaction(callback)();
  }

  static close() {
    if (conexao) {
      conexao.close();
      conexao = null;
    }
  }

  static getDbPath() {
    return DB_PATH;
  }
}

module.exports = SqliteConnection;
