"""
Checklist App — Backend Flask + SQLite
=======================================
Servidor web para gerenciar tarefas diárias/semanais/mensais.
Armazenamento em banco de dados SQLite (persistente em qualquer ambiente).

Como executar localmente:
    python app.py

Como hospedar no Render:
    Veja o arquivo DEPLOY.md
"""

from flask import Flask, request, jsonify, render_template
import sqlite3
import os
import uuid
from datetime import datetime, date, timedelta

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------

app = Flask(__name__)

# O banco de dados fica na mesma pasta do app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "checklist.db")

CATEGORIAS_VALIDAS = {"trabalho", "faculdade", "pessoal", "projetos"}
PRIORIDADES_VALIDAS = {"alta", "media", "baixa"}
STATUS_VALIDOS      = {"pendente", "andamento", "concluida"}


# ---------------------------------------------------------------------------
# Banco de dados — inicialização e helpers
# ---------------------------------------------------------------------------

def get_db():
    """Abre uma conexão com o banco e configura para retornar dicionários."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # permite acessar colunas por nome
    return conn


def init_db():
    """Cria a tabela de tarefas se ela ainda não existir."""
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tarefas (
                id          TEXT PRIMARY KEY,
                nome        TEXT NOT NULL,
                categoria   TEXT NOT NULL DEFAULT 'pessoal',
                prioridade  TEXT NOT NULL DEFAULT 'media',
                status      TEXT NOT NULL DEFAULT 'pendente',
                data        TEXT NOT NULL DEFAULT '',
                hora        TEXT NOT NULL DEFAULT '',
                criada_em   TEXT NOT NULL,
                atualizada_em TEXT NOT NULL DEFAULT ''
            )
        """)
        conn.commit()


def row_para_dict(row) -> dict:
    """Converte uma linha do SQLite em dicionário Python."""
    return dict(row)


# ---------------------------------------------------------------------------
# Validação
# ---------------------------------------------------------------------------

def validar_campos(dados: dict) -> tuple[bool, str]:
    if not dados.get("nome", "").strip():
        return False, "O campo 'nome' é obrigatório."
    if dados.get("categoria") and dados["categoria"] not in CATEGORIAS_VALIDAS:
        return False, f"Categoria inválida. Use: {', '.join(CATEGORIAS_VALIDAS)}"
    if dados.get("prioridade") and dados["prioridade"] not in PRIORIDADES_VALIDAS:
        return False, f"Prioridade inválida. Use: {', '.join(PRIORIDADES_VALIDAS)}"
    if dados.get("status") and dados["status"] not in STATUS_VALIDOS:
        return False, f"Status inválido. Use: {', '.join(STATUS_VALIDOS)}"
    if dados.get("data"):
        try:
            datetime.strptime(dados["data"], "%Y-%m-%d")
        except ValueError:
            return False, "Formato de data inválido. Use YYYY-MM-DD."
    if dados.get("hora"):
        try:
            datetime.strptime(dados["hora"], "%H:%M")
        except ValueError:
            return False, "Formato de hora inválido. Use HH:MM."
    return True, ""


# ---------------------------------------------------------------------------
# Rotas — Frontend
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Rotas — API REST
# ---------------------------------------------------------------------------

@app.route("/api/tarefas", methods=["GET"])
def listar_tarefas():
    """
    Lista tarefas com filtros opcionais via query string.

    GET /api/tarefas
    GET /api/tarefas?filtro=hoje
    GET /api/tarefas?filtro=semana
    GET /api/tarefas?filtro=pendentes
    GET /api/tarefas?filtro=concluidas
    GET /api/tarefas?categoria=trabalho
    GET /api/tarefas?prioridade=alta
    """
    filtro    = request.args.get("filtro", "").lower()
    categoria = request.args.get("categoria", "").lower()
    prioridade = request.args.get("prioridade", "").lower()

    hoje      = date.today().isoformat()
    fim_semana = (date.today() + timedelta(days=6 - date.today().weekday())).isoformat()

    query  = "SELECT * FROM tarefas WHERE 1=1"
    params = []

    if filtro == "hoje":
        query += " AND data = ?"
        params.append(hoje)
    elif filtro == "semana":
        query += " AND data >= ? AND data <= ?"
        params += [hoje, fim_semana]
    elif filtro == "pendentes":
        query += " AND status = 'pendente'"
    elif filtro == "concluidas":
        query += " AND status = 'concluida'"

    if categoria and categoria in CATEGORIAS_VALIDAS:
        query += " AND categoria = ?"
        params.append(categoria)

    if prioridade and prioridade in PRIORIDADES_VALIDAS:
        query += " AND prioridade = ?"
        params.append(prioridade)

    query += " ORDER BY CASE prioridade WHEN 'alta' THEN 1 WHEN 'media' THEN 2 ELSE 3 END, data"

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()

    tarefas = [row_para_dict(r) for r in rows]
    return jsonify({"tarefas": tarefas, "total": len(tarefas)})


@app.route("/api/tarefas", methods=["POST"])
def criar_tarefa():
    """
    Cria uma nova tarefa.

    Body JSON:
    {
        "nome": "Estudar Python",    (obrigatório)
        "categoria": "faculdade",    (opcional)
        "prioridade": "alta",        (opcional)
        "data": "2026-05-25",        (opcional)
        "hora": "09:00"              (opcional)
    }
    """
    dados = request.get_json(silent=True)
    if not dados:
        return jsonify({"erro": "JSON inválido ou ausente."}), 400

    valido, msg = validar_campos(dados)
    if not valido:
        return jsonify({"erro": msg}), 400

    nova = {
        "id":           str(uuid.uuid4()),
        "nome":         dados["nome"].strip(),
        "categoria":    dados.get("categoria", "pessoal"),
        "prioridade":   dados.get("prioridade", "media"),
        "status":       "pendente",
        "data":         dados.get("data", ""),
        "hora":         dados.get("hora", ""),
        "criada_em":    datetime.now().isoformat(timespec="seconds"),
        "atualizada_em": "",
    }

    with get_db() as conn:
        conn.execute("""
            INSERT INTO tarefas
                (id, nome, categoria, prioridade, status, data, hora, criada_em, atualizada_em)
            VALUES
                (:id, :nome, :categoria, :prioridade, :status, :data, :hora, :criada_em, :atualizada_em)
        """, nova)
        conn.commit()

    return jsonify({"mensagem": "Tarefa criada com sucesso.", "tarefa": nova}), 201


@app.route("/api/tarefas/<tarefa_id>", methods=["GET"])
def obter_tarefa(tarefa_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone()
    if not row:
        return jsonify({"erro": "Tarefa não encontrada."}), 404
    return jsonify(row_para_dict(row))


@app.route("/api/tarefas/<tarefa_id>", methods=["PUT"])
def atualizar_tarefa(tarefa_id: str):
    """
    Atualiza campos de uma tarefa existente (somente os campos enviados).

    Body JSON (todos opcionais):
    { "nome": "...", "categoria": "...", "prioridade": "...",
      "status": "...", "data": "...", "hora": "..." }
    """
    dados = request.get_json(silent=True)
    if not dados:
        return jsonify({"erro": "JSON inválido ou ausente."}), 400

    # Valida apenas os campos presentes
    validacao = {**dados, "nome": dados.get("nome", "placeholder")}
    valido, msg = validar_campos(validacao)
    if not valido and "obrigatório" not in msg:
        return jsonify({"erro": msg}), 400

    with get_db() as conn:
        row = conn.execute("SELECT * FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone()
        if not row:
            return jsonify({"erro": "Tarefa não encontrada."}), 404

        campos_editaveis = ["nome", "categoria", "prioridade", "status", "data", "hora"]
        sets   = []
        params = []
        for campo in campos_editaveis:
            if campo in dados:
                sets.append(f"{campo} = ?")
                valor = dados[campo].strip() if isinstance(dados[campo], str) else dados[campo]
                params.append(valor)

        sets.append("atualizada_em = ?")
        params.append(datetime.now().isoformat(timespec="seconds"))
        params.append(tarefa_id)

        conn.execute(f"UPDATE tarefas SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()

        tarefa = row_para_dict(conn.execute("SELECT * FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone())

    return jsonify({"mensagem": "Tarefa atualizada com sucesso.", "tarefa": tarefa})


@app.route("/api/tarefas/<tarefa_id>", methods=["DELETE"])
def deletar_tarefa(tarefa_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT id FROM tarefas WHERE id = ?", (tarefa_id,)).fetchone()
        if not row:
            return jsonify({"erro": "Tarefa não encontrada."}), 404
        conn.execute("DELETE FROM tarefas WHERE id = ?", (tarefa_id,))
        conn.commit()
    return jsonify({"mensagem": "Tarefa removida com sucesso."})


# ---------------------------------------------------------------------------
# Rota — Estatísticas
# ---------------------------------------------------------------------------

@app.route("/api/estatisticas", methods=["GET"])
def estatisticas():
    with get_db() as conn:
        total      = conn.execute("SELECT COUNT(*) FROM tarefas").fetchone()[0]
        concluidas = conn.execute("SELECT COUNT(*) FROM tarefas WHERE status = 'concluida'").fetchone()[0]
        pendentes  = conn.execute("SELECT COUNT(*) FROM tarefas WHERE status = 'pendente'").fetchone()[0]
        em_and     = conn.execute("SELECT COUNT(*) FROM tarefas WHERE status = 'andamento'").fetchone()[0]

        por_cat  = {c: 0 for c in CATEGORIAS_VALIDAS}
        por_prio = {p: 0 for p in PRIORIDADES_VALIDAS}

        for row in conn.execute("SELECT categoria, COUNT(*) as n FROM tarefas GROUP BY categoria"):
            if row["categoria"] in por_cat:
                por_cat[row["categoria"]] = row["n"]

        for row in conn.execute("SELECT prioridade, COUNT(*) as n FROM tarefas GROUP BY prioridade"):
            if row["prioridade"] in por_prio:
                por_prio[row["prioridade"]] = row["n"]

    percentual = round(concluidas / total * 100) if total > 0 else 0

    return jsonify({
        "total": total,
        "concluidas": concluidas,
        "pendentes": pendentes,
        "em_andamento": em_and,
        "percentual_conclusao": percentual,
        "por_categoria": por_cat,
        "por_prioridade": por_prio,
    })


# ---------------------------------------------------------------------------
# Inicialização
# ---------------------------------------------------------------------------

# Cria o banco de dados e a tabela ao iniciar (se ainda não existirem)
init_db()

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  Checklist App — Servidor iniciado!")
    print(f"  Banco de dados: {DB_PATH}")
    print("  Acesse: http://localhost:5000")
    print("  Para parar: Ctrl + C")
    print("=" * 50 + "\n")
    app.run(debug=True, port=5000)
