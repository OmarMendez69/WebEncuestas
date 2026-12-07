# Cómo correr WebEncuestas con la base de datos

1. **Base de datos.** Si no la tienen creada todavía, abran `BD_Encuestas.sql` en MySQL Workbench y ejecútenlo.
   Crea la base `BD_Encuestas` con las 9 tablas del diccionario de datos, las 12 preguntas y un administrador de prueba.
   Si su base ya existe con otro nombre, solo cambien `database="BD_Encuestas"` en `get_conexion()` de `app.py`.

   **Si ya tenían la base creada**, ejecuten también `agregar_horario.sql` (una sola vez):
   agrega la hora de inicio y de fin a las evaluaciones.
   Para cargar profesores y materias de prueba, ejecuten `datos_prueba.sql`.

2. **Instalar dependencias** (con el `.venv` activado):
   ```
   pip install -r requirements.txt
   ```

3. **Correr:**
   ```
   python app.py
   ```
   Y abrir http://127.0.0.1:5000

4. **Entrar como administrador:**
   - usuario: `admin`
   - contraseña: `Admin123`

   La contraseña se guarda cifrada (werkzeug), como pide el diccionario de datos.

## Conexión (igual que la del profe)

```python
def get_conexion():
    return mysql.connector.connect(
        host="localhost", user="root", password="12345",
        database="BD_Encuestas", port=3306)
```

## Rutas principales

| Pantalla | Ruta | Caso de uso |
|---|---|---|
| Inicio (alumno) | `/` | — |
| Iniciar sesión | `/login` | CU01 |
| Menú | `/menu` | — |
| Grupos | `/grupos` | CU02 |
| Profesores | `/profesores` | CU03 |
| Materias | `/materias` | CU04 |
| Materias del profesor | `/profesor_materias/<id>` | CU05 |
| Nueva evaluación | `/nueva_evaluacion` | CU06 |
| Evaluaciones | `/evaluaciones` | CU07 |
| Responder (alumno) | `/alumno/evaluaciones` | CU08 |
| Resultados | `/resultados` | CU09 |
| Reporte (PDF) | `/reporte` | CU10 |
| Preguntas | `/preguntas` | CU11 |

## Seguridad

- Todas las pantallas del administrador revisan la sesión; si alguien escribe la URL directo, lo manda al login.
- La llave de la sesión ya no está escrita en el código (el repo es público). Se genera sola al arrancar.
  Por eso, **cada vez que se reinicia el servidor hay que volver a iniciar sesión**. Si quieren una llave fija:
  ```
  export SECRET_KEY="una-frase-larga-que-nadie-sepa"
  flask --app app run
  ```
- Después de cerrar sesión, el botón «Atrás» del navegador ya no muestra las páginas del administrador.
- Si alguien cambia un id en un formulario o en la URL, la app avisa que el registro no existe en vez de tronar.
- El alumno no puede ver las preguntas ni enviar la encuesta sin la clave, y la clave de una evaluación no abre otra.

## Horario de las evaluaciones

- Al crear una evaluación se elige la **fecha de aplicación** y la **hora de inicio y de fin** (por ejemplo, de 11:00 a 12:00).
- Antes de la hora de inicio el alumno ve la evaluación, pero no puede poner la clave.
- Después de la hora de fin ya no aparece y la clave ya no funciona.
- Si un alumno puso la clave antes de la hora de fin, tiene 10 minutos extra para enviar
  (para que no pierda sus respuestas). Se cambia en `MINUTOS_TOLERANCIA` de `app.py`.
- La hora es la de la computadora donde corre el servidor.
- Para dar más tiempo, el administrador cambia el horario con el botón **Modificar**.
