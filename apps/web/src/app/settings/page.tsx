"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const router = useRouter();
  const [providers, setProviders] = useState<Record<string, string[]>>({});

  useEffect(() => {
    if (!api.getToken()) {
      router.push("/");
      return;
    }
    api.listProviders().then((r) => setProviders(r.providers));
  }, [router]);

  return (
    <AppShell>
      <div className="p-8 max-w-2xl">
        <h1 className="text-2xl font-bold mb-1">Настройки</h1>
        <p className="text-muted text-sm mb-8">Конфигурация on-prem развёртывания</p>

        <section className="mb-8">
          <h2 className="text-lg font-semibold mb-4">LLM-провайдеры</h2>
          <div className="space-y-3">
            {Object.entries(providers).map(([name, models]) => (
              <div key={name} className="bg-card border border-border rounded-xl p-4">
                <p className="font-medium capitalize">{name}</p>
                <p className="text-sm text-muted mt-1">{models.join(", ")}</p>
              </div>
            ))}
            {Object.keys(providers).length === 0 && (
              <p className="text-muted text-sm">
                Настройте API-ключи в .env для активации провайдеров
              </p>
            )}
          </div>
        </section>

        <section>
          <h2 className="text-lg font-semibold mb-4">On-prem компоненты</h2>
          <div className="bg-card border border-border rounded-xl p-4 space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-muted">PostgreSQL + pgvector</span>
              <span className="text-green-400">:5432</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">MinIO (S3)</span>
              <span className="text-green-400">:9000</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Redis</span>
              <span className="text-green-400">:6379</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Ollama (локальные LLM)</span>
              <span className="text-accent">:11434</span>
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
