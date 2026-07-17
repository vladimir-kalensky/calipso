"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  MessageSquare,
  FileText,
  Sparkles,
  Plug,
  Settings,
  LayoutDashboard,
} from "lucide-react";
import clsx from "clsx";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "Чат", icon: MessageSquare },
  { href: "/documents", label: "Документы", icon: FileText },
  { href: "/skills", label: "Навыки", icon: Sparkles },
  { href: "/connectors", label: "Коннекторы", icon: Plug },
  { href: "/settings", label: "Настройки", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-60 border-r border-border bg-card flex flex-col h-screen">
      <div className="p-4 border-b border-border">
        <Link href="/dashboard" className="text-xl font-bold tracking-tight">
          Calipso
        </Link>
      </div>
      <nav className="flex-1 p-3 space-y-1">
        {nav.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className={clsx(
              "flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition",
              pathname.startsWith(href)
                ? "bg-primary/15 text-primary"
                : "text-muted hover:text-foreground hover:bg-background"
            )}
          >
            <Icon size={18} />
            {label}
          </Link>
        ))}
      </nav>
    </aside>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-screen">
      <Sidebar />
      <main className="flex-1 overflow-auto">{children}</main>
    </div>
  );
}
