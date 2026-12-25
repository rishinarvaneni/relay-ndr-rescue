import React, { useState, useEffect } from "react";
import {
  Activity,
  RotateCcw,
  PhoneCall,
  Volume2,
  Clock3,
  CircleCheck,
  TriangleAlert,
  ArrowUpRight,
  Pause,
} from "lucide-react";

const money = (x) => "₹" + Math.round(x).toLocaleString("en-IN");
const stamp = (s) =>
  new Date(s * 1000).toLocaleTimeString("en-IN", {
    hour: "numeric",
    minute: "2-digit",
    timeZone: "Asia/Kolkata",
  });
const labels = {
  prepaid: "Payment link",
  reattempt: "Reattempt",
  rto: "Return",
  opt_out: "Opt-out",
  address_update: "Address edit",
};
function Trend({ rows, period }) {
  const now = Date.now() / 1000;
  const span =
    period === "0"
      ? Math.max(86400, ...rows.map((r) => now - r.created))
      : Number(period) * 3600;
  const n = span <= 86400 ? 8 : span <= 604800 ? 7 : 10;
  const bins = Array.from({ length: n }, (_, i) => ({
    start: now - span + (span * i) / n,
    total: 0,
    rto: 0,
  }));
  for (const r of rows) {
    const b =
      bins[
        Math.min(
          n - 1,
          Math.max(0, Math.floor(((r.created - now + span) * n) / span)),
        )
      ];
    b.total++;
    if (r.status === "Resolved" && r.result === "rto") b.rto++;
  }
  const [selected, choose] = useState(null);
  const active = selected === null ? null : bins[selected];
  const fmt = (s) =>
    span <= 86400
      ? stamp(s)
      : new Date(s * 1000).toLocaleDateString("en-IN", {
          day: "numeric",
          month: "short",
          timeZone: "Asia/Kolkata",
        });
  const rate = (b) => (b.total ? Math.round((1000 * b.rto) / b.total) / 10 : 0);
  const max = Math.max(30, ...bins.map(rate));
  return (
    <div className="card panel">
      <div className="row">
        <h2>RTO trend</h2>
        <span className="push live">
          <i />
          Live
        </span>
      </div>
      <p>Confirmed returns by case creation time · IST</p>
      <div className="trend">
        {bins.map((b, i) => (
          <button
            key={i}
            className={selected === i ? "marked" : ""}
            onFocus={() => choose(i)}
            onMouseEnter={() => choose(i)}
            onClick={() => choose(i)}
          >
            <small>{b.total ? rate(b) + "%" : "—"}</small>
            <span
              style={{
                height: Math.max(2, (100 * rate(b)) / max) + "px",
                opacity: !b.total ? 0.2 : 1,
              }}
            />
            <small>{fmt(b.start)}</small>
          </button>
        ))}
      </div>
      <p className="foot">
        {active
          ? fmt(active.start) +
            " · " +
            active.rto +
            " confirmed returns from " +
            active.total +
            " cases"
          : "Select a bar for the number of cases and confirmed returns."}
      </p>
    </div>
  );
}
export function Insights({ data, period }) {
  const [share, set] = useState(70);
  const m = data.metrics,
    avoided = (m.rescued * share) / 100,
    spend = m.outbound * m.unit;
  return (
    <>
      <Trend rows={data.rows} period={period} />
      <div className="card panel savings">
        <h2>Potential freight savings</h2>
        <p>Scenario based on ₹150–₹200 per avoided return</p>
        <div className="sum">
          {money(avoided * 150 - spend)} – {money(avoided * 200 - spend)}
        </div>
        <div className="row">
          <label htmlFor="share">Rescues that prevent a return</label>
          <b className="push">{share}%</b>
        </div>
        <input
          id="share"
          type="range"
          min="0"
          max="100"
          step="5"
          value={share}
          onChange={(e) => set(+e.target.value)}
        />
        <p className="foot">
          {m.rescued} rescue actions · {money(spend)} messaging cost deducted.
          This estimate needs delivery scans to verify.
        </p>
      </div>
    </>
  );
}

function VoicePreview({ item, toast }) {
  const [playing, set] = useState(false);
  useEffect(() => () => window.speechSynthesis?.cancel(), [item.id]);
  function play() {
    if (!window.speechSynthesis) {
      toast("Speech is unavailable in this browser");
      return;
    }
    speechSynthesis.cancel();
    if (playing) {
      set(false);
      return;
    }
    const u = new SpeechSynthesisUtterance(item.text);
    u.lang = item.locale;
    u.onend = () => set(false);
    u.onerror = () => {
      set(false);
      toast("Voice unavailable. Read the transcript below.");
    };
    speechSynthesis.speak(u);
    set(true);
  }
  return (
    <div className="script">
      <div className="row">
        <button className="link" onClick={play}>
          {playing ? <Pause size={16} /> : <Volume2 size={16} />}
          {playing ? "Stop" : "Play preview"}
        </button>
        <small className="push">{item.locale}</small>
      </div>
      <p lang={item.locale}>{item.text}</p>
    </div>
  );
}

export function Recovery({ data, api, toast, refresh, open }) {
  const [busy, setBusy] = useState(false),
    [lang, L] = useState("en"),
    [preview, show] = useState(null);
  const admin = ["demo", "ops"].includes(data.role),
    demo = admin && data.sync === "Demo";
  const current = data.calls.find((c) => c.id === preview) || data.calls[0];
  async function run(path) {
    if (busy) return;
    setBusy(true);
    try {
      const obj = await api(path, {});
      if (obj.voice) show(obj.id);
      await refresh();
      toast(
        obj.voice
          ? "Silence simulated · no call placed"
          : obj.recovered
            ? "TMS update recovered"
            : obj.retryable
              ? "Update queued for retry"
              : "Update reviewed",
      );
    } catch (e) {
      toast(e.message);
    } finally {
      setBusy(false);
    }
  }
  const failed = data.failures.filter((x) => x.retryable).length;
  return (
    <div className="recover">
      <div className="stats card">
        {[
          [Clock3, "Waiting for retry", failed],
          [
            TriangleAlert,
            "Needs review",
            data.failures.filter((x) => !x.retryable && !x.recovered && x.code)
              .length,
          ],
          [
            CircleCheck,
            "Recovered",
            data.failures.filter((x) => x.recovered).length,
          ],
          [PhoneCall, "Voice fallbacks", data.calls.length],
        ].map(([Icon, k, n]) => (
          <div key={k}>
            <Icon size={18} />
            <span>{k}</span>
            <strong>{n}</strong>
          </div>
        ))}
      </div>
      <div className="recoveryGrid">
        <section className="card panel">
          <div className="row">
            <h2>TMS writes</h2>
            {demo && (
              <button
                className="outline push"
                onClick={() => run("simulate/failure")}
                disabled={busy}
              >
                Simulate failure
              </button>
            )}
          </div>
          <p>
            Retries reuse the confirmed change and the original idempotency key.
          </p>
          {!data.failures.length ? (
            <div className="healthy">
              <CircleCheck size={30} />
              <h3>No failed writes</h3>
              <p>Pending updates and recovered shipments appear here.</p>
            </div>
          ) : (
            data.failures.map((x) => (
              <div className="operation" key={x.id}>
                <div className="row">
                  <button className="link" onClick={() => open(x.id)}>
                    {x.awb}
                    <ArrowUpRight size={14} />
                  </button>
                  <span
                    className={
                      "push tag " + (x.recovered ? "Resolved" : "Needshelp")
                    }
                  >
                    {x.recovered
                      ? "Recovered"
                      : x.retryable
                        ? "Retry pending"
                        : x.code
                          ? "Review"
                          : "Sending"}
                  </span>
                </div>
                <p>
                  {labels[x.operation]} ·{" "}
                  {x.code ? "HTTP " + x.code + " · " : ""}
                  {x.batches} submission {x.batches === 1 ? "cycle" : "cycles"}
                </p>
                <div className="row">
                  <small>
                    {x.recovered
                      ? "Recovered " + stamp(x.recovered)
                      : x.retry
                        ? "Next attempt " + stamp(x.retry)
                        : x.code
                          ? "Review the timeline before acting"
                          : "Sending to TMS"}
                  </small>
                  {x.retryable && admin && (
                    <button
                      disabled={busy}
                      onClick={() => run("recovery/" + x.id + "/retry")}
                      className="outline push"
                    >
                      <RotateCcw size={14} />
                      Retry now
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </section>
        <section className="card panel">
          <div className="row">
            <h2>Voice fallback</h2>
            <span className="tag push">
              {data.voice === "twilio"
                ? "Consent required"
                : data.voice === "off"
                  ? "Off"
                  : "Preview mode"}
            </span>
          </div>
          <p>
            After one unanswered reminder, Relay hands the case to an operator
            and checks call eligibility.
          </p>
          {demo && data.voice !== "off" && (
            <div className="row simulate">
              <select
                aria-label="Voice language"
                value={lang}
                onChange={(e) => L(e.target.value)}
              >
                {Object.entries({
                  en: "English",
                  hi: "Hindi",
                  ta: "Tamil",
                  hinglish: "Hinglish",
                }).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
              <button
                className="primary"
                disabled={busy}
                onClick={() => run("simulate/silence?lang=" + lang)}
              >
                Simulate no reply
              </button>
            </div>
          )}
          {current && <VoicePreview item={current} toast={toast} />}
          {demo && (
            <p className="foot">
              Simulations never dial a number. Audio uses your browser’s
              available voices.
            </p>
          )}
          {data.calls.map((x) => (
            <div key={x.id} className="row operation">
              <button className="link" onClick={() => open(x.id)}>
                {x.awb}
              </button>
              <button className="link" onClick={() => show(x.id)}>
                {x.locale}
              </button>
              <span className="push tag">{x.state}</span>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
