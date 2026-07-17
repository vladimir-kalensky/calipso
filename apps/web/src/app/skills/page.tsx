"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

interface Skill {
  id: string;
  name: string;
  description: string;
  scope: string;
  definition: string;
  is_active: boolean;
}

const DEFAULT_SKILL = `name: My Skill
description: Custom skill description
triggers:
  - /myskill
tools:
  - rag_search
scope: personal
prompt: |
  You are a helpful assistant specialized in...
permissions: []
version: 1
is_active: true
`;

export default function SkillsPage() {
  const router = useRouter();
  const [skills, setSkills] = useState<Skill[]>([]);
  const [showEditor, setShowEditor] = useState(false);
  const [definition, setDefinition] = useState(DEFAULT_SKILL);
  const [name, setName] = useState("My Skill");

  useEffect(() => {
    if (!api.getToken()) {
      router.push("/");
      return;
    }
    const wsId = localStorage.getItem("calipso_workspace_id");
    api.listSkills(wsId || undefined).then((s) => setSkills(s as Skill[]));
  }, [router]);

  async function handleCreate() {
    const wsId = localStorage.getItem("calipso_workspace_id");
    await api.createSkill({
      name,
      definition,
      workspace_id: wsId || undefined,
    });
    setShowEditor(false);
    const updated = await api.listSkills(wsId || undefined) as Skill[];
    setSkills(updated);
  }

  return (
    <AppShell>
      <div className="p-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Навыки</h1>
            <p className="text-muted text-sm mt-1">Переиспользуемые AI-workflows в YAML</p>
          </div>
          <button
            onClick={() => setShowEditor(!showEditor)}
            className="bg-primary hover:bg-primary/90 text-white px-4 py-2 rounded-lg transition"
          >
            + Создать навык
          </button>
        </div>

        {showEditor && (
          <div className="bg-card border border-border rounded-xl p-4 mb-6 space-y-3">
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Название"
              className="w-full bg-background border border-border rounded-lg px-3 py-2"
            />
            <textarea
              value={definition}
              onChange={(e) => setDefinition(e.target.value)}
              rows={14}
              className="w-full bg-background border border-border rounded-lg px-3 py-2 font-mono text-sm"
            />
            <div className="flex gap-2">
              <button onClick={handleCreate} className="bg-primary text-white px-4 py-2 rounded-lg">
                Сохранить
              </button>
              <button
                onClick={() => setShowEditor(false)}
                className="text-muted px-4 py-2 rounded-lg hover:text-foreground"
              >
                Отмена
              </button>
            </div>
          </div>
        )}

        <div className="grid gap-3">
          {skills.map((skill) => (
            <div key={skill.id} className="bg-card border border-border rounded-xl p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium">{skill.name}</p>
                  <p className="text-sm text-muted">{skill.description || "Без описания"}</p>
                </div>
                <span className="text-xs bg-primary/15 text-primary px-2 py-1 rounded">
                  {skill.scope}
                </span>
              </div>
            </div>
          ))}
          {skills.length === 0 && !showEditor && (
            <div className="text-center text-muted py-12">
              Создайте первый навык для автоматизации задач
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
