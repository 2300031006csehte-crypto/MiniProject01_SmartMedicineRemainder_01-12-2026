import { useCallback, useEffect, useState } from 'react';
import { Bot, Send, ShieldAlert, Sparkles } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import LoadingSpinner from '../components/common/LoadingSpinner';
import AppLayout from '../components/layout/AppLayout';
import { useAuth } from '../context/AuthContext';
import { aiService } from '../services/aiService';
import { extractErrorMessage } from '../services/api';
import { caregiverService } from '../services/caregiverService';

const SUGGESTED_QUESTIONS = [
  'How is my medication adherence this week?',
  'Which medicines have I missed most often?',
  'What is my adherence percentage?',
  'What patterns can you identify in my medicine history?',
  'How can I improve my medication routine?',
];

export default function AIAssistantPage() {
  const { user } = useAuth();
  const isCaregiver = user?.role === 'caregiver';

  const [patients, setPatients] = useState([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hello! I am the MediPal AI Assistant. Ask me about your medication adherence, missed-dose patterns, or practical routine tips.',
    },
  ]);
  const [input, setInput] = useState('');
  const [interactionId, setInteractionId] = useState(null);
  const [sending, setSending] = useState(false);
  const [insights, setInsights] = useState([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    if (!isCaregiver) return;
    caregiverService.getPatients(false).then((list) => {
      setPatients(list);
      if (list.length > 0) setSelectedPatientId(list[0].patient_id);
    }).catch(() => {});
  }, [isCaregiver]);

  const loadInsights = useCallback(async () => {
    if (isCaregiver && !selectedPatientId) return;
    try {
      const params = isCaregiver ? { patient_id: selectedPatientId } : {};
      const data = await aiService.getInsights(params);
      setInsights(data);
    } catch {
      // ignore initial load error if unlinked
    }
  }, [isCaregiver, selectedPatientId]);

  useEffect(() => {
    loadInsights();
  }, [loadInsights]);

  const sendMessage = async (textToSend) => {
    const trimmed = (textToSend || input).trim();
    if (!trimmed || sending) return;
    if (isCaregiver && !selectedPatientId) {
      setErrorMsg('Please select an accepted patient first.');
      return;
    }

    setErrorMsg('');
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setSending(true);

    try {
      const payload = {
        message: trimmed,
        previous_interaction_id: interactionId,
        days: 30,
      };
      if (isCaregiver) payload.patient_id = selectedPatientId;

      const res = await aiService.chat(payload);
      if (res.interaction_id) setInteractionId(res.interaction_id);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.reply,
          meta: res.used_fallback ? 'Grounded Data Summary' : `Powered by ${res.model_used}`,
        },
      ]);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'MediPal AI Assistant could not respond right now.'));
    } finally {
      setSending(false);
    }
  };

  const handleGenerateInsights = async () => {
    if (isCaregiver && !selectedPatientId) return;
    setAnalyzing(true);
    setErrorMsg('');
    try {
      await aiService.analyzeAdherence(
        isCaregiver ? { patient_id: selectedPatientId, days: 30 } : { days: 30 }
      );
      await loadInsights();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to generate adherence insights.'));
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl sm:text-4xl font-extrabold flex items-center gap-3">
              <Bot className="h-9 w-9 text-[#5B4BB7]" aria-hidden="true" />
              <span>MediPal AI Assistant</span>
            </h1>
            <p className="mt-1 text-lg text-[#50607A]">
              Ask questions about your recorded adherence history and discover helpful routine tips.
            </p>
          </div>

          {isCaregiver && patients.length > 0 && (
            <div>
              <label htmlFor="ai-patient" className="block text-sm font-bold mb-1">
                Patient
              </label>
              <select
                id="ai-patient"
                value={selectedPatientId}
                onChange={(e) => {
                  setSelectedPatientId(e.target.value);
                  setInteractionId(null);
                }}
                className="rounded-2xl border-2 border-[#D8D2F4] bg-white px-4 py-2.5 text-lg font-bold"
              >
                {patients.map((p) => (
                  <option key={p.patient_id} value={p.patient_id}>
                    {p.full_name}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        {/* Clinical Safety Banner */}
        <div className="flex items-start gap-3 rounded-2xl border border-[#E0B3D6] bg-[#F5DDF0]/70 px-5 py-4 text-base font-semibold text-[#26344A]">
          <ShieldAlert className="mt-0.5 h-6 w-6 shrink-0 text-[#6B2D5C]" aria-hidden="true" />
          <span>
            Safety Note: MediPal AI analyzes your recorded adherence data for routine support only.
            It does not diagnose conditions, prescribe medicines, or alter prescribed dosages. Always
            consult a qualified healthcare professional for medical questions.
          </span>
        </div>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />

        <div className="grid gap-6 lg:grid-cols-3 items-start">
          {/* Chat Column */}
          <Card className="lg:col-span-2 flex flex-col min-h-[420px] sm:min-h-[520px] min-w-0">
            <div className="flex-1 space-y-4 overflow-y-auto pr-1 min-h-[220px] max-h-[45dvh] lg:max-h-[420px]">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[85%] break-words rounded-3xl px-5 py-4 text-lg leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-[#A99BEA] text-[#1D273B] font-semibold'
                        : 'bg-[#EEF5FF] text-[#26344A] border border-[#DCEAFF]'
                    }`}
                  >
                    <p className="whitespace-pre-line break-words">{msg.text}</p>
                    {msg.meta && (
                      <p className="mt-2 text-xs font-bold text-[#50607A]">{msg.meta}</p>
                    )}
                  </div>
                </div>
              ))}
              {sending && <LoadingSpinner label="Analyzing your adherence history..." />}
            </div>

            {/* Suggested Questions */}
            <div className="mt-4 pt-4 border-t border-[#E5E1F8]">
              <p className="text-sm font-bold text-[#50607A] mb-2">Suggested questions:</p>
              <div className="flex flex-wrap gap-2">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    disabled={sending}
                    onClick={() => sendMessage(q)}
                    className="rounded-2xl bg-[#F8F7FF] hover:bg-[#EEF5FF] border border-[#D8D2F4] px-3.5 py-2 text-sm font-bold text-[#26344A] text-left transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>

            {/* Message Input */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
              className="mt-4 flex flex-col sm:flex-row gap-3"
            >
              <label htmlFor="ai-chat-input" className="sr-only">
                Ask MediPal AI Assistant
              </label>
              <input
                id="ai-chat-input"
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask a question about your medicine adherence..."
                className="min-w-0 flex-1 rounded-2xl border-2 border-[#D8D2F4] bg-[#F8F7FF] px-4 py-3 text-lg"
              />
              <Button type="submit" disabled={sending || !input.trim()} className="shrink-0">
                <Send className="h-5 w-5" aria-hidden="true" />
                <span>Ask</span>
              </Button>
            </form>
          </Card>

          {/* Saved Insights Panel */}
          <Card className="bg-[#EEF5FF]/60 space-y-4 min-w-0 lg:max-h-[640px] lg:overflow-y-auto">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-2xl font-extrabold flex items-center gap-2">
                <Sparkles className="h-6 w-6 text-[#5B4BB7]" aria-hidden="true" />
                <span>Saved Insights</span>
              </h2>
            </div>

            <Button
              variant="primary"
              className="w-full"
              onClick={handleGenerateInsights}
              disabled={analyzing || (isCaregiver && !selectedPatientId)}
            >
              {analyzing ? 'Generating...' : 'Analyze My Adherence'}
            </Button>

            {insights.length === 0 ? (
              <p className="text-base text-[#50607A]">
                Click &quot;Analyze My Adherence&quot; to generate and save a fresh adherence
                summary from your recorded doses.
              </p>
            ) : (
              <div className="space-y-3">
                {insights.map((ins) => (
                  <div
                    key={ins.id}
                    className="rounded-2xl bg-white p-4 border border-[#D8D2F4]"
                  >
                    <p className="text-xs font-bold text-[#5B4BB7]">
                      {ins.date_range_start} to {ins.date_range_end}
                    </p>
                    <p className="mt-1.5 text-base leading-relaxed text-[#26344A]">
                      {ins.insight_text}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}
