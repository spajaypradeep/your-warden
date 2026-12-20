import { createContext, useContext, useMemo, type PropsWithChildren } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { Role, SessionStatus } from "../api/types";

interface SessionContextValue { session?: SessionStatus; loading: boolean; unavailable: boolean; authenticate: (role: Role, credential: string) => Promise<void>; refresh: () => Promise<unknown>; }
const SessionContext = createContext<SessionContextValue | undefined>(undefined);
export function SessionProvider({ children }: PropsWithChildren) {
  const client = useQueryClient();
  const query = useQuery({ queryKey: ["session"], queryFn: api.session, retry: false, refetchOnWindowFocus: false });
  const mutation = useMutation({ mutationFn: ({ role, credential }: { role: Role; credential: string }) => api.createSession(role, credential), onSuccess: async () => { await client.invalidateQueries({ queryKey: ["session"] }); } });
  const value = useMemo(() => ({ session: query.data, loading: query.isLoading, unavailable: query.isError, authenticate: async (role: Role, credential: string) => { await mutation.mutateAsync({ role, credential }); }, refresh: () => query.refetch() }), [mutation, query]);
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}
export function useSession(): SessionContextValue { const context = useContext(SessionContext); if (!context) throw new Error("SessionProvider is required."); return context; }
