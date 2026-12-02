// Internal Vercel services, reached through bindings declared on `web` in the root vercel.json.
// Vercel injects the base URLs at runtime (functions only: not at build time, not in middleware).
// Never set PIPELINE_URL / LOCAL_TRAIN_URL yourself; `vercel dev` injects them locally too.

type Service = "PIPELINE_URL" | "LOCAL_TRAIN_URL";

export const serviceUrl = (env: Service, path: string): URL | null => {
  const base = process.env[env];
  if (!base) return null;
  // Keep any path prefix on the base URL: "https://x/svc" + "search" -> "https://x/svc/search".
  return new URL(path.replace(/^\//, ""), base.endsWith("/") ? base : `${base}/`);
};

export async function callService<T>(env: Service, path: string, timeoutMs = 8000): Promise<T> {
  const url = serviceUrl(env, path);
  if (!url) throw new Error(`${env} is not bound`);
  const res = await fetch(url, { signal: AbortSignal.timeout(timeoutMs), cache: "no-store" });
  if (!res.ok) throw new Error(`${env} ${url.pathname} -> HTTP ${res.status}`);
  return (await res.json()) as T;
}
