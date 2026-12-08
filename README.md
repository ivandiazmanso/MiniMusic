# MiniMusic

Foro web musical desarrollado con **Flask**, **Jinja2** y **MariaDB / MySQL**, con una interfaz oscura con una inpiración en Apple Music.

## Equipo

* **Fred Farit Bendezu Hernández** — Diseño inicial (Figma), base de datos (`schema.sql`), conexión y rutas de autenticación (`/registro`, `/login`, `/logout`).
* **Iván Díaz Manso** — Plantilla base (`base.html`), feed principal (`index.html`), filtro por género y publicación de álbumes (`/publicar`).
* **Mario López Sánchez** — Vista de detalle del álbum (`album.html`), hilos de comentarios (`/album/<id>`) y perfil de usuario (`/perfil`).

## Estructura del proyecto

* `app.py` — Aplicación Flask, conexión a base de datos, rutas y manejo de errores.
* `schema.sql` — Definición de la base de datos y las tres tablas (`usuarios`, `publicaciones`, `comentarios`).
* `templates/base.html` — Estructura base, barra lateral y mensajes flash.
* `templates/login.html` y `templates/registro.html` — Formularios de acceso y registro.
* `templates/index.html` — Catálogo de álbumes, filtro por género y modal de publicación.
* `templates/album.html` — Detalle del álbum, reseña y comentarios en hilo.
* `templates/perfil.html` — Datos de cuenta y cambio de contraseña.

## Puesta en marcha en local

1. Crea y activa el entorno virtual e instala las dependencias necesarias:
   ```bash
   python -m venv .venv
   # En Windows:
   .venv\Scripts\activate
   pip install flask mariadb werkzeug
