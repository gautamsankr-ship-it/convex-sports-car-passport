export const fmtDate = (ms: number) =>
  new Date(ms).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });

export const fmtNum = (n: number) => n.toLocaleString("en-GB");

export const STATUS_TEXT: Record<string, string> = {
  SHOWPIECE: "Showpiece (not for sale)",
  ORDERED: "Ordered",
  "IN-BUILD": "In build",
  INSPECTED: "Inspected",
  READY: "Ready for delivery",
  DELIVERED: "Delivered",
  CANCELLED: "Order cancelled",
  SCRAPPED: "Scrapped",
};

export const CERT_NAME: Record<string, string> = { MOT: "MOT", "ROAD-TAX": "Road tax", INSURANCE: "Insurance" };

export const shortAddr = (a: number | null | undefined) => (a == null ? "nobody" : `#${a}`);
