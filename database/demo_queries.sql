-- ============================================================================
-- CareChart - Workbench demo queries
-- Open in MySQL Workbench: File > Open SQL Script.
-- Run ONE query at a time: click inside it, then press Cmd + Enter.
-- Each demo: run the query BEFORE the action in the app, then run it AGAIN after.
-- ============================================================================

USE carechart;


-- ----------------------------------------------------------------------------
-- DEMO 1: Doctor writes a prescription  (app runs an INSERT)
-- In the app: log in as drsmith, open Patricia Miller's chart (admission 4),
-- click + Write Prescription, and save one.
-- Before: 1 row (Metoprolol).  After: 2 rows, the new one on top with end_date NULL (active).
-- ----------------------------------------------------------------------------
SELECT rx.prescription_id, p.first_name, p.last_name, m.name AS medication,
       rx.dose, m.dosage_unit, rx.frequency, rx.start_date, rx.end_date
FROM Prescription rx
JOIN Admission a ON rx.admission_id = a.admission_id
JOIN Patient p ON a.patient_id = p.patient_id
JOIN Medication m ON rx.medication_id = m.medication_id
WHERE rx.admission_id = 4
ORDER BY rx.prescription_id DESC;


-- ----------------------------------------------------------------------------
-- DEMO 2: Doctor discharges a patient  (app runs an UPDATE, not a DELETE)
-- In the app: as drsmith, open Daniel Taylor's chart (admission 9),
-- click Discharge Patient.
-- ----------------------------------------------------------------------------

-- 2a. Daniel Taylor's admission row.
-- Before: discharge_date is NULL.  After: still 1 row, discharge_date = the time you clicked.
SELECT a.admission_id, p.first_name, p.last_name, a.admit_date, a.discharge_date
FROM Admission a
JOIN Patient p ON a.patient_id = p.patient_id
WHERE a.admission_id = 9;

-- 2b. Dr. Smith's dashboard (the app's exact query, with 1 = Dr. Smith).
-- Before: 4 rows.  After: 3 rows (Daniel Taylor filtered out by IS NULL).
SELECT a.admission_id, p.first_name, p.last_name, r.room_number,
       s.level_name, a.admit_date
FROM Admission a
JOIN Patient p ON a.patient_id = p.patient_id
LEFT JOIN Room r ON a.room_id = r.room_id
JOIN Severity s ON a.severity_id = s.severity_id
WHERE a.doctor_id = 1 AND a.discharge_date IS NULL
ORDER BY s.priority, a.admit_date;


-- ----------------------------------------------------------------------------
-- DEMO 3: Nurse records vitals  (app runs an INSERT; one save changes 3 things)
-- In the app: log in as nkim, open Ethan Wilson's chart (admission 7),
-- fill in Record Vitals, and save.
-- ----------------------------------------------------------------------------

-- 3a. Nurse Kim's dashboard (the app's exact query, with 6 = Grace Kim).
-- Before: Ethan Wilson's last_vitals is from early this morning.
-- After: Ethan's last_vitals = right now.
SELECT a.admission_id, p.first_name, p.last_name, r.room_number,
       s.level_name, p.allergies,
       (SELECT MAX(v.recorded_at)
        FROM Vitals v
        WHERE v.admission_id = a.admission_id) AS last_vitals
FROM Admission a
JOIN Patient p ON a.patient_id = p.patient_id
LEFT JOIN Room r ON a.room_id = r.room_id
JOIN Severity s ON a.severity_id = s.severity_id
WHERE a.nurse_id = 6 AND a.discharge_date IS NULL
ORDER BY s.priority, a.admit_date;

-- 3b. Ethan Wilson's vitals history.
-- Before: 2 rows.  After: 3 rows; new one on top with nurse_id 6 and
-- recorded_at = now (filled in by DEFAULT CURRENT_TIMESTAMP).
SELECT * FROM Vitals WHERE admission_id = 7 ORDER BY recorded_at DESC;

-- 3c. "Patients needing vitals" report (the app's exact query from reports()).
-- Before: Ethan Wilson is on the list.  After: Ethan is gone.
SELECT a.admission_id, p.first_name, p.last_name, r.room_number, s.level_name
FROM Admission a
JOIN Patient p ON a.patient_id = p.patient_id
LEFT JOIN Room r ON a.room_id = r.room_id
JOIN Severity s ON a.severity_id = s.severity_id
WHERE a.discharge_date IS NULL
  AND a.admission_id NOT IN (SELECT v.admission_id
                             FROM Vitals v
                             WHERE v.recorded_at >= NOW() - INTERVAL 4 HOUR)
ORDER BY s.priority;

-- 3d. Every patient Nurse Kim has ever had, including discharged.
-- 6 rows: 3 current + 3 discharged. Sophia Martinez appears twice (a repeat visit).
SELECT a.admission_id, p.first_name, p.last_name, a.reason, a.discharge_date
FROM Admission a
JOIN Patient p ON a.patient_id = p.patient_id
WHERE a.nurse_id = 6
ORDER BY a.admission_id;


-- ----------------------------------------------------------------------------
-- DEMO 4: Doctor writes a note  (app runs an INSERT)
-- In the app: log in as drsmith, open Daniel Taylor's chart (admission 9),
-- type a note in Doctor's Notes, and click Save Note.
-- Before: 0 rows.  After: 1 row, created_at = the time you clicked
-- (filled in by DEFAULT CURRENT_TIMESTAMP).
-- ----------------------------------------------------------------------------
SELECT n.note_id, p.first_name, p.last_name, n.note_text, n.created_at,
       CONCAT(doc.first_name, ' ', doc.last_name) AS doctor_name
FROM DoctorNote n
JOIN Admission a ON n.admission_id = a.admission_id
JOIN Patient p ON a.patient_id = p.patient_id
JOIN Staff doc ON n.doctor_id = doc.staff_id
WHERE n.admission_id = 9
ORDER BY n.created_at DESC, n.note_id DESC;


-- ----------------------------------------------------------------------------
-- BONUS: The database rejects impossible data (CHECK constraint)
-- Run this one on its own. Expected: "Check constraint ... is violated",
-- and nothing is saved (run 3b again: no new row).
-- ----------------------------------------------------------------------------
INSERT INTO Vitals (admission_id, nurse_id, temperature, heart_rate,
                    systolic_bp, diastolic_bp, oxygen_level)
VALUES (7, 6, 150, 90, 100, 65, 99);
