import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  Bot,
  CalendarClock,
  HeartPulse,
  History,
  Home,
  LogOut,
  Menu,
  Pill,
  UserCircle,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export default function AppLayout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isCaregiver = user?.role === 'caregiver';

  const navItems = isCaregiver
    ? [
        { to: '/caregiver', label: 'Caregiver Hub', icon: Users },
        { to: '/reports', label: 'Reports', icon: BarChart3 },
        { to: '/ai-assistant', label: 'AI Assistant', icon: Bot },
        { to: '/notifications', label: 'Alerts', icon: Bell },
        { to: '/profile', label: 'Profile', icon: UserCircle },
      ]
    : [
        { to: '/dashboard', label: 'Dashboard', icon: Home },
        { to: '/medicines', label: 'Medicines', icon: Pill },
        { to: '/schedule', label: 'Schedule', icon: CalendarClock },
        { to: '/history', label: 'History', icon: History },
        { to: '/ai-assistant', label: 'AI Assistant', icon: Bot },
        { to: '/reports', label: 'Reports', icon: BarChart3 },
        { to: '/notifications', label: 'Alerts', icon: Bell },
        { to: '/profile', label: 'Profile', icon: UserCircle },
      ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="h-dvh w-full overflow-hidden bg-[#F8F7FF] text-[#26344A] flex flex-col lg:flex-row">
      {/* Desktop Sidebar (scrolls independently on shorter viewports) */}
      <aside className="hidden lg:flex lg:w-72 lg:shrink-0 lg:flex-col lg:h-full lg:overflow-y-auto bg-white border-r border-[#E5E1F8] p-6 justify-between gap-6">
        <div className="min-w-0">
          <Link
            to={isCaregiver ? '/caregiver' : '/dashboard'}
            className="flex items-center gap-3 px-2 py-2 rounded-2xl"
          >
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#A99BEA] text-[#1D273B]">
              <HeartPulse className="h-7 w-7" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <span className="block text-2xl font-extrabold tracking-tight text-[#26344A]">
                MediPal
              </span>
              <span className="block text-sm font-semibold text-[#5A6A85]">
                {isCaregiver ? 'Caregiver Portal' : 'Smart Reminder'}
              </span>
            </div>
          </Link>

          <nav className="mt-6 space-y-1.5" aria-label="Main navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `flex items-center gap-3.5 rounded-2xl px-4 py-3 text-lg font-bold transition-colors ${
                      isActive
                        ? 'bg-[#EEF5FF] text-[#26344A] border border-[#A9C9F5]'
                        : 'text-[#4B5B73] hover:bg-[#F8F7FF] hover:text-[#26344A]'
                    }`
                  }
                >
                  <Icon className="h-6 w-6 shrink-0" aria-hidden="true" />
                  <span className="truncate">{item.label}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="space-y-4 border-t border-[#E5E1F8] pt-5 shrink-0">
          <div className="rounded-2xl bg-[#F8F7FF] p-4 min-w-0">
            <p className="text-sm font-bold uppercase tracking-wide text-[#5B4BB7]">
              Signed in as
            </p>
            <p className="mt-1 truncate text-lg font-extrabold text-[#26344A]">
              {user?.full_name}
            </p>
            <p className="truncate text-sm text-[#5A6A85]">{user?.email}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2.5 rounded-2xl bg-[#F5DDF0] px-4 py-3.5 text-lg font-bold text-[#26344A] hover:bg-[#ECC9E5] transition-colors"
          >
            <LogOut className="h-5 w-5" aria-hidden="true" />
            <span>Log Out</span>
          </button>
        </div>
      </aside>

      {/* Mobile Top Header */}
      <header className="lg:hidden shrink-0 z-30 flex items-center justify-between bg-white/95 backdrop-blur border-b border-[#E5E1F8] px-4 py-3">
        <Link
          to={isCaregiver ? '/caregiver' : '/dashboard'}
          className="flex items-center gap-2.5"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#A99BEA] text-[#1D273B]">
            <HeartPulse className="h-6 w-6" aria-hidden="true" />
          </div>
          <span className="text-xl font-extrabold text-[#26344A]">MediPal</span>
        </Link>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-xl bg-[#F5DDF0] px-3 py-2 text-sm font-bold text-[#26344A]"
            aria-label="Log Out"
          >
            Log Out
          </button>
          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="rounded-xl border border-[#D8D2F4] bg-[#F8F7FF] p-2.5 text-[#26344A]"
            aria-label={mobileMenuOpen ? 'Close menu' : 'Open menu'}
          >
            {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
        </div>
      </header>

      {/* Mobile Slide-Down Drawer */}
      {mobileMenuOpen && (
        <nav
          className="lg:hidden shrink-0 max-h-[60dvh] overflow-y-auto bg-white border-b border-[#E5E1F8] px-4 py-4 space-y-1.5"
          aria-label="Mobile menu"
        >
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-2xl px-4 py-3 text-lg font-bold ${
                    isActive ? 'bg-[#EEF5FF] text-[#26344A]' : 'text-[#4B5B73]'
                  }`
                }
              >
                <Icon className="h-5 w-5 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      )}

      {/* Main Content (scrolls independently inside viewport) */}
      <main className="flex-1 min-w-0 min-h-0 overflow-y-auto overflow-x-hidden pb-24 lg:pb-10">
        <div className="mx-auto w-full max-w-6xl px-4 sm:px-8 py-6 sm:py-8">{children}</div>
      </main>

      {/* Mobile Bottom Navigation */}
      <nav
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-[#E5E1F8] flex justify-around py-2 px-1"
        aria-label="Quick bottom navigation"
      >
        {navItems.slice(0, 5).map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 rounded-xl px-2 py-1.5 text-xs font-bold ${
                  isActive ? 'text-[#5B4BB7] bg-[#EEF5FF]' : 'text-[#50607A]'
                }`
              }
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              <span className="truncate max-w-[64px]">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
