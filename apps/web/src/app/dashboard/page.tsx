"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<{ email: string; full_name: string } | null>(null);
  const [workspaces, setWorkspaces] = useState<Array<{ id: string; name: string; slug: string }>>([]);

  useEffect(() => {
    if (!api.getToken()) {
      router.push("/");
      return;
    }

    Promise.all([api.me(), api.listWorkspaces()])
      .then(([u, ws]) => {
        setUser(u);
        setWorkspaces(ws);
        if (ws.length > 0) {
          localStorage.setItem("calipso_workspace_id", ws[0].id);
        }
      })
      .catch(() => router.push("/"));
  }, [router]);

  async function createWorkspace() {
    const name = prompt("Название workspace:");
    if (!name) return;
    const slug = name.toLowerCase().replace(/\s+/g, "-");
    const ws = await api.createWorkspace(name, slug) as { id: string; name: string; slug: string };
    setWorkspaces((prev) => [...prev, ws]);
    localStorage.setItem("calipso_workspace_id", ws.id);
  }

  return (
    <AppShell>
      <div className="p-8 max-w-4xl">
        <h1 className="text-2xl font-bold mb-1">
          Добро пожаловать{user?.full_name ? `, ${user.full_name}` : ""}
        </h1>
        <p className="text-muted mb-8">{user?.email}</p>

        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Workspaces</h2>
            <button
              onClick={createWorkspace}
              className="text-sm bg-primary hover:bg-primary/90 text-white px-4 py-2 rounded-lg transition"
            >
              + Создать
            </button>
          </div>

          {workspaces.length === 0 ? (
            <div className="bg-card border border-border rounded-xl p-8 text-center text-muted">
              Создайте workspace для начала работы
            </div>
          ) : (
            <div className="grid gap-3">
              {workspaces.map((ws) => (
                <div
                  key={ws.id}
                  className="bg-card border border-border rounded-xl p-4 flex items-center justify-between"
                >
                  <div>
                    <p className="font-medium">{ws.name}</p>
                    <p className="text-sm text-muted">{ws.slug}</p>
                  </div>
                  <button
                    onClick={() => localStorage.setItem("calipso_workspace_id", ws.id)}
                    className="text-sm text-primary hover:underline"
                  >
                    Выбрать
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
