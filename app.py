# ==============================
# Importamos las librerías necesarias
# ==============================
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename
import os
import sqlite3

# ==============================
# Configuración principal
# ==============================

# Inicializamos la aplicación Flask
app = Flask(__name__)

# Carpeta donde se guardarán las fotos de las motos
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Nombre del archivo de la base de datos SQLite
DATABASE = "motos.db"


# ==============================
# Funciones de ayuda para la base de datos
# ==============================

# Conectar a la base de datos SQLite
def get_db_connection():
    conn = sqlite3.connect(DATABASE)          # Conexión a SQLite
    conn.row_factory = sqlite3.Row            # Permite acceder a las columnas por nombre
    return conn

# Crear tablas si no existen
def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # Crear tabla de motos
    cur.execute("""
        CREATE TABLE IF NOT EXISTS motos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            marca TEXT NOT NULL,
            modelo TEXT NOT NULL,
            precio_compra REAL,
            precio_venta REAL,
            vendedor TEXT,
            vendedor_cel TEXT,
            comprador TEXT,
            comprador_cel TEXT,
            foto TEXT
        )
    """)

    # Crear tabla de gastos
    cur.execute("""
        CREATE TABLE IF NOT EXISTS gastos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            moto_id INTEGER NOT NULL,
            descripcion TEXT NOT NULL,
            monto REAL NOT NULL,
            FOREIGN KEY(moto_id) REFERENCES motos(id)
        )
    """)

    conn.commit()
    conn.close()


# ==============================
# Rutas de la aplicación
# ==============================

# Ruta principal: lista de motos
@app.route("/")
def index():
    conn = get_db_connection()
    motos = conn.execute("SELECT * FROM motos").fetchall()
    conn.close()
    return render_template("index.html", motos=motos)


# Ruta para agregar una moto
@app.route("/add_moto", methods=["GET", "POST"])
def add_moto():
    if request.method == "POST":
        # Capturamos los datos del formulario
        marca = request.form["marca"]
        modelo = request.form["modelo"]
        anio = request.form["anio"]
        precio_compra = request.form["precio_compra"]
        precio_venta = request.form["precio_venta"]
        vendedor = request.form["vendedor"]
        vendedor_cel = request.form["vendedor_cel"]
        comprador = request.form["comprador"]
        comprador_cel = request.form["comprador_cel"]

        # Procesamos la foto si existe
        foto = request.files["foto"]
        filename = ""
        if foto and foto.filename != "":
            filename = secure_filename(foto.filename)
            foto_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            foto.save(foto_path)

        # Guardamos la moto en la base de datos
        conn = get_db_connection()
        conn.execute("""
            INSERT INTO motos (marca, modelo, anio, precio_compra, precio_venta, vendedor, vendedor_cel, comprador, comprador_cel, foto)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (marca, modelo, anio, precio_compra, precio_venta, vendedor, vendedor_cel, comprador, comprador_cel, filename))
        conn.commit()
        conn.close()

        return redirect(url_for("index"))

    return render_template("add_moto.html")


# Ruta para ver el detalle de una moto
@app.route("/moto/<int:moto_id>")
def moto_detail(moto_id):
    conn = get_db_connection()

    # Obtenemos la moto
    moto = conn.execute("SELECT * FROM motos WHERE id = ?", (moto_id,)).fetchone()
    if not moto:
        conn.close()
        return "Moto no encontrada", 404

    # Obtenemos los gastos de esa moto
    gastos = conn.execute("SELECT * FROM gastos WHERE moto_id = ?", (moto_id,)).fetchall()

    # Calculamos los totales
    total_gastos = sum([g["monto"] for g in gastos])
    costo_compra = float(moto["precio_compra"] or 0)  # Evita valores vacíos
    total_invertido = costo_compra + total_gastos

    conn.close()

    # Enviamos datos a la plantilla
    return render_template(
        "moto_detail.html",
        moto=moto,
        gastos=gastos,
        total_gastos=total_gastos,
        costo_compra=costo_compra,
        total_invertido=total_invertido
    )


# Ruta para agregar un gasto a una moto
@app.route("/moto/<int:moto_id>/add_gasto", methods=["GET", "POST"])
def add_gasto(moto_id):
    if request.method == "POST":
        descripcion = request.form["descripcion"]
        monto = request.form["monto"]

        conn = get_db_connection()
        conn.execute("INSERT INTO gastos (moto_id, descripcion, monto) VALUES (?, ?, ?)",
                     (moto_id, descripcion, monto))
        conn.commit()
        conn.close()

        return redirect(url_for("moto_detail", moto_id=moto_id))

    return render_template("add_gasto.html", moto_id=moto_id)


# Ruta para editar una moto
@app.route("/moto/<int:moto_id>/edit", methods=["GET", "POST"])
def edit_moto(moto_id):
    conn = get_db_connection()
    moto = conn.execute("SELECT * FROM motos WHERE id = ?", (moto_id,)).fetchone()

    if not moto:
        conn.close()
        return "Moto no encontrada", 404

    if request.method == "POST":
        # Actualizamos los datos
        marca = request.form["marca"]
        modelo = request.form["modelo"]
        precio_compra = request.form["precio_compra"]
        precio_venta = request.form["precio_venta"]
        vendedor = request.form["vendedor"]
        vendedor_cel = request.form["vendedor_cel"]
        comprador = request.form["comprador"]
        comprador_cel = request.form["comprador_cel"]

        # Verificamos si se subió una nueva foto
        foto = request.files["foto"]
        filename = moto["foto"]  # mantener la foto anterior
        if foto and foto.filename != "":
            filename = secure_filename(foto.filename)
            foto_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            foto.save(foto_path)

        conn.execute("""
            UPDATE motos
            SET marca=?, modelo=?, precio_compra=?, precio_venta=?, vendedor=?, vendedor_cel=?, comprador=?, comprador_cel=?, foto=?
            WHERE id=?
        """, (marca, modelo, precio_compra, precio_venta, vendedor, vendedor_cel, comprador, comprador_cel, filename, moto_id))
        conn.commit()
        conn.close()

        return redirect(url_for("moto_detail", moto_id=moto_id))

    conn.close()
    return render_template("edit_moto.html", moto=moto)


# Ruta para editar un gasto
@app.route("/moto/<int:moto_id>/edit_gasto/<int:gasto_id>", methods=["GET", "POST"])
def edit_gasto(moto_id, gasto_id):
    conn = get_db_connection()
    gasto = conn.execute("SELECT * FROM gastos WHERE id = ? AND moto_id = ?", (gasto_id, moto_id)).fetchone()

    if not gasto:
        conn.close()
        return "Gasto no encontrado", 404

    if request.method == "POST":
        descripcion = request.form["descripcion"]
        monto = request.form["monto"]

        conn.execute("UPDATE gastos SET descripcion=?, monto=? WHERE id=?", (descripcion, monto, gasto_id))
        conn.commit()
        conn.close()

        return redirect(url_for("moto_detail", moto_id=moto_id))

    conn.close()
    return render_template("edit_gasto.html", gasto=gasto, moto_id=moto_id)


# ==============================
# Inicializamos la base de datos al arrancar
# ==============================
if __name__ == "__main__":
    init_db()       # Crea las tablas si no existen
    app.run(debug=True)