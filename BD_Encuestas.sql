-- =====================================================
-- Base de datos del Sistema de Evaluación Docente
-- Sigue el diccionario de datos de la documentación.
-- Si ya tienen la base creada con otro nombre, cambien
-- el nombre en get_conexion() de app.py.
-- =====================================================

CREATE DATABASE IF NOT EXISTS BD_Encuestas
    CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE BD_Encuestas;

CREATE TABLE administrador (
    idAdministrador INT AUTO_INCREMENT PRIMARY KEY,
    usuario         VARCHAR(50)  NOT NULL UNIQUE,
    password        VARCHAR(255) NOT NULL,          -- se guarda cifrada
    nombre          VARCHAR(150) NOT NULL
);

CREATE TABLE grupo (
    idGrupo         INT AUTO_INCREMENT PRIMARY KEY,
    nombre          VARCHAR(20) NOT NULL UNIQUE,
    cantidadAlumnos TINYINT UNSIGNED NOT NULL,
    CHECK (cantidadAlumnos BETWEEN 0 AND 99)
);

CREATE TABLE profesor (
    idProfesor      INT AUTO_INCREMENT PRIMARY KEY,
    nombres         VARCHAR(35) NOT NULL,
    apellidoPaterno VARCHAR(30) NOT NULL,
    apellidoMaterno VARCHAR(30) NULL,
    estatus         VARCHAR(20) DEFAULT 'Activo'
);

CREATE TABLE materia (
    idMateria INT AUTO_INCREMENT PRIMARY KEY,
    nombre    VARCHAR(100) NOT NULL UNIQUE,
    estatus   VARCHAR(20) DEFAULT 'Activo'
);

CREATE TABLE profesor_materia (
    idProfesor INT NOT NULL,
    idMateria  INT NOT NULL,
    PRIMARY KEY (idProfesor, idMateria),
    FOREIGN KEY (idProfesor) REFERENCES profesor(idProfesor),
    FOREIGN KEY (idMateria)  REFERENCES materia(idMateria)
);

CREATE TABLE pregunta (
    idPregunta INT AUTO_INCREMENT PRIMARY KEY,
    numero     INT NOT NULL UNIQUE,
    texto      VARCHAR(300) NOT NULL UNIQUE,
    CHECK (numero >= 1)
);

CREATE TABLE evaluacion (
    idEvaluacion    INT AUTO_INCREMENT PRIMARY KEY,
    idAdministrador INT NOT NULL,
    idProfesor      INT NOT NULL,
    idMateria       INT NOT NULL,
    idGrupo         INT NOT NULL,
    numAlumnos      INT NOT NULL,
    claveAcceso     VARCHAR(10) NOT NULL,
    fecha           DATE NOT NULL,                  -- día en que se aplica
    horaInicio      TIME NOT NULL,                  -- desde qué hora pueden responder
    horaFin         TIME NOT NULL,                  -- hasta qué hora pueden responder
    estatus         VARCHAR(20) DEFAULT 'Abierta',
    CHECK (numAlumnos > 0),
    CHECK (horaFin > horaInicio),
    FOREIGN KEY (idAdministrador) REFERENCES administrador(idAdministrador),
    FOREIGN KEY (idProfesor, idMateria) REFERENCES profesor_materia(idProfesor, idMateria),
    FOREIGN KEY (idGrupo) REFERENCES grupo(idGrupo)
);

CREATE TABLE encuesta_alumno (
    idEncuesta   INT AUTO_INCREMENT PRIMARY KEY,
    idEvaluacion INT NOT NULL,
    numAlumno    INT NOT NULL,
    promedio     DECIMAL(4,2) NOT NULL,
    comentario   VARCHAR(500) NULL,
    fechaHora    DATETIME NOT NULL,
    UNIQUE (idEvaluacion, numAlumno),
    FOREIGN KEY (idEvaluacion) REFERENCES evaluacion(idEvaluacion)
);

CREATE TABLE respuesta (
    idRespuesta  INT AUTO_INCREMENT PRIMARY KEY,
    idEncuesta   INT NOT NULL,
    idPregunta   INT NOT NULL,
    calificacion INT NOT NULL,
    CHECK (calificacion BETWEEN 5 AND 10),
    UNIQUE (idEncuesta, idPregunta),
    FOREIGN KEY (idEncuesta) REFERENCES encuesta_alumno(idEncuesta),
    FOREIGN KEY (idPregunta) REFERENCES pregunta(idPregunta) ON DELETE RESTRICT
);

-- =====================================================
-- Datos iniciales
-- =====================================================

-- Administrador de prueba
-- usuario: admin   contraseña: Admin123
-- (la contraseña va cifrada con werkzeug, igual que la guarda app.py)
INSERT INTO administrador (usuario, password, nombre) VALUES
('admin',
 'pbkdf2:sha256:1000000$LKD8MtWyntsL5EN5$9b75a78ecbf65c22236bfcae2a8368cfc2e58b0163719d8397e89d11992fb87e',
 'Administrador del Sistema');

-- Las 12 preguntas establecidas
INSERT INTO pregunta (numero, texto) VALUES
(1,  'El profesor expone los contenidos y prácticas de su asignatura de manera clara, gradual y congruente.'),
(2,  'El profesor proporciona orientación y apoyo a los alumnos con problemas de aprendizaje.'),
(3,  'Propicia un ambiente de confianza y de participación durante la clase.'),
(4,  'Establece controles de evaluación del aprendizaje considerando: exámenes parciales, participación, trabajos, prácticas, etc.'),
(5,  'El profesor da seguimiento al programa, considerando los propósitos y contenidos, a fin de lograr el saber, el saber hacer y el saber ser.'),
(6,  'El profesor emplea métodos didácticos (gráficas, folletos, acetatos, ilustraciones, dinámicas de grupo o trabajos en equipo) para facilitar la comprensión de los temas.'),
(7,  'El profesor proporciona mayores referencias sobre los temas que se les dificultan a los alumnos.'),
(8,  'El profesor responde todas las preguntas formuladas por los alumnos.'),
(9,  'El profesor muestra disposición para atender a los alumnos dentro y fuera de clase para resolver y aclarar preguntas o dudas en temas que te interesen.'),
(10, 'El nivel de dificultad de los ejemplos de clase es congruente con el de los exámenes.'),
(11, 'El profesor entra a tiempo a clase.'),
(12, 'El profesor fomenta el auto-aprendizaje o actividades de lectura.');
