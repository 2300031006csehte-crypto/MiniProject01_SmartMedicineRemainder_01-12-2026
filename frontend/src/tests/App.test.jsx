import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '../App';
import { AuthProvider } from '../context/AuthContext';
import { aiService } from '../services/aiService';
import { analyticsService } from '../services/analyticsService';
import { authService } from '../services/authService';
import { caregiverService } from '../services/caregiverService';
import { medicineService } from '../services/medicineService';
import { reminderService } from '../services/reminderService';

vi.mock('../services/authService', () => ({
  authService: {
    getMe: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    forgotPassword: vi.fn(),
    resendVerification: vi.fn(),
    sendOtp: vi.fn(),
    verifyOtp: vi.fn(),
    updateMe: vi.fn(),
  },
}));

vi.mock('../services/analyticsService', () => ({
  analyticsService: {
    getAdherenceSummary: vi.fn(),
    getDaily: vi.fn(),
    getWeekly: vi.fn(),
    getMonthly: vi.fn(),
  },
}));

vi.mock('../services/reminderService', () => ({
  reminderService: {
    getUpcomingReminders: vi.fn(),
    getTodayReminders: vi.fn(),
    getHistory: vi.fn(),
    markTaken: vi.fn(),
    snooze: vi.fn(),
    skip: vi.fn(),
  },
}));

vi.mock('../services/aiService', () => ({
  aiService: {
    getInsights: vi.fn(),
    chat: vi.fn(),
    analyzeAdherence: vi.fn(),
  },
}));

vi.mock('../services/caregiverService', () => ({
  caregiverService: {
    getPatientCaregiverLinks: vi.fn(),
    getPatients: vi.fn(),
  },
}));

vi.mock('../services/medicineService', () => ({
  medicineService: {
    listMedicines: vi.fn(),
    listPrescriptions: vi.fn(),
    createMedicine: vi.fn(),
    createPrescription: vi.fn(),
  },
}));

function renderAt(route = '/') {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe('MediPal Frontend Core Flows', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it('renders the landing page with primary headline and CTAs', async () => {
    renderAt('/');
    expect(await screen.findByText('Never Miss a Medicine Again.')).toBeInTheDocument();
    expect(screen.getByText('Get Started Free')).toBeInTheDocument();
    expect(screen.getByText('Login to Account')).toBeInTheDocument();
  });

  it('redirects unauthenticated users from protected dashboard to login', async () => {
    renderAt('/dashboard');
    expect(await screen.findByText('Welcome Back')).toBeInTheDocument();
  });

  it('renders login form validation errors when submitted empty', async () => {
    const user = userEvent.setup();
    renderAt('/login');
    await user.click(await screen.findByRole('button', { name: /sign in/i }));
    expect(await screen.findByText('Please enter your email address.')).toBeInTheDocument();
  });

  it('renders patient dashboard with live API data and marks next reminder as taken', async () => {
    localStorage.setItem('medipal_access_token', 'fake-jwt');
    authService.getMe.mockResolvedValue({
      id: 'u1',
      full_name: 'Eleanor Vance',
      email: 'eleanor@example.com',
      role: 'patient',
      timezone: 'UTC',
      patient_id: 'p1',
    });
    analyticsService.getAdherenceSummary.mockResolvedValue({
      active_medicines_count: 2,
      pending_today: 1,
      taken_today: 1,
      missed_count: 0,
      weekly_adherence_percentage: 92.5,
    });
    reminderService.getUpcomingReminders.mockResolvedValue([
      {
        id: 'rem-1',
        medicine_name: 'Metformin',
        dosage: '500 mg',
        instructions: 'Take after dinner',
        effective_at: new Date().toISOString(),
        status: 'pending',
      },
    ]);
    reminderService.getHistory.mockResolvedValue([]);
    aiService.getInsights.mockResolvedValue([]);
    caregiverService.getPatientCaregiverLinks.mockResolvedValue([]);
    reminderService.markTaken.mockResolvedValue({ id: 'rem-1', status: 'taken' });

    const user = userEvent.setup();
    renderAt('/dashboard');

    expect(await screen.findByText(/Metformin — 500 mg/)).toBeInTheDocument();
    expect(screen.getByText('92.5%')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /mark as taken/i }));
    await waitFor(() => {
      expect(reminderService.markTaken).toHaveBeenCalledWith('rem-1');
    });
  });

  it('allows creating a medicine and prescription from AddMedicinePage', async () => {
    localStorage.setItem('medipal_access_token', 'fake-jwt');
    authService.getMe.mockResolvedValue({
      id: 'u1',
      full_name: 'Eleanor Vance',
      email: 'eleanor@example.com',
      role: 'patient',
      timezone: 'UTC',
      patient_id: 'p1',
    });
    medicineService.createMedicine.mockResolvedValue({ id: 'med-1', name: 'Lisinopril' });
    medicineService.createPrescription.mockResolvedValue({ id: 'rx-1' });
    medicineService.listMedicines.mockResolvedValue([]);
    medicineService.listPrescriptions.mockResolvedValue([]);

    const user = userEvent.setup();
    renderAt('/medicines/add');

    await user.type(await screen.findByLabelText(/medicine name/i), 'Lisinopril');
    await user.type(screen.getByLabelText(/prescribed dosage/i), '10 mg');
    await user.click(screen.getByRole('button', { name: /save medicine & schedule/i }));

    await waitFor(() => {
      expect(medicineService.createMedicine).toHaveBeenCalled();
      expect(medicineService.createPrescription).toHaveBeenCalled();
    });
  });

  it('sends a question to MediPal AI Assistant and renders reply', async () => {
    localStorage.setItem('medipal_access_token', 'fake-jwt');
    authService.getMe.mockResolvedValue({
      id: 'u1',
      full_name: 'Eleanor Vance',
      email: 'eleanor@example.com',
      role: 'patient',
      timezone: 'UTC',
      patient_id: 'p1',
    });
    aiService.getInsights.mockResolvedValue([]);
    aiService.chat.mockResolvedValue({
      reply: 'Your adherence this week is 92.5%. Keep up the great morning routine!',
      interaction_id: 'int-1',
      model_used: 'gemini-3.8-flash',
      used_fallback: false,
      safety_notice: 'General support only.',
      adherence_snapshot: {},
    });

    const user = userEvent.setup();
    renderAt('/ai-assistant');

    await user.click(await screen.findByText('How is my medication adherence this week?'));
    expect(
      await screen.findByText('Your adherence this week is 92.5%. Keep up the great morning routine!')
    ).toBeInTheDocument();
  });

  it('configures independent scrollable main content and sidebar within viewport', async () => {
    localStorage.setItem('medipal_access_token', 'fake-jwt');
    authService.getMe.mockResolvedValue({
      id: 'u1',
      full_name: 'Eleanor Vance',
      email: 'eleanor@example.com',
      role: 'patient',
      timezone: 'UTC',
      patient_id: 'p1',
    });
    analyticsService.getAdherenceSummary.mockResolvedValue({
      active_medicines_count: 1,
      pending_today: 0,
      taken_today: 1,
      missed_count: 0,
      weekly_adherence_percentage: 100,
    });
    reminderService.getUpcomingReminders.mockResolvedValue([]);
    reminderService.getHistory.mockResolvedValue([]);
    aiService.getInsights.mockResolvedValue([]);
    caregiverService.getPatientCaregiverLinks.mockResolvedValue([]);

    const { container } = renderAt('/dashboard');
    const mainEl = await screen.findByRole('main');
    const asideEl = container.querySelector('aside');

    expect(mainEl.className).toContain('overflow-y-auto');
    expect(mainEl.className).toContain('min-h-0');
    expect(mainEl.className).toContain('min-w-0');
    expect(asideEl?.className).toContain('lg:overflow-y-auto');
  });
});
