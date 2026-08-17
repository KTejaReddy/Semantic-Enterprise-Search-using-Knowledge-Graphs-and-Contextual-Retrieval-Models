import { Navigate, Route, Routes } from "react-router-dom";
import { useMe } from "@/lib/queries";
import { useAuthStore } from "@/store/auth";
import { AppShell } from "@/components/layout/AppShell";
import { PageLoader } from "@/components/ui";
import { LoginPage } from "@/pages/LoginPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { DocumentsPage } from "@/pages/DocumentsPage";
import { DocumentDetailPage } from "@/pages/DocumentDetailPage";
import { GraphPage } from "@/pages/GraphPage";
import { SearchPage } from "@/pages/SearchPage";
import { AssistantPage } from "@/pages/AssistantPage";
import { ProvidersPage } from "@/pages/ProvidersPage";
import { PromptsPage } from "@/pages/PromptsPage";
import { ModelManagerPage } from "@/pages/ModelManagerPage";
import { LabPage } from "@/pages/LabPage";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { TimelinePage } from "@/pages/TimelinePage";
import { AdminPage } from "@/pages/AdminPage";
import { SettingsPage } from "@/pages/SettingsPage";

function RequireAuth({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem("ses_access");
  const { data: me, isLoading, error } = useMe();
  const setUser = useAuthStore((s) => s.setUser);

  if (!token) return <Navigate to="/login" replace />;
  if (isLoading) return <PageLoader />;
  if (error || !me) {
    localStorage.removeItem("ses_access");
    localStorage.removeItem("ses_refresh");
    return <Navigate to="/login" replace />;
  }
  setUser(me);
  return <>{children}</>;
}

function RoleGuard({ children, roles }: { children: React.ReactNode; roles: string[] }) {
  const user = useAuthStore((s) => s.user);
  if (user && !roles.includes(user.role?.code ?? "")) {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <RequireAuth>
            <AppShell />
          </RequireAuth>
        }
      >
        <Route path="/" element={<DashboardPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="/documents/:id" element={<DocumentDetailPage />} />
        <Route path="/graph" element={<GraphPage />} />
        <Route path="/search" element={<SearchPage />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route
          path="/providers"
          element={
            <RoleGuard roles={["admin", "ai_engineer"]}>
              <ProvidersPage />
            </RoleGuard>
          }
        />
        <Route
          path="/prompts"
          element={
            <RoleGuard roles={["admin", "ai_engineer"]}>
              <PromptsPage />
            </RoleGuard>
          }
        />
        <Route
          path="/models"
          element={
            <RoleGuard roles={["admin", "ai_engineer"]}>
              <ModelManagerPage />
            </RoleGuard>
          }
        />
        <Route
          path="/lab"
          element={
            <RoleGuard roles={["admin", "knowledge_manager", "ai_engineer"]}>
              <LabPage />
            </RoleGuard>
          }
        />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/timeline" element={<TimelinePage />} />
        <Route
          path="/admin"
          element={
            <RoleGuard roles={["admin"]}>
              <AdminPage />
            </RoleGuard>
          }
        />
        <Route
          path="/settings"
          element={
            <RoleGuard roles={["admin", "knowledge_manager", "ai_engineer"]}>
              <SettingsPage />
            </RoleGuard>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
