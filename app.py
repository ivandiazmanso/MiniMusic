from flask import Flask, render_template, request, redirect, url_for, session, flash
import mariadb
from werkzeug.security import generate_password_hash, check_password_hash

# Inicializa la aplicación Flask
app = Flask(__name__)
# Clave secreta necesaria para firmar y proteger las sesiones en Flask
app.secret_key = 'clave_super_secreta_minimusic'

# Datos de conexión a la base de datos MariaDB/MySQL en local
DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'root',
    'password': '',
    'database': 'minimusic'
}


def get_db_connection():
    # Abre y devuelve una conexión nueva con la base de datos
    return mariadb.connect(**DB_CONFIG)


@app.route('/registro', methods=['GET', 'POST'])
def registro():
    # Si se envía el formulario, procesamos el alta del nuevo usuario
    if request.method == 'POST':
        # .strip() quita espacios accidentales al principio o al final
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        # Comprueba que se hayan rellenado todos los campos obligatorios
        if not username or not email or not password:
            flash('Todos los campos son obligatorios.', 'danger')
            return render_template('registro.html')

        # Genera un hash seguro de la contraseña para no guardarla en texto plano
        hashed_pw = generate_password_hash(password)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Usamos ? como marcador de parámetro para evitar inyección SQL
            cursor.execute(
                "INSERT INTO usuarios (username, email, password) VALUES (?, ?, ?)",
                (username, email, hashed_pw)
            )
            # Confirma los cambios en la base de datos
            conn.commit()
            flash('Cuenta creada con éxito. Ya puedes iniciar sesión.', 'success')
            return redirect(url_for('login'))
        except mariadb.IntegrityError:
            # Salta si ya existe ese nombre de usuario o correo por la restricción UNIQUE
            flash('El nombre de usuario o el correo ya están registrados.', 'danger')
        except mariadb.Error as e:
            # Captura cualquier otro error de MariaDB
            flash(f'Error en la base de datos: {e}', 'danger')
        finally:
            # Cierra siempre la conexión si se llegó a abrir
            if conn:
                conn.close()

    # Si es GET (o hubo error en campos), muestra la plantilla de registro
    return render_template('registro.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    # Si se envía el formulario, valida las credenciales del usuario
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password']
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Busca al usuario por su correo electrónico
            cursor.execute(
                "SELECT id, username, password FROM usuarios WHERE email = ?",
                (email,)
            )
            usuario = cursor.fetchone()

            # Comprueba que exista el usuario y que la contraseña coincida con su hash
            if usuario and check_password_hash(usuario[2], password):
                # Guarda datos básicos en sesión para mantener al usuario autenticado
                session['user_id'] = usuario[0]
                session['username'] = usuario[1]
                return redirect(url_for('feed'))
            else:
                flash('Correo o contraseña incorrectos.', 'danger')
        except mariadb.Error as e:
            flash(f'Error al conectar con el servidor: {e}', 'danger')
        finally:
            # Cierra la conexión al terminar la consulta
            if conn:
                conn.close()

    # Muestra el formulario de inicio de sesión
    return render_template('login.html')


@app.route('/logout')
def logout():
    # Limpia todos los datos guardados en la sesión actual
    session.clear()
    # Redirige de vuelta a la pantalla de login
    return redirect(url_for('login'))
