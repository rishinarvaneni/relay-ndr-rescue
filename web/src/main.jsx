import { Insights, Recovery } from "./Operations";
import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Inbox,
  Barcode,
  MapPin,
  Wallet,
  Truck,
  AlertTriangle,
  LoaderCircle,
  Activity,
  SlidersHorizontal,
  ChevronDown,
  CalendarDays,
  Plus,
  MessagesSquare,
  CircleCheckBig,
  Timer,
  Search,
  Headset,
  SendHorizontal,
  Copy,
  ExternalLink,
  ArrowLeft,
  X,
  CheckCheck,
  Package,
  MessageCircle,
  UserRound,
  PackageCheck,
  Settings2,
  ShieldCheck,
  RefreshCw,
  AlertCircle,
  Bot,
  PanelRight,
  ChartColumn,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "./styles.css";
const REASONS = {
  CUSTOMER_NOT_REACHABLE: "Customer unreachable",
  ADDRESS_ISSUE: "Address issue",
  COD_NOT_READY: "COD not ready",
  CUSTOMER_REFUSED: "Customer refused",
  FUTURE_DELIVERY_REQUESTED: "Delivery reschedule",
};
const LANG = { en: "English", hi: "Hindi", hinglish: "Hinglish", ta: "Tamil" };
const ACTIONS = {
  reattempt: "Reschedule delivery",
  address_update: "Update address",
  prepaid: "Switch to prepaid",
  rto: "Return to origin",
};
const phases = {
  reattempt: "Reattempt scheduled",
  address_update: "Address updated",
  rto: "Return confirmed",
  prepaid: "Payment link requested",
  close_politely: "Chat closed",
  opt_out: "Opted out",
};
const colors = ["#3467e8", "#098061", "#7354d7", "#b96319"];
const fmt = (s) =>
  new Date(s * 1000)
    .toLocaleTimeString("en-IN", {
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
      timeZone: "Asia/Kolkata",
    })
    .toUpperCase();
const age = (s) => {
  const min = Math.floor((Date.now() / 1000 - s) / 60);
  return min < 1
    ? "Now"
    : min < 60
      ? min + "m"
      : min < 1440
        ? Math.floor(min / 60) + "h"
        : Math.floor(min / 1440) + "d";
};
const status = (c) =>
  c.status === "Waiting" && c.replied ? "In chat" : c.status;
async function api(path, body) {
  const res = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  const data = await res.json();
  if (!res.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Please check your input.",
    );
  return data;
}
function Avatar({ name }) {
  const n = name.split(" ").filter(Boolean);
  return (
    <div className={"avatar a" + (name.charCodeAt(0) % 6)}>
      {n[0]?.[0]}
      {n[1]?.[0]}
    </div>
  );
}
function Tag({ c }) {
  return (
    <span className={"tag " + status(c).replaceAll(" ", "")}>
      <i />
      {status(c)}
    </span>
  );
}
function Select({ value, change, options, label, children }) {
  return (
    <label className="select">
      {children}
      <select
        aria-label={label}
        value={value}
        onChange={(e) => change(e.target.value)}
      >
        {Object.entries(options).map(([k, v]) => (
          <option key={k} value={k}>
            {v}
          </option>
        ))}
      </select>
      <ChevronDown size={14} />
    </label>
  );
}
function Spark({ rows, i }) {
  let counts = Array.from({ length: 14 }, () => 0),
    totals = counts.slice(),
    samples = counts.map(() => []);
  const times = rows.map((c) => c.created),
    first = Math.min(...times),
    span = Math.max(...times) - first || 1;
  for (const c of rows) {
    const b = Math.min(13, Math.floor(((c.created - first) * 14) / span));
    totals[b]++;
    if (
      i === 0 ||
      (i === 1 && c.status === "Resolved") ||
      (i === 2 && ["reattempt", "address_update", "prepaid"].includes(c.result))
    )
      counts[b]++;
    if (i === 3 && c.status === "Resolved")
      samples[b].push((c.updated - c.created) / 60);
  }
  if (i === 2)
    counts = counts.map((v, j) => (100 * v) / Math.max(totals[j], 1));
  if (i === 3)
    counts = samples.map((arr) => {
      arr.sort((a, b) => a - b);
      return arr.length
        ? (arr[Math.floor(arr.length / 2)] +
            arr[Math.ceil(arr.length / 2) - 1]) /
            2
        : 0;
    });
  const max = Math.max(1, ...counts),
    min = Math.min(...counts);
  const pts = counts.map((v, j) => [
    j * 8,
    32 - ((v - min) / Math.max(1, max - min)) * 25,
  ]);
  let d =
    "M0 " +
    pts[0][1] +
    pts
      .slice(1)
      .map(
        ([x, y], j) =>
          " C" +
          (x - 4) +
          " " +
          pts[j][1] +
          "," +
          (x - 4) +
          " " +
          y +
          "," +
          x +
          " " +
          y,
      )
      .join("");
  return (
    <svg aria-hidden="true" viewBox="-1 0 106 43" className="spark">
      <defs>
        <linearGradient id={"g" + i} x1="0" y1="0" x2="0" y2="1">
          <stop stopColor={colors[i]} stopOpacity=".21" />
          <stop offset="1" stopColor={colors[i]} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path fill={"url(#g" + i + ")"} d={d + " L104 43 L0 43Z"} />
      <path
        fill="none"
        stroke={colors[i]}
        strokeWidth="2.1"
        strokeLinecap="round"
        d={d}
      />
    </svg>
  );
}
function Metrics({ data, detailed }) {
  const m = data.metrics;
  return (
    <div className={"metrics card" + (detailed ? " detailed" : "")}>
      {[
        ["Contacted", m.contacted, MessagesSquare],
        ["Resolved", m.resolved, CircleCheckBig],
        ["Rescue rate", m.rate + "%", PackageCheck],
        [
          "Median resolution",
          m.median == null ? "—" : m.median + " min",
          Timer,
        ],
      ].map(([label, value, Icon], i) => (
        <div
          key={label}
          className="metric"
          style={{ "--accent": colors[i] }}
          title={
            [
              "Chats started",
              "TMS outcomes confirmed",
              "Reattempts, address updates and prepaid requests divided by cases",
              "Median time from first message to confirmed outcome",
            ][i]
          }
        >
          <span className="metricIcon">
            <Icon size={19} />
          </span>
          <div className="metricText">
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
          {detailed && <Spark rows={data.rows} i={i} />}
        </div>
      ))}
    </div>
  );
}
function List({ data, selected, pick }) {
  const [q, Q] = useState(""),
    [tab, T] = useState("All"),
    [filters, F] = useState(false),
    [reason, R] = useState(""),
    [brand, B] = useState(""),
    [lang, L] = useState(""),
    [stage, S] = useState("");
  let rows = data.rows.filter(
    (c) =>
      (!stage || status(c) === stage) &&
      (!lang || c.lang === lang) &&
      (!reason || c.reason === reason) &&
      (!brand || c.brand === brand) &&
      [c.name, c.awb, c.brand, c.event]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  const help = rows.filter((c) => c.status === "Needs help").length;
  if (tab !== "All") rows = rows.filter((c) => tab === status(c));
  const clear = () => {
    R("");
    B("");
    L("");
    S("");
    Q("");
    T("All");
  };
  return (
    <aside className="list">
      <div className="tools">
        <div className="row">
          <h3>Conversations</h3>
          <span className="count">{rows.length}</span>
          <button
            title="Filter conversations"
            aria-expanded={filters}
            className={
              "icon push " +
              (filters || reason || brand || lang || stage ? "active" : "")
            }
            onClick={() => F(!filters)}
          >
            <SlidersHorizontal size={17} />
          </button>
        </div>
        <div className="search">
          <Search size={16} />
          <input
            aria-label="Search conversations"
            placeholder="Search name, AWB or brand"
            value={q}
            onChange={(e) => Q(e.target.value)}
          />
          {q && (
            <button
              className="icon"
              aria-label="Clear search"
              onClick={() => Q("")}
            >
              <X size={14} />
            </button>
          )}
        </div>
        {filters ? (
          <div className="filters">
            <Select
              label="Reason"
              options={{ "": "All issues", ...REASONS }}
              value={reason}
              change={R}
            />
            <Select
              label="Language"
              value={lang}
              change={L}
              options={{ "": "All languages", ...LANG }}
            />
            <Select
              label="Brand"
              value={brand}
              change={B}
              options={{
                "": "All brands",
                ...Object.fromEntries(
                  Object.keys(data.policies).map((k) => [k, k]),
                ),
              }}
            />
            <Select
              label="Status"
              value={stage}
              change={(v) => {
                S(v);
                T("All");
              }}
              options={Object.fromEntries(
                [
                  "",
                  "Waiting",
                  "In chat",
                  "Needs help",
                  "Human",
                  "Resolved",
                  "Closed",
                  "Opted out",
                  "Syncing",
                ].map((k) => [k, k || "All statuses"]),
              )}
            />
            <button className="link" onClick={clear}>
              Reset
            </button>
            <button className="link" onClick={() => F(false)}>
              Done
            </button>
          </div>
        ) : (
          <div className="tabs">
            {["All", "Needs help", "Waiting"].map((t) => (
              <button
                aria-pressed={tab === t}
                className={tab === t ? "active" : ""}
                key={t}
                onClick={() => {
                  T(t);
                  S("");
                }}
              >
                {t}
                {t === "Needs help" && <b>{help}</b>}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="scroll">
        {!rows.length && (
          <div className="empty">
            No matching conversations
            <button className="link" onClick={clear}>
              Clear filters
            </button>
          </div>
        )}
        {rows.map((c) => (
          <button
            key={c.id}
            aria-current={c.id === selected ? "true" : undefined}
            onClick={() => pick(c.id)}
            className={"case " + (c.id === selected ? "selected" : "")}
          >
            <Avatar name={c.name} />
            <div className="grow">
              <div className="row">
                <strong>{c.name}</strong>
                <small className="push">{age(c.updated)}</small>
              </div>
              <div className="issue">{REASONS[c.reason] || c.reason}</div>
              <div className="caseFoot">
                <Tag c={c} />
                <span>{c.brand}</span>
              </div>
            </div>
          </button>
        ))}
      </div>
    </aside>
  );
}
function Thread({ c, customer = false }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.scrollTop = ref.current.scrollHeight;
  }, [c.messages.length, c.id]);
  let day = "";
  return (
    <div className="thread" ref={ref} role="log" aria-label="Chat messages">
      {c.messages.map((m, i) => {
        const out = customer ? m.role === "customer" : m.role !== "customer";
        const date = new Date(m.at * 1000).toLocaleDateString("en-IN", {
          timeZone: "Asia/Kolkata",
        });
        const show = date !== day;
        day = date;
        return (
          <React.Fragment key={i}>
            {show && (
              <span className="date">
                {date ===
                new Date().toLocaleDateString("en-IN", {
                  timeZone: "Asia/Kolkata",
                })
                  ? "Today"
                  : date}
              </span>
            )}
            <div className={"bubble " + (out ? "out" : "in")}>
              {!customer && (
                <div className="byline">
                  <b>
                    {!out ? (
                      c.name.split(" ")[0]
                    ) : (
                      <>
                        {m.role === "operator" ? (
                          <>
                            <Headset />
                            Operator
                          </>
                        ) : (
                          <>
                            <Bot />
                            Relay agent
                          </>
                        )}
                      </>
                    )}
                  </b>
                  <small>
                    {fmt(m.at)}
                    {out && <CheckCheck size={15} />}
                  </small>
                </div>
              )}
              <div className="messageText">{m.text}</div>
              {customer && (
                <small>
                  {fmt(m.at)} {out && <CheckCheck size={15} />}
                </small>
              )}
            </div>
          </React.Fragment>
        );
      })}
    </div>
  );
}
function quickReplies(c) {
  const index = { en: 0, hinglish: 1, hi: 2, ta: 3 }[c.lang] ?? 0;
  if (c.pending)
    return [
      ["Yes, confirm", "No"],
      ["Haan", "Nahi"],
      ["हाँ", "नहीं"],
      ["ஆம்", "இல்லை"],
    ][index];
  if (c.needsSlot || c.draft?.fields?.date)
    return [
      ["Morning", "Afternoon", "Evening"],
      ["Subah", "Dopahar", "Shaam"],
      ["सुबह", "दोपहर", "शाम"],
      ["காலை", "மதியம்", "மாலை"],
    ][index];
  if (
    c.editingAddress ||
    c.draft?.action === "address_update" ||
    c.reason === "ADDRESS_ISSUE"
  )
    return [];
  const human = [
    "Talk to a person",
    "Staff se baat karao",
    "मैनेजर से बात कराओ",
    "உதவியாளர்",
  ][index];
  if (c.reason === "COD_NOT_READY")
    return [
      ["Pay online", "Online pay", "ऑनलाइन भुगतान", "ஆன்லைனில் கட்டணம்"][index],
      human,
    ];
  const saturday =
    new Intl.DateTimeFormat("en-US", {
      weekday: "short",
      timeZone: "Asia/Kolkata",
    }).format(new Date()) === "Sat";
  const day = saturday
    ? ["Monday morning", "Monday subah", "सोमवार सुबह", "திங்கள் காலை"]
    : ["Tomorrow morning", "Kal subah", "कल सुबह", "நாளை காலை"];
  return [day[index], human];
}
function Composer({ c, action, customer = false, busy }) {
  const [text, T] = useState("");
  const operator = !customer && c.status === "Human";
  const readonly =
    c.blocked ||
    ["Opted out", "Closed", "Resolved", "Syncing"].includes(c.status);
  const options =
    operator || readonly || c.status !== "Waiting" ? [] : quickReplies(c);
  if (!customer && !operator && !readonly && c.source === "Sandbox")
    return <div className="ended">Waiting for the customer · Sandbox</div>;
  if (readonly)
    return (
      <div className="ended">
        <CircleCheckBig size={17} />
        {phases[c.result] || c.status}
      </div>
    );
  async function send(txt) {
    if (!txt.trim() || busy) return;
    if (await action(operator ? "operator" : "messages", { text: txt })) T("");
  }
  return (
    <div className="composer">
      <div className="composerTools">
        {!customer && (
          <div className="row hint">
            {operator ? (
              <>
                <Headset size={15} />
                Replying as operator
              </>
            ) : (
              <>
                <UserRound size={15} />
                Reply as customer
              </>
            )}
          </div>
        )}
        {options.length > 0 && (
          <div className="row options">
            {options.map((v) => (
              <button key={v} disabled={busy} onClick={() => send(v)}>
                {v}
              </button>
            ))}
          </div>
        )}
      </div>
      <form
        className="input"
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
      >
        <input
          aria-label="Message"
          placeholder={
            operator || customer ? "Type a message…" : "Type a customer reply…"
          }
          value={text}
          onChange={(e) => T(e.target.value)}
          maxLength={1000}
        />
        <button
          className="primary"
          disabled={busy || !text.trim()}
          aria-label="Send"
        >
          {busy ? (
            <LoaderCircle className="spin" size={17} />
          ) : (
            <SendHorizontal size={17} />
          )}
        </button>
      </form>
    </div>
  );
}
function OpenChat({ c }) {
  return (
    <a href={"/?chat=" + c.id} target="_blank" rel="noreferrer">
      <ExternalLink size={15} />
      Open customer chat
    </a>
  );
}
function Conversation({ c, action, busy, back, info }) {
  const human = c.status === "Human",
    allow = human || ["Waiting", "Needs help"].includes(c.status);
  return (
    <section className="conversation">
      <div className="chatHead row">
        <button
          className="mobile icon"
          aria-label="Back to conversations"
          onClick={back}
        >
          <ArrowLeft />
        </button>
        <Avatar name={c.name} />
        <div className="grow">
          <h3>{c.name}</h3>
          <div className="meta">
            <MessageCircle size={14} /> Web chat <i /> {LANG[c.lang]}
          </div>
        </div>
        {allow ? (
          <button
            className="outline"
            disabled={busy}
            onClick={() => action(human ? "release" : "take")}
          >
            <Headset size={16} />
            {human ? "Resume agent" : "Take over"}
          </button>
        ) : (
          <Tag c={c} />
        )}
        <button
          className="infoBtn icon"
          title="Shipment details"
          onClick={info}
        >
          <PanelRight size={18} />
        </button>
      </div>
      {human && (
        <div className="alert row">
          Agent paused
          <button className="link push" onClick={() => action("close")}>
            Close case
          </button>
        </div>
      )}
      {c.status === "Needs help" && (
        <div className="alert row">
          <AlertCircle size={16} />
          Waiting for an operator
        </div>
      )}
      <Thread c={c} />
      <Composer c={c} action={action} busy={busy} key={c.status} />
    </section>
  );
}
function Details({ c, hide, toast }) {
  const [all, A] = useState(false);
  const events = c.timeline
    .filter((e) => all || e.label !== "NDR received")
    .map((e, i) =>
      e.label === "Agent replied" && i === 1
        ? { ...e, label: "Conversation started" }
        : e,
    );
  const show = all ? events : events.slice(-4);
  return (
    <aside className="details">
      <div className="section">
        <div className="row">
          <h3>Shipment details</h3>
          <button
            className="icon push infoBtn"
            aria-label="Close shipment details"
            onClick={hide}
          >
            <X size={17} />
          </button>
        </div>
        <div className="item row">
          <img src="/parcel.svg" alt="" />
          <div>
            <strong>{c.brand}</strong>
            <small>{c.items.map((x) => x.name).join(", ")}</small>
          </div>
        </div>
        {[
          [
            "AWB",
            <button
              className="copy"
              title="Copy AWB"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(c.awb);
                  toast("AWB copied");
                } catch {
                  toast(c.awb);
                }
              }}
            >
              {c.awb}
              <Copy size={13} />
            </button>,
          ],
          ["Destination", c.city],
          ["Payment", c.payment + " · ₹" + c.amount.toLocaleString("en-IN")],
          ["Attempt", "#" + c.attempt],
          ["Issue", REASONS[c.reason]],
        ].map(([k, v], i) => {
          const Icon = [Barcode, MapPin, Wallet, Truck, AlertTriangle][i];
          return (
            <div key={k} className="fact">
              <span>
                <Icon size={15} />
                {k}
              </span>
              <b>{v}</b>
            </div>
          );
        })}
      </div>
      <div className="section timeline">
        <div className="row">
          <h3>Timeline</h3>
          <button className="link push" onClick={() => A(!all)}>
            {all ? "Summary" : "View all"}
          </button>
        </div>
        {show.map((e, i) => (
          <div className="event" key={i}>
            <i />
            {e.label}
            <small>{fmt(e.at)}</small>
          </div>
        ))}
      </div>
      <div className="open">
        <OpenChat c={c} />
      </div>
    </aside>
  );
}
function Analytics({ data, period }) {
  const m = data.metrics,
    rows = data.rows;
  return (
    <div className="grid">
      <Insights data={data} period={period} />
      <div className="card panel">
        <h2>Outcomes</h2>
        {[
          ["Rescued", m.rescued],
          ["Return confirmed · " + (m.return_rate ?? 0) + "%", m.rto],
          [
            "In progress",
            rows.filter((c) =>
              ["Waiting", "Syncing", "Human", "Needs help"].includes(c.status),
            ).length,
          ],
          [
            "Closed or opted out",
            rows.filter((c) => ["Closed", "Opted out"].includes(c.status))
              .length,
          ],
        ].map(([k, v], i) => (
          <div className="bar" key={k}>
            <div className="row">
              {k}
              <strong className="push">{v}</strong>
            </div>
            <div>
              <i
                style={{
                  background: colors[i],
                  width: (100 * v) / Math.max(rows.length, 1) + "%",
                }}
              />
            </div>
          </div>
        ))}
        <p>
          A rescue is a confirmed reattempt, address change or prepaid request.
          Final delivery is tracked separately by the courier.
        </p>
      </div>
      <div className="card panel">
        <h2>Cost per rescue</h2>
        <div className="big">{m.cost == null ? "—" : "₹" + m.cost}</div>
        {[
          ["Customer replies", m.responded + " chats"],
          ["Outbound messages", m.outbound],
          ["Assumed cost per message", "₹" + m.unit],
          ["Estimated messaging spend", "₹" + (m.outbound * m.unit).toFixed(2)],
          ["Confirmed rescue actions", m.rescued],
        ].map(([k, v]) => (
          <div className="fact" key={k}>
            {k}
            <strong>{v}</strong>
          </div>
        ))}
        <p>Messaging estimate only. Excludes staffing and hosting.</p>
      </div>
      <div className="card panel wide">
        <h2>Failure reasons</h2>
        {Object.entries(REASONS).map(([reason, label]) => (
          <div className="fact" key={reason}>
            {label}
            <strong>{rows.filter((c) => c.reason === reason).length}</strong>
          </div>
        ))}
      </div>
    </div>
  );
}
function Rules({ data, toast, refresh }) {
  const [brand, B] = useState(Object.keys(data.policies)[0]),
    [policy, P] = useState(data.policies[brand]);
  const toggle = (key, v) =>
    P({
      ...policy,
      [key]: policy[key].includes(v)
        ? policy[key].filter((x) => x !== v)
        : [...policy[key], v],
    });
  return (
    <div className="card panel rules">
      <div className="row">
        <h2>Conversation settings</h2>
        <Select
          label="Brand"
          value={brand}
          change={(v) => {
            B(v);
            P(data.policies[v]);
          }}
          options={Object.fromEntries(
            Object.keys(data.policies).map((k) => [k, k]),
          )}
        />
      </div>
      <p>
        Set the greeting for new cases and the actions Relay can confirm for{" "}
        {brand}. Restricted requests go to the desk.
      </p>
      <div className="ruleTone">
        <h3>Greeting style</h3>
        <Select
          label="Tone"
          value={policy.tone}
          change={(v) => P({ ...policy, tone: v })}
          options={{ Friendly: "Friendly", Concise: "Concise" }}
        />
      </div>
      <div className="ruleColumns">
        {Object.entries({ languages: LANG, actions: ACTIONS }).map(
          ([key, obj]) => (
            <section key={key}>
              <h3>{key === "languages" ? "Languages" : "Allowed actions"}</h3>
              {Object.entries(obj).map(([v, label]) => (
                <label key={v}>
                  <span>{label}</span>
                  <input
                    type="checkbox"
                    checked={policy[key].includes(v)}
                    onChange={() => toggle(key, v)}
                  />
                </label>
              ))}
            </section>
          ),
        )}
      </div>
      <div className="row alert">
        <ShieldCheck size={17} />
        Opt-outs always apply. Refunds, discounts and free delivery are
        restricted.
      </div>
      <div className="row ruleActions">
        {!policy.languages.length && (
          <span role="alert">Select at least one language.</span>
        )}
        <button
          className="primary push"
          disabled={
            !policy.languages.length ||
            JSON.stringify(policy) === JSON.stringify(data.policies[brand])
          }
          onClick={async () => {
            try {
              await api("rules/" + encodeURIComponent(brand), policy);
              await refresh();
              toast("Brand rules saved");
            } catch (e) {
              toast(e.message);
            }
          }}
        >
          Save changes
        </button>
      </div>
    </div>
  );
}
function NewCase({ close, create, data, busy }) {
  const [form, F] = useState({
    name: "",
    city: "Bengaluru",
    brand: "boAt",
    amount: 1499,
    reason: Object.keys(REASONS)[0],
    lang: "en",
  });
  const set = (k) => (v) => F({ ...form, [k]: v });
  return (
    <div className="overlay" onMouseDown={close}>
      <form
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label="New demo case"
        onMouseDown={(e) => e.stopPropagation()}
        onSubmit={(e) => {
          e.preventDefault();
          create(form);
        }}
      >
        <div className="row">
          <h2>New demo case</h2>
          <button
            type="button"
            className="icon push"
            aria-label="Close form"
            onClick={close}
          >
            <X size={20} />
          </button>
        </div>
        <p>Simulate a failed delivery. Use fictional customer details.</p>
        <div className="formFields">
          {[
            ["name", "Customer name"],
            ["city", "City"],
            ["amount", "COD amount (₹)"],
            [
              "brand",
              "Brand",
              Object.fromEntries(Object.keys(data.policies).map((k) => [k, k])),
            ],
            ["lang", "Language", LANG],
            ["reason", "Failure reason", REASONS],
          ].map(([k, label, opts]) => (
            <div className="field" key={k}>
              {label}
              {opts ? (
                <Select
                  label={label}
                  options={opts}
                  value={form[k]}
                  change={set(k)}
                />
              ) : (
                <input
                  aria-label={label}
                  autoFocus={k === "name"}
                  required
                  maxLength={60}
                  placeholder="Full name"
                  type={k === "amount" ? "number" : "text"}
                  min="1"
                  value={form[k]}
                  onChange={(e) => set(k)(e.target.value)}
                />
              )}
            </div>
          ))}
        </div>
        <div className="row">
          <button type="button" className="outline push" onClick={close}>
            Cancel
          </button>
          <button className="primary" disabled={busy}>
            {busy ? "Starting…" : "Start conversation"}
          </button>
        </div>
      </form>
    </div>
  );
}
function Customer({ id }) {
  const [c, C] = useState(null),
    [error, E] = useState(""),
    [busy, W] = useState(false);
  async function refresh() {
    try {
      C(await api("chat/" + id));
      E("");
    } catch (e) {
      E(e.message);
    }
  }
  useEffect(() => {
    refresh();
    const n = setInterval(refresh, 2500);
    return () => clearInterval(n);
  }, []);
  async function action(_, body) {
    W(true);
    try {
      await api("chat/" + id, body);
      await refresh();
      return true;
    } catch (e) {
      E(e.message);
    } finally {
      W(false);
    }
  }
  return (
    <div className="customer">
      <main>
        {error && <div className="alert">{error}</div>}
        {c && (
          <>
            <div className="row chatHead">
              <div className="avatar">
                <Package />
              </div>
              <div>
                <h3>{c.brand} · Delivery</h3>
                <small>
                  {c.source !== "Sandbox"
                    ? "Simulated chat"
                    : "Delivery assistance"}{" "}
                  · {LANG[c.lang]}
                </small>
              </div>
            </div>
            <Thread c={c} customer />
            <Composer c={c} customer busy={busy} action={action} />
          </>
        )}
      </main>
    </div>
  );
}
function App() {
  const [data, D] = useState(null),
    [view, V] = useState("Inbox"),
    [selected, S] = useState(null),
    [c, C] = useState(null),
    [period, P] = useState("24"),
    [modal, M] = useState(false),
    [info, I] = useState(false),
    [toast, H] = useState(""),
    [busy, W] = useState(false),
    [chat, A] = useState(false),
    [menu, U] = useState(false);
  const seq = useRef(0);
  const [listVersion, resetList] = useState(0);
  function notice(msg) {
    H(msg);
    clearTimeout(window.hide);
    window.hide = setTimeout(() => H(""), 3200);
  }
  async function refresh(id = selected) {
    const n = ++seq.current;
    try {
      const inbox = await api("inbox?hours=" + period);
      if (
        !data &&
        !inbox.rows.length &&
        period === "24" &&
        inbox.sync === "Demo"
      ) {
        P("0");
        return;
      }
      if (inbox.role === "viewer") V("Analytics");
      const next = inbox.rows.some((r) => r.id === id) ? id : inbox.rows[0]?.id;
      const detail = next ? await api("cases/" + next) : null;
      if (seq.current !== n) return;
      D(inbox);
      C(detail);
      S(next);
    } catch (e) {
      notice(e.message);
    }
  }
  useEffect(() => {
    // Give slow inbox and case reads time to finish before the next poll.
    let stopped = false;
    let timer;
    async function poll() {
      await refresh();
      if (!stopped) timer = setTimeout(poll, 4000);
    }
    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [period, selected]);
  useEffect(() => {
    const dismiss = (e) => {
      if (!e.target.closest(".profile")) U(false);
    };
    document.addEventListener("pointerdown", dismiss);
    const fn = (e) => {
      if (e.key === "Escape") {
        M(false);
        I(false);
        U(false);
      }
    };
    window.addEventListener("keydown", fn);
    return () => {
      window.removeEventListener("keydown", fn);
      document.removeEventListener("pointerdown", dismiss);
    };
  }, []);
  async function action(method, body = null) {
    W(true);
    try {
      await api("cases/" + c.id + "/" + method, body);
      await refresh();
      return true;
    } catch (e) {
      notice(e.message);
    } finally {
      W(false);
    }
  }
  function pick(id) {
    S(id);
    A(true);
    I(false);
  }
  async function create(body) {
    if (busy) return;
    W(true);
    try {
      const v = await api("cases", body);
      M(false);
      resetList((n) => n + 1);
      V("Inbox");
      pick(v.id);
      await refresh(v.id);
    } catch (e) {
      notice(e.message);
    } finally {
      W(false);
    }
  }
  const titles = {
    Inbox: "Rescue inbox",
    Analytics: "Analytics",
    Recovery: "Recovery",
    "Brand rules": "Brand rules",
  };
  return (
    <>
      <header>
        <div className="wrap top row">
          <button
            className="logo"
            onClick={() => {
              V(data?.role === "viewer" ? "Analytics" : "Inbox");
              A(false);
              I(false);
            }}
          >
            <img src="/relay.svg" />
            Relay
          </button>
          <nav>
            {[
              ["Inbox", Inbox],
              ["Analytics", ChartColumn],
              ["Recovery", Activity],
              ["Brand rules", Settings2],
            ]
              .filter(([name]) =>
                data?.role === "viewer"
                  ? name === "Analytics"
                  : data?.role === "operator"
                    ? name !== "Brand rules"
                    : true,
              )
              .map(([name, Icon]) => (
                <button
                  key={name}
                  aria-current={view === name ? "page" : undefined}
                  className={view === name ? "chosen" : ""}
                  onClick={() => {
                    V(name);
                    I(false);
                    A(false);
                    U(false);
                  }}
                >
                  <Icon size={17} />
                  {name}
                </button>
              ))}
          </nav>
          <div className="push row profile">
            <span className="live">
              <i />
              {data?.sync === "Demo" ? "Demo mode" : data?.sync || "Connecting"}
            </span>
            <button
              onClick={() => U(!menu)}
              aria-expanded={menu}
              aria-label="Workspace information"
            >
              <div className="avatar">
                {{ viewer: "VI", operator: "OP", ops: "AD" }[data?.role] ||
                  "RS"}
              </div>
              <ChevronDown size={14} />
            </button>
            {menu && (
              <div className="menu card">
                <h3>Rescue desk · {data?.role}</h3>
                <p>
                  {data?.sync === "Demo"
                    ? "Synthetic shipments with simulated TMS writes."
                    : "Sandbox feed enabled. Demo cases stay local."}{" "}
                  Times shown in IST.
                </p>
                <button
                  className="link"
                  onClick={() => {
                    refresh();
                    U(false);
                    notice("Refreshing inbox");
                  }}
                >
                  <RefreshCw size={14} />
                  Refresh
                </button>
              </div>
            )}
          </div>
        </div>
      </header>
      <main
        className={
          "wrap " +
          (view === "Inbox" ? "inboxPage " : "") +
          (chat && c ? "chatOpen" : "")
        }
      >
        <div className="title row">
          <h1>{titles[view]}</h1>
          {view !== "Brand rules" && (
            <>
              <div className="push dateControl">
                <Select
                  label="Date range"
                  value={period}
                  change={P}
                  options={{
                    24: "Last 24 hours",
                    168: "Last 7 days",
                    720: "Last 30 days",
                    0: "All time",
                  }}
                >
                  <CalendarDays size={16} />
                </Select>
              </div>
              {data?.role !== "viewer" && view !== "Recovery" && (
                <button
                  className="primary"
                  disabled={!data || busy}
                  onClick={() => M(true)}
                >
                  <Plus size={17} />
                  New case
                </button>
              )}
            </>
          )}
        </div>
        {data ? (
          <>
            {view !== "Brand rules" && view !== "Recovery" && (
              <Metrics data={data} detailed={view === "Analytics"} />
            )}
            {view === "Inbox" ? (
              <div className={"desk card " + (info ? "showInfo" : "")}>
                <List
                  key={listVersion}
                  data={data}
                  pick={pick}
                  selected={selected}
                />
                {c ? (
                  <>
                    <Conversation
                      c={c}
                      key={c.id}
                      busy={busy}
                      action={action}
                      info={() => I(!info)}
                      back={() => A(false)}
                    />
                    <Details
                      c={c}
                      key={"d" + c.id}
                      hide={() => I(false)}
                      toast={notice}
                    />
                  </>
                ) : (
                  <div className="empty">No cases in this period</div>
                )}
              </div>
            ) : view === "Analytics" ? (
              <Analytics data={data} period={period} />
            ) : view === "Recovery" ? (
              <Recovery
                api={api}
                data={data}
                refresh={refresh}
                toast={notice}
                open={(id) => {
                  V("Inbox");
                  pick(id);
                }}
              />
            ) : (
              <Rules data={data} refresh={refresh} toast={notice} />
            )}
          </>
        ) : (
          <div className="empty" role="status">
            <LoaderCircle className="spin" size={24} />
            Connecting to the rescue desk…
          </div>
        )}
      </main>
      {modal && data && (
        <NewCase
          busy={busy}
          data={data}
          close={() => M(false)}
          create={create}
        />
      )}
      {toast && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}
    </>
  );
}
const id = new URLSearchParams(location.search).get("chat");
createRoot(document.getElementById("root")).render(
  id ? <Customer id={id} /> : <App />,
);
