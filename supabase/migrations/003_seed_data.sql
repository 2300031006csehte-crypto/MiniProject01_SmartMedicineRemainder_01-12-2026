-- MediPal – Smart Medicine Reminder
-- Migration 003: Sample Seed Data (Idempotent Development Seed)
-- Note: Run this AFTER creating at least one patient and one caregiver user via Supabase Auth
-- or adjust the emails below to match your test Supabase Auth accounts.

DO $$
DECLARE
    v_patient_profile_id UUID;
    v_caregiver_profile_id UUID;
    v_patient_id UUID;
    v_caregiver_id UUID;
    v_med_metformin UUID;
    v_med_lisinopril UUID;
    v_med_atorvastatin UUID;
    v_rx_metformin UUID;
    v_rx_lisinopril UUID;
    v_rx_atorvastatin UUID;
    v_rem_1 UUID;
    v_rem_2 UUID;
    v_rem_3 UUID;
BEGIN
    SELECT id INTO v_patient_profile_id FROM public.profiles WHERE role = 'patient' ORDER BY created_at LIMIT 1;
    SELECT id INTO v_caregiver_profile_id FROM public.profiles WHERE role = 'caregiver' ORDER BY created_at LIMIT 1;

    IF v_patient_profile_id IS NULL THEN
        RAISE NOTICE 'No patient profile found in public.profiles. Register a patient account first before running seed data.';
        RETURN;
    END IF;

    SELECT id INTO v_patient_id FROM public.patients WHERE profile_id = v_patient_profile_id;

    IF v_caregiver_profile_id IS NOT NULL THEN
        SELECT id INTO v_caregiver_id FROM public.caregivers WHERE profile_id = v_caregiver_profile_id;
        IF v_caregiver_id IS NOT NULL THEN
            INSERT INTO public.caregiver_patients (caregiver_id, patient_id, relationship, status)
            VALUES (v_caregiver_id, v_patient_id, 'Daughter / Primary Caregiver', 'accepted')
            ON CONFLICT DO NOTHING;
        END IF;
    END IF;

    -- Sample Medicines
    INSERT INTO public.medicines (id, patient_id, name, type, instructions)
    VALUES
        (gen_random_uuid(), v_patient_id, 'Metformin', 'tablet', 'Take with a full glass of water right after breakfast and dinner.'),
        (gen_random_uuid(), v_patient_id, 'Lisinopril', 'tablet', 'Take once daily in the morning. Stand up slowly if feeling dizzy.'),
        (gen_random_uuid(), v_patient_id, 'Atorvastatin', 'tablet', 'Take once daily in the evening before bedtime.')
    ON CONFLICT DO NOTHING;

    SELECT id INTO v_med_metformin FROM public.medicines WHERE patient_id = v_patient_id AND name = 'Metformin' LIMIT 1;
    SELECT id INTO v_med_lisinopril FROM public.medicines WHERE patient_id = v_patient_id AND name = 'Lisinopril' LIMIT 1;
    SELECT id INTO v_med_atorvastatin FROM public.medicines WHERE patient_id = v_patient_id AND name = 'Atorvastatin' LIMIT 1;

    -- Sample Prescriptions
    INSERT INTO public.prescriptions (id, patient_id, medicine_id, dosage, frequency, schedule_type, scheduled_times, days_of_week, start_date, end_date, notes, status)
    VALUES
        (gen_random_uuid(), v_patient_id, v_med_metformin, '500 mg', 'Twice daily', 'daily', '["08:00", "20:00"]'::jsonb, '[]'::jsonb, CURRENT_DATE - INTERVAL '14 days', CURRENT_DATE + INTERVAL '60 days', 'Blood sugar management', 'active'),
        (gen_random_uuid(), v_patient_id, v_med_lisinopril, '10 mg', 'Once daily', 'daily', '["09:00"]'::jsonb, '[]'::jsonb, CURRENT_DATE - INTERVAL '14 days', CURRENT_DATE + INTERVAL '90 days', 'Blood pressure support', 'active'),
        (gen_random_uuid(), v_patient_id, v_med_atorvastatin, '20 mg', 'Once daily (evening)', 'daily', '["21:00"]'::jsonb, '[]'::jsonb, CURRENT_DATE - INTERVAL '14 days', CURRENT_DATE + INTERVAL '90 days', 'Cholesterol management', 'active')
    ON CONFLICT DO NOTHING;

    SELECT id INTO v_rx_metformin FROM public.prescriptions WHERE patient_id = v_patient_id AND medicine_id = v_med_metformin LIMIT 1;
    SELECT id INTO v_rx_lisinopril FROM public.prescriptions WHERE patient_id = v_patient_id AND medicine_id = v_med_lisinopril LIMIT 1;
    SELECT id INTO v_rx_atorvastatin FROM public.prescriptions WHERE patient_id = v_patient_id AND medicine_id = v_med_atorvastatin LIMIT 1;

    -- Sample Reminders for yesterday and today
    INSERT INTO public.reminders (id, prescription_id, scheduled_at, status)
    VALUES
        (gen_random_uuid(), v_rx_metformin, (CURRENT_DATE - INTERVAL '1 day') + TIME '08:00', 'taken'),
        (gen_random_uuid(), v_rx_metformin, (CURRENT_DATE - INTERVAL '1 day') + TIME '20:00', 'missed'),
        (gen_random_uuid(), v_rx_lisinopril, CURRENT_DATE + TIME '09:00', 'taken'),
        (gen_random_uuid(), v_rx_metformin, CURRENT_DATE + TIME '20:00', 'pending'),
        (gen_random_uuid(), v_rx_atorvastatin, CURRENT_DATE + TIME '21:00', 'pending')
    ON CONFLICT (prescription_id, scheduled_at) DO NOTHING;

    SELECT id INTO v_rem_1 FROM public.reminders WHERE prescription_id = v_rx_metformin AND status = 'taken' LIMIT 1;
    SELECT id INTO v_rem_2 FROM public.reminders WHERE prescription_id = v_rx_metformin AND status = 'missed' LIMIT 1;
    SELECT id INTO v_rem_3 FROM public.reminders WHERE prescription_id = v_rx_lisinopril AND status = 'taken' LIMIT 1;

    IF v_rem_1 IS NOT NULL THEN
        INSERT INTO public.medication_logs (reminder_id, patient_id, action, action_time, notes)
        VALUES (v_rem_1, v_patient_id, 'taken', (CURRENT_DATE - INTERVAL '1 day') + TIME '08:12', 'Taken after breakfast');
    END IF;
    IF v_rem_2 IS NOT NULL THEN
        INSERT INTO public.medication_logs (reminder_id, patient_id, action, action_time, notes)
        VALUES (v_rem_2, v_patient_id, 'missed', (CURRENT_DATE - INTERVAL '1 day') + TIME '21:05', 'Marked missed after grace period');
    END IF;
    IF v_rem_3 IS NOT NULL THEN
        INSERT INTO public.medication_logs (reminder_id, patient_id, action, action_time, notes)
        VALUES (v_rem_3, v_patient_id, 'taken', CURRENT_DATE + TIME '09:05', 'Taken on time');
    END IF;

    -- Sample AI Insight
    INSERT INTO public.ai_insights (patient_id, insight_type, insight_text, date_range_start, date_range_end)
    VALUES (
        v_patient_id,
        'weekly_summary',
        'Morning doses show strong consistency. Evening doses after 8:00 PM had occasional misses—setting an extra chime or pairing with dinner cleanup can help keep evenings on track.',
        CURRENT_DATE - INTERVAL '7 days',
        CURRENT_DATE
    );
END $$;
