import { createContext, useContext, useEffect, useMemo, useState, type PropsWithChildren } from "react";

export type Theme = "dark" | "light" | "system";
export interface Preferences { theme: Theme; collapsed: boolean; compact: boolean; reducedMotion: boolean; pageSize: number; setTheme: (value: Theme) => void; setCollapsed: (value: boolean) => void; setCompact: (value: boolean) => void; setReducedMotion: (value: boolean) => void; setPageSize: (value: number) => void; }
const key = "your-warden-dashboard-preferences";
const PreferenceContext = createContext<Preferences | undefined>(undefined);
function load(): Omit<Preferences, "setTheme" | "setCollapsed" | "setCompact" | "setReducedMotion" | "setPageSize"> { try { const raw = localStorage.getItem(key); return raw ? { theme: "dark", collapsed: false, compact: false, reducedMotion: false, pageSize: 25, ...JSON.parse(raw) } : { theme: "dark", collapsed: false, compact: false, reducedMotion: false, pageSize: 25 }; } catch { return { theme: "dark", collapsed: false, compact: false, reducedMotion: false, pageSize: 25 }; } }
export function PreferencesProvider({ children }: PropsWithChildren) {
  const [state, setState] = useState(load);
  useEffect(() => { localStorage.setItem(key, JSON.stringify(state)); const resolved = state.theme === "system" ? (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark") : state.theme; document.documentElement.dataset.theme = resolved; document.documentElement.dataset.compact = String(state.compact); document.documentElement.dataset.reducedMotion = String(state.reducedMotion); }, [state]);
  const value = useMemo(() => ({ ...state, setTheme: (theme: Theme) => setState((current) => ({ ...current, theme })), setCollapsed: (collapsed: boolean) => setState((current) => ({ ...current, collapsed })), setCompact: (compact: boolean) => setState((current) => ({ ...current, compact })), setReducedMotion: (reducedMotion: boolean) => setState((current) => ({ ...current, reducedMotion })), setPageSize: (pageSize: number) => setState((current) => ({ ...current, pageSize })) }), [state]);
  return <PreferenceContext.Provider value={value}>{children}</PreferenceContext.Provider>;
}
export function usePreferences(): Preferences { const context = useContext(PreferenceContext); if (!context) throw new Error("PreferencesProvider is required."); return context; }
