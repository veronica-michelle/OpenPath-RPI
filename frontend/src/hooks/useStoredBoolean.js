import { useCallback, useState } from 'react';

function read(key, fallback) {
  try {
    const saved = localStorage.getItem(key);
    if (saved === 'true') return true;
    if (saved === 'false') return false;
  } catch {
    // storage can be blocked (private mode, embedded frames); use the fallback
  }
  return fallback;
}

// A boolean preference that survives reloads. Someone who needs step-free
// routes needs them every visit, so making them re-enable the setting each
// time is a small trap the app should not set.
export default function useStoredBoolean(key, fallback = false) {
  const [value, setValue] = useState(() => read(key, fallback));

  const update = useCallback((next) => {
    setValue(next);
    try {
      localStorage.setItem(key, String(next));
    } catch {
      // ignore: the setting still applies for this visit
    }
  }, [key]);

  return [value, update];
}
