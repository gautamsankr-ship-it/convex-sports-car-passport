import { useEffect, useState } from "react";
import { demo } from "./api";
import { STATUS_TEXT, fmtNum } from "./format";
import type { CarSummary, DemoRole, Edition } from "./types";

const NEXT: Record<string, string> = { ORDERED: "IN-BUILD", "IN-BUILD": "INSPECTED", INSPECTED: "READY" };

type Notice = { tone: "ok" | "bad"; text: string } | null;

function useRoles() {
  const [roles, setRoles] = useState<DemoRole[] | null>(null);
  const [off, setOff] = useState(false);
  useEffect(() => {
    demo.roles().then(setRoles).catch(() => setOff(true));
  }, []);
  return { roles, off };
}

function DemoOff() {
  return (
    <div className="card">
      <h2>Demo actions are switched off</h2>
      <p>This public demo only reads the chain, so it holds no keys and nobody can change anything here. Owner and manufacturer actions are signed by throwaway demo keys, so they only run on your own computer: see the README (Run it yourself). To try them, stop the API and start it again with demo writes on:</p>
      <pre className="plain-text">{`$env:DEMO_WRITES="1"\npython -m uvicorn api:app --port 8000`}</pre>
    </div>
  );
}

function Banner() {
  return (
    <div className="card demo-banner">
      Demo mode: actions are signed by throwaway demo keys held by the local API, so you can try each role.
      A real product would sign in the user's own wallet. The contract still enforces every rule.
    </div>
  );
}

function useAction(reload: () => void) {
  const [notice, setNotice] = useState<Notice>(null);
  const [busy, setBusy] = useState(false);
  const run = async (label: string, fn: () => Promise<unknown>) => {
    setBusy(true);
    setNotice(null);
    try {
      await fn();
      setNotice({ tone: "ok", text: `${label}: done.` });
      reload();
    } catch (e) {
      setNotice({ tone: "bad", text: `${label}: refused by the contract. ${(e as Error).message}` });
    } finally {
      setBusy(false);
    }
  };
  return { notice, busy, run, clear: () => setNotice(null) };
}

function NoticeBox({ notice }: { notice: Notice }) {
  if (!notice) return null;
  return <div className={`card notice ${notice.tone}`}>{notice.text}</div>;
}

export function OwnerView({ cars, reload }: { cars: CarSummary[]; reload: () => void }) {
  const { roles, off } = useRoles();
  const [who, setWho] = useState("JIMMY");
  const [prices, setPrices] = useState<Record<number, string>>({});
  const { notice, busy, run, clear } = useAction(reload);

  if (off) return <DemoOff />;
  if (!roles) return <p className="muted">Loading…</p>;
  const buyers = roles.filter((r) => r.role !== "MAKER");
  const me = buyers.find((r) => r.role === who) ?? buyers[0];
  const mine = cars.filter((c) => c.owner === me.address && c.status === "DELIVERED");
  const forSale = cars.filter((c) => c.listing && c.listing.seller !== me.address);

  return (
    <>
      <Banner />
      <div className="card">
        <h2>Viewing as</h2>
        <div className="seg">
          {buyers.map((r) => (
            <button key={r.role} className={r.role === me.role ? "active" : ""} onClick={() => { setWho(r.role); clear(); }}>
              {r.name} <span className="muted">(#{r.address})</span>
            </button>
          ))}
        </div>
      </div>
      <NoticeBox notice={notice} />

      <section className="card">
        <h2>My cars</h2>
        {mine.length === 0 && <p className="muted">{me.name} does not own a delivered car.</p>}
        {mine.map((c) => (
          <div className="row" key={c.serial}>
            <div>
              <strong>{c.chassis}</strong>
              <div className="muted">
                {fmtNum(c.odometer ?? 0)} miles
                {c.listing ? ` · listed at ${fmtNum(c.listing.price)}` : " · not for sale"}
              </div>
            </div>
            {c.listing ? (
              <button disabled={busy} onClick={() => run("Cancel listing", () => demo.cancelListing(me.role, c.serial))}>
                Cancel listing
              </button>
            ) : (
              <div className="inline">
                <input
                  type="number" min="1" placeholder="Price"
                  value={prices[c.serial] ?? ""}
                  onChange={(e) => setPrices({ ...prices, [c.serial]: e.target.value })}
                />
                <button
                  disabled={busy || !Number(prices[c.serial])}
                  onClick={() => run("List for sale", () => demo.list(me.role, c.serial, Number(prices[c.serial])))}
                >
                  List for sale
                </button>
              </div>
            )}
          </div>
        ))}
        <p className="muted small">
          A new car has a resale lock-in (2 minutes in this demo). Listing earlier is refused by the contract.
          A 5% royalty goes to the maker on each resale.
        </p>
      </section>

      <section className="card">
        <h2>Cars for sale</h2>
        {forSale.length === 0 && <p className="muted">No cars listed by other owners.</p>}
        {forSale.map((c) => (
          <div className="row" key={c.serial}>
            <div>
              <strong>{c.chassis}</strong>
              <div className="muted">Price {fmtNum(c.listing!.price)} · seller #{c.listing!.seller}</div>
            </div>
            <button disabled={busy} onClick={() => run("Buy", () => demo.buy(me.role, c.serial))}>Buy</button>
          </div>
        ))}
        <p className="muted small">After a sale the new owner starts with no MOT, road tax or insurance certificates.</p>
      </section>
    </>
  );
}

export function ManufacturerView({ cars, edition, reload }: { cars: CarSummary[]; edition: Edition | null; reload: () => void }) {
  const { roles, off } = useRoles();
  const { notice, busy, run } = useAction(reload);
  const [taken, setTaken] = useState<number | null>(null);

  if (off) return <DemoOff />;
  if (!roles) return <p className="muted">Loading…</p>;
  const queue = cars.filter((c) => c.status in NEXT || c.status === "READY");
  const paused = edition?.data.paused ?? false;

  return (
    <>
      <Banner />
      <NoticeBox notice={notice} />
      <section className="card">
        <h2>Edition</h2>
        <p>{edition?.text ?? "Loading…"}</p>
        <div className="inline">
          <button disabled={busy} onClick={() => run(paused ? "Resume sales" : "Pause sales", () => demo.setPaused(!paused))}>
            {paused ? "Resume the factory" : "Pause the factory"}
          </button>
          <button
            disabled={busy}
            onClick={() => run("Collect income", async () => { const r = await demo.withdraw(); setTaken(r.withdrawn); })}
          >
            Collect income
          </button>
        </div>
        {taken !== null && <p className="muted small">Last withdrawal: {fmtNum(taken)}.</p>}
      </section>

      <section className="card">
        <h2>Build queue</h2>
        {queue.length === 0 && <p className="muted">No cars in build. Orders appear here after a buyer orders a car.</p>}
        {queue.map((c) => (
          <div className="row" key={c.serial}>
            <div>
              <strong>{c.chassis}</strong>
              <div className="muted">{STATUS_TEXT[c.status] ?? c.status}</div>
            </div>
            {NEXT[c.status] ? (
              <button disabled={busy} onClick={() => run(`Move ${c.chassis}`, () => demo.setStatus(c.serial, NEXT[c.status]))}>
                Move to {(STATUS_TEXT[NEXT[c.status]] ?? NEXT[c.status]).toLowerCase()}
              </button>
            ) : (
              <span className="muted">Waiting for the buyer to take delivery</span>
            )}
          </div>
        ))}
        <p className="muted small">The build only moves forward, one stage at a time, and only the maker can move it.</p>
      </section>
    </>
  );
}
