"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

interface Connector {
  id: string;
  type: string;
  name: string;
  is_active: boolean;
  last_sync_at: string | null;
}

export default function ConnectorsPage() {
  const router = useRouter();
  const [connectors, setConnectors] = useState<Connector[]>([]);
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);

  useEffect(() => {
    if (!api.getToken()) {
      router.push("/");
      return;
    }
    const wsId = localStorage.getItem("calipso_workspace_id");
    if (!wsId) {
      router.push("/dashboard");
      return;
    }
    setWorkspaceId(wsId);
    api.listConnectors(wsId).then((c) => setConnectors(c as Connector[]));
  }, [router]);

  async function connectGoogleDrive() {
    if (!workspaceId) return;
    const { auth_url } = await api.getGoogleDriveAuthUrl(workspaceId);
    window.location.href = auth_url;
  }

  return (
    <AppShell>
      <div className="p-8">
        <h1 className="text-2xl font-bold mb-1">Коннекторы</h1>
        <p className="text-muted text-sm mb-8">Подключение корпоративных хранилищ</p>

        <div className="grid gap-4 max-w-lg">
          <div className="bg-card border border-border rounded-xl p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">Google Drive</p>
                <p className="text-sm text-muted mt-1">
                  Синхронизация файлов с автоиндексацией
                </p>
              </div>
              <button
                onClick={connectGoogleDrive}
                className="bg-primary hover:bg-primary/90 text-white px-4 py-2 rounded-lg text-sm transition"
              >
                Подключить
              </button>
            </div>
          </div>
        </div>

        {connectors.length > 0 && (
          <section className="mt-8">
            <h2 className="text-lg font-semibold mb-4">Активные подключения</h2>
            <div className="grid gap-3">
              {connectors.map((c) => (
                <div
                  key={c.id}
                  className="bg-card border border-border rounded-xl p-4 flex items-center justify-between"
                >
                  <div>
                    <p className="font-medium">{c.name}</p>
                    <p className="text-sm text-muted">{c.type}</p>
                  </div>
                  <span className="text-xs text-green-400">Активен</span>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </AppShell>
  );
}
