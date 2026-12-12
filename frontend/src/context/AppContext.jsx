import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "../services/api";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [health, setHealth] = useState({ status: "checking", checkedAt: null });
  const [refreshVersion, setRefreshVersion] = useState(0);

  const refreshData = useCallback(() => setRefreshVersion((value) => value + 1), []);

  useEffect(() => {
    let active = true;
    let activeController = null;
    let checkInProgress = false;

    const checkEndpoint = async (check) => {
      activeController = new AbortController();
      const timeoutId = window.setTimeout(() => activeController?.abort(), 15000);
      try {
        const result = await check({ signal: activeController.signal });
        if (result?.status !== "ok" && result?.status !== "running") {
          throw new Error("استجابة فحص الخدمة غير صالحة.");
        }
      } finally {
        window.clearTimeout(timeoutId);
        activeController = null;
      }
    };

    const checkHealth = async () => {
      if (!active || checkInProgress) return;
      checkInProgress = true;
      setHealth((current) => ({ ...current, status: "checking" }));
      try {
        try {
          await checkEndpoint(api.health);
        } catch (_primaryError) {
          if (!active) return;
          await checkEndpoint(api.fallbackHealth);
        }
        if (active) {
          setHealth({ status: "online", checkedAt: Date.now() });
        }
      } catch (_error) {
        if (active) setHealth({ status: "offline", checkedAt: Date.now() });
      } finally {
        checkInProgress = false;
      }
    };

    void checkHealth();
    const interval = window.setInterval(checkHealth, 30000);
    return () => {
      active = false;
      window.clearInterval(interval);
      activeController?.abort();
    };
  }, [refreshVersion]);

  const value = useMemo(
    () => ({ health, refreshData, refreshVersion }),
    [health, refreshData, refreshVersion]
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp must be used within AppProvider");
  return context;
}
