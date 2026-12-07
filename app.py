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

@app.route('/')
def feed():
    # Si no ha iniciado sesión, lo mandamos al login
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Lee el filtro de género si viene por URL (?genero=Rock)
    genero_filtro = request.args.get('genero', '')
    conn = None
    publicaciones = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Hacemos JOIN con usuarios para mostrar quién publicó cada álbum
        if genero_filtro:
            cursor.execute("""
                SELECT p.id, p.titulo, p.artista, p.genero, p.anio, p.portada_url, u.username
                FROM publicaciones p
                JOIN usuarios u ON p.user_id = u.id
                WHERE p.genero = ?
                ORDER BY p.fecha_publicacion DESC
            """, (genero_filtro,))
        else:
            cursor.execute("""
                SELECT p.id, p.titulo, p.artista, p.genero, p.anio, p.portada_url, u.username
                FROM publicaciones p
                JOIN usuarios u ON p.user_id = u.id
                ORDER BY p.fecha_publicacion DESC
            """)
        publicaciones = cursor.fetchall()
    except mariadb.Error as e:
        flash(f'No se pudo cargar el catálogo: {e}', 'danger')
    finally:
        if conn:
            conn.close()

    return render_template(
        'index.html',
        publicaciones=publicaciones,
        genero_actual=genero_filtro
    )


@app.route('/publicar', methods=['POST'])
def publicar():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    titulo = request.form['titulo'].strip()
    artista = request.form['artista'].strip()
    genero = request.form['genero']
    anio = request.form['anio']
    # Si no ponen URL de portada, usamos una imagen por defecto
    portada_url = (
        request.form['portada_url'].strip()
        or 'https://via.placeholder.com/300/1c1c1e/fa243c?text=MiniMusic'
    )
    resena = request.form['resena'].strip()

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO publicaciones (titulo, artista, genero, anio, portada_url, resena, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (titulo, artista, genero, anio, portada_url, resena, session['user_id']))
        conn.commit()
        flash('Álbum publicado en el catálogo.', 'success')
    except mariadb.Error as e:
        flash(f'Error al guardar la publicación: {e}', 'danger')
    finally:
        if conn:
            conn.close()

    return redirect(url_for('feed'))


@app.route('/album/<int:post_id>', methods=['GET', 'POST'])
def detalle_album(post_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Guarda un comentario nuevo en el hilo del álbum si se envía el formulario
        if request.method == 'POST':
            contenido = request.form['contenido'].strip()
            if contenido:
                cursor.execute(
                    "INSERT INTO comentarios (contenido, post_id, user_id) VALUES (?, ?, ?)",
                    (contenido, post_id, session['user_id'])
                )
                conn.commit()
                flash('Comentario añadido al hilo.', 'success')
                return redirect(url_for('detalle_album', post_id=post_id))

        # Obtiene los datos completos del álbum
        cursor.execute("""
            SELECT p.id, p.titulo, p.artista, p.genero, p.anio, p.portada_url, p.resena, u.username
            FROM publicaciones p
            JOIN usuarios u ON p.user_id = u.id
            WHERE p.id = ?
        """, (post_id,))
        album = cursor.fetchone()

        if not album:
            flash('El álbum solicitado no existe.', 'warning')
            return redirect(url_for('feed'))

        # Obtiene los comentarios asociados al álbum
        cursor.execute("""
            SELECT c.contenido, c.fecha_comentario, u.username
            FROM comentarios c
            JOIN usuarios u ON c.user_id = u.id
            WHERE c.post_id = ?
            ORDER BY c.fecha_comentario ASC
        """, (post_id,))
        comentarios = cursor.fetchall()

        return render_template('album.html', album=album, comentarios=comentarios)
    except mariadb.Error as e:
        flash(f'Error al cargar el álbum: {e}', 'danger')
        return redirect(url_for('feed'))
    finally:
        if conn:
            conn.close()


@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Actualiza la contraseña del usuario si envía el formulario
        if request.method == 'POST':
            nueva_password = request.form['nueva_password']
            if len(nueva_password) < 4:
                flash('La nueva contraseña debe tener al menos 4 caracteres.', 'warning')
            else:
                hashed_pw = generate_password_hash(nueva_password)
                cursor.execute(
                    "UPDATE usuarios SET password = ? WHERE id = ?",
                    (hashed_pw, session['user_id'])
                )
                conn.commit()
                flash('Contraseña actualizada correctamente.', 'success')

        # Consulta los datos del usuario logueado para mostrarlos en el perfil
        cursor.execute(
            "SELECT username, email, fecha_registro FROM usuarios WHERE id = ?",
            (session['user_id'],)
        )
        datos_usuario = cursor.fetchone()
        return render_template('perfil.html', usuario=datos_usuario)
    except mariadb.Error as e:
        flash(f'Error en el perfil: {e}', 'danger')
        return redirect(url_for('feed'))
    finally:
        if conn:
            conn.close()


if __name__ == '__main__':
    # Arranca el servidor de desarrollo de Flask
    app.run(debug=True)
