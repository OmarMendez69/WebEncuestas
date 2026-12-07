from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash
from datetime import date, datetime
import unicodedata
import re
import mysql.connector

app = Flask(__name__)
app.secret_key = '12345'


#=========================================
#==== Conexión a la base de datos ========
#=========================================

def get_conexion():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="12345",
        database="BD_Encuestas",
        port=3306
    )


#=========================================
#==== Funciones de apoyo =================
#=========================================

LETRAS = 'A-Za-zÁÉÍÓÚÜÑáéíóúüñ'

# Quita espacios de más: "  Bases   de  Datos " -> "Bases de Datos"
def limpiar(texto):
    return re.sub(r'\s+', ' ', texto or '').strip()

# Para comparar sin importar acentos ni mayúsculas
def sin_acentos(texto):
    texto = unicodedata.normalize('NFD', texto)
    texto = ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
    return texto.lower()

# Revisa que sea un número entero (sin decimales, signos ni letras)
def es_entero(valor):
    return re.fullmatch(r'[0-9]+', valor or '') is not None

# Nombre completo del profesor
def nombre_profesor(p):
    nombre = p['nombres'] + ' ' + p['apellidoPaterno']
    if p['apellidoMaterno']:
        nombre += ' ' + p['apellidoMaterno']
    return nombre


#=========================================
#==== Inicio y sesión (CU01) =============
#=========================================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login")
def frmLogin():
    return render_template("login.html")


@app.route("/iniciar_sesion", methods=['POST'])
def iniciar_sesion():
    usuario = limpiar(request.form.get('usuario'))
    password = request.form.get('password') or ''

    # E-1 Campos vacíos
    if usuario == '' or password == '':
        flash('Capture usuario y contraseña.', 'danger')
        return redirect(url_for("frmLogin"))

    # E-2 Usuario muy largo
    if len(usuario) > 50:
        flash('El usuario no puede pasar de 50 caracteres.', 'danger')
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT idAdministrador, usuario, password, nombre FROM administrador WHERE usuario = %s", (usuario,))
    admin = cursor.fetchone()
    cursor.close()
    conexion.close()

    # E-3 No se dice cuál de los dos datos falló
    if admin is None or not check_password_hash(admin['password'], password):
        flash('Usuario o contraseña incorrectos.', 'danger')
        return redirect(url_for("frmLogin"))

    session['usuario'] = admin['usuario']
    session['idAdministrador'] = admin['idAdministrador']
    session['nombre'] = admin['nombre']
    return redirect(url_for("menu"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("frmLogin"))


@app.route("/menu")
def menu():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))
    return render_template("menu.html", nombre=session['nombre'])


#=========================================
#==== Grupos (CU02) ======================
#=========================================

@app.route("/grupos")
def frmGrupos():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT idGrupo, nombre, cantidadAlumnos FROM grupo ORDER BY nombre")
    grupos = cursor.fetchall()

    # Si se presionó Editar, se carga el grupo en el formulario
    editar = None
    idEditar = request.args.get('editar')
    if idEditar:
        cursor.execute("SELECT idGrupo, nombre, cantidadAlumnos FROM grupo WHERE idGrupo = %s", (idEditar,))
        editar = cursor.fetchone()

    cursor.close()
    conexion.close()
    return render_template("Form-grupos.html", grupos=grupos, editar=editar)


@app.route("/guardar_grupo", methods=['POST'])
def guardar_grupo():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idGrupo = request.form.get('idGrupo') or ''
    nombre = (request.form.get('nombre') or '').upper().replace(' ', '')
    cantidad = (request.form.get('cantidad') or '').strip()

    # Si falla una validación se regresa al mismo formulario (nuevo o editar)
    if idGrupo:
        regreso = url_for("frmGrupos", editar=idGrupo)
    else:
        regreso = url_for("frmGrupos")

    if nombre == '':
        flash('Escribe el nombre del grupo. Ejemplo: GTID243', 'danger')
        return redirect(regreso)

    if len(nombre) != 7:
        flash('El grupo debe tener 7 caracteres. Ejemplo: GTID243', 'danger')
        return redirect(regreso)

    if not re.fullmatch(r'[A-Z]{4}[1-9]{3}', nombre):
        flash('El grupo debe comenzar con cuatro letras mayúsculas y tener 3 números del 1 al 9. Ejemplo: GTID243', 'danger')
        return redirect(regreso)

    if cantidad == '':
        flash('Escribe la cantidad de alumnos. Ejemplo: 30', 'danger')
        return redirect(regreso)

    if not es_entero(cantidad) or int(cantidad) < 1 or int(cantidad) > 99:
        flash('La cantidad de alumnos debe ser un número entero mayor que 0 (máximo 99). Ejemplo: 30', 'danger')
        return redirect(regreso)

    conexion = get_conexion()
    cursor = conexion.cursor()

    # Revisar que el grupo no esté repetido (sin contarse a sí mismo al editar)
    if idGrupo:
        cursor.execute("SELECT idGrupo FROM grupo WHERE nombre = %s AND idGrupo <> %s", (nombre, idGrupo))
    else:
        cursor.execute("SELECT idGrupo FROM grupo WHERE nombre = %s", (nombre,))

    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash(f"Ese grupo ya está registrado: {nombre}", "danger")
        return redirect(regreso)

    if idGrupo:
        cursor.execute("UPDATE grupo SET nombre = %s, cantidadAlumnos = %s WHERE idGrupo = %s", (nombre, cantidad, idGrupo))
        mensaje = f"Grupo modificado correctamente: {nombre}"
    else:
        cursor.execute("INSERT INTO grupo (nombre, cantidadAlumnos) VALUES (%s, %s)", (nombre, cantidad))
        mensaje = f"Grupo guardado correctamente: {nombre}"

    conexion.commit()
    cursor.close()
    conexion.close()

    flash(mensaje, 'success')
    return redirect(url_for("frmGrupos"))


@app.route("/eliminar_grupo", methods=['POST'])
def eliminar_grupo():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idGrupo = request.form.get('idGrupo')

    conexion = get_conexion()
    cursor = conexion.cursor()

    # E-7 No se elimina si tiene evaluaciones
    cursor.execute("SELECT idEvaluacion FROM evaluacion WHERE idGrupo = %s", (idGrupo,))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash('No se puede eliminar el grupo porque tiene evaluaciones registradas.', 'danger')
        return redirect(url_for("frmGrupos"))

    cursor.execute("DELETE FROM grupo WHERE idGrupo = %s", (idGrupo,))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Grupo eliminado correctamente.', 'success')
    return redirect(url_for("frmGrupos"))


#=========================================
#==== Profesores (CU03) ==================
#=========================================

# Cada palabra: primera letra mayúscula y las demás minúsculas (Juan Carlos)
def validar_nombre(valor, campo, maximo):
    if len(valor) > maximo:
        return f'{campo} no puede pasar de {maximo} caracteres.'

    if not re.fullmatch(f'[{LETRAS} ]+', valor):
        return 'El nombre y los apellidos solo pueden llevar letras (con acentos y ñ) y espacios.'

    for palabra in valor.split(' '):
        if not re.fullmatch('[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+', palabra):
            return 'La primera letra de cada palabra debe ser mayúscula y las demás minúsculas. Ejemplo: Juan Carlos.'

    return ''


@app.route("/profesores")
def frmProfesores():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("""SELECT idProfesor, nombres, apellidoPaterno, apellidoMaterno, estatus
                      FROM profesor ORDER BY apellidoPaterno, nombres""")
    profesores = cursor.fetchall()

    editar = None
    idEditar = request.args.get('editar')
    if idEditar:
        cursor.execute("""SELECT idProfesor, nombres, apellidoPaterno, apellidoMaterno, estatus
                          FROM profesor WHERE idProfesor = %s""", (idEditar,))
        editar = cursor.fetchone()

    cursor.close()
    conexion.close()

    for p in profesores:
        p['nombreCompleto'] = nombre_profesor(p)

    return render_template("Form-profesor.html", profesores=profesores, editar=editar)


@app.route("/guardar_profesor", methods=['POST'])
def guardar_profesor():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idProfesor = request.form.get('idProfesor') or ''
    nombres = limpiar(request.form.get('nombre'))
    paterno = limpiar(request.form.get('apellidoPaterno'))
    materno = limpiar(request.form.get('apellidoMaterno'))
    estatus = request.form.get('estatus') or 'Activo'

    if idProfesor:
        regreso = url_for("frmProfesores", editar=idProfesor)
    else:
        regreso = url_for("frmProfesores")

    if nombres == '':
        flash('Escribe el nombre del profesor.', 'danger')
        return redirect(regreso)

    if paterno == '':
        flash('Escribe el apellido paterno del profesor.', 'danger')
        return redirect(regreso)

    error = validar_nombre(nombres, 'El nombre', 35)
    if error == '':
        error = validar_nombre(paterno, 'El apellido paterno', 30)
    if error == '' and materno != '':
        error = validar_nombre(materno, 'El apellido materno', 30)

    if error:
        flash(error, 'danger')
        return redirect(regreso)

    if estatus not in ('Activo', 'Inactivo'):
        flash('Selecciona un estatus válido.', 'danger')
        return redirect(regreso)

    if materno == '':
        materno = None

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Revisar que el profesor no esté repetido (mismo nombre completo)
    completo = sin_acentos(nombre_profesor({'nombres': nombres, 'apellidoPaterno': paterno, 'apellidoMaterno': materno}))
    cursor.execute("SELECT idProfesor, nombres, apellidoPaterno, apellidoMaterno FROM profesor")
    for p in cursor.fetchall():
        if str(p['idProfesor']) != idProfesor and sin_acentos(nombre_profesor(p)) == completo:
            cursor.close()
            conexion.close()
            flash('Este profesor ya está registrado.', 'danger')
            return redirect(regreso)

    if idProfesor:
        cursor.execute("""UPDATE profesor SET nombres = %s, apellidoPaterno = %s, apellidoMaterno = %s, estatus = %s
                          WHERE idProfesor = %s""", (nombres, paterno, materno, estatus, idProfesor))
        mensaje = 'Profesor modificado correctamente.'
    else:
        cursor.execute("""INSERT INTO profesor (nombres, apellidoPaterno, apellidoMaterno, estatus)
                          VALUES (%s, %s, %s, %s)""", (nombres, paterno, materno, estatus))
        mensaje = 'Profesor guardado correctamente.'

    conexion.commit()
    cursor.close()
    conexion.close()

    flash(mensaje, 'success')
    return redirect(url_for("frmProfesores"))


@app.route("/eliminar_profesor", methods=['POST'])
def eliminar_profesor():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idProfesor = request.form.get('idProfesor')

    conexion = get_conexion()
    cursor = conexion.cursor()

    # E-8 Si tiene evaluaciones no se elimina: pasa a Inactivo
    cursor.execute("SELECT idEvaluacion FROM evaluacion WHERE idProfesor = %s", (idProfesor,))
    if cursor.fetchone():
        cursor.execute("UPDATE profesor SET estatus = 'Inactivo' WHERE idProfesor = %s", (idProfesor,))
        conexion.commit()
        cursor.close()
        conexion.close()
        flash('Este profesor tiene evaluaciones registradas, por eso no se elimina. Su estatus cambió a Inactivo.', 'danger')
        return redirect(url_for("frmProfesores"))

    # Primero se quitan sus materias asignadas y luego el profesor
    cursor.execute("DELETE FROM profesor_materia WHERE idProfesor = %s", (idProfesor,))
    cursor.execute("DELETE FROM profesor WHERE idProfesor = %s", (idProfesor,))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Profesor eliminado correctamente.', 'success')
    return redirect(url_for("frmProfesores"))


#=========================================
#==== Materias (CU04) ====================
#=========================================

RE_MATERIA = f'[{LETRAS}0-9][{LETRAS}0-9 .,:;()/&\'+\\-]*'

def validar_materia(v):
    if v == '':
        return 'Escribe el nombre de la materia.'
    if len(v) < 3:
        return 'El nombre de la materia debe tener al menos 3 caracteres.'
    if len(v) > 100:
        return 'El nombre de la materia no puede pasar de 100 caracteres.'
    if not re.fullmatch(RE_MATERIA, v):
        return 'Debe empezar con letra o número y solo puede llevar letras, números, espacios y . , : ; ( ) / & + -'
    if len(re.findall(f'[{LETRAS}]', v)) < 3:
        return 'El nombre debe tener al menos 3 letras.'
    if re.search(r'(.)\1\1', v, re.IGNORECASE):
        return 'El nombre tiene el mismo carácter repetido 3 veces seguidas.'
    for palabra in v.split(' '):
        letra = re.search(f'[{LETRAS}]', palabra)
        if letra and letra.group() != letra.group().upper():
            return 'La primera letra de cada palabra debe ser mayúscula. Ejemplo: Bases De Datos.'
    return ''


@app.route("/materias")
def frmMaterias():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT idMateria, nombre, estatus FROM materia ORDER BY nombre")
    materias = cursor.fetchall()

    editar = None
    idEditar = request.args.get('editar')
    if idEditar:
        cursor.execute("SELECT idMateria, nombre, estatus FROM materia WHERE idMateria = %s", (idEditar,))
        editar = cursor.fetchone()

    cursor.close()
    conexion.close()
    return render_template("Form-materias.html", materias=materias, editar=editar)


@app.route("/guardar_materia", methods=['POST'])
def guardar_materia():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idMateria = request.form.get('idMateria') or ''
    nombre = limpiar(request.form.get('nombre'))
    estatus = request.form.get('estatus') or 'Activo'

    if idMateria:
        regreso = url_for("frmMaterias", editar=idMateria)
    else:
        regreso = url_for("frmMaterias")

    error = validar_materia(nombre)
    if error:
        flash(error, 'danger')
        return redirect(regreso)

    if estatus not in ('Activo', 'Inactivo'):
        flash('Elige un estatus válido (Activo o Inactivo).', 'danger')
        return redirect(regreso)

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Revisar que no esté repetida (sin importar acentos ni mayúsculas)
    cursor.execute("SELECT idMateria, nombre FROM materia")
    for m in cursor.fetchall():
        if str(m['idMateria']) != idMateria and sin_acentos(m['nombre']) == sin_acentos(nombre):
            cursor.close()
            conexion.close()
            flash(f"Esa materia ya está registrada: {nombre}", "danger")
            return redirect(regreso)

    if idMateria:
        cursor.execute("UPDATE materia SET nombre = %s, estatus = %s WHERE idMateria = %s", (nombre, estatus, idMateria))
        mensaje = f"Materia modificada correctamente: {nombre}"
    else:
        cursor.execute("INSERT INTO materia (nombre, estatus) VALUES (%s, %s)", (nombre, estatus))
        mensaje = f"Materia guardada correctamente: {nombre}"

    conexion.commit()
    cursor.close()
    conexion.close()

    flash(mensaje, 'success')
    return redirect(url_for("frmMaterias"))


@app.route("/eliminar_materia", methods=['POST'])
def eliminar_materia():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idMateria = request.form.get('idMateria')

    conexion = get_conexion()
    cursor = conexion.cursor()

    # A4 Si está asignada o tiene evaluaciones no se elimina: pasa a Inactivo
    cursor.execute("SELECT idMateria FROM profesor_materia WHERE idMateria = %s", (idMateria,))
    asignada = cursor.fetchone()
    cursor.execute("SELECT idEvaluacion FROM evaluacion WHERE idMateria = %s", (idMateria,))
    conEvaluaciones = cursor.fetchone()

    if asignada or conEvaluaciones:
        cursor.execute("UPDATE materia SET estatus = 'Inactivo' WHERE idMateria = %s", (idMateria,))
        conexion.commit()
        cursor.close()
        conexion.close()
        flash('La materia está asignada a un profesor o tiene evaluaciones, por eso no se elimina. Su estatus cambió a Inactivo.', 'danger')
        return redirect(url_for("frmMaterias"))

    cursor.execute("DELETE FROM materia WHERE idMateria = %s", (idMateria,))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Materia eliminada correctamente.', 'success')
    return redirect(url_for("frmMaterias"))


#=========================================
#==== Asignar materias (CU05) ============
#=========================================

@app.route("/profesor_materias/<int:idProfesor>")
def frmAsignarMaterias(idProfesor):
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute("""SELECT idProfesor, nombres, apellidoPaterno, apellidoMaterno, estatus
                      FROM profesor WHERE idProfesor = %s""", (idProfesor,))
    profesor = cursor.fetchone()

    if profesor is None:
        cursor.close()
        conexion.close()
        flash('El profesor no existe.', 'danger')
        return redirect(url_for("frmProfesores"))

    # Materias que ya imparte
    cursor.execute("""SELECT m.idMateria, m.nombre
                      FROM profesor_materia pm
                      INNER JOIN materia m ON m.idMateria = pm.idMateria
                      WHERE pm.idProfesor = %s
                      ORDER BY m.nombre""", (idProfesor,))
    asignadas = cursor.fetchall()

    # Materias activas que todavía no tiene
    cursor.execute("""SELECT idMateria, nombre FROM materia
                      WHERE estatus = 'Activo'
                      AND idMateria NOT IN (SELECT idMateria FROM profesor_materia WHERE idProfesor = %s)
                      ORDER BY nombre""", (idProfesor,))
    disponibles = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM materia")
    totalMaterias = cursor.fetchone()['total']

    cursor.close()
    conexion.close()

    profesor['nombreCompleto'] = nombre_profesor(profesor)
    return render_template("Form-asignar-materias.html", profesor=profesor,
                           asignadas=asignadas, disponibles=disponibles,
                           totalMaterias=totalMaterias)


@app.route("/asignar_materia", methods=['POST'])
def asignar_materia():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idProfesor = request.form.get('idProfesor')
    idMateria = request.form.get('materia') or ''
    regreso = url_for("frmAsignarMaterias", idProfesor=idProfesor)

    conexion = get_conexion()
    cursor = conexion.cursor()

    # E-3 No hay materias registradas
    cursor.execute("SELECT idMateria FROM materia")
    if not cursor.fetchall():
        cursor.close()
        conexion.close()
        flash('No hay materias registradas. Primero registra las materias.', 'danger')
        return redirect(regreso)

    # E-1 No eligió materia
    if idMateria == '':
        cursor.close()
        conexion.close()
        flash('Selecciona la materia que quieres asignar.', 'danger')
        return redirect(regreso)

    # E-2 Ya está asignada
    cursor.execute("SELECT idMateria FROM profesor_materia WHERE idProfesor = %s AND idMateria = %s", (idProfesor, idMateria))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash('Esa materia ya está asignada a este profesor.', 'danger')
        return redirect(regreso)

    cursor.execute("INSERT INTO profesor_materia (idProfesor, idMateria) VALUES (%s, %s)", (idProfesor, idMateria))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Materia asignada correctamente.', 'success')
    return redirect(regreso)


@app.route("/quitar_materia", methods=['POST'])
def quitar_materia():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idProfesor = request.form.get('idProfesor')
    idMateria = request.form.get('idMateria')
    regreso = url_for("frmAsignarMaterias", idProfesor=idProfesor)

    conexion = get_conexion()
    cursor = conexion.cursor()

    # E-4 Ya tiene evaluaciones con esa materia
    cursor.execute("SELECT idEvaluacion FROM evaluacion WHERE idProfesor = %s AND idMateria = %s", (idProfesor, idMateria))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash('No se puede quitar la materia porque este profesor ya tiene evaluaciones con ella.', 'danger')
        return redirect(regreso)

    cursor.execute("DELETE FROM profesor_materia WHERE idProfesor = %s AND idMateria = %s", (idProfesor, idMateria))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Materia quitada correctamente.', 'success')
    return redirect(regreso)


#=========================================
#==== Preguntas (CU11) ===================
#=========================================

RE_PREGUNTA = f'[{LETRAS}0-9¿¡][{LETRAS}0-9 .,:;()/&\'"+%¿?¡!\\-]*'

def validar_pregunta(v):
    if v == '':
        return 'Escribe el texto de la pregunta. Ejemplo: El profesor entra a tiempo a clase.'
    if len(v) < 10:
        return 'La pregunta debe tener al menos 10 caracteres.'
    if len(v) > 300:
        return 'La pregunta no puede pasar de 300 caracteres.'
    if not re.fullmatch(RE_PREGUNTA, v):
        return 'Debe empezar con letra o número y solo puede llevar letras, números, espacios y . , : ; ( ) / & + % ? ! - " \''
    if len(re.findall(f'[{LETRAS}]', v)) < 10:
        return 'La pregunta debe tener al menos 10 letras.'
    if re.search(f'([{LETRAS}])\\1\\1', v, re.IGNORECASE):
        return 'La pregunta tiene la misma letra repetida 3 veces seguidas.'
    primera = re.search(f'[{LETRAS}]', v).group()
    if primera != primera.upper():
        return 'La pregunta debe comenzar con mayúscula.'
    return ''


@app.route("/preguntas")
def frmPreguntas():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT idPregunta, numero, texto FROM pregunta ORDER BY numero")
    preguntas = cursor.fetchall()

    editar = None
    idEditar = request.args.get('editar')
    if idEditar:
        cursor.execute("SELECT idPregunta, numero, texto FROM pregunta WHERE idPregunta = %s", (idEditar,))
        editar = cursor.fetchone()

    cursor.close()
    conexion.close()
    return render_template("Form-preguntas.html", preguntas=preguntas, editar=editar)


@app.route("/guardar_pregunta", methods=['POST'])
def guardar_pregunta():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idPregunta = request.form.get('idPregunta') or ''
    texto = limpiar(request.form.get('texto'))

    if idPregunta:
        regreso = url_for("frmPreguntas", editar=idPregunta)
    else:
        regreso = url_for("frmPreguntas")

    error = validar_pregunta(texto)
    if error:
        flash(error, 'danger')
        return redirect(regreso)

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    # E-3 Pregunta repetida
    cursor.execute("SELECT idPregunta, texto FROM pregunta")
    for p in cursor.fetchall():
        if str(p['idPregunta']) != idPregunta and sin_acentos(p['texto']) == sin_acentos(texto):
            cursor.close()
            conexion.close()
            flash('Esa pregunta ya está registrada.', 'danger')
            return redirect(regreso)

    if idPregunta:
        # Al editar se conservan las calificaciones ya registradas
        cursor.execute("UPDATE pregunta SET texto = %s WHERE idPregunta = %s", (texto, idPregunta))
        mensaje = 'Pregunta modificada correctamente.'
    else:
        # Se agrega al final con el siguiente número consecutivo
        cursor.execute("SELECT IFNULL(MAX(numero), 0) + 1 AS siguiente FROM pregunta")
        siguiente = cursor.fetchone()['siguiente']
        cursor.execute("INSERT INTO pregunta (numero, texto) VALUES (%s, %s)", (siguiente, texto))
        mensaje = 'Pregunta guardada correctamente.'

    conexion.commit()
    cursor.close()
    conexion.close()

    flash(mensaje, 'success')
    return redirect(url_for("frmPreguntas"))


@app.route("/eliminar_pregunta", methods=['POST'])
def eliminar_pregunta():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idPregunta = request.form.get('idPregunta')

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    # E-4 Tiene respuestas registradas
    cursor.execute("SELECT idRespuesta FROM respuesta WHERE idPregunta = %s", (idPregunta,))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash('No se puede eliminar la pregunta porque ya tiene respuestas registradas.', 'danger')
        return redirect(url_for("frmPreguntas"))

    cursor.execute("SELECT COUNT(*) AS total FROM pregunta")
    if cursor.fetchone()['total'] <= 1:
        cursor.close()
        conexion.close()
        flash('La encuesta debe tener al menos una pregunta.', 'danger')
        return redirect(url_for("frmPreguntas"))

    cursor.execute("DELETE FROM pregunta WHERE idPregunta = %s", (idPregunta,))

    # Volver a numerar 1, 2, 3... en orden
    cursor.execute("SELECT idPregunta FROM pregunta ORDER BY numero")
    restantes = cursor.fetchall()
    numero = 1
    for p in restantes:
        cursor.execute("UPDATE pregunta SET numero = %s WHERE idPregunta = %s", (numero, p['idPregunta']))
        numero += 1

    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Pregunta eliminada correctamente.', 'success')
    return redirect(url_for("frmPreguntas"))


#=========================================
#==== Registrar evaluación (CU06) ========
#=========================================

@app.route("/nueva_evaluacion")
def frmEvaluacion():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute("SELECT idGrupo, nombre FROM grupo ORDER BY nombre")
    grupos = cursor.fetchall()

    cursor.execute("""SELECT idProfesor, nombres, apellidoPaterno, apellidoMaterno
                      FROM profesor WHERE estatus = 'Activo'
                      ORDER BY apellidoPaterno, nombres""")
    profesores = cursor.fetchall()

    # Materias de cada profesor, para llenar la lista al elegirlo
    cursor.execute("""SELECT pm.idProfesor, m.idMateria, m.nombre
                      FROM profesor_materia pm
                      INNER JOIN materia m ON m.idMateria = pm.idMateria
                      WHERE m.estatus = 'Activo'
                      ORDER BY m.nombre""")
    materiasPorProfesor = {}
    for fila in cursor.fetchall():
        clave = str(fila['idProfesor'])
        if clave not in materiasPorProfesor:
            materiasPorProfesor[clave] = []
        materiasPorProfesor[clave].append({'id': fila['idMateria'], 'nombre': fila['nombre']})

    cursor.close()
    conexion.close()

    for p in profesores:
        p['nombreCompleto'] = nombre_profesor(p)

    return render_template("Form-evaluacion.html", grupos=grupos, profesores=profesores,
                           materiasPorProfesor=materiasPorProfesor)


@app.route("/guardar_evaluacion", methods=['POST'])
def guardar_evaluacion():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idGrupo = request.form.get('grupo') or ''
    idProfesor = request.form.get('profesor') or ''
    idMateria = request.form.get('materia') or ''
    numAlumnos = (request.form.get('numAlumnos') or '').strip()
    clave = (request.form.get('clave') or '').strip()

    if idGrupo == '':
        flash('Selecciona el grupo.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    if idProfesor == '':
        flash('Selecciona el profesor.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    # E-5 Profesor inactivo
    cursor.execute("SELECT estatus FROM profesor WHERE idProfesor = %s", (idProfesor,))
    profesor = cursor.fetchone()
    if profesor is None or profesor['estatus'] != 'Activo':
        cursor.close()
        conexion.close()
        flash('Este profesor está inactivo y no puede recibir nuevas evaluaciones.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    # E-4 Profesor sin materias
    cursor.execute("SELECT idMateria FROM profesor_materia WHERE idProfesor = %s", (idProfesor,))
    if not cursor.fetchall():
        cursor.close()
        conexion.close()
        flash('Este profesor no tiene materias asignadas. Asígnale materias primero.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    # E-3 Materia que no imparte el profesor
    cursor.execute("SELECT idMateria FROM profesor_materia WHERE idProfesor = %s AND idMateria = %s", (idProfesor, idMateria))
    if idMateria == '' or cursor.fetchone() is None:
        cursor.close()
        conexion.close()
        flash('Selecciona la materia.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    # E-6 y E-7 Número de alumnos (sin máximo fijo)
    if numAlumnos == '':
        cursor.close()
        conexion.close()
        flash('Escribe el número de alumnos.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    if not es_entero(numAlumnos) or int(numAlumnos) < 1:
        cursor.close()
        conexion.close()
        flash('El número de alumnos debe ser un entero mayor que cero.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    # E-8 y E-9 Clave de acceso (de 4 a 6 números)
    if clave == '':
        cursor.close()
        conexion.close()
        flash('Escribe la clave de acceso.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    if not re.fullmatch(r'[0-9]{4,6}', clave):
        cursor.close()
        conexion.close()
        flash('La clave debe tener de 4 a 6 números (solo dígitos). Ejemplo: 4821', 'danger')
        return redirect(url_for("frmEvaluacion"))

    # E-10 Ya hay una evaluación abierta igual
    cursor.execute("""SELECT idEvaluacion FROM evaluacion
                      WHERE idGrupo = %s AND idProfesor = %s AND idMateria = %s AND estatus = 'Abierta'""",
                   (idGrupo, idProfesor, idMateria))
    if cursor.fetchone():
        cursor.close()
        conexion.close()
        flash('Ya hay una evaluación abierta para este grupo, profesor y materia.', 'danger')
        return redirect(url_for("frmEvaluacion"))

    cursor.execute("""INSERT INTO evaluacion (idAdministrador, idProfesor, idMateria, idGrupo, numAlumnos, claveAcceso, fecha, estatus)
                      VALUES (%s, %s, %s, %s, %s, %s, %s, 'Abierta')""",
                   (session['idAdministrador'], idProfesor, idMateria, idGrupo, numAlumnos, clave, date.today()))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash(f'Evaluación guardada correctamente. Clave de acceso: {clave}', 'success')
    return redirect(url_for("evaluaciones"))


#=========================================
#==== Evaluaciones registradas (CU07) ====
#=========================================

# Lista de evaluaciones con sus datos y cuántas encuestas llevan
CONSULTA_EVALUACIONES = """
    SELECT e.idEvaluacion, e.numAlumnos, e.claveAcceso, e.fecha, e.estatus,
           e.idGrupo, e.idProfesor, e.idMateria,
           g.nombre AS grupo, m.nombre AS materia,
           p.nombres, p.apellidoPaterno, p.apellidoMaterno,
           (SELECT COUNT(*) FROM encuesta_alumno ea WHERE ea.idEvaluacion = e.idEvaluacion) AS respondidas
    FROM evaluacion e
    INNER JOIN grupo g ON g.idGrupo = e.idGrupo
    INNER JOIN profesor p ON p.idProfesor = e.idProfesor
    INNER JOIN materia m ON m.idMateria = e.idMateria
"""


@app.route("/evaluaciones")
def evaluaciones():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(CONSULTA_EVALUACIONES + " ORDER BY e.fecha DESC, e.idEvaluacion DESC")
    lista = cursor.fetchall()

    editar = None
    idEditar = request.args.get('editar')
    if idEditar:
        cursor.execute(CONSULTA_EVALUACIONES + " WHERE e.idEvaluacion = %s", (idEditar,))
        editar = cursor.fetchone()
        if editar:
            editar['profesor'] = nombre_profesor(editar)

    cursor.close()
    conexion.close()

    for e in lista:
        e['profesor'] = nombre_profesor(e)

    return render_template("evaluaciones.html", evaluaciones=lista, editar=editar)


@app.route("/modificar_evaluacion", methods=['POST'])
def modificar_evaluacion():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idEvaluacion = request.form.get('idEvaluacion')
    numAlumnos = (request.form.get('numAlumnos') or '').strip()
    clave = (request.form.get('clave') or '').strip()
    regreso = url_for("evaluaciones", editar=idEvaluacion)

    if numAlumnos == '':
        flash('Escribe el número de alumnos.', 'danger')
        return redirect(regreso)

    if not es_entero(numAlumnos) or int(numAlumnos) < 1:
        flash('El número de alumnos debe ser un entero mayor que cero.', 'danger')
        return redirect(regreso)

    if clave == '':
        flash('Escribe la clave de acceso.', 'danger')
        return redirect(regreso)

    if not re.fullmatch(r'[0-9]{4,6}', clave):
        flash('La clave debe tener de 4 a 6 números (solo dígitos). Ejemplo: 4821', 'danger')
        return redirect(regreso)

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    # E-3 No puede ser menor que las encuestas ya respondidas
    cursor.execute("SELECT COUNT(*) AS respondidas FROM encuesta_alumno WHERE idEvaluacion = %s", (idEvaluacion,))
    respondidas = cursor.fetchone()['respondidas']
    if int(numAlumnos) < respondidas:
        cursor.close()
        conexion.close()
        flash(f'El número de alumnos no puede ser menor que las encuestas ya respondidas: {respondidas}.', 'danger')
        return redirect(regreso)

    cursor.execute("UPDATE evaluacion SET numAlumnos = %s, claveAcceso = %s WHERE idEvaluacion = %s",
                   (numAlumnos, clave, idEvaluacion))

    # Si ya se completó el número de alumnos, se cierra
    if int(numAlumnos) == respondidas:
        cursor.execute("UPDATE evaluacion SET estatus = 'Cerrada' WHERE idEvaluacion = %s", (idEvaluacion,))

    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Cambios guardados correctamente.', 'success')
    return redirect(url_for("evaluaciones"))


@app.route("/cerrar_evaluacion", methods=['POST'])
def cerrar_evaluacion():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idEvaluacion = request.form.get('idEvaluacion')

    conexion = get_conexion()
    cursor = conexion.cursor()
    cursor.execute("UPDATE evaluacion SET estatus = 'Cerrada' WHERE idEvaluacion = %s", (idEvaluacion,))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Evaluación cerrada. Los alumnos ya no pueden responderla.', 'success')
    return redirect(url_for("evaluaciones"))


@app.route("/eliminar_evaluacion", methods=['POST'])
def eliminar_evaluacion():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idEvaluacion = request.form.get('idEvaluacion')

    conexion = get_conexion()
    cursor = conexion.cursor()

    # Se borra en orden: respuestas -> encuestas -> evaluación
    cursor.execute("""DELETE FROM respuesta WHERE idEncuesta IN
                      (SELECT idEncuesta FROM encuesta_alumno WHERE idEvaluacion = %s)""", (idEvaluacion,))
    cursor.execute("DELETE FROM encuesta_alumno WHERE idEvaluacion = %s", (idEvaluacion,))
    cursor.execute("DELETE FROM evaluacion WHERE idEvaluacion = %s", (idEvaluacion,))
    conexion.commit()
    cursor.close()
    conexion.close()

    flash('Evaluación eliminada junto con sus encuestas y respuestas.', 'success')
    return redirect(url_for("evaluaciones"))


#=========================================
#==== Alumno: responder (CU08) ===========
#=========================================

# Evaluación abierta y con lugar para más encuestas
def evaluacion_disponible(cursor, idEvaluacion):
    cursor.execute(CONSULTA_EVALUACIONES + " WHERE e.idEvaluacion = %s", (idEvaluacion,))
    e = cursor.fetchone()
    if e is None or e['estatus'] != 'Abierta' or e['respondidas'] >= e['numAlumnos']:
        return None
    e['profesor'] = nombre_profesor(e)
    return e


@app.route("/alumno/evaluaciones")
def alumno_evaluaciones():
    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(CONSULTA_EVALUACIONES + " WHERE e.estatus = 'Abierta' ORDER BY g.nombre")
    lista = []
    for e in cursor.fetchall():
        if e['respondidas'] < e['numAlumnos']:
            e['profesor'] = nombre_profesor(e)
            lista.append(e)
    cursor.close()
    conexion.close()
    return render_template("alumno-evaluaciones.html", evaluaciones=lista)


@app.route("/alumno/clave/<int:idEvaluacion>")
def alumno_clave(idEvaluacion):
    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    evaluacion = evaluacion_disponible(cursor, idEvaluacion)
    cursor.close()
    conexion.close()

    if evaluacion is None:
        flash('Esta evaluación ya no está disponible.', 'danger')
        return redirect(url_for("alumno_evaluaciones"))

    return render_template("alumno-clave.html", evaluacion=evaluacion)


@app.route("/alumno/verificar_clave", methods=['POST'])
def verificar_clave():
    idEvaluacion = request.form.get('idEvaluacion')
    clave = (request.form.get('clave') or '').strip()

    if clave == '':
        flash('Escribe la clave de acceso.', 'danger')
        return redirect(url_for("alumno_clave", idEvaluacion=idEvaluacion))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    evaluacion = evaluacion_disponible(cursor, idEvaluacion)
    cursor.close()
    conexion.close()

    if evaluacion is None:
        flash('Esta evaluación ya no está disponible.', 'danger')
        return redirect(url_for("alumno_evaluaciones"))

    # A1 Clave incorrecta: no se muestran las preguntas
    if clave != evaluacion['claveAcceso']:
        flash('Clave incorrecta.', 'danger')
        return redirect(url_for("alumno_clave", idEvaluacion=idEvaluacion))

    # Se guarda en la sesión que la clave ya fue validada
    session['evaluacionValida'] = evaluacion['idEvaluacion']
    return redirect(url_for("alumno_encuesta", idEvaluacion=evaluacion['idEvaluacion']))


@app.route("/alumno/encuesta/<int:idEvaluacion>")
def alumno_encuesta(idEvaluacion):
    # Sin clave validada no se muestran las preguntas
    if session.get('evaluacionValida') != idEvaluacion:
        return redirect(url_for("alumno_clave", idEvaluacion=idEvaluacion))

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    evaluacion = evaluacion_disponible(cursor, idEvaluacion)
    cursor.execute("SELECT idPregunta, numero, texto FROM pregunta ORDER BY numero")
    preguntas = cursor.fetchall()
    cursor.close()
    conexion.close()

    if evaluacion is None:
        flash('Esta evaluación ya no está disponible.', 'danger')
        return redirect(url_for("alumno_evaluaciones"))

    return render_template("Form-alumnos.html", evaluacion=evaluacion, preguntas=preguntas)


@app.route("/alumno/enviar", methods=['POST'])
def enviar_encuesta():
    idEvaluacion = int(request.form.get('idEvaluacion') or 0)
    comentario = (request.form.get('comentario') or '').strip()

    if session.get('evaluacionValida') != idEvaluacion:
        return redirect(url_for("alumno_clave", idEvaluacion=idEvaluacion))

    regreso = url_for("alumno_encuesta", idEvaluacion=idEvaluacion)

    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute("SELECT idPregunta, numero FROM pregunta ORDER BY numero")
    preguntas = cursor.fetchall()

    # E-4 y E-5 Todas las preguntas con calificación entera de 5 a 10
    calificaciones = []
    faltan = []
    for p in preguntas:
        valor = request.form.get('p' + str(p['idPregunta'])) or ''
        if not es_entero(valor) or int(valor) < 5 or int(valor) > 10:
            faltan.append(str(p['numero']))
        else:
            calificaciones.append((p['idPregunta'], int(valor)))

    if faltan:
        cursor.close()
        conexion.close()
        flash(f'Debes responder las {len(preguntas)} preguntas antes de enviar (del 5 al 10). Faltan: ' + ', '.join(faltan), 'danger')
        return redirect(regreso)

    # E-6 Comentario de máximo 500 caracteres
    if len(comentario) > 500:
        cursor.close()
        conexion.close()
        flash('El comentario no puede pasar de 500 caracteres.', 'danger')
        return redirect(regreso)

    # E-7 La evaluación se cerró mientras respondía
    evaluacion = evaluacion_disponible(cursor, idEvaluacion)
    if evaluacion is None:
        cursor.close()
        conexion.close()
        session.pop('evaluacionValida', None)
        flash('Esta evaluación ya no está disponible.', 'danger')
        return redirect(url_for("alumno_evaluaciones"))

    # Promedio de las calificaciones y número consecutivo de alumno
    suma = 0
    for c in calificaciones:
        suma += c[1]
    promedio = round(suma / len(calificaciones), 2)

    cursor.execute("SELECT IFNULL(MAX(numAlumno), 0) + 1 AS siguiente FROM encuesta_alumno WHERE idEvaluacion = %s", (idEvaluacion,))
    numAlumno = cursor.fetchone()['siguiente']

    if comentario == '':
        comentario = None

    cursor.execute("""INSERT INTO encuesta_alumno (idEvaluacion, numAlumno, promedio, comentario, fechaHora)
                      VALUES (%s, %s, %s, %s, %s)""",
                   (idEvaluacion, numAlumno, promedio, comentario, datetime.now()))
    idEncuesta = cursor.lastrowid

    for c in calificaciones:
        cursor.execute("INSERT INTO respuesta (idEncuesta, idPregunta, calificacion) VALUES (%s, %s, %s)",
                       (idEncuesta, c[0], c[1]))

    # Si ya respondieron todos, la evaluación se cierra
    if evaluacion['respondidas'] + 1 >= evaluacion['numAlumnos']:
        cursor.execute("UPDATE evaluacion SET estatus = 'Cerrada' WHERE idEvaluacion = %s", (idEvaluacion,))

    conexion.commit()
    cursor.close()
    conexion.close()

    session.pop('evaluacionValida', None)
    return redirect(url_for("gracias"))


@app.route("/alumno/gracias")
def gracias():
    return render_template("gracias.html")


#=========================================
#==== Resultados y reporte (CU09, CU10) ==
#=========================================

# Arma los resultados de las evaluaciones que cumplen con los filtros
def obtener_resultados(idGrupo, idProfesor, idMateria):
    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)

    consulta = CONSULTA_EVALUACIONES + " WHERE 1 = 1"
    parametros = []
    if idGrupo:
        consulta += " AND e.idGrupo = %s"
        parametros.append(idGrupo)
    if idProfesor:
        consulta += " AND e.idProfesor = %s"
        parametros.append(idProfesor)
    if idMateria:
        consulta += " AND e.idMateria = %s"
        parametros.append(idMateria)
    consulta += " ORDER BY e.fecha, g.nombre"

    cursor.execute(consulta, tuple(parametros))
    lista = cursor.fetchall()

    cursor.execute("SELECT idPregunta, numero FROM pregunta ORDER BY numero")
    preguntas = cursor.fetchall()

    resultados = []
    for e in lista:
        e['profesor'] = nombre_profesor(e)

        # Encuestas de la evaluación
        cursor.execute("""SELECT idEncuesta, numAlumno, promedio, comentario
                          FROM encuesta_alumno WHERE idEvaluacion = %s ORDER BY numAlumno""",
                       (e['idEvaluacion'],))
        encuestas = cursor.fetchall()

        # Calificaciones de cada alumno por pregunta
        alumnos = []
        for enc in encuestas:
            cursor.execute("SELECT idPregunta, calificacion FROM respuesta WHERE idEncuesta = %s", (enc['idEncuesta'],))
            respuestas = {}
            for r in cursor.fetchall():
                respuestas[r['idPregunta']] = r['calificacion']
            alumnos.append({
                'numAlumno': enc['numAlumno'],
                'calificaciones': [respuestas.get(p['idPregunta']) for p in preguntas],
                'promedio': float(enc['promedio'])
            })

        # Promedio de cada pregunta
        promediosPregunta = []
        for i in range(len(preguntas)):
            valores = [a['calificaciones'][i] for a in alumnos if a['calificaciones'][i] is not None]
            if valores:
                promediosPregunta.append(sum(valores) / len(valores))
            else:
                promediosPregunta.append(None)

        # Promedio general = promedio de los promedios por alumno
        promedioGeneral = None
        if alumnos:
            promedioGeneral = sum(a['promedio'] for a in alumnos) / len(alumnos)

        e['alumnos'] = alumnos
        e['promediosPregunta'] = promediosPregunta
        e['promedioGeneral'] = promedioGeneral
        e['comentarios'] = [enc['comentario'] for enc in encuestas if enc['comentario']]
        resultados.append(e)

    # Promedio general del profesor (cuando se filtró por profesor)
    promedioProfesor = None
    nombreProfesor = None
    if idProfesor:
        cursor.execute("""SELECT AVG(ea.promedio) AS promedio
                          FROM encuesta_alumno ea
                          INNER JOIN evaluacion e ON e.idEvaluacion = ea.idEvaluacion
                          WHERE e.idProfesor = %s""", (idProfesor,))
        fila = cursor.fetchone()
        if fila['promedio'] is not None:
            promedioProfesor = float(fila['promedio'])
        cursor.execute("SELECT nombres, apellidoPaterno, apellidoMaterno FROM profesor WHERE idProfesor = %s", (idProfesor,))
        p = cursor.fetchone()
        if p:
            nombreProfesor = nombre_profesor(p)

    cursor.close()
    conexion.close()
    return resultados, preguntas, promedioProfesor, nombreProfesor


@app.route("/resultados")
def resultados():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idGrupo = request.args.get('grupo') or ''
    idProfesor = request.args.get('profesor') or ''
    idMateria = request.args.get('materia') or ''

    # Listas para los filtros
    conexion = get_conexion()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT idGrupo, nombre FROM grupo ORDER BY nombre")
    grupos = cursor.fetchall()
    cursor.execute("SELECT idProfesor, nombres, apellidoPaterno, apellidoMaterno FROM profesor ORDER BY apellidoPaterno, nombres")
    profesores = cursor.fetchall()
    cursor.execute("SELECT idMateria, nombre FROM materia ORDER BY nombre")
    materias = cursor.fetchall()
    cursor.close()
    conexion.close()

    for p in profesores:
        p['nombreCompleto'] = nombre_profesor(p)

    lista, preguntas, promedioProfesor, nombreProfesor = obtener_resultados(idGrupo, idProfesor, idMateria)

    return render_template("resultados.html", grupos=grupos, profesores=profesores, materias=materias,
                           resultados=lista, preguntas=preguntas,
                           promedioProfesor=promedioProfesor, nombreProfesor=nombreProfesor,
                           filtro={'grupo': idGrupo, 'profesor': idProfesor, 'materia': idMateria})


@app.route("/reporte")
def reporte():
    if 'usuario' not in session:
        return redirect(url_for("frmLogin"))

    idGrupo = request.args.get('grupo') or ''
    idProfesor = request.args.get('profesor') or ''
    idMateria = request.args.get('materia') or ''

    lista, preguntas, promedioProfesor, nombreProfesor = obtener_resultados(idGrupo, idProfesor, idMateria)

    # E-1 Sin resultados con información no hay reporte
    conEncuestas = [e for e in lista if e['alumnos']]
    if not conEncuestas:
        flash('Primero consulta resultados con información para generar el reporte.', 'danger')
        return redirect(url_for("resultados", grupo=idGrupo, profesor=idProfesor, materia=idMateria))

    return render_template("reporte.html", resultados=conEncuestas, preguntas=preguntas,
                           promedioProfesor=promedioProfesor, nombreProfesor=nombreProfesor,
                           fecha=date.today().strftime('%d/%m/%Y'))


if __name__ == "__main__":
    app.run(debug=True)
