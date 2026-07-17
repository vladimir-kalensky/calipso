const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiClient {
  private token: string | null = null;

  setToken(token: string) {
    this.token = token;
    if (typeof window !== "undefined") {
      localStorage.setItem("calipso_token", token);
    }
  }

  getToken(): string | null {
    if (this.token) return this.token;
    if (typeof window !== "undefined") {
      return localStorage.getItem("calipso_token");
    }
    return null;
  }

  clearToken() {
    this.token = null;
    if (typeof window !== "undefined") {
      localStorage.removeItem("calipso_token");
    }
  }

  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      ...(options.headers as Record<string, string>),
    };

    if (!(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }

    const token = this.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_URL}${path}`, { ...options, headers });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Request failed" }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    if (response.status === 204) return undefined as T;
    return response.json();
  }

  // Auth
  register(email: string, password: string, fullName: string) {
    return this.request("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
  }

  login(email: string, password: string) {
    return this.request<{ access_token: string; refresh_token: string }>(
      "/api/v1/auth/login",
      { method: "POST", body: JSON.stringify({ email, password }) }
    );
  }

  me() {
    return this.request<{ id: string; email: string; full_name: string }>(
      "/api/v1/auth/me"
    );
  }

  // Workspaces
  createWorkspace(name: string, slug: string) {
    return this.request("/api/v1/workspaces", {
      method: "POST",
      body: JSON.stringify({ name, slug, description: "" }),
    });
  }

  listWorkspaces() {
    return this.request<Array<{ id: string; name: string; slug: string }>>(
      "/api/v1/workspaces"
    );
  }

  // Documents
  uploadDocument(workspaceId: string, file: File) {
    const form = new FormData();
    form.append("file", file);
    return this.request(`/api/v1/documents/upload?workspace_id=${workspaceId}`, {
      method: "POST",
      body: form,
    });
  }

  listDocuments(workspaceId: string) {
    return this.request(`/api/v1/documents?workspace_id=${workspaceId}`);
  }

  // Chats
  createChat(workspaceId: string, title?: string) {
    return this.request("/api/v1/chats", {
      method: "POST",
      body: JSON.stringify({ workspace_id: workspaceId, title: title || "New Chat" }),
    });
  }

  listChats(workspaceId: string) {
    return this.request(`/api/v1/chats?workspace_id=${workspaceId}`);
  }

  sendMessage(chatId: string, content: string) {
    return this.request(`/api/v1/chats/${chatId}/messages`, {
      method: "POST",
      body: JSON.stringify({ content }),
    });
  }

  // Skills
  listSkills(workspaceId?: string) {
    const qs = workspaceId ? `?workspace_id=${workspaceId}` : "";
    return this.request(`/api/v1/skills${qs}`);
  }

  createSkill(data: { name: string; definition: string; workspace_id?: string }) {
    return this.request("/api/v1/skills", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  // Connectors
  getGoogleDriveAuthUrl(workspaceId: string) {
    return this.request<{ auth_url: string }>(
      `/api/v1/connectors/google-drive/auth?workspace_id=${workspaceId}`
    );
  }

  listConnectors(workspaceId: string) {
    return this.request(`/api/v1/connectors?workspace_id=${workspaceId}`);
  }

  // LLM
  listProviders() {
    return this.request<{ providers: Record<string, string[]> }>(
      "/api/v1/llm/providers"
    );
  }
}

export const api = new ApiClient();
