# 🎸 API de Acordes de Guitarra

Evaluación N°4 – Programación Back End (Django REST Framework).
API REST para consultar acordes de guitarra, armar canciones con su progresión de acordes y obtener el **diagrama del mástil en SVG**.

## Cumplimiento de la evaluación

| Requisito | Dónde está |
|---|---|
| Django REST Framework | `config/settings.py` (`REST_FRAMEWORK`), `chords/views.py` |
| Simple JWT | `accounts/` (login, refresh, logout con blacklist) |
| Django Guardian | `chords/permissions.py`, `OwnedModelViewSet` (permisos por objeto + `share`) |
| Integración externa | **Google OAuth** → `POST /api/auth/google/` (`accounts/views.py`) |
| Resultados en JSON | Todos los endpoints; `/songs/{id}/diagrams/` entrega progresión + SVG |
| Documentación de endpoints | Esta tabla + Swagger en `/api/docs/` |
| Despliegue en Render | `render.yaml` + `build.sh` |

## Endpoints

Base: `/api/`. Autenticación: cabecera `Authorization: Bearer <access_token>`.

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/auth/register/` | No | Crea usuario (`username`, `email`, `password`) |
| POST | `/auth/token/` | No | Login → `access` (15 min) y `refresh` (1 día) |
| POST | `/auth/token/refresh/` | No | Renueva el `access` (rota el refresh) |
| POST | `/auth/logout/` | No | Invalida un `refresh` (`{"refresh": "..."}`) |
| POST | `/auth/google/` | No | Login con Google (`{"id_token": "..."}`) → JWT propios |
| GET | `/auth/me/` | Sí | Datos del usuario actual |
| GET | `/chords/` | No | Lista acordes visibles. `?search=Am`, `?ordering=name`, `?page=2` |
| POST | `/chords/` | Sí | Crea un acorde (queda como dueño) |
| GET | `/chords/{id}/` | No* | Detalle |
| PUT/PATCH | `/chords/{id}/` | Sí | Edita (permiso Guardian `change_chord`) |
| DELETE | `/chords/{id}/` | Sí | Borra (permiso Guardian `delete_chord`) |
| GET | `/chords/{id}/diagram/` | No* | Diagrama en **SVG** (`image/svg+xml`) |
| POST | `/chords/{id}/share/` | Sí | Solo dueño: `{"username": "bob", "can_edit": false}` |
| GET/POST | `/songs/` | Lectura No / Escritura Sí | Lista / crea canciones |
| GET/PUT/PATCH/DELETE | `/songs/{id}/` | Igual que acordes | Detalle y edición |
| GET | `/songs/{id}/diagrams/` | No* | Progresión en JSON: `name`, `tab`, `svg` de cada acorde |
| POST | `/songs/{id}/share/` | Sí | Compartir canción (igual que acordes) |

\* Los objetos **públicos** los ve cualquiera; los **privados** solo su dueño o quienes recibieron permiso por `share`.
Como `<img>` no puede enviar el token, los diagramas de acordes privados solo se ven con la API (cabecera Bearer).

### Formato de un acorde

`frets` va de la cuerda grave (E) a la aguda (e): `-1` = muda, `0` = al aire. `fingers`: `0` = ninguno, `1-4` = índice, medio, anular, meñique.

```json
{
  "name": "Am", "root": "A", "quality": "minor",
  "frets":   [-1, 0, 2, 2, 1, 0],
  "fingers": [0, 0, 2, 3, 1, 0],
  "is_public": true
}
```
La respuesta agrega `tab` (`"x02210"`) y `diagram_url`.

### Ejemplo de uso (curl)

```bash
# 1) Registro y login
curl -X POST localhost:8000/api/auth/register/ -H "Content-Type: application/json" \
     -d '{"username":"alice","email":"alice@example.com","password":"Str0ng-pass-123"}'
curl -X POST localhost:8000/api/auth/token/ -H "Content-Type: application/json" \
     -d '{"username":"alice","password":"Str0ng-pass-123"}'

# 2) Crear un acorde propio
curl -X POST localhost:8000/api/chords/ -H "Authorization: Bearer $ACCESS" \
     -H "Content-Type: application/json" \
     -d '{"name":"Am9","root":"A","quality":"other","frets":[-1,0,2,4,1,0]}'

# 3) Crear una canción con progresión (ids de acordes) y ver sus diagramas
curl -X POST localhost:8000/api/songs/ -H "Authorization: Bearer $ACCESS" \
     -H "Content-Type: application/json" \
     -d '{"title":"Mi canción","artist":"Yo","chord_ids":[7,1,5,1]}'
curl localhost:8000/api/songs/1/diagrams/
```

La página de inicio (`/`) muestra todos los acordes con su diagrama consumiendo la API.

## Cómo funcionan los permisos (Django Guardian)

* Al crear un acorde o canción, el usuario recibe `view`, `change` y `delete` **sobre ese objeto**.
* `visible_to()` (`chords/permissions.py`) filtra qué ve cada usuario: públicos + propios + compartidos.
* `ObjectLevelPermission` exige `change_*` / `delete_*` sobre el objeto para escribir.
* `POST .../share/` otorga `view` (y opcionalmente `change`) a otro usuario. Nunca `delete`.
* Los acordes del sistema (sin dueño) solo los edita un superusuario.

## Ejecutar en local

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_chords       # carga 20 acordes básicos
python manage.py createsuperuser   # opcional, para /admin/
python manage.py test              # corre las pruebas
python manage.py runserver
```

En local `DEBUG` es `True` automáticamente (en Render es `False`). Swagger: http://localhost:8000/api/docs/

## Configurar Google OAuth

1. En [Google Cloud Console](https://console.cloud.google.com/) → *APIs y servicios* → *Credenciales* → **Crear ID de cliente OAuth** (tipo *Aplicación web*).
2. Agrega como origen autorizado tu URL (`http://localhost:8000` y `https://TU-APP.onrender.com`).
3. Copia el **Client ID** a la variable de entorno `GOOGLE_CLIENT_ID`.
4. El frontend obtiene un `id_token` con Google Identity Services y lo envía a `POST /api/auth/google/`. El servidor lo verifica con Google (firma, audiencia, expiración, correo verificado) y responde con JWT propios.

Para probarlo rápido sin frontend, usa el [OAuth 2.0 Playground](https://developers.google.com/oauthplayground) o una página mínima con el botón de Google.

## Despliegue en Render

1. Sube el proyecto a GitHub:
   ```bash
   git init && git add . && git commit -m "API de acordes"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/acordes-api.git
   git push -u origin main
   ```
2. En [Render](https://render.com): **New → Blueprint**, elige el repositorio. Lee `render.yaml` y crea el servicio web.
3. En el servicio, abre **Environment** y agrega `DATABASE_URL` con el **Internal Database URL** de una base PostgreSQL existente en Render. No guardes esa URL en el repositorio.
4. Agrega también `GOOGLE_CLIENT_ID` si vas a habilitar el inicio de sesión con Google.
5. Guarda los cambios y espera el deploy. `build.sh` aplica las migraciones y carga los acordes iniciales. Luego abre `https://TU-APP.onrender.com/` y `/api/docs/`.
6. Para entrar a `/admin/`, abre la *Shell* del servicio y ejecuta `python manage.py createsuperuser`.

Si prefieres crear una base PostgreSQL nueva, créala primero en Render y configura su **Internal Database URL** en `DATABASE_URL`. El plan gratuito de Render puede limitar la cantidad de bases gratuitas activas.

> En el plan gratuito el servicio se "duerme" tras inactividad: la primera petición puede tardar ~1 minuto. Ábrelo antes de la revisión.

## Seguridad aplicada

* Contraseñas validadas con los validadores de Django; tokens de acceso de 15 min; refresh con rotación y blacklist.
* Límite de peticiones (throttling): 10/min en registro, login y Google; 120/min anónimos.
* `SECRET_KEY` y `GOOGLE_CLIENT_ID` por variables de entorno (nunca en el repositorio).
* En producción: HTTPS forzado, cookies seguras, HSTS.
* Verificación del `id_token` de Google en el servidor.
