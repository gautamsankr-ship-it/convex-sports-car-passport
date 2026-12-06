export interface Money { price: number; vat: number; delivery: number; total: number; deposit: number }
export interface ServiceEntry { note: string; included: boolean; workshop: number; miles: number; at: number }
export interface Telemetry { "miles-driven": number; fuel: number; mpg: number; device: number; at: number }
export interface OwnerEntry { owner: number; price: number; at: number; royalty?: number }
export interface Cert { "valid-until": number; ref: string; by: number; at: number }

export interface Passport {
  chassis: string;
  status: string;
  spec?: { colour?: string; trim?: string };
  options?: string[];
  money?: Money;
  owner?: number | null;
  nft?: number;
  odometer?: number;
  "services-left"?: number;
  "delivered-at"?: number;
  "warranty-until"?: number;
  services?: ServiceEntry[];
  telemetry?: Telemetry[];
  owners?: OwnerEntry[];
  compliance?: Record<string, Cert>;
  listing?: { price: number; seller: number } | null;
  fee?: number;
  refunded?: number;
  scrapped?: { reason: string; at: number; by: number; odometer: number };
}

export type CertStatus = "VALID" | "EXPIRED" | "MISSING";

export interface CarResponse {
  data: Passport;
  text: string;
  compliance: Record<string, CertStatus> | null;
  road_legal: boolean | null;
}

export interface Edition {
  data: { model: string; "edition-size": number; sold: number; remaining: number; showpiece: boolean; paused: boolean };
  text: string;
}

export interface CarSummary {
  serial: number; chassis: string; status: string; owner: number | null; odometer: number | null;
  listing?: { price: number; seller: number } | null;
}

export interface DemoRole { role: string; address: number; name: string }
