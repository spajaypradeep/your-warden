import { createContext, useContext, useMemo, type PropsWithChildren } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { AuthStatus, Role, SessionStatus } from "../api/types";

interface SessionContextValue { session?: SessionStatus; auth?: AuthStatus; loading: boolean; unavailable: boolean; authenticate: (role: Role, credential: string) => Promise<void>; exploreDemo: () => Promise<void>; logout: () => Promise<void>; refresh: () => Promise<unknown>; }
const SessionContext = createContext<SessionContextValue | undefined>(undefined);
export function SessionProvider({ children }: PropsWithChildren) {
  const client = useQueryClient();
  const query = useQuery({ queryKey: ["session"], queryFn: api.session, retry: false, refetchOnWindowFocus: false });
  const auth = useQuery({ queryKey: ["auth-status"], queryFn: api.authStatus, retry: false, refetchOnWindowFocus: false });
  const mutation = useMutation({ mutationFn: ({ role, credential }: { role: Role; credential: string }) => api.createSession(role, credential), onSuccess: async () => { await client.invalidateQueries({ queryKey: ["session"] }); } });
  const demo = useMutation({ mutationFn: api.demoSession, onSuccess: async () => { await client.invalidateQueries({ queryKey: ["session"] }); } });
  const signOut = useMutation({ mutationFn: api.logout, onSuccess: async () => { await client.invalidateQueries({ queryKey: ["session"] }); } });
  const value = useMemo(() => ({ session: query.data, auth: auth.data, loading: query.isLoading || auth.isLoading, unavailable: query.isError || auth.isError, authenticate: async (role: Role, credential: string) => { await mutation.mutateAsync({ role, credential }); }, exploreDemo: async () => { await demo.mutateAsync(); }, logout: async () => { await signOut.mutateAsync(); }, refresh: async () => { await Promise.all([query.refetch(), auth.refetch()]); } }), [auth, demo, mutation, query, signOut]);
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}
export function useSession(): SessionContextValue { const context = useContext(SessionContext); if (!context) throw new Error("SessionProvider is required."); return context; }
