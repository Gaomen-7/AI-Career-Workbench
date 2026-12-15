"use client";

import { useCallback, useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

type CheckState =
  | { status: "loading" }
  | { status: "ok"; detail: string }
  | { status: "error"; detail: string };

async function checkEndpoint(path: string): Promise<CheckState> {
  try {
    const resp = await fetch(`${API_BASE}${path}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    const body: unknown = await resp.json();
    if (!resp.ok) {
      return { status: "error", detail: `HTTP ${resp.status}: ${JSON.stringify(body)}` };
    }
    return { status: "ok", detail: JSON.stringify(body) };
  } catch (err) {
    return { status: "error", detail: err instanceof Error ? err.message : String(err) };
  }
}

function Badge({ state }: { state: CheckState }) {
  if (state.status === "loading") {
    return <span className="badge badge-loading" role="status">检查中…</span>;
  }
  if (state.status === "ok") {
    return <span className="badge badge-ok">正常 · 200</span>;
  }
  return <span className="badge badge-error">异常</span>;
}

export default function Home() {
  const [api, setApi] = useState<CheckState>({ status: "loading" });
  const [db, setDb] = useState<CheckState>({ status: "loading" });

  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const [apiResult, dbResult] = await Promise.all([
        checkEndpoint("/api/v1/health"),
        checkEndpoint("/api/v1/health/db"),
      ]);
      if (!cancelled) {
        setApi(apiResult);
        setDb(dbResult);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  const runChecks = useCallback(() => {
    setApi({ status: "loading" });
    setDb({ status: "loading" });
    setReloadKey((key) => key + 1);
  }, []);

  return (
    <main>
      <h1>AI Career Workbench</h1>
      <p>P0 基础骨架 · 服务健康状态（API：{API_BASE}）</p>

      <div className="card">
        <div>
          <div>API 存活 /api/v1/health</div>
          <div className="detail">{api.status !== "loading" ? api.detail : ""}</div>
        </div>
        <Badge state={api} />
      </div>

      <div className="card">
        <div>
          <div>数据库连通 /api/v1/health/db</div>
          <div className="detail">{db.status !== "loading" ? db.detail : ""}</div>
        </div>
        <Badge state={db} />
      </div>

      <button type="button" onClick={runChecks}>
        重新检查
      </button>
    </main>
  );
}