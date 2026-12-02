import { Link } from 'react-router-dom';
import {
  BellRing,
  Bot,
  CalendarCheck,
  HeartHandshake,
  HeartPulse,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import HeroIllustration from '../assets/HeroIllustration';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import { useAuth } from '../context/AuthContext';

export default function LandingPage() {
  const { isAuthenticated, user } = useAuth();
  const dashboardPath = user?.role === 'caregiver' ? '/caregiver' : '/dashboard';

  return (
    <div className="min-h-dvh w-full overflow-x-hidden bg-[#F8F7FF] text-[#26344A]">
      {/* Header Navigation */}
      <header className="sticky top-0 z-20 bg-white/90 backdrop-blur border-b border-[#E5E1F8]">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 sm:px-8 py-4">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#A99BEA] text-[#1D273B]">
              <HeartPulse className="h-7 w-7" aria-hidden="true" />
            </div>
            <span className="text-2xl font-extrabold tracking-tight">MediPal</span>
          </Link>

          <nav className="flex items-center gap-3" aria-label="Landing navigation">
            {isAuthenticated ? (
              <Link to={dashboardPath}>
                <Button size="sm">Open My Dashboard</Button>
              </Link>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="outline" size="sm">
                    Login
                  </Button>
                </Link>
                <Link to="/register">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="mx-auto max-w-6xl px-4 sm:px-8 py-12 sm:py-20">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full bg-[#F5DDF0] px-4 py-2 text-base font-bold text-[#26344A]">
              <Sparkles className="h-5 w-5 text-[#5B4BB7]" aria-hidden="true" />
              Gentle, Senior-Friendly Medication Care
            </span>
            <h1 className="mt-5 text-4xl sm:text-5xl font-extrabold leading-tight tracking-tight text-[#26344A]">
              Never Miss a Medicine Again.
            </h1>
            <p className="mt-5 text-xl leading-relaxed text-[#46566E]">
              MediPal helps patients, older adults, and family caregivers manage daily
              prescriptions, receive timely reminders, track every dose, and understand
              adherence patterns with a calm, easy-to-read companion.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link to="/register">
                <Button size="lg">Get Started Free</Button>
              </Link>
              <Link to="/login">
                <Button variant="outline" size="lg">
                  Login to Account
                </Button>
              </Link>
            </div>
          </div>

          <div className="rounded-3xl bg-white p-6 sm:p-8 border border-[#E5E1F8] shadow-soft">
            <HeroIllustration />
          </div>
        </div>
      </section>

      {/* Feature Overview */}
      <section className="bg-[#EEF5FF] py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-8">
          <div className="text-center max-w-2xl mx-auto">
            <h2 className="text-3xl sm:text-4xl font-extrabold">
              Designed for Clarity, Calm, and Peace of Mind
            </h2>
            <p className="mt-3 text-xl text-[#46566E]">
              Every screen uses large readable text, gentle pastel contrast, and clear action
              buttons.
            </p>
          </div>

          <div className="mt-12 grid gap-6 md:grid-cols-3">
            <Card>
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EEF5FF] text-[#355A9A]">
                <CalendarCheck className="h-8 w-8" aria-hidden="true" />
              </div>
              <h3 className="mt-5 text-2xl font-extrabold">Simple Medicine Schedules</h3>
              <p className="mt-2 text-lg text-[#4B5B73]">
                Organize tablets, capsules, syrups, and injections with daily or weekly times and
                one-tap Taken, Snooze, or Skip actions.
              </p>
            </Card>

            <Card>
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#F5DDF0] text-[#6B2D5C]">
                <BellRing className="h-8 w-8" aria-hidden="true" />
              </div>
              <h3 className="mt-5 text-2xl font-extrabold">Timely Alerts & Caregivers</h3>
              <p className="mt-2 text-lg text-[#4B5B73]">
                A dedicated background scheduler sends due reminders and notifies approved
                caregivers if a dose is missed.
              </p>
            </Card>

            <Card>
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#F8F7FF] text-[#5B4BB7]">
                <Bot className="h-8 w-8" aria-hidden="true" />
              </div>
              <h3 className="mt-5 text-2xl font-extrabold">MediPal AI Assistant</h3>
              <p className="mt-2 text-lg text-[#4B5B73]">
                Analyzes your real adherence history to spot missed-time patterns and share gentle,
                non-medical routine suggestions.
              </p>
            </Card>
          </div>
        </div>
      </section>

      {/* Patient & Caregiver Benefits + AI Intro */}
      <section className="mx-auto max-w-6xl px-4 sm:px-8 py-16">
        <div className="grid gap-8 lg:grid-cols-2">
          <Card className="bg-white">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#A9C9F5]/40 text-[#26344A]">
                <ShieldCheck className="h-7 w-7" aria-hidden="true" />
              </div>
              <h3 className="text-2xl font-extrabold">For Patients & Seniors</h3>
            </div>
            <ul className="mt-5 space-y-3 text-lg text-[#46566E]">
              <li>• Clear "Next Medicine Reminder" card right on your home screen.</li>
              <li>• Large 18px+ typography and comfortable buttons with zero clutter.</li>
              <li>• Complete history timeline and downloadable adherence reports.</li>
              <li>• Ask MediPal AI Assistant questions about your recorded schedule anytime.</li>
            </ul>
            <div className="mt-6">
              <Link to="/register?role=patient">
                <Button variant="secondary">Register as Patient</Button>
              </Link>
            </div>
          </Card>

          <Card className="bg-white">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F5DDF0] text-[#26344A]">
                <HeartHandshake className="h-7 w-7" aria-hidden="true" />
              </div>
              <h3 className="text-2xl font-extrabold">For Family Caregivers</h3>
            </div>
            <ul className="mt-5 space-y-3 text-lg text-[#46566E]">
              <li>• Monitor loved ones only after they explicitly approve your link request.</li>
              <li>• Receive missed-dose alerts and view active medicines at a glance.</li>
              <li>• Review weekly and monthly adherence charts across patients.</li>
              <li>• Export CSV reports for family check-ins or doctor visits.</li>
            </ul>
            <div className="mt-6">
              <Link to="/register?role=caregiver">
                <Button variant="highlight">Register as Caregiver</Button>
              </Link>
            </div>
          </Card>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-white border-t border-[#E5E1F8] py-10">
        <div className="mx-auto max-w-6xl px-4 sm:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-base text-[#50607A]">
          <div className="flex items-center gap-2.5 font-bold text-[#26344A]">
            <HeartPulse className="h-6 w-6 text-[#7A68D8]" aria-hidden="true" />
            <span>MediPal – Smart Medicine Reminder</span>
          </div>
          <p>
            Support: support@medipal.app · Built for gentle, safe medication adherence tracking.
          </p>
        </div>
      </footer>
    </div>
  );
}
