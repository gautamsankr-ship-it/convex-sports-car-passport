import { useEffect, useState } from "react";
import { api, exportUrl, type ExportFormat } from "./api";
import { CERT_NAME, STATUS_TEXT, fmtDate, fmtNum, shortAddr } from "./format";
import { ManufacturerView, OwnerView } from "./DemoViews";
import type { CarResponse, CarSummary, CertStatus, Edition } from "./types";

function Badge({ tone, children }: { tone: "green" | "red" | "grey" | "blue"; children: React.ReactNode }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      {children}
    </section>
  );
}

const FORMAT_LABEL: [ExportFormat, string][] = [["pdf", "PDF"], ["xlsx", "Excel"], ["csv", "CSV"]];

function Downloads({ serial }: { serial?: number }) {
  return (
    <div className="downloads">
      {FORMAT_LABEL.map(([f, label]) => (
        <a key={f} href={exportUrl(f, serial)} download>{label}</a>
      ))}
    </div>
  );
}

function certTone(s: CertStatus) {
  return s === "VALID" ? "green" : s === "EXPIRED" ? "red" : "grey";
}

function CarPage({ car, serial }: { car: CarResponse; serial: number }) {
  const p = car.data;
  const delivered = p.status === "DELIVERED";
  const telemetry = p.telemetry ?? [];
  const miles = telemetry.reduce((a, t) => a + t["miles-driven"], 0);
  const fuel = telemetry.reduce((a, t) => a + t.fuel, 0);

  return (
    <>
      <div className="card hero">
        <div>
          <h1>{p.chassis}</h1>
          <p className="muted">
            {p.spec?.colour ?? "?"} with {p.spec?.trim ?? "?"} trim
            {p.options?.length ? ` · options: ${p.options.join(", ")}` : ""}
          </p>
          <div className="dl-row">
            <span className="muted small">Download this car's details:</span>
            <Downloads serial={serial} />
          </div>
        </div>
        <div className="hero-right">
          <Badge tone={p.status === "SCRAPPED" || p.status === "CANCELLED" ? "red" : "blue"}>
            {STATUS_TEXT[p.status] ?? p.status}
          </Badge>
          {car.road_legal !== null && (
            <Badge tone={car.road_legal ? "green" : "red"}>{car.road_legal ? "Road legal" : "Not road legal"}</Badge>
          )}
        </div>
      </div>

      <div className="grid">
        <Section title="Overview">
          {p.status === "SHOWPIECE" && (
            <p className="muted">The manufacturer's showpiece, No. 0. It sits outside the numbered edition, stays with the maker and is not for sale.</p>
          )}
          <dl>
            {p.money && (<><dt>Price (incl. VAT and delivery)</dt><dd>{fmtNum(p.money.total)}</dd></>)}
            {delivered && (<>
              <dt>Current owner</dt><dd>{shortAddr(p.owner)}</dd>
              <dt>NFT id</dt><dd>{p.nft}</dd>
              <dt>Odometer</dt><dd>{fmtNum(p.odometer ?? 0)} miles</dd>
              <dt>Delivered</dt><dd>{p["delivered-at"] ? fmtDate(p["delivered-at"]) : "-"}</dd>
              <dt>Warranty until</dt><dd>{p["warranty-until"] ? fmtDate(p["warranty-until"]) : "-"}</dd>
              <dt>Included services left</dt><dd>{p["services-left"]}</dd>
            </>)}
            {p.listing && (<><dt>For sale at</dt><dd>{fmtNum(p.listing.price)}</dd></>)}
          </dl>
        </Section>

        {car.compliance && (
          <Section title="MOT, road tax and insurance">
            <ul className="plain">
              {Object.entries(car.compliance).map(([kind, status]) => {
                const cert = p.compliance?.[kind];
                return (
                  <li key={kind}>
                    <strong>{CERT_NAME[kind] ?? kind}</strong>{" "}
                    <Badge tone={certTone(status)}>{status === "MISSING" ? "No certificate" : status.toLowerCase()}</Badge>
                    {cert && <span className="muted"> until {fmtDate(cert["valid-until"])} · ref {cert.ref}</span>}
                  </li>
                );
              })}
            </ul>
          </Section>
        )}
      </div>

      {delivered && (
        <Section title="Service history">
          {p.services?.length ? (
            <table>
              <thead><tr><th>Date</th><th>Miles</th><th>Work</th><th>Workshop</th><th>Cost</th></tr></thead>
              <tbody>
                {p.services.map((s, i) => (
                  <tr key={i}>
                    <td>{fmtDate(s.at)}</td><td>{fmtNum(s.miles)}</td><td>{s.note}</td>
                    <td>{shortAddr(s.workshop)}</td><td>{s.included ? "included" : "paid"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <p className="muted">No services recorded yet.</p>}
        </Section>
      )}

      {telemetry.length > 0 && (
        <Section title="Fuel economy">
          <p className="big">{(miles / fuel).toFixed(1)} <span className="muted">miles per gallon</span></p>
          <p className="muted">{fmtNum(miles)} miles over {telemetry.length} readings from the car's device. Mileage and fuel only: no location is stored.</p>
        </Section>
      )}

      {p.owners && p.owners.length > 0 && (
        <Section title="Owner history">
          <ol className="timeline">
            {p.owners.map((o, i) => (
              <li key={i}>
                <strong>{shortAddr(o.owner)}</strong> · {fmtDate(o.at)} · {fmtNum(o.price)}
                {o.royalty ? <span className="muted"> (royalty {fmtNum(o.royalty)} to the maker)</span> : null}
              </li>
            ))}
          </ol>
        </Section>
      )}

      {p.scrapped && (
        <Section title="End of life">
          <p>Scrapped on {fmtDate(p.scrapped.at)} ({p.scrapped.reason.toLowerCase().replace("-", " ")}) at {fmtNum(p.scrapped.odometer)} miles.</p>
        </Section>
      )}

      <Section title="In plain English">
        <pre className="plain-text">{car.text}</pre>
      </Section>
    </>
  );
}

export default function App() {
  const [edition, setEdition] = useState<Edition | null>(null);
  const [cars, setCars] = useState<CarSummary[]>([]);
  const [serial, setSerial] = useState<number | null>(null);
  const [car, setCar] = useState<CarResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<"public" | "owner" | "maker">("public");
  const [tick, setTick] = useState(0);
  const reload = () => setTick((n) => n + 1);

  useEffect(() => {
    api.edition().then(setEdition).catch((e) => setError(e.message));
    api.cars().then((list) => {
      setCars(list);
      setSerial((s) => s ?? (list.length ? list[0].serial : null));
    }).catch((e) => setError(e.message));
  }, [tick]);

  useEffect(() => {
    if (serial == null) return;
    api.car(serial).then((c) => { setCar(c); setError(null); }).catch((e) => setError(e.message));
  }, [serial, tick]);

  return (
    <div className="page">
      <header>
        <h1 className="brand">Digital Car Passport</h1>
        {edition && <p className="muted">{edition.text}</p>}
        <nav className="tabs">
          <button className={view === "public" ? "active" : ""} onClick={() => setView("public")}>Public passport</button>
          <button className={view === "owner" ? "active" : ""} onClick={() => setView("owner")}>Owner</button>
          <button className={view === "maker" ? "active" : ""} onClick={() => setView("maker")}>Manufacturer</button>
        </nav>
      </header>

      {error && <div className="card error">Could not load data: {error}. Is the API running on port 8000?</div>}

      {view === "owner" && <OwnerView cars={cars} reload={reload} />}
      {view === "maker" && <ManufacturerView cars={cars} edition={edition} reload={reload} />}

      {view === "public" && <div className="layout">
        <aside className="card">
          <h2>Cars</h2>
          <ul className="plain pick">
            {cars.map((c) => (
              <li key={c.serial}>
                <button className={c.serial === serial ? "active" : ""} onClick={() => setSerial(c.serial)}>
                  <strong>{c.chassis}</strong>
                  <span className="muted"> {STATUS_TEXT[c.status] ?? c.status}</span>
                </button>
              </li>
            ))}
          </ul>
          {cars.length === 0 && !error && <p className="muted">No cars yet.</p>}
          {cars.length > 0 && (<>
            <h2 className="sub">Download all cars</h2>
            <Downloads />
          </>)}
        </aside>
        <main>{car ? <CarPage car={car} serial={serial!} /> : !error && <p className="muted">Loading…</p>}</main>
      </div>}

      <footer className="muted">
        Educational demo on a Convex test network. Not audited. No personal data is stored on-chain.
      </footer>
    </div>
  );
}
