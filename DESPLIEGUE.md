# Publicar WebEncuestas gratis (Render + TiDB Cloud)

- **App Flask:** Render (plan Free, sin tarjeta). Se duerme tras 15 min sin visitas; la primera visita tarda ~1 min en despertar.
- **Base de datos:** TiDB Cloud Starter (compatible con MySQL, gratis, sin tarjeta). 5 GiB gratis al mes.

> En diciembre de 2026 ya no hay MySQL gratis en PythonAnywhere (cuentas nuevas) ni en Aiven.

---

## Paso 1. Subir los cambios a GitHub

```
git add .
git commit -m "Conexión por variables de entorno, horario y despliegue"
git push
```

## Paso 2. Crear la base en TiDB Cloud

1. Entra a https://tidbcloud.com y crea una cuenta (con Google o GitHub).
2. Se crea sola una instancia **Starter** llamada `Instance0`. Si no, **Create Resource → Starter**, región en AWS.
3. Abre la instancia → **SQL Editor**.
4. Pega todo el contenido de `BD_Encuestas.sql`, selecciona todo y dale **Run**.
5. (Opcional) Pega `datos_prueba.sql` y dale **Run**.
6. Revisa: `SELECT * FROM BD_Encuestas.pregunta;` debe dar 12 filas.
7. Clic en **Connect** (arriba a la derecha):
   - *Connect With:* **General**
   - Presiona **Generate Password** y **cópiala ya** (no se vuelve a mostrar).
   - Anota **HOST**, **PORT** (4000) y **USERNAME** (algo como `3pTAoNNegb47Uc8.root`).

## Paso 3. Crear la app en Render

1. Entra a https://render.com y crea una cuenta con GitHub.
2. **New → Web Service** y elige el repo `WebEncuestas`.
   (Si el repo no es tuyo y es público: **Public Git Repository** y pega la URL.)
3. Llena:
   - **Language:** Python 3
   - **Branch:** main
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Instance Type:** Free
4. En **Environment Variables** agrega:

| Nombre | Valor |
|---|---|
| `DB_HOST` | el HOST de TiDB |
| `DB_PORT` | `4000` |
| `DB_USER` | el USERNAME de TiDB (con el prefijo) |
| `DB_PASSWORD` | la contraseña generada |
| `DB_NAME` | `BD_Encuestas` |
| `DB_SSL_CA` | `/etc/ssl/certs/ca-certificates.crt` |
| `SECRET_KEY` | botón **Generate** |

5. **Deploy Web Service**. En 2–5 minutos te da la URL: `https://webencuestas-xxxx.onrender.com`.

## Paso 4. Cambiar la contraseña del administrador

`admin / Admin123` está en el repo público: cámbiala.

1. En tu compu, con el `.venv` activado:
   ```
   python -c "from werkzeug.security import generate_password_hash as g; print(g('TuNuevaClave'))"
   ```
2. En el SQL Editor de TiDB:
   ```sql
   UPDATE BD_Encuestas.administrador SET password = 'pega_aquí_lo_que_imprimió' WHERE usuario = 'admin';
   ```

## Actualizar después

Cada `git push` a `main` vuelve a publicar la app sola (si conectaste el repo con tu cuenta).
Si usaste *Public Git Repository*: en Render → **Manual Deploy → Deploy latest commit**.

## Si algo falla

Render → tu servicio → **Logs**.

- `Access denied`: revisa `DB_USER` (lleva el prefijo) y `DB_PASSWORD`.
- `SSL` o `certificate`: revisa `DB_SSL_CA`.
- `Unknown database`: no corriste `BD_Encuestas.sql` en TiDB.
- Tarda en abrir: se estaba despertando (plan Free); espera un minuto.
