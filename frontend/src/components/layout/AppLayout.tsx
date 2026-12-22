
import type { ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";

import {
  BrainCircuit,
  Inbox,
  MessageSquare,
  Search,
} from "lucide-react";

import { knowledgeApi } from "../../api/knowledge";

export type AppPage = "knowledge" | "search" | "query";

interface AppLayoutProps {
  children: ReactNode;
  activePage: AppPage;
}

const navigation = [
  {
    id: "knowledge",
    label: "Knowledge Inbox",
    icon: Inbox,
  },
  {
    id: "search",
    label: "Semantic Search",
    icon: Search,
  },
  {
    id: "query",
    label: "Ask AI",
    icon: MessageSquare,
  },
] as const;

export default function AppLayout({
  children,
  activePage,
}: AppLayoutProps) {
  const readiness = useQuery({
    queryKey: ["readiness"],
    queryFn: ({ signal }) =>
      knowledgeApi.getReadiness(signal),
    refetchInterval: 30_000,
  });

  const isReady = readiness.data?.status === "ready";

  const statusLabel = readiness.isPending
    ? "Checking services..."
    : isReady
      ? "Local AI connected"
      : "Services not ready";

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">
          <BrainCircuit size={28} />
          <span>Turium</span>
        </div>

        <nav
          className="navigation"
          aria-label="Main navigation"
        >
          {navigation.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.id;

            return (
              <a
                key={item.id}
                href={`#${item.id}`}
                className={`nav-item ${
                  isActive ? "active" : ""
                }`}
                aria-current={
                  isActive ? "page" : undefined
                }
              >
                <Icon size={19} />
                <span>{item.label}</span>
              </a>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="service-status" role="status">
            <span
              className={`status-dot ${
                isReady ? "online" : "offline"
              }`}
            />
            {statusLabel}
          </div>

          <span className="model-label">
            Qwen 2.5 3B · Local AI
          </span>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          Knowledge Workspace
        </header>

        <main className="main-content">
          {children}
        </main>
      </div>
    </div>
  );
}
