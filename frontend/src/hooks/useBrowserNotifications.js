import { useCallback, useEffect, useState } from 'react';

export function useBrowserNotifications() {
  const supported = typeof window !== 'undefined' && 'Notification' in window;
  const [permission, setPermission] = useState(
    supported ? window.Notification.permission : 'unsupported'
  );

  useEffect(() => {
    if (supported) {
      setPermission(window.Notification.permission);
    }
  }, [supported]);

  const requestPermission = useCallback(async () => {
    if (!supported) return 'unsupported';
    const result = await window.Notification.requestPermission();
    setPermission(result);
    return result;
  }, [supported]);

  const showNotification = useCallback(
    (title, body) => {
      if (!supported || window.Notification.permission !== 'granted') return false;
      try {
        new window.Notification(title, {
          body,
          tag: `medipal-${Date.now()}`,
        });
        return true;
      } catch {
        return false;
      }
    },
    [supported]
  );

  return {
    supported,
    permission,
    requestPermission,
    showNotification,
  };
}
