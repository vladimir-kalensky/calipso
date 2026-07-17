"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Upload } from "lucide-react";
import { AppShell } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

interface Document {
  id: string;
  filename: string;
  size: number;
  index_status: string;
  source: string;
  created_at: string;
}

const statusLabels: Record<string, string> = {
  pending: "Ожидает",
  indexing: "Индексация...",
  indexed: "Готов",
  failed: "Ошибка",
  empty: "Пустой",
};

export default function DocumentsPage() {
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [uploading, setUploading] = useState(false);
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
    loadDocuments(wsId);
  }, [router]);

  async function loadDocuments(wsId: string) {
    const docs = await api.listDocuments(wsId) as Document[];
    setDocuments(docs);
  }

  async function handleUpload(files: FileList | null) {
    if (!files || !workspaceId) return;
    setUploading(true);
    try {
      for (const file of Array.from(files)) {
        await api.uploadDocument(workspaceId, file);
      }
      await loadDocuments(workspaceId);
    } finally {
      setUploading(false);
    }
  }

  function formatSize(bytes: number) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  return (
    <AppShell>
      <div className="p-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Документы</h1>
            <p className="text-muted text-sm mt-1">Автоматическая индексация при загрузке</p>
          </div>
          <button
            onClick={() => fileRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-2 bg-primary hover:bg-primary/90 text-white px-4 py-2 rounded-lg transition disabled:opacity-50"
          >
            <Upload size={18} />
            {uploading ? "Загрузка..." : "Загрузить"}
          </button>
          <input
            ref={fileRef}
            type="file"
            multiple
            className="hidden"
            onChange={(e) => handleUpload(e.target.files)}
          />
        </div>

        {documents.length === 0 ? (
          <div
            onClick={() => fileRef.current?.click()}
            className="border-2 border-dashed border-border rounded-xl p-16 text-center cursor-pointer hover:border-primary/50 transition"
          >
            <Upload size={40} className="mx-auto text-muted mb-4" />
            <p className="text-muted">Перетащите файлы или нажмите для загрузки</p>
            <p className="text-sm text-muted mt-2">PDF, DOCX, TXT, MD и другие</p>
          </div>
        ) : (
          <div className="bg-card border border-border rounded-xl overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-muted">
                  <th className="text-left px-4 py-3 font-medium">Файл</th>
                  <th className="text-left px-4 py-3 font-medium">Размер</th>
                  <th className="text-left px-4 py-3 font-medium">Источник</th>
                  <th className="text-left px-4 py-3 font-medium">Статус</th>
                </tr>
              </thead>
              <tbody>
                {documents.map((doc) => (
                  <tr key={doc.id} className="border-b border-border last:border-0">
                    <td className="px-4 py-3">{doc.filename}</td>
                    <td className="px-4 py-3 text-muted">{formatSize(doc.size)}</td>
                    <td className="px-4 py-3 text-muted">{doc.source}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-xs ${
                          doc.index_status === "indexed"
                            ? "bg-green-500/15 text-green-400"
                            : doc.index_status === "failed"
                              ? "bg-red-500/15 text-red-400"
                              : "bg-yellow-500/15 text-yellow-400"
                        }`}
                      >
                        {statusLabels[doc.index_status] || doc.index_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
