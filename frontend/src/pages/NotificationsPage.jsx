import { useCallback, useEffect, useState } from 'react';
import { Bell, BellRing, Check, Send } from 'lucide-react';
import AlertBanner from '../components/common/AlertBanner';
import Button from '../components/common/Button';
import Card from '../components/common/Card';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import AppLayout from '../components/layout/AppLayout';
import { useBrowserNotifications } from '../hooks/useBrowserNotifications';
import { extractErrorMessage } from '../services/api';
import { notificationService } from '../services/notificationService';
import { formatFriendlyDateTime } from '../utils/formatters';

export default function NotificationsPage() {
  const [notifications, setNotifications] = useState([]);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const { supported, permission, requestPermission, showNotification } = useBrowserNotifications();

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const data = await notificationService.listNotifications({
        unread_only: unreadOnly,
      });
      setNotifications(data);
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Unable to load notifications.'));
    } finally {
      setLoading(false);
    }
  }, [unreadOnly]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const handleMarkRead = async (id) => {
    try {
      await notificationService.markRead(id);
      await loadNotifications();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not mark notification as read.'));
    }
  };

  const handleEnableBrowserAlerts = async () => {
    const result = await requestPermission();
    if (result === 'granted') {
      setSuccessMsg('Browser notifications enabled while MediPal is open.');
      showNotification('MediPal Alerts Enabled', 'You will receive browser alerts while your browser is open.');
    } else {
      setErrorMsg('Browser notification permission was not granted. Email and in-app alerts remain active.');
    }
  };

  const handleTestNotification = async () => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const res = await notificationService.sendTest({ send_email: false });
      setSuccessMsg('Test notification created!');
      if (permission === 'granted') {
        showNotification(res.title, res.message);
      }
      await loadNotifications();
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, 'Could not send test notification.'));
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl sm:text-4xl font-extrabold">Notification Center</h1>
            <p className="mt-1 text-lg text-[#50607A]">
              Stay informed on due medicines, missed doses, and caregiver alerts.
            </p>
          </div>
          <Button variant="secondary" onClick={handleTestNotification}>
            <Send className="h-5 w-5" aria-hidden="true" />
            <span>Send Test Alert</span>
          </Button>
        </div>

        {/* Browser Notification Permission Banner */}
        <Card className="bg-[#EEF5FF] border-[#A9C9F5]">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <h2 className="text-xl font-extrabold flex items-center gap-2">
                <BellRing className="h-6 w-6 text-[#355A9A]" aria-hidden="true" />
                <span>Browser & Email Alerts</span>
              </h2>
              <p className="mt-1 text-base text-[#46566E]">
                {supported
                  ? permission === 'granted'
                    ? 'Browser notifications are enabled. Note: browser alerts only appear while your browser is open; email alerts handle notifications when your browser is closed.'
                    : 'Allow browser notifications for instant popups while MediPal is open. Email alerts are used when your browser is closed.'
                  : 'Your current browser does not support desktop notifications. In-app and email alerts remain available.'}
              </p>
            </div>
            {supported && permission !== 'granted' && (
              <Button onClick={handleEnableBrowserAlerts}>Enable Browser Alerts</Button>
            )}
          </div>
        </Card>

        <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg('')} />
        <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg('')} />

        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => setUnreadOnly(false)}
            className={`rounded-2xl px-5 py-2.5 text-base font-bold ${
              !unreadOnly ? 'bg-[#A99BEA] text-[#1D273B]' : 'bg-white border border-[#D8D2F4]'
            }`}
          >
            All Alerts
          </button>
          <button
            type="button"
            onClick={() => setUnreadOnly(true)}
            className={`rounded-2xl px-5 py-2.5 text-base font-bold ${
              unreadOnly ? 'bg-[#A99BEA] text-[#1D273B]' : 'bg-white border border-[#D8D2F4]'
            }`}
          >
            Unread Only
          </button>
        </div>

        {loading ? (
          <LoadingSpinner label="Loading alerts..." />
        ) : notifications.length === 0 ? (
          <EmptyState
            icon={Bell}
            title="No notifications yet"
            description="Your due medicine reminders, missed-dose alerts, and caregiver updates will appear here."
          />
        ) : (
          <div className="space-y-3">
            {notifications.map((n) => {
              const isUnread = !n.read_at;
              return (
                <Card
                  key={n.id}
                  className={isUnread ? 'border-2 border-[#A99BEA] bg-white' : 'bg-white/80'}
                >
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2.5">
                        <span className="rounded-full bg-[#F5DDF0] px-3 py-0.5 text-sm font-bold capitalize">
                          {n.notification_type.replace('_', ' ')}
                        </span>
                        {isUnread && (
                          <span className="rounded-full bg-[#A99BEA] px-3 py-0.5 text-sm font-extrabold text-[#1D273B]">
                            Unread
                          </span>
                        )}
                        <span className="text-sm text-[#50607A]">
                          {formatFriendlyDateTime(n.created_at)}
                        </span>
                      </div>
                      <h3 className="mt-2 text-xl font-extrabold">{n.title}</h3>
                      <p className="mt-1 text-lg text-[#46566E]">{n.message}</p>
                    </div>

                    {isUnread && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleMarkRead(n.id)}
                      >
                        <Check className="h-4 w-4" aria-hidden="true" />
                        <span>Mark as Read</span>
                      </Button>
                    )}
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
