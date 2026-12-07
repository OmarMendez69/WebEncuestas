-- =====================================================
-- Agrega la hora de inicio y de fin a las evaluaciones.
-- Ejecútenlo UNA vez en la base que ya tienen creada
-- (si crean la base desde cero con BD_Encuestas.sql, no hace falta).
-- Las evaluaciones que ya existían quedan disponibles todo el día;
-- pueden cambiarles el horario con el botón Modificar.
-- =====================================================
USE BD_Encuestas;

ALTER TABLE evaluacion
    ADD COLUMN horaInicio TIME NOT NULL DEFAULT '00:00:00' AFTER fecha,
    ADD COLUMN horaFin    TIME NOT NULL DEFAULT '23:59:59' AFTER horaInicio,
    ADD CONSTRAINT chk_evaluacion_horario CHECK (horaFin > horaInicio);
