import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ToastProvider } from "./components/Toast";
import { AuthForm } from "./features/auth/AuthForm";
import { AuthProvider } from "./hooks/useAuth";
import { ApplicationsPage } from "./routes/ApplicationsPage";
import { BoardPage } from "./routes/BoardPage";
import { DashboardPage } from "./routes/DashboardPage";
import { Layout } from "./routes/Layout";
import { JdMatchPage } from "./routes/JdMatchPage";
import { ResumesPage } from "./routes/ResumesPage";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import "./styles.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <ToastProvider>
          <Routes>
            <Route path="/login" element={<AuthForm mode="login" />} />
            <Route path="/register" element={<AuthForm mode="register" />} />
            <Route element={<ProtectedRoute />}>
              <Route element={<Layout />}>
                <Route path="/" element={<Navigate to="/board" replace />} />
                <Route path="/board" element={<BoardPage />} />
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/applications" element={<ApplicationsPage />} />
                <Route path="/jd-match" element={<JdMatchPage />} />
                <Route path="/resumes" element={<ResumesPage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          </ToastProvider>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
