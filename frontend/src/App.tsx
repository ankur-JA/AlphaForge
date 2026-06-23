import { useEffect, useState } from "react";

type Health = { status: string; environment: string; live_trading_enabled: boolean };

const metrics = [
  ["Portfolio value", "₹0"],
  ["CAGR", "—"],
  ["XIRR", "—"],
  ["Sharpe", "—"],
  ["Sortino", "—"],
  ["Max drawdown", "—"],
];

export function App() {
  const [health, setHealth] = useState<Health | null>(null);
  useEffect(() => {
    fetch("/api/v1/health").then((r) => r.json()).then(setHealth).catch(() => setHealth(null));
  }, []);
  return (
    <main>
      <header>
        <div><span className="eyebrow">INDIAN EQUITY RESEARCH</span><h1>AlphaForge</h1></div>
        <div className="status"><i className={health ? "online" : ""} />
          {health ? `${health.environment} · ${health.live_trading_enabled ? "LIVE" : "PAPER"}` : "API unavailable"}
        </div>
      </header>
      <section className="metrics">
        {metrics.map(([label, value]) => <article key={label}><span>{label}</span><strong>{value}</strong></article>)}
      </section>
      <section className="grid">
        <article className="panel wide"><span className="eyebrow">PORTFOLIO</span><h2>Equity curve</h2>
          <div className="empty">Portfolio history will appear after the first broker sync.</div></article>
        <article className="panel"><span className="eyebrow">ALLOCATION</span><h2>Sector exposure</h2>
          <div className="empty">No positions</div></article>
        <article className="panel wide"><span className="eyebrow">DAILY RANKING</span><h2>Top opportunities</h2>
          <table><thead><tr><th>Symbol</th><th>Alpha</th><th>Action</th><th>Target</th></tr></thead>
            <tbody><tr><td colSpan={4}>Research pipeline has not run.</td></tr></tbody></table></article>
        <article className="panel"><span className="eyebrow">RISK</span><h2>Guardrails</h2>
          <ul><li>Stock cap <b>10%</b></li><li>Sector cap <b>25%</b></li><li>VaR cap <b>5%</b></li></ul></article>
      </section>
      <footer>Recommendations require human review. Execution is disabled by default.</footer>
    </main>
  );
}

