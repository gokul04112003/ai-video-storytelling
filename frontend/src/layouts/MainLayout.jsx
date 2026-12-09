import { AnimatePresence, motion } from "framer-motion";
import {
  Bell,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Film,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Moon,
  Plus,
  Search,
  Settings,
  Shield,
  Sparkles,
  Sun,
  Wand2,
  X,
} from "lucide-react";
import { useState } from "react";

export const STUDIO_THEMES = [
  { key: "obsidian", label: "Obsidian Director", swatch: "linear-gradient(135deg, #7c3aed, #22d3ee)" },
  { key: "cyberpunk", label: "Cyberpunk Neon", swatch: "linear-gradient(135deg, #ec4899, #22d3ee)" },
  { key: "golden", label: "Golden Cinema", swatch: "linear-gradient(135deg, #f59e0b, #b45309)" },
  { key: "emerald", label: "Emerald Documentary", swatch: "linear-gradient(135deg, #10b981, #2dd4bf)" },
  { key: "daylight", label: "Minimalist Daylight", swatch: "linear-gradient(135deg, #f8fafc, #2563eb)" },
];

const NAV_ITEMS = [
  { key: "overview", label: "Dashboard", icon: LayoutDashboard },
  { key: "projects", label: "My Projects", icon: FolderKanban },
  { key: "library", label: "Video Library", icon: Film },
  { key: "multi-video", label: "Story Generator", icon: Wand2 },
  { key: "narration", label: "AI Narration", icon: Mic },
  { key: "stories", label: "Generated Stories", icon: BookOpen },
  { key: "settings", label: "Settings", icon: Settings },
];

export function MainLayout({
  user,
  activeView,
  theme,
  searchQuery = "",
  onSearchChange,
  notifications = [],
  onThemeChange,
  onNavigate,
  onCreateNewStory,
  onLogout,
  children,
}) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [showNotifs, setShowNotifs] = useState(false);

  if (!user) {
    return (
      <div className="app-shell">
        <header className="topbar topbar-public">
          <div className="topbar-left">
            <div className="brand-btn">
              <span className="brand-mark">
                <Sparkles size={17} />
              </span>
              <span>
                <span>StoryForge AI</span>
                <span className="brand-sub">Cinematic Multi-Video Studio</span>
              </span>
            </div>
          </div>
          <div className="topbar-right">
            <div className="theme-pills" role="group" aria-label="Studio Themes">
              {STUDIO_THEMES.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  title={`Theme: ${t.label}`}
                  className={`theme-swatch ${theme === t.key ? "active" : ""}`}
                  style={{ background: t.swatch }}
                  onClick={() => onThemeChange(t.key)}
                />
              ))}
            </div>
          </div>
        </header>
        <main className="main-container">{children}</main>
      </div>
    );
  }

  const initials = (user.full_name || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const isLight = theme === "daylight";

  function handleNavClick(key) {
    onNavigate(key);
    setMobileOpen(false);
  }

  return (
    <div className={`saas-layout ${collapsed ? "sidebar-collapsed" : ""}`}>
      {/* Mobile Sidebar Backdrop */}
      {mobileOpen && (
        <div className="mobile-backdrop" onClick={() => setMobileOpen(false)} />
      )}

      {/* Left Collapsible Sidebar */}
      <aside className={`saas-sidebar ${collapsed ? "collapsed" : ""} ${mobileOpen ? "mobile-open" : ""}`}>
        <div className="sidebar-brand-row">
          <button type="button" className="brand-btn" onClick={() => handleNavClick("overview")}>
            <span className="brand-mark">
              <Sparkles size={17} />
            </span>
            {!collapsed && (
              <span>
                <span>StoryForge AI</span>
                <span className="brand-sub">Director SaaS</span>
              </span>
            )}
          </button>

          <button
            type="button"
            className="icon-btn desktop-only"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight size={15} /> : <ChevronLeft size={15} />}
          </button>
          <button
            type="button"
            className="icon-btn mobile-only"
            onClick={() => setMobileOpen(false)}
            aria-label="Close menu"
          >
            <X size={15} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Primary Sidebar">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive =
              activeView === item.key ||
              (item.key === "projects" && activeView === "workspace");
            return (
              <button
                key={item.key}
                type="button"
                title={collapsed ? item.label : undefined}
                className={`sidebar-link ${isActive ? "active" : ""}`}
                onClick={() => handleNavClick(item.key)}
              >
                <Icon size={18} className="sidebar-link-icon" />
                {!collapsed && <span>{item.label}</span>}
                {isActive && <span className="sidebar-active-glow" />}
              </button>
            );
          })}

          {user.role === "admin" && (
            <button
              type="button"
              title={collapsed ? "Admin Telemetry" : undefined}
              className={`sidebar-link ${activeView === "admin" ? "active" : ""}`}
              onClick={() => handleNavClick("admin")}
            >
              <Shield size={18} className="sidebar-link-icon" />
              {!collapsed && <span>Admin Telemetry</span>}
              {activeView === "admin" && <span className="sidebar-active-glow" />}
            </button>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user-card">
            <div className="avatar-circle">{initials}</div>
            {!collapsed && (
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="sidebar-user-name">{user.full_name}</div>
                <div className="muted" style={{ fontSize: "0.7rem" }}>
                  {user.role.toUpperCase()} PLAN
                </div>
              </div>
            )}
            <button
              type="button"
              className="icon-btn"
              onClick={onLogout}
              title="Sign Out"
              aria-label="Sign Out"
            >
              <LogOut size={14} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area + Top Navbar */}
      <div className="saas-main-wrap">
        <header className="topbar saas-topbar">
          <div className="topbar-left" style={{ flex: 1 }}>
            <button
              type="button"
              className="icon-btn mobile-only"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={18} />
            </button>

            <div className="topbar-search">
              <Search size={15} className="muted" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => onSearchChange?.(e.target.value)}
                placeholder="Search projects, videos, or generated stories..."
                aria-label="Search workspace"
              />
            </div>
          </div>

          <div className="topbar-right">
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={onCreateNewStory}
            >
              <Plus size={15} />
              <span>Create New Story</span>
            </button>

            <div style={{ position: "relative" }}>
              <button
                type="button"
                className="icon-btn"
                onClick={() => setShowNotifs((s) => !s)}
                aria-label="Notifications"
                title="Recent Activity & Notifications"
              >
                <Bell size={16} />
                {notifications.length > 0 && <span className="notif-dot" />}
              </button>

              <AnimatePresence>
                {showNotifs && (
                  <motion.div
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 6 }}
                    className="notif-popover card card-elevated"
                  >
                    <div className="section-header" style={{ marginBottom: "0.5rem" }}>
                      <strong style={{ fontSize: "0.86rem" }}>Studio Notifications</strong>
                      <button type="button" className="icon-btn-plain" onClick={() => setShowNotifs(false)}>
                        <X size={14} />
                      </button>
                    </div>
                    {notifications.length === 0 ? (
                      <p className="muted" style={{ margin: 0, fontSize: "0.8rem" }}>
                        No recent events yet.
                      </p>
                    ) : (
                      <div style={{ display: "flex", flexDirection: "column", gap: "0.45rem" }}>
                        {notifications.slice(0, 5).map((n, i) => (
                          <div key={i} className="notif-row">
                            <span style={{ fontSize: "0.8rem" }}>{n.text}</span>
                            <span className="muted mono" style={{ fontSize: "0.68rem" }}>{n.time}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            <button
              type="button"
              className="icon-btn"
              onClick={() => onThemeChange(isLight ? "obsidian" : "daylight")}
              title={isLight ? "Switch to Obsidian Dark" : "Switch to Minimalist Daylight"}
              aria-label="Toggle dark/light theme"
            >
              {isLight ? <Moon size={16} /> : <Sun size={16} />}
            </button>

            <div className="theme-pills desktop-only" role="group" aria-label="Studio Themes">
              {STUDIO_THEMES.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  title={`Theme: ${t.label}`}
                  className={`theme-swatch ${theme === t.key ? "active" : ""}`}
                  style={{ background: t.swatch }}
                  onClick={() => onThemeChange(t.key)}
                />
              ))}
            </div>

            <button
              type="button"
              className="avatar-circle avatar-btn"
              onClick={() => handleNavClick("settings")}
              title={`${user.full_name} (${user.role})`}
            >
              {initials}
            </button>
          </div>
        </header>

        <main className="saas-content">
          <motion.div
            key={activeView}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22 }}
          >
            {children}
          </motion.div>
        </main>

        <footer className="studio-footer">
          <span>StoryForge AI · Runway × Premiere SaaS Studio</span>
          <span className="mono">BLIP Vision · Whisper ASR · Tamil / English / Tanglish Voice</span>
        </footer>
      </div>
    </div>
  );
}
