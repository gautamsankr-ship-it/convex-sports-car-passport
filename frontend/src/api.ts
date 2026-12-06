const BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* not JSON */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* not JSON */
    }
    throw new Error(typeof detail === "string" ? detail : "Request refused");
  }
  return res.json() as Promise<T>;
}

export type ExportFormat = "csv" | "xlsx" | "pdf";
export const exportUrl = (format: ExportFormat, serial?: number) =>
  `${BASE}/export/cars${serial == null ? "" : `/${serial}`}?format=${format}`;

export const demo = {
  roles: () => get<import("./types").DemoRole[]>("/demo/roles"),
  setStatus: (serial: number, status: string) => post("/demo/maker/status", { serial, status }),
  setPaused: (paused: boolean) => post("/demo/maker/pause", { paused }),
  withdraw: () => post<{ withdrawn: number }>("/demo/maker/withdraw"),
  list: (role: string, serial: number, price: number) => post("/demo/owner/list", { role, serial, price }),
  cancelListing: (role: string, serial: number) => post("/demo/owner/cancel-listing", { role, serial }),
  buy: (role: string, serial: number) => post("/demo/buyer/buy", { role, serial }),
};

export const api = {
  edition: () => get<import("./types").Edition>("/edition"),
  cars: () => get<import("./types").CarSummary[]>("/cars"),
  car: (serial: number) => get<import("./types").CarResponse>(`/cars/${serial}`),
};
