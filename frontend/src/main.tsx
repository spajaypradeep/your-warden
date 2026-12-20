import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { App } from "./App";
import { PreferencesProvider } from "./providers/preferences";
import { SessionProvider } from "./providers/session";
import "./styles/tokens.css";
import "./styles/app.css";

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: (count, error) => !("status" in error && (error as { status?: number }).status === 401) && count < 1, staleTime: 15_000, refetchOnWindowFocus: false }, mutations: { retry: false } } });
createRoot(document.getElementById("root")!).render(<StrictMode><QueryClientProvider client={queryClient}><PreferencesProvider><SessionProvider><BrowserRouter><App /></BrowserRouter></SessionProvider></PreferencesProvider></QueryClientProvider></StrictMode>);
