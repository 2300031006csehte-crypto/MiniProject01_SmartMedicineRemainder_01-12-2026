import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import AIAssistantPage from './pages/AIAssistantPage';
import AddMedicinePage from './pages/AddMedicinePage';
import CaregiverDashboard from './pages/CaregiverDashboard';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import HistoryPage from './pages/HistoryPage';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import MedicinesPage from './pages/MedicinesPage';
import NotificationsPage from './pages/NotificationsPage';
import PatientDashboard from './pages/PatientDashboard';
import ProfilePage from './pages/ProfilePage';
import RegisterPage from './pages/RegisterPage';
import ReportsPage from './pages/ReportsPage';
import ResetPasswordPage from './pages/ResetPasswordPage';
import SchedulePage from './pages/SchedulePage';
import ProtectedRoute from './routes/ProtectedRoute';

export function AppRoutes() {
  return (
    <Routes>
      {/* Public Routes */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      {/* Patient-Only Routes */}
      <Route element={<ProtectedRoute allowedRoles={['patient']} />}>
        <Route path="/dashboard" element={<PatientDashboard />} />
        <Route path="/medicines" element={<MedicinesPage />} />
        <Route path="/medicines/add" element={<AddMedicinePage />} />
        <Route path="/medicines/edit/:id" element={<AddMedicinePage />} />
        <Route path="/schedule" element={<SchedulePage />} />
        <Route path="/history" element={<HistoryPage />} />
      </Route>

      {/* Caregiver-Only Routes */}
      <Route element={<ProtectedRoute allowedRoles={['caregiver']} />}>
        <Route path="/caregiver" element={<CaregiverDashboard />} />
      </Route>

      {/* Shared Authenticated Routes */}
      <Route element={<ProtectedRoute allowedRoles={['patient', 'caregiver']} />}>
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route path="/ai-assistant" element={<AIAssistantPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
