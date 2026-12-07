-- =====================================================
-- Datos de prueba: materias, profesores y su asignación
-- Ejecutar UNA sola vez, después de BD_Encuestas.sql
-- =====================================================
USE BD_Encuestas;

-- Materias
INSERT INTO materia (nombre, estatus) VALUES
('Aplicaciones WEB', 'Activo'),
('Estructura de Datos', 'Activo'),
('Desarrollo de Aplicaciones Moviles', 'Activo'),
('Inglés IV', 'Activo'),
('Ética Profesional', 'Activo'),
('Cálculo de Varias Variables', 'Activo'),
('Análisis y Diseño de Software', 'Activo');

-- Profesores (nombres, apellido paterno, apellido materno)
INSERT INTO profesor (nombres, apellidoPaterno, apellidoMaterno, estatus) VALUES
('Ricardo',      'Muro',      'Gomez',   'Activo'),
('Apolinar',     'Trejo',     'Cuevas',  'Activo'),
('Anastacio',    'Rodriguez', 'Garcia',  'Activo'),
('Jaime Omar',   'Cuellar',   'Monzón',  'Activo'),
('Erika',        'Vazquez',   'Juarez',  'Activo'),
('Ricardo',      'Ramirez',   'Esparza', 'Activo'),
('Maria Teresa', 'Diaz',      'Robledo', 'Activo');

-- Asignar a cada profesor su materia (se buscan los id por nombre)
INSERT INTO profesor_materia (idProfesor, idMateria)
SELECT p.idProfesor, m.idMateria FROM profesor p, materia m
WHERE p.apellidoPaterno = 'Muro' AND p.nombres = 'Ricardo' AND m.nombre = 'Aplicaciones WEB';

INSERT INTO profesor_materia (idProfesor, idMateria)
SELECT p.idProfesor, m.idMateria FROM profesor p, materia m
WHERE p.apellidoPaterno = 'Trejo' AND p.nombres = 'Apolinar' AND m.nombre = 'Estructura de Datos';

INSERT INTO profesor_materia (idProfesor, idMateria)
SELECT p.idProfesor, m.idMateria FROM profesor p, materia m
WHERE p.apellidoPaterno = 'Rodriguez' AND p.nombres = 'Anastacio' AND m.nombre = 'Desarrollo de Aplicaciones Moviles';

INSERT INTO profesor_materia (idProfesor, idMateria)
SELECT p.idProfesor, m.idMateria FROM profesor p, materia m
WHERE p.apellidoPaterno = 'Cuellar' AND p.nombres = 'Jaime Omar' AND m.nombre = 'Inglés IV';

INSERT INTO profesor_materia (idProfesor, idMateria)
SELECT p.idProfesor, m.idMateria FROM profesor p, materia m
WHERE p.apellidoPaterno = 'Vazquez' AND p.nombres = 'Erika' AND m.nombre = 'Ética Profesional';

INSERT INTO profesor_materia (idProfesor, idMateria)
SELECT p.idProfesor, m.idMateria FROM profesor p, materia m
WHERE p.apellidoPaterno = 'Ramirez' AND p.nombres = 'Ricardo' AND m.nombre = 'Cálculo de Varias Variables';

INSERT INTO profesor_materia (idProfesor, idMateria)
SELECT p.idProfesor, m.idMateria FROM profesor p, materia m
WHERE p.apellidoPaterno = 'Diaz' AND p.nombres = 'Maria Teresa' AND m.nombre = 'Análisis y Diseño de Software';

-- Revisión: deben salir 7 filas
SELECT m.nombre AS Asignatura,
       CONCAT(p.apellidoPaterno, ' ', p.apellidoMaterno, ' ', p.nombres) AS Profesor
FROM profesor_materia pm
INNER JOIN profesor p ON p.idProfesor = pm.idProfesor
INNER JOIN materia m ON m.idMateria = pm.idMateria
ORDER BY m.nombre;
