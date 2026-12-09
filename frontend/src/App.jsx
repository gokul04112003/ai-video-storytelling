import { useEffect, useState } from "react";
import { ToastProvider } from "./components/ToastProvider";
import { useAuth } from "./hooks/useAuth";
import { MainLayout } from "./layouts/MainLayout";
import { AdminPage } from "./pages/AdminPage";
import { AuthPage } from "./pages/AuthPage";
import { DashboardOverviewPage } from "./pages/DashboardOverviewPage";
import { DashboardPage } from "./pages/DashboardPage";
import { GeneratedStoriesPage } from "./pages/GeneratedStoriesPage";
import { MultiVideoPage } from "./pages/MultiVideoPage";
import { SettingsPage } from "./pages/SettingsPage";
import { VideoLibraryPage } from "./pages/VideoLibraryPage";
import { WorkspacePage } from "./pages/WorkspacePage";
import { api } from "./services/api";

function AppShell() {
  const { user, initializing, authError, login, register, logout } = useAuth();
  const [view, setView] = useState("overview");
  const [activeProjectId, setActiveProjectId] = useState(null);
  const [activeMultiSessionId, setActiveMultiSessionId] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [notifications, setNotifications] = useState([]);
  const [theme, setTheme] = useState(() => localStorage.getItem("storystudio_theme") || "obsidian");

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("storystudio_theme", theme);
  }, [theme]);

  useEffect(() => {
    if (!user) return;
    api
      .listMultiVideoSessions()
      .then((sessions) => {
        const items = (sessions || []).slice(0, 4).map((s) => ({
          text: `${s.title} (${s.clips?.length || 0} videos) — ${s.status}`,
          time: new Date(s.updated_at || s.created_at).toLocaleTimeString(),
        }));
        setNotifications(items);
      })
      .catch(() => {});
  }, [user, view]);

  if (initializing) {
    return (
      <MainLayout theme={theme} onThemeChange={setTheme} onNavigate={() => {}}>
        <div className="card skeleton-card" style={{ height: "160px" }} />
      </MainLayout>
    );
  }

  if (!user) {
    return (
      <MainLayout theme={theme} onThemeChange={setTheme} onNavigate={() => {}}>
        <AuthPage onLogin={login} onRegister={register} error={authError} />
      </MainLayout>
    );
  }

  function openProject(projectId) {
    setActiveProjectId(projectId);
    setView("workspace");
  }

  function openMultiVideoSession(sessionId) {
    setActiveMultiSessionId(sessionId);
    setView("multi-video");
  }

  function handleCreateNewStory() {
    setActiveMultiSessionId(null);
    setView("multi-video");
  }

  return (
    <MainLayout
      user={user}
      activeView={view}
      theme={theme}
      searchQuery={searchQuery}
      onSearchChange={setSearchQuery}
      notifications={notifications}
      onThemeChange={setTheme}
      onNavigate={setView}
      onCreateNewStory={handleCreateNewStory}
      onLogout={() => {
        logout();
        setActiveProjectId(null);
        setActiveMultiSessionId(null);
        setView("overview");
      }}
    >
      {view === "admin" && user.role === "admin" ? (
        <AdminPage />
      ) : view === "multi-video" ? (
        <MultiVideoPage initialSessionId={activeMultiSessionId} focusSection="all" />
      ) : view === "narration" ? (
        <MultiVideoPage initialSessionId={activeMultiSessionId} focusSection="narration" />
      ) : view === "library" ? (
        <VideoLibraryPage searchQuery={searchQuery} onOpenMultiVideoSession={openMultiVideoSession} />
      ) : view === "stories" ? (
        <GeneratedStoriesPage
          searchQuery={searchQuery}
          onOpenMultiVideoSession={openMultiVideoSession}
          onCreateNewStory={handleCreateNewStory}
        />
      ) : view === "settings" ? (
        <SettingsPage user={user} theme={theme} onThemeChange={setTheme} />
      ) : view === "workspace" && activeProjectId ? (
        <WorkspacePage projectId={activeProjectId} onBack={() => setView("projects")} />
      ) : view === "projects" ? (
        <DashboardPage onOpenProject={openProject} />
      ) : (
        <DashboardOverviewPage
          searchQuery={searchQuery}
          onNavigate={setView}
          onOpenProject={openProject}
          onOpenMultiVideoSession={openMultiVideoSession}
        />
      )}
    </MainLayout>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AppShell />
    </ToastProvider>
  );
}
