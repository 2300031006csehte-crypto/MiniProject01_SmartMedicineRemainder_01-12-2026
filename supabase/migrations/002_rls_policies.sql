-- MediPal – Smart Medicine Reminder
-- Migration 002: Row Level Security (RLS) Policies

-- Helper functions (SECURITY DEFINER to avoid recursive RLS lookups)
CREATE OR REPLACE FUNCTION public.current_patient_id()
RETURNS UUID
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT id FROM public.patients WHERE profile_id = auth.uid() LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.current_caregiver_id()
RETURNS UUID
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT id FROM public.caregivers WHERE profile_id = auth.uid() LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.is_patient_owner(target_patient_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.patients p
        WHERE p.id = target_patient_id
          AND p.profile_id = auth.uid()
    );
$$;

CREATE OR REPLACE FUNCTION public.is_accepted_caregiver(target_patient_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.caregiver_patients cp
        JOIN public.caregivers c ON c.id = cp.caregiver_id
        WHERE cp.patient_id = target_patient_id
          AND cp.status = 'accepted'
          AND c.profile_id = auth.uid()
    );
$$;

CREATE OR REPLACE FUNCTION public.can_access_patient(target_patient_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT public.is_patient_owner(target_patient_id)
        OR public.is_accepted_caregiver(target_patient_id);
$$;

-- Enable RLS on all tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.patients ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.caregivers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.caregiver_patients ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medicines ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.prescriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reminders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medication_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_insights ENABLE ROW LEVEL SECURITY;

-- 1. profiles policies
CREATE POLICY profiles_select_own_or_linked
    ON public.profiles FOR SELECT
    USING (
        id = auth.uid()
        OR EXISTS (
            SELECT 1
            FROM public.patients p
            WHERE p.profile_id = profiles.id
              AND public.is_accepted_caregiver(p.id)
        )
        OR EXISTS (
            SELECT 1
            FROM public.caregivers c
            JOIN public.caregiver_patients cp ON cp.caregiver_id = c.id
            JOIN public.patients p ON p.id = cp.patient_id
            WHERE c.profile_id = profiles.id
              AND p.profile_id = auth.uid()
              AND cp.status IN ('pending', 'accepted')
        )
    );

CREATE POLICY profiles_update_own_no_role_change
    ON public.profiles FOR UPDATE
    USING (id = auth.uid())
    WITH CHECK (
        id = auth.uid()
        AND role = (SELECT p.role FROM public.profiles p WHERE p.id = auth.uid())
    );

-- 2. patients policies
CREATE POLICY patients_select_own_or_accepted_caregiver
    ON public.patients FOR SELECT
    USING (
        profile_id = auth.uid()
        OR public.is_accepted_caregiver(id)
    );

CREATE POLICY patients_update_own
    ON public.patients FOR UPDATE
    USING (profile_id = auth.uid())
    WITH CHECK (profile_id = auth.uid());

-- 3. caregivers policies
CREATE POLICY caregivers_select_own_or_linked_patient
    ON public.caregivers FOR SELECT
    USING (
        profile_id = auth.uid()
        OR EXISTS (
            SELECT 1
            FROM public.caregiver_patients cp
            JOIN public.patients p ON p.id = cp.patient_id
            WHERE cp.caregiver_id = caregivers.id
              AND p.profile_id = auth.uid()
              AND cp.status IN ('pending', 'accepted')
        )
    );

-- 4. caregiver_patients policies
CREATE POLICY caregiver_patients_select_participants
    ON public.caregiver_patients FOR SELECT
    USING (
        caregiver_id = public.current_caregiver_id()
        OR patient_id = public.current_patient_id()
    );

-- Caregivers can only create pending link requests for themselves
CREATE POLICY caregiver_patients_insert_caregiver_pending
    ON public.caregiver_patients FOR INSERT
    WITH CHECK (
        caregiver_id = public.current_caregiver_id()
        AND status = 'pending'
    );

-- Patients can accept or revoke links for themselves; caregivers can only revoke their own links
CREATE POLICY caregiver_patients_update_participants
    ON public.caregiver_patients FOR UPDATE
    USING (
        patient_id = public.current_patient_id()
        OR caregiver_id = public.current_caregiver_id()
    )
    WITH CHECK (
        (patient_id = public.current_patient_id() AND status IN ('accepted', 'revoked'))
        OR (caregiver_id = public.current_caregiver_id() AND status = 'revoked')
    );

CREATE POLICY caregiver_patients_delete_participants
    ON public.caregiver_patients FOR DELETE
    USING (
        patient_id = public.current_patient_id()
        OR caregiver_id = public.current_caregiver_id()
    );

-- 5. medicines policies
CREATE POLICY medicines_select_patient_or_caregiver
    ON public.medicines FOR SELECT
    USING (public.can_access_patient(patient_id));

CREATE POLICY medicines_insert_patient
    ON public.medicines FOR INSERT
    WITH CHECK (public.is_patient_owner(patient_id));

CREATE POLICY medicines_update_patient
    ON public.medicines FOR UPDATE
    USING (public.is_patient_owner(patient_id))
    WITH CHECK (public.is_patient_owner(patient_id));

CREATE POLICY medicines_delete_patient
    ON public.medicines FOR DELETE
    USING (public.is_patient_owner(patient_id));

-- 6. prescriptions policies
CREATE POLICY prescriptions_select_patient_or_caregiver
    ON public.prescriptions FOR SELECT
    USING (public.can_access_patient(patient_id));

CREATE POLICY prescriptions_insert_patient
    ON public.prescriptions FOR INSERT
    WITH CHECK (public.is_patient_owner(patient_id));

CREATE POLICY prescriptions_update_patient
    ON public.prescriptions FOR UPDATE
    USING (public.is_patient_owner(patient_id))
    WITH CHECK (public.is_patient_owner(patient_id));

CREATE POLICY prescriptions_delete_patient
    ON public.prescriptions FOR DELETE
    USING (public.is_patient_owner(patient_id));

-- 7. reminders policies
CREATE POLICY reminders_select_patient_or_caregiver
    ON public.reminders FOR SELECT
    USING (
        EXISTS (
            SELECT 1
            FROM public.prescriptions pr
            WHERE pr.id = reminders.prescription_id
              AND public.can_access_patient(pr.patient_id)
        )
    );

CREATE POLICY reminders_insert_patient
    ON public.reminders FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.prescriptions pr
            WHERE pr.id = reminders.prescription_id
              AND public.is_patient_owner(pr.patient_id)
        )
    );

CREATE POLICY reminders_update_patient
    ON public.reminders FOR UPDATE
    USING (
        EXISTS (
            SELECT 1
            FROM public.prescriptions pr
            WHERE pr.id = reminders.prescription_id
              AND public.is_patient_owner(pr.patient_id)
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1
            FROM public.prescriptions pr
            WHERE pr.id = reminders.prescription_id
              AND public.is_patient_owner(pr.patient_id)
        )
    );

CREATE POLICY reminders_delete_patient
    ON public.reminders FOR DELETE
    USING (
        EXISTS (
            SELECT 1
            FROM public.prescriptions pr
            WHERE pr.id = reminders.prescription_id
              AND public.is_patient_owner(pr.patient_id)
        )
    );

-- 8. medication_logs policies
CREATE POLICY medication_logs_select_patient_or_caregiver
    ON public.medication_logs FOR SELECT
    USING (public.can_access_patient(patient_id));

CREATE POLICY medication_logs_insert_patient
    ON public.medication_logs FOR INSERT
    WITH CHECK (public.is_patient_owner(patient_id));

-- 9. notifications policies
CREATE POLICY notifications_select_own
    ON public.notifications FOR SELECT
    USING (recipient_id = auth.uid());

CREATE POLICY notifications_update_own
    ON public.notifications FOR UPDATE
    USING (recipient_id = auth.uid())
    WITH CHECK (recipient_id = auth.uid());

-- 10. ai_insights policies
CREATE POLICY ai_insights_select_patient_or_caregiver
    ON public.ai_insights FOR SELECT
    USING (public.can_access_patient(patient_id));

CREATE POLICY ai_insights_insert_patient
    ON public.ai_insights FOR INSERT
    WITH CHECK (public.is_patient_owner(patient_id));
