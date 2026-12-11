# -*- coding: utf-8 -*-
"""
Gera os diagramas do projeto em PNG usando Pillow (sem Graphviz/PlantUML).
Desenho simples de proposito: caixas, linhas retas e texto grande o bastante
para ficar legivel impresso em uma pagina A4.
Rodar com:  py gerar_diagramas.py
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

SAIDA = os.path.dirname(os.path.abspath(__file__))

FONTES = {
    'normal': r'C:\Windows\Fonts\arial.ttf',
    'negrito': r'C:\Windows\Fonts\arialbd.ttf',
    'italico': r'C:\Windows\Fonts\ariali.ttf',
}


def fonte(tipo, tamanho):
    caminho = FONTES.get(tipo, FONTES['normal'])
    try:
        return ImageFont.truetype(caminho, tamanho)
    except OSError:
        return ImageFont.truetype(FONTES['normal'], tamanho)


def nova_imagem(largura, altura):
    img = Image.new('RGB', (largura, altura), 'white')
    return img, ImageDraw.Draw(img)


def centrar_texto(d, x, y, texto, f, cor='black'):
    caixa = d.textbbox((0, 0), texto, font=f)
    d.text((x - (caixa[2] - caixa[0]) / 2, y), texto, font=f, fill=cor)


def seta(d, x1, y1, x2, y2, cor='black', largura=2, ponta=12):
    d.line((x1, y1, x2, y2), fill=cor, width=largura)
    angulo = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2, y2)
    p2 = (x2 - ponta * math.cos(angulo - 0.40), y2 - ponta * math.sin(angulo - 0.40))
    p3 = (x2 - ponta * math.cos(angulo + 0.40), y2 - ponta * math.sin(angulo + 0.40))
    d.polygon([p1, p2, p3], fill=cor)


def tracejada(d, x1, y1, x2, y2, cor='black'):
    passos = 14
    for i in range(passos):
        if i % 2:
            continue
        ax = x1 + (x2 - x1) * i / passos
        ay = y1 + (y2 - y1) * i / passos
        bx = x1 + (x2 - x1) * (i + 1) / passos
        by = y1 + (y2 - y1) * (i + 1) / passos
        d.line((ax, ay, bx, by), fill=cor, width=2)
    seta(d, x1, y1, x2, y2, cor)


def rota(d, pontos, cor='black', rotulo=None, rotulo_xy=None, f_rot=None, dash=False):
    for i in range(len(pontos) - 2):
        d.line((pontos[i][0], pontos[i][1], pontos[i + 1][0], pontos[i + 1][1]),
               fill=cor, width=2)
    a, b = pontos[-2], pontos[-1]
    if dash:
        tracejada(d, a[0], a[1], b[0], b[1], cor)
    else:
        seta(d, a[0], a[1], b[0], b[1], cor)
    if rotulo:
        x, y = rotulo_xy
        largura = d.textbbox((0, 0), rotulo, font=f_rot)[2]
        d.rectangle((x - 3, y - 3, x + largura + 3, y + 18), fill='white')
        d.text((x, y), rotulo, font=f_rot, fill='black')


def elipse(d, x, y, largura, altura, texto, f):
    d.ellipse((x, y, x + largura, y + altura), outline='black', fill='#e8eef7', width=2)
    palavras = texto.split(' ')
    linhas, atual = [], ''
    for p in palavras:
        teste = (atual + ' ' + p).strip()
        if d.textbbox((0, 0), teste, font=f)[2] > largura - 26 and atual:
            linhas.append(atual)
            atual = p
        else:
            atual = teste
    if atual:
        linhas.append(atual)
    altura_linha = 19
    inicio = y + altura / 2 - len(linhas) * altura_linha / 2
    for i, linha in enumerate(linhas):
        centrar_texto(d, x + largura / 2, inicio + i * altura_linha, linha, f)


def boneco(d, x, y, nome, f):
    d.ellipse((x - 13, y, x + 13, y + 26), outline='black', width=2)
    d.line((x, y + 26, x, y + 62), fill='black', width=2)
    d.line((x - 24, y + 39, x + 24, y + 39), fill='black', width=2)
    d.line((x, y + 62, x - 19, y + 92), fill='black', width=2)
    d.line((x, y + 62, x + 19, y + 92), fill='black', width=2)
    centrar_texto(d, x, y + 98, nome, f)


def caixa_entidade(d, x, y, largura, titulo, colunas, f_titulo, f_corpo):
    topo = 32
    linha = 21
    altura = topo + len(colunas) * linha + 10
    d.rectangle((x, y, x + largura, y + altura), outline='black', fill='white', width=2)
    d.rectangle((x, y, x + largura, y + topo), outline='black', fill='#d9e2f3', width=2)
    centrar_texto(d, x + largura / 2, y + 7, titulo, f_titulo)
    for i, coluna in enumerate(colunas):
        f_linha = f_corpo
        if d.textbbox((0, 0), coluna, font=f_corpo)[2] > largura - 16:
            f_linha = fonte('normal', 12)
        d.text((x + 8, y + topo + 4 + i * linha), coluna, font=f_linha, fill='black')
    return y + altura


def caixa_classe(d, x, y, largura, nome, atributos, metodos, f_titulo, f_corpo):
    linha = 20
    altura = 30 + len(atributos) * linha + 10 + len(metodos) * linha + 8
    d.rectangle((x, y, x + largura, y + altura), outline='black', fill='#fdfdfd', width=2)
    d.rectangle((x, y, x + largura, y + 30), outline='black', fill='#d9e2f3', width=2)
    centrar_texto(d, x + largura / 2, y + 7, nome, f_titulo)
    yy = y + 36
    for a in atributos:
        d.text((x + 8, yy), a, font=f_corpo, fill='black')
        yy += linha
    yy += 6
    d.line((x, yy - 3, x + largura, yy - 3), fill='black', width=1)
    for m in metodos:
        d.text((x + 8, yy), m, font=f_corpo, fill='black')
        yy += linha
    return y + altura


# --------------------------------------------------------------------------
# 1. Casos de uso
# --------------------------------------------------------------------------
def casos_de_uso():
    img, d = nova_imagem(1150, 920)
    f = fonte('normal', 15)
    f_titulo = fonte('negrito', 21)
    f_ator = fonte('negrito', 15)

    centrar_texto(d, 575, 18, 'Casos de uso - API Raizes do Nordeste', f_titulo)
    d.rectangle((250, 62, 910, 862), outline='black', width=2)
    centrar_texto(d, 580, 74, 'Sistema Back-End (API REST)', fonte('italico', 15))

    esquerdos = [
        ('Autenticar usuario', 108),
        ('Consultar unidades e cardapio', 238),
        ('Criar pedido (canalPedido)', 368),
        ('Consultar pedido e status', 498),
        ('Processar pagamento (mock)', 628),
        ('Consultar fidelidade', 758),
    ]
    direitos = [
        ('Movimentar estoque da unidade', 108),
        ('Consultar auditoria', 238),
        ('Anonimizar dados (LGPD)', 368),
        ('Cadastrar funcionario', 498),
        ('Atualizar status do pedido', 628),
    ]
    for texto, y in esquerdos:
        elipse(d, 278, y, 292, 74, texto, f)
    for texto, y in direitos:
        elipse(d, 588, y, 292, 74, texto, f)

    boneco(d, 118, 330, 'Cliente', f_ator)
    boneco(d, 118, 500, 'Atendente', f_ator)
    boneco(d, 118, 660, 'Gateway Mock', f_ator)
    boneco(d, 1040, 140, 'Gerente', f_ator)
    boneco(d, 1040, 400, 'Admin', f_ator)
    boneco(d, 1040, 660, 'Cozinha', f_ator)

    # Cliente dispara os casos da coluna esquerda
    for _, y in esquerdos:
        seta(d, 158, 420, 278, y + 37)
    # Atendente registra o pedido no balcao e consulta o status
    seta(d, 158, 545, 278, 405)
    seta(d, 158, 545, 278, 535)
    # Gateway externo participa apenas do pagamento
    seta(d, 158, 700, 278, 665)
    # Atores internos da coluna direita
    seta(d, 1000, 205, 880, 145)
    seta(d, 1000, 215, 880, 275)
    seta(d, 1000, 465, 880, 405)
    seta(d, 1000, 475, 880, 535)
    seta(d, 1000, 725, 880, 665)

    d.text((262, 835), 'O token JWT emitido no login e reaproveitado nos demais casos.',
           font=fonte('italico', 13), fill='black')

    img.save(os.path.join(SAIDA, 'casos_de_uso.png'))
    return 'casos_de_uso.png'


# --------------------------------------------------------------------------
# 2. DER
# --------------------------------------------------------------------------
def der():
    img, d = nova_imagem(980, 1170)
    f_t = fonte('negrito', 16)
    f_c = fonte('normal', 14)
    f_rot = fonte('normal', 13)
    centrar_texto(d, 490, 16, 'DER - banco relacional (SQLite)', fonte('negrito', 21))

    caixas = {}

    def desenhar(nome, x, y, colunas, largura=280):
        fim = caixa_entidade(d, x, y, largura, nome, colunas, f_t, f_c)
        caixas[nome] = (x, y, largura, fim)

    desenhar('unidades', 30, 70, ['PK id', 'nome', 'cidade', 'estado', 'tipo_cozinha', 'ativa'])
    desenhar('estoques', 30, 274, ['PK id', 'FK unidade_id', 'FK produto_id', 'quantidade_disponivel',
                                   'estoque_minimo', 'preco_regional', 'UK(unidade, produto)'])
    desenhar('movimentacoes_estoque', 30, 499, ['PK id', 'FK estoque_id', 'tipo (ENTRADA/SAIDA',
                                                '      RESERVA/ESTORNO)', 'quantidade', 'motivo',
                                                'FK usuario_id', 'created_at'])
    desenhar('produtos', 30, 747, ['PK id', 'sku (UK)', 'nome', 'categoria', 'preco_base',
                                   'sazonal_junino', 'exige_cozinha_completa'])

    desenhar('usuarios', 350, 70, ['PK id', 'nome', 'email (UK)', 'cpf_hash', 'telefone',
                                   'senha_hash', 'perfil', 'consentimento_lgpd', 'anonimizado'])
    desenhar('pedidos', 350, 337, ['PK id', 'codigo_pedido (UK)', 'FK cliente_id', 'FK unidade_id',
                                   'canal_pedido', 'status', 'subtotal', 'desconto', 'total',
                                   'forma_pagamento', 'pontos_resgatados'])
    desenhar('itens_pedido', 350, 646, ['PK id', 'FK pedido_id', 'FK produto_id', 'nome_produto',
                                        'quantidade', 'preco_unitario', 'subtotal'])
    desenhar('logs_auditoria', 350, 871, ['PK id', 'FK usuario_id', 'acao', 'recurso',
                                          'recurso_id', 'detalhes (JSON)', 'ip_origem', 'created_at'])

    desenhar('pagamentos', 690, 70, ['PK id', 'FK pedido_id', 'transacao_externa_id (UK)', 'metodo',
                                     'valor', 'status', 'mensagem_retorno', 'payload_resposta'], 270)
    desenhar('fidelidade_contas', 690, 316, ['PK id', 'FK cliente_id (UK)', 'saldo_pontos',
                                             'categoria_cliente'], 270)
    desenhar('fidelidade_historico', 690, 478, ['PK id', 'FK conta_id', 'FK pedido_id',
                                                'tipo (ACUMULO/RESGATE', '      /ESTORNO)',
                                                'pontos', 'descricao'], 270)

    # unidades 1:N estoques / estoques 1:N movimentacoes
    rota(d, [(170, 236), (170, 274)], rotulo='1:N', rotulo_xy=(178, 245), f_rot=f_rot)
    rota(d, [(170, 461), (170, 499)], rotulo='1:N', rotulo_xy=(178, 470), f_rot=f_rot)
    # produtos 1:N estoques (pela margem esquerda)
    rota(d, [(30, 843), (12, 843), (12, 380), (30, 380)], rotulo='1:N', rotulo_xy=(4, 600), f_rot=f_rot)
    # usuarios 1:N pedidos / pedidos 1:N itens
    rota(d, [(490, 299), (490, 337)], rotulo='1:N', rotulo_xy=(498, 305), f_rot=f_rot)
    rota(d, [(490, 608), (490, 646)], rotulo='1:N', rotulo_xy=(498, 612), f_rot=f_rot)
    # usuarios 1:N logs (contorna a coluna do meio pela esquerda)
    rota(d, [(350, 200), (322, 200), (322, 950), (350, 950)], rotulo='1:N', rotulo_xy=(300, 540), f_rot=f_rot)
    # pedidos 1:N pagamentos
    rota(d, [(630, 400), (646, 400), (646, 180), (690, 180)],
         rotulo='1:N', rotulo_xy=(648, 330), f_rot=f_rot)
    # usuarios 1:1 fidelidade_contas
    rota(d, [(630, 240), (662, 240), (662, 380), (690, 380)],
         rotulo='1:1', rotulo_xy=(632, 214), f_rot=f_rot)
    # contas 1:N historico
    rota(d, [(700, 440), (700, 478)], rotulo='1:N', rotulo_xy=(708, 446), f_rot=f_rot)
    # pedidos 1:N historico
    rota(d, [(630, 560), (770, 560), (770, 478)],
         rotulo='1:N', rotulo_xy=(646, 566), f_rot=f_rot)
    # itens_pedido N:1 produtos
    rota(d, [(350, 760), (322, 760), (322, 900), (310, 900)],
         rotulo='N:1', rotulo_xy=(330, 920), f_rot=f_rot)

    d.text((30, 1100), 'PK = chave primaria, FK = chave estrangeira, UK = restricao de unicidade.',
           font=fonte('italico', 13), fill='black')
    d.text((30, 1122), 'FK usuario_id de movimentacoes_estoque tambem aponta para usuarios(id).',
           font=fonte('italico', 13), fill='black')

    img.save(os.path.join(SAIDA, 'der_banco_dados.png'))
    return 'der_banco_dados.png'


# --------------------------------------------------------------------------
# 3. Diagrama de classes
# --------------------------------------------------------------------------
def classes():
    img, d = nova_imagem(1000, 900)
    f_t = fonte('negrito', 15)
    f_c = fonte('normal', 13)
    centrar_texto(d, 500, 14, 'Diagrama de classes - dominio, servicos e infraestrutura', fonte('negrito', 20))

    caixas = {}

    def desenhar(nome, x, y, largura, atributos, metodos):
        fim = caixa_classe(d, x, y, largura, nome, atributos, metodos, f_t, f_c)
        caixas[nome] = (x, y, largura, fim)

    desenhar('Pedido', 20, 62, 300,
             ['- unidadeId: int', '- clienteId: int', '- canalPedido: CanalPedido',
              '- itens: ItemPedido[]', '- formaPagamento: string', '- cupomPromocional: string',
              '- pontosResgatados: int', '- status: StatusPedido'],
             ['+ validarContrato()'])

    desenhar('ItemPedido', 20, 322, 300,
             ['- produtoId: int', '- nomeProduto: string', '- quantidade: int',
              '- precoUnitario: float', '- subtotal: float'],
             ['+ calcularSubtotal()'])

    desenhar('<<enum>> StatusPedido', 20, 522, 300,
             ['AGUARDANDO_PAGAMENTO', 'PAGAMENTO_RECUSADO', 'EM_PREPARO',
              'PRONTO', 'ENTREGUE', 'CANCELADO'],
             ['+ canTransition(atual, novo)'])

    desenhar('<<enum>> CanalPedido', 20, 742, 300,
             ['APP / TOTEM / BALCAO', 'PICKUP / WEB'],
             ['+ isValid(valor)'])

    desenhar('AuthService', 360, 62, 300,
             ['{static}'],
             ['+ login(email, senha, ip)', '+ cadastrarUsuario(dados)',
              '+ anonimizarTitular(id)'])

    desenhar('PedidoService', 360, 222, 300,
             ['{static}'],
             ['+ criarPedido(payload, usuario)', '+ listarPedidos(filtros)',
              '+ obterPedidoPorId(id)', '+ atualizarStatusPedido(id)',
              '+ estornarPontosDoPedido(id)'])

    desenhar('CatalogoEstoqueService', 360, 462, 300,
             ['{static}'],
             ['+ listarUnidades()', '+ consultarCardapioUnidade(id)',
              '+ listarProdutos(filtros)', '+ movimentarEstoque(dados)'])

    desenhar('PagamentoMockService', 360, 662, 300,
             ['{static}'],
             ['+ processarPagamentoMock(dados)', '+ consultarSaldoFidelidade(id)'])

    desenhar('AuditoriaService', 700, 62, 280,
             ['{static}'],
             ['+ registrar(dados)', '+ listar(filtros)'])

    desenhar('SqliteConnection', 700, 202, 280,
             ['- DB_PATH: string'],
             ['+ execScript(sql)', '+ run(sql, params)', '+ get(sql, params)',
              '+ all(sql, params)', '+ transaction(callback)'])

    desenhar('PasswordHasher', 700, 422, 280,
             ['{static}'],
             ['+ hash(senha)', '+ verify(senha, hash)', '+ hashCpf(cpf)'])

    desenhar('JwtProvider', 700, 562, 280,
             ['{static} secret: string'],
             ['+ sign(payload)', '+ verify(token)'])

    desenhar('AppError extends Error', 700, 682, 280,
             ['+ statusCode: int', '+ errorCode: string', '+ details: array'],
             ['+ constructor(...)'])

    def topo(n): return caixas[n][1]
    def base(n): return caixas[n][3]
    def esq(n, dy=40): return (caixas[n][0], caixas[n][1] + dy)
    def dir_(n, dy=40): return (caixas[n][0] + caixas[n][2], caixas[n][1] + dy)

    # Pedido 1..* ItemPedido
    rota(d, [(170, base('Pedido')), (170, topo('ItemPedido'))],
         rotulo='1 .. 1..*', rotulo_xy=(180, 300), f_rot=f_c)
    # Pedido depende dos enums
    rota(d, [(20, 100), (6, 100), (6, 560), (20, 560)], dash=True)
    rota(d, [(20, 130), (14, 130), (14, 780), (20, 780)], dash=True)
    # PedidoService usa Pedido
    rota(d, [(360, 262), (320, 220)], rotulo='valida', rotulo_xy=(322, 232), f_rot=f_c)
    # servicos -> persistencia
    rota(d, [(660, 110), (700, 240)], rotulo='persiste', rotulo_xy=(664, 200), f_rot=f_c)
    rota(d, [(660, 282), (700, 282)])
    rota(d, [(660, 722), (680, 722), (680, 330), (700, 330)], rotulo='persiste',
         rotulo_xy=(684, 700), f_rot=f_c)
    # PedidoService grava auditoria
    rota(d, [(510, 222), (510, 190), (840, 190), (840, base('AuditoriaService'))],
         rotulo='registra', rotulo_xy=(560, 192), f_rot=f_c)

    d.text((20, 858), 'Seta cheia = associacao. Seta tracejada = dependencia de uso.',
           font=fonte('italico', 13), fill='black')

    img.save(os.path.join(SAIDA, 'diagrama_classes.png'))
    return 'diagrama_classes.png'


# --------------------------------------------------------------------------
# 4. Sequencia
# --------------------------------------------------------------------------
def sequencia():
    img, d = nova_imagem(1120, 960)
    f = fonte('normal', 15)
    f_t = fonte('negrito', 15)
    centrar_texto(d, 560, 14, 'Sequencia - criar pedido e processar pagamento mock', fonte('negrito', 20))

    atores = [('Cliente', 90), ('API (app.js)', 280), ('PedidoService', 470),
              ('SQLite', 655), ('PagamentoMock', 840), ('Gateway Mock', 1020)]
    for nome, x in atores:
        d.rectangle((x - 80, 58, x + 80, 98), outline='black', width=2, fill='#d9e2f3')
        centrar_texto(d, x, 66, nome, f_t)
        d.line((x, 98, x, 920), fill='black', width=1)

    mensagens = [
        (0, 1, 130, 'POST /pedidos (JWT, canalPedido, itens)'),
        (1, 2, 176, 'criarPedido(payload, usuario, ip)'),
        (2, 3, 222, 'BEGIN TRANSACTION'),
        (3, 2, 268, 'UPDATE estoques ... WHERE saldo >= qtd'),
        (2, 3, 314, 'INSERT pedidos / itens_pedido / movimentacoes'),
        (2, 3, 360, 'INSERT logs_auditoria'),
        (2, 3, 406, 'COMMIT'),
        (2, 1, 452, '201 Created (AGUARDANDO_PAGAMENTO)'),
        (1, 0, 498, 'pedidoId + total'),
        (0, 1, 544, 'POST /pagamentos/mock'),
        (1, 4, 590, 'processarPagamentoMock(pedidoId)'),
        (4, 5, 636, 'cobranca externa (simulada)'),
        (5, 4, 682, 'APROVADO ou RECUSADO'),
        (4, 3, 728, 'INSERT pagamentos + UPDATE pedidos + pontos'),
        (4, 1, 774, 'statusPedidoAtualizado'),
        (1, 0, 820, '200 OK (EM_PREPARO ou PAGAMENTO_RECUSADO)'),
    ]

    for de, para, y, texto in mensagens:
        x1, x2 = atores[de][1], atores[para][1]
        seta(d, x1, y, x2, y)
        centro = (x1 + x2) / 2
        largura = d.textbbox((0, 0), texto, font=f)[2]
        d.rectangle((centro - largura / 2 - 5, y - 22, centro + largura / 2 + 5, y - 3), fill='white')
        centrar_texto(d, centro, y - 21, texto, f)

    img.save(os.path.join(SAIDA, 'sequencia_fluxo_critico.png'))
    return 'sequencia_fluxo_critico.png'


# --------------------------------------------------------------------------
# 5. Camadas
# --------------------------------------------------------------------------
def camadas():
    img, d = nova_imagem(1000, 700)
    f = fonte('normal', 15)
    f_t = fonte('negrito', 17)
    centrar_texto(d, 500, 14, 'Arquitetura em camadas', fonte('negrito', 21))

    camadas_info = [
        ('API (src/app.js, src/api)', 'rotas HTTP, autenticacao JWT, RBAC, serializacao JSON', '#fce4d6'),
        ('Application (src/application)', 'casos de uso: Auth, CatalogoEstoque, Pedido, Pagamento, Auditoria', '#fff2cc'),
        ('Domain (src/domain)', 'entidade Pedido, enums e AppError - nao conhece framework', '#e2efda'),
        ('Infrastructure (src/infrastructure)', 'SQLite (better-sqlite3), hash scrypt, JWT HS256', '#deebf7'),
    ]

    y = 66
    for titulo, descricao, cor in camadas_info:
        d.rectangle((90, y, 910, y + 112), outline='black', width=2, fill=cor)
        centrar_texto(d, 500, y + 18, titulo, f_t)
        centrar_texto(d, 500, y + 60, descricao, f)
        y += 112

    d.text((90, 545), 'As dependencias apontam sempre para dentro: a API chama Application,', font=f, fill='black')
    d.text((90, 572), 'que chama Domain; Infrastructure implementa os detalhes que o Domain declara.', font=f, fill='black')
    d.text((90, 612), 'Banco: SQLite em arquivo. Transporte: modulo http nativo, sem framework web.', font=f, fill='black')
    d.text((90, 639), 'Testes: node tests/run_tests.js, 14 cenarios (T01 a T14).', font=f, fill='black')

    img.save(os.path.join(SAIDA, 'arquitetura_camadas.png'))
    return 'arquitetura_camadas.png'


if __name__ == '__main__':
    gerados = [casos_de_uso(), der(), classes(), sequencia(), camadas()]
    print('Gerados:', ', '.join(gerados))
