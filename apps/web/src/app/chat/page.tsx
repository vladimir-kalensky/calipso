"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/sidebar";
import { api } from "@/lib/api";

interface Message {
  role: string;
  content: string;
}

export default function ChatPage() {
  const router = useRouter();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [chatId, setChatId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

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

    api.createChat(wsId).then((chat: { id: string }) => setChatId(chat.id));
  }, [router]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleSend(e: FormEvent) {
    e.preventDefault();
    if (!input.trim() || !chatId || loading) return;

    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setLoading(true);

    try {
      const response = await api.sendMessage(chatId, userMsg) as { role: string; content: string };
      setMessages((prev) => [...prev, { role: response.role, content: response.content }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Ошибка: ${err instanceof Error ? err.message : "unknown"}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell>
      <div className="flex flex-col h-screen">
        <header className="border-b border-border px-6 py-4">
          <h1 className="text-lg font-semibold">Чат с RAG</h1>
          <p className="text-sm text-muted">Ответы на основе документов workspace</p>
        </header>

        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          {messages.length === 0 && (
            <div className="text-center text-muted mt-20">
              <p className="text-lg">Задайте вопрос по вашим документам</p>
              <p className="text-sm mt-2">Загрузите файлы в разделе «Документы» для RAG</p>
            </div>
          )}
          {messages.map((msg, i) => (
            <div
              key={i}
              className={`max-w-2xl ${msg.role === "user" ? "ml-auto" : ""}`}
            >
              <div
                className={`rounded-xl px-4 py-3 text-sm whitespace-pre-wrap ${
                  msg.role === "user"
                    ? "bg-primary text-white"
                    : "bg-card border border-border"
                }`}
              >
                {msg.content}
              </div>
            </div>
          ))}
          {loading && (
            <div className="text-muted text-sm animate-pulse">Думаю...</div>
          )}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={handleSend} className="border-t border-border p-4">
          <div className="flex gap-3 max-w-3xl mx-auto">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Сообщение..."
              className="flex-1 bg-card border border-border rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-primary"
            />
            <button
              type="submit"
              disabled={loading}
              className="bg-primary hover:bg-primary/90 text-white px-6 py-3 rounded-xl transition disabled:opacity-50"
            >
              Отправить
            </button>
          </div>
        </form>
      </div>
    </AppShell>
  );
}
