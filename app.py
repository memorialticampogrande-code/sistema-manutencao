import sqlite3, os, uuid
from datetime import datetime
from flask import Flask, request, redirect, render_template_string, send_file

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ================= BANCO =================

def conectar():
    return sqlite3.connect("sistema.db")

def criar_tabelas():
    conn = conectar()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        senha TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS tecnicos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS ordens (
        id TEXT PRIMARY KEY,
        protocolo TEXT UNIQUE,
        descricao TEXT,
        setor TEXT,
        tecnico TEXT,
        status TEXT,
        servico TEXT,
        foto TEXT,
        data TEXT
    )
    """)

    conn.commit()
    conn.close()

# ================= PROTOCOLO =================

def gerar_protocolo():
    return "OS-" + datetime.now().strftime("%Y%m%d%H%M%S") + "-" + str(uuid.uuid4())[:4]

# ================= TEMPLATE =================

BASE = """
<!DOCTYPE html>
<html>
<head>
<title>Sistema de Manutenção</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">

<style>
body { background:#f4f6f9; }

.sidebar {
    height:100vh;
    background:#1f2937;
    color:white;
    padding:20px;
}

.sidebar a {
    display:block;
    color:white;
    text-decoration:none;
    margin:10px 0;
    padding:8px;
    border-radius:8px;
}

.sidebar a:hover {
    background:#0d6efd;
}

.card {
    border-radius:15px;
}
</style>

</head>

<body>

<div class="container-fluid">
<div class="row">

<!-- SIDEBAR -->
<div class="col-2 sidebar">

<div style="text-align:center; margin-bottom:20px;">
    <img src="/static/logo.png" width="120" style="border-radius:10px;">
    <h5 class="mt-2">Sistema</h5>
</div>

<a href="/">🏠 Home</a>
<a href="/nova">➕ Nova OS</a>
<a href="/ordens">📋 Ordens</a>
<a href="/dashboard">📊 Dashboard</a>
<a href="/usuarios">👤 Usuários</a>
<a href="/tecnicos">🛠 Técnicos</a>

</div>

<!-- CONTEÚDO -->
<div class="col-10 p-4">
{{conteudo|safe}}
</div>

</div>
</div>

</body>
</html>
"""

# ================= HOME =================

@app.route('/')
def home():
    conteudo = """
    <h2>Bem-vindo ao Sistema</h2>
    <p>Gerencie ordens de serviço, técnicos e usuários.</p>
    """
    return render_template_string(BASE, conteudo=conteudo)

# ================= USUÁRIOS =================

@app.route('/usuarios', methods=['GET','POST'])
def usuarios():
    conn = conectar()
    c = conn.cursor()

    if request.method == 'POST':
        c.execute("INSERT INTO usuarios VALUES (NULL,?,?)",
                  (request.form['user'], request.form['senha']))
        conn.commit()

    c.execute("SELECT * FROM usuarios")
    dados = c.fetchall()

    lista = "".join([f"<li>{u[1]}</li>" for u in dados])

    conteudo = f"""
    <h2>Usuários</h2>

    <form method='post' class='card p-3 mb-3'>
        <input class='form-control mb-2' name='user' placeholder='Usuário'>
        <input class='form-control mb-2' name='senha' placeholder='Senha'>
        <button class='btn btn-success'>Criar</button>
    </form>

    <ul>{lista}</ul>
    """

    return render_template_string(BASE, conteudo=conteudo)

# ================= TECNICOS =================

@app.route('/tecnicos', methods=['GET','POST'])
def tecnicos():
    conn = conectar()
    c = conn.cursor()

    if request.method == 'POST':
        c.execute("INSERT INTO tecnicos VALUES (NULL,?)",
                  (request.form['nome'],))
        conn.commit()

    c.execute("SELECT * FROM tecnicos")
    dados = c.fetchall()

    lista = "".join([f"<li>{t[1]}</li>" for t in dados])

    conteudo = f"""
    <h2>Técnicos</h2>

    <form method='post' class='card p-3 mb-3'>
        <input class='form-control mb-2' name='nome' placeholder='Nome do técnico'>
        <button class='btn btn-primary'>Adicionar</button>
    </form>

    <ul>{lista}</ul>
    """

    return render_template_string(BASE, conteudo=conteudo)

# ================= NOVA OS =================

@app.route('/nova', methods=['GET','POST'])
def nova():
    conn = conectar()
    c = conn.cursor()

    if request.method == 'POST':

        arquivo = request.files['foto']
        nome_arquivo = ""

        if arquivo:
            nome_arquivo = str(uuid.uuid4()) + ".jpg"
            arquivo.save(os.path.join(UPLOAD_FOLDER, nome_arquivo))

        c.execute("INSERT INTO ordens VALUES (?,?,?,?,?,?,?,?,?)", (
            str(uuid.uuid4()),
            gerar_protocolo(),
            request.form['descricao'],
            request.form['setor'],
            request.form['tecnico'],
            "Aberta",
            "",
            nome_arquivo,
            datetime.now().strftime("%Y-%m-%d")
        ))

        conn.commit()
        return redirect('/ordens')

    c.execute("SELECT nome FROM tecnicos")
    tecnicos = c.fetchall()
    op = "".join([f"<option>{t[0]}</option>" for t in tecnicos])

    conteudo = f"""
    <h2>Nova Ordem</h2>

    <form method='post' enctype='multipart/form-data' class='card p-4 shadow'>
        <input class='form-control mb-2' name='descricao' placeholder='Descrição'>
        <input class='form-control mb-2' name='setor' placeholder='Setor'>

        <select class='form-control mb-2' name='tecnico'>
            {op}
        </select>

        <input class='form-control mb-2' type='file' name='foto'>
        <button class='btn btn-primary'>Salvar</button>
    </form>
    """

    return render_template_string(BASE, conteudo=conteudo)

# ================= ORDENS =================

@app.route('/ordens')
def ordens():
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT * FROM ordens")
    dados = c.fetchall()

    html = "<h2>Ordens</h2>"

    for o in dados:
        img = f"<img src='/foto/{o[7]}' width='100'>" if o[7] else ""

        html += f"""
        <div class='card p-3 mb-3 shadow'>
        <b>{o[1]}</b><br>
        {o[2]}<br>
        Setor: {o[3]}<br>
        Técnico: {o[4]}<br>
        Status: {o[5]}<br>
        <b>Serviço:</b> {o[6]}<br>
        {img}
        </div>
        """

    return render_template_string(BASE, conteudo=html)

# ================= FOTO =================

@app.route('/foto/<nome>')
def foto(nome):
    return send_file(os.path.join(UPLOAD_FOLDER, nome))

# ================= DASHBOARD =================

@app.route('/dashboard')
def dashboard():
    conn = conectar()
    c = conn.cursor()

    c.execute("SELECT status, COUNT(*) FROM ordens GROUP BY status")
    dados = c.fetchall()

    labels = [d[0] for d in dados]
    valores = [d[1] for d in dados]

    conteudo = f"""
    <h2>Dashboard</h2>

    <div class="card p-4 shadow">
        <canvas id="grafico"></canvas>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

    <script>
    new Chart(document.getElementById('grafico'), {{
        type: 'bar',
        data: {{
            labels: {labels},
            datasets: [{{
                label: 'Ordens',
                data: {valores}
            }}]
        }}
    }});
    </script>
    """

    return render_template_string(BASE, conteudo=conteudo)

# ================= RUN =================

if __name__ == '__main__':
    criar_tabelas()
    app.run(debug=True)