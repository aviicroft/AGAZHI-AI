import { useState, useEffect, type ReactNode, type FormEvent } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";
import {
  LayoutDashboard,
  FolderOpen,
  Plug,
  MessagesSquare,
  Bot,
  ScanSearch,
  Network,
  Activity,
  Contact,
  Archive,
  ClipboardCheck,
  FileDown,
  History,
  Settings,
  HeartPulse,
  ShieldCheck,
  LogOut,
  Plus,
  Search,
  ArrowUpRight,
} from "lucide-react";
import { ReactFlow } from "@xyflow/react";
import { BarChart, Bar, XAxis, Tooltip, ResponsiveContainer } from "recharts";
type Person = { name: string; id: string; role: string; enabled: boolean };
type Case = {
  id: string;
  reference: string;
  scope: Record<string, string>;
  owner: string;
  reviewer: string;
  modified: string;
};
type Event = {
  id: string;
  created: string;
  actor: string;
  action: string;
  details: Record<string, unknown>;
};
type Home = {
  me: string;
  people: Person[];
  cases: Case[];
  database: string;
  ai: boolean;
  channels: { platform: string; status: string; reason: string }[];
  system: Event[];
};
type Thread = {
  id: string;
  account: string;
  state: string;
  manual: boolean;
  platform: string;
};
type Message = {
  id: string;
  thread: string;
  body: string;
  direction: string;
  created: string;
  external: string;
  raw: unknown;
};
type Finding = {
  id: string;
  source: string;
  related: string;
  value: string;
  kind: string;
  classification: string;
  reason: string;
  status: string;
  normalized: string;
};
type Detail = {
  case: Case;
  threads: Thread[];
  messages: Message[];
  events: Event[];
  findings: Finding[];
  profiles: {
    account: string;
    platform: string;
    question: string;
    pending: number;
    sources: string[];
    findings: string[];
  }[];
};
const pages = [
  "Overview",
  "Cases",
  "Integrations",
  "Conversations",
  "Agent activity",
  "Indicators",
  "Correlation",
  "Behaviour",
  "Account profiles",
  "Evidence vault",
  "Approvals",
  "Reports",
  "Audit logs",
  "Settings",
  "System health",
];
const icons = [
  LayoutDashboard,
  FolderOpen,
  Plug,
  MessagesSquare,
  Bot,
  ScanSearch,
  Network,
  Activity,
  Contact,
  Archive,
  ClipboardCheck,
  FileDown,
  History,
  Settings,
  HeartPulse,
];
const stamp = (v: string) => new Date(v).toLocaleString();
const brand = (
  <div className="brand">
    <ShieldCheck size={36} />
    <div>
      AGAZHI <em>AI</em>
      <small>அகழி AI</small>
    </div>
  </div>
);
const badge = <span className="badge">●　Authorized Test Environment</span>;
function List<T>({ data, render }: { data: T[]; render: (v: T) => ReactNode }) {
  const [q, set] = useState(""),
    [p, go] = useState(0);
  const rows = data.filter((v) =>
    JSON.stringify(v).toLowerCase().includes(q.toLowerCase()),
  );
  const page = Math.min(p, Math.max(0, Math.ceil(rows.length / 8) - 1));
  return (
    <>
      <label className="search">
        <Search size={16} />
        <input
          placeholder="Search records"
          value={q}
          onChange={(e) => {
            set(e.target.value);
            go(0);
          }}
        />
      </label>
      {rows.slice(page * 8, page * 8 + 8).map((v, i) => (
        <article key={JSON.stringify(v) + i}>{render(v)}</article>
      ))}
      {!rows.length && <p>No matching records.</p>}
      {rows.length > 8 && (
        <div className="row">
          <button disabled={!page} onClick={() => go(page - 1)}>
            Previous
          </button>
          {page + 1} / {Math.ceil(rows.length / 8)}
          <button
            disabled={(page + 1) * 8 >= rows.length}
            onClick={() => go(page + 1)}
          >
            Next
          </button>
        </div>
      )}
    </>
  );
}
export default function App() {
  const [token, login] = useState(""),
    [id, choose] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(false),
    [edit, show] = useState("");
  const client = useQueryClient(),
    navigate = useNavigate(),
    loc = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [loc.pathname]);
  const page = Number(loc.pathname.slice(1)) || 0;
  const { register, handleSubmit, reset } = useForm<{
    name: string;
    password: string;
  }>();
  function logout() {
    login("");
    choose("");
    show("");
    reset();
    client.clear();
    navigate("/");
  }
  async function api(
    path: string,
    body?: unknown,
    method = body ? "POST" : "GET",
  ) {
    const r = await fetch("/api/" + path, {
      method,
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!r.ok) {
      if (r.status === 401) logout();
      throw Error(
        (await r.json().catch(() => ({}))).detail || "Service unavailable",
      );
    }
    if (path.includes("/export/")) {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await r.blob());
      a.download = "AGAZHI-" + id + "." + path.split("/").pop();
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      return;
    }
    return r.json();
  }
  async function run(fn: () => Promise<unknown>) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      await fn();
      await client.invalidateQueries();
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  const home = useQuery<Home>({
    queryKey: ["home"],
    queryFn: () => api("home"),
    enabled: !!token,
  });
  const h = home.data,
    cid = id || h?.cases.at(-1)?.id || "",
    root = "cases/" + cid;
  const detail = useQuery<Detail>({
    queryKey: ["case", cid],
    queryFn: () => api(root),
    enabled: !!token && !!cid,
  });
  const matches = useQuery<
    {
      id: string;
      kind: string;
      value: string;
      support: {
        case: string;
        source: string;
        platform: string;
        account: string;
        body: string;
      }[];
      review?: Event;
    }[]
  >({
    queryKey: ["matches", cid],
    queryFn: () => api(root + "/matches"),
    enabled: !!token && !!cid && page === 6,
  });
  useEffect(() => {
    if (!token || !window.WebSocket) return;
    const s = new WebSocket(
      (location.protocol === "https:" ? "wss://" : "ws://") +
        location.host +
        "/api/updates",
    );
    s.onopen = () => s.send(token);
    s.onmessage = () => client.invalidateQueries();
    const timer = setInterval(() => {
      if (s.readyState === 1) s.send("ping");
    }, 5000);
    return () => {
      clearInterval(timer);
      s.close();
    };
  }, [token, client]);
  const warning = (error || home.error || detail.error) && (
    <div role="alert">{error || String(home.error || detail.error)}</div>
  );
  if (!token)
    return (
      <main className="login">
        <section>
          {brand}
          <h1>Investigator sign in</h1>
          <p>From Digital Conversations to Evidence-Linked Intelligence.</p>
          <form
            onSubmit={handleSubmit((x) =>
              run(async () => {
                if (
                  !z
                    .object({
                      name: z.string().min(2),
                      password: z.string().min(12),
                    })
                    .safeParse(x).success
                )
                  throw Error(
                    "Enter your username and at least 12 password characters.",
                  );
                login((await api("login", x)).token);
              }),
            )}
          >
            <label>
              Username
              <input autoComplete="username" {...register("name")} />
            </label>
            <label>
              Password
              <input
                type="password"
                autoComplete="current-password"
                {...register("password")}
              />
            </label>
            {warning}
            <button className="primary" disabled={busy}>
              Sign in <ArrowUpRight size={17} />
            </button>
          </form>
          {badge}
        </section>
      </main>
    );
  if (!h)
    return (
      <main>
        {warning || <Skeleton role="status">Loading workspace…</Skeleton>}
        <button onClick={logout}>Sign out</button>
      </main>
    );
  const me = h.people.find((x) => x.id === h.me)!,
    write = me.role !== "Reviewer",
    admin = me.role === "Administrator";
  const d = detail.data,
    c = d?.case,
    ts = d?.threads || [],
    ms = d?.messages || [],
    fs = d?.findings || [],
    ev = d?.events || [];
  const links = fs.filter((x) => x.related),
    ind = fs.filter((x) => !x.related && x.kind !== "Behaviour");
  const post = (path: string, x: unknown = {}) => run(() => api(path, x));
  function form(fn: (x: Record<string, string>) => Promise<unknown>) {
    return (e: FormEvent<HTMLFormElement>) => {
      e.preventDefault();
      const f = e.currentTarget;
      run(async () => {
        await fn(Object.fromEntries(new FormData(f)) as Record<string, string>);
        f.reset();
      });
    };
  }
  const newCase = () => {
    show("new");
    navigate("/1");
  };
  const selector = (role: string, name: string, current?: string) => (
    <label>
      {role}
      <select name={name} defaultValue={current || ""}>
        <option value="">{role === "Reviewer" ? "Unassigned" : "Self"}</option>
        {h.people
          .filter((x) => x.role === role && x.enabled)
          .map((x) => (
            <option key={x.id} value={x.id}>
              {x.name}
            </option>
          ))}
      </select>
    </label>
  );
  const consent = (
    <label className="row">
      <input type="checkbox" required />I confirm test authorization and
      participant consent.
    </label>
  );
  const scope = edit === "new" ? undefined : c?.scope;
  const caseForm = (
    <form
      key={edit + cid}
      onSubmit={form(async (x) => {
        const key = await api(
          scope ? root : "cases",
          {
            ...x,
            limit: Number(x.limit),
            owner: x.owner || null,
            reviewer: x.reviewer || null,
            expiry: new Date(x.expiry).toISOString(),
            consent: true,
          },
          scope ? "PUT" : "POST",
        );
        choose(key);
        show("");
        navigate("/3");
      })}
    >
      <h2>{scope ? "Edit scope · resets approvals" : "New test case"}</h2>
      <div className="grid gap-4 md:grid-cols-2">
        {[
          "reference",
          "title",
          "complaint",
          "category",
          "contact",
          "website",
          "background",
          "previous",
          "escalation",
        ].map((k) => (
          <label key={k}>
            {k}
            <input
              name={k}
              required={["title", "reference"].includes(k)}
              defaultValue={
                scope?.[k] ?? (k === "escalation" ? "Pause on conflict" : "")
              }
            />
          </label>
        ))}
        {admin && selector("Investigator", "owner", scope?.owner)}
        {selector("Reviewer", "reviewer", scope?.reviewer)}
        <label>
          Objective
          <select name="objective" defaultValue={scope?.objective}>
            <option>Product availability</option>
            <option>Product description</option>
            <option>Product variations</option>
          </select>
        </label>
        <label>
          Reply limit
          <input
            type="number"
            name="limit"
            defaultValue={scope?.limit || 10}
            min="1"
            max="100"
            required
          />
        </label>
        <label>
          Expires (local)
          <input
            type="datetime-local"
            required
            name="expiry"
            defaultValue={new Date(
              new Date(scope?.expiry || Date.now() + 86400000).getTime() -
                new Date().getTimezoneOffset() * 60000,
            )
              .toISOString()
              .slice(0, 16)}
          />
        </label>
        <label>
          Status
          <select name="status" defaultValue={scope?.status}>
            <option>Open</option>
            <option>Closed</option>
          </select>
        </label>
      </div>
      {consent}
      <div className="row">
        <button className="primary" disabled={busy}>
          Save case
        </button>
        <button type="button" onClick={() => show("")}>
          Cancel
        </button>
      </div>
    </form>
  );
  const source = (id: string) => {
    const m = ms.find((x) => x.id === id),
      t = ts.find((x) => x.id === m?.thread);
    return (
      m && (
        <blockquote>
          <small>
            {t?.platform} / {t?.account} · {stamp(m.created)} · {m.direction}
          </small>
          {m.body}
          <small>{id}</small>
        </blockquote>
      )
    );
  };
  const review = (f: Finding) => (
    <>
      <div className="row">
        <em>{f.kind}</em>
        <strong>{f.value}</strong>
        <span className="tag">{f.status}</span>
      </div>
      <p>
        {f.classification} · {f.reason}
      </p>
      {source(f.source)}
      {source(f.related)}
      {ev
        .filter((e) => e.details.finding === f.id)
        .map((e) => (
          <p key={e.id}>
            {e.actor} · {String(e.details.remark)}
          </p>
        ))}
      <form className="row" onSubmit={form((x) => api("findings/" + f.id, x))}>
        <input name="remark" required placeholder="Review note or correction" />
        <select name="status" aria-label="Review decision">
          <option>PENDING</option>
          <option>ACCEPTED</option>
          <option>REJECTED</option>
        </select>
        <button disabled={busy}>Record review</button>
      </form>
    </>
  );
  const thread = (t: Thread) => {
    const path = "threads/" + t.id,
      active = t.state === "ACTIVE",
      lab = t.platform.startsWith("Lab");
    return (
      <>
        <div className="row">
          <em>{t.platform}</em>
          <strong>{t.account}</strong>
          <span className="tag">
            {t.state} {t.manual && "· Manual"}
          </span>
        </div>
        <p>
          {c?.scope.objective} · {c?.scope.limit} replies · Expires{" "}
          {stamp(c!.scope.expiry)}
        </p>
        {write && (
          <div className="row">
            {(
              {
                DRAFT: ["submit", "complete"],
                PENDING_APPROVAL: ["approve", "complete"],
                ACTIVE: t.manual
                  ? ["pause", "complete"]
                  : ["pause", "takeover", "complete"],
                PAUSED: ["resume", "takeover", "complete"],
                FAILED: ["complete"],
              } as Record<string, string[]>
            )[t.state]?.map((a) => (
              <button
                disabled={busy}
                key={a}
                onClick={() => post(path + "/control/" + a)}
              >
                {a}
              </button>
            ))}
          </div>
        )}
        {ms
          .filter((m) => m.thread === t.id)
          .map((m) => (
            <div key={m.id}>{source(m.id)}</div>
          ))}
        {write && active && lab && (
          <form
            className="row"
            onSubmit={form((x) =>
              api(path + "/messages", {
                body: x.body,
                manual: x.mode === "Manual",
              }),
            )}
          >
            <select aria-label="Direction" name="mode">
              <option>Incoming</option>
              {t.manual && <option>Manual</option>}
            </select>
            <input
              name="body"
              required
              maxLength={500}
              placeholder="Synthetic message"
            />
            <button disabled={busy}>Record message</button>
          </form>
        )}
        {write && active && !t.manual && t.platform.startsWith("Shop") && (
          <div className="row">
            <button disabled={busy} onClick={() => post(path + "/shop")}>
              Run enquiry
            </button>
            <button
              disabled={busy}
              onClick={() => post(path + "/shop?alternate=true")}
            >
              Try alternate layout
            </button>
          </div>
        )}
      </>
    );
  };
  const events = (items: Event[]) => (
    <List
      data={[...items].reverse()}
      render={(e) => (
        <>
          <strong>{e.action}</strong>
          <small>
            {stamp(e.created)} · {e.actor}
          </small>
          <div className="flex flex-wrap gap-3">
            {Object.entries(e.details).map(([k, v]) => (
              <code key={k}>
                {k} · {typeof v === "object" ? JSON.stringify(v) : String(v)}
              </code>
            ))}
          </div>
        </>
      )}
    />
  );
  const graph = links.slice(0, 8);
  const stats = [
    ["Conversations", ts.length, 3],
    ["Messages", ms.length, 9],
    ["Indicators", ind.length, 5],
    ["Pending links", links.filter((f) => f.status === "PENDING").length, 6],
  ] as const;
  return (
    <div className="shell">
      <aside>
        {brand}
        <nav>
          {pages.map((label, i) => {
            const Icon = icons[i];
            return (
              <NavLink
                key={label}
                to={i ? "/" + i : "/"}
                onClick={() => {
                  show("");
                  fail("");
                }}
              >
                <Icon size={17} />
                {label}
              </NavLink>
            );
          })}
        </nav>
        <button onClick={logout}>
          <LogOut size={16} />
          Sign out
        </button>
      </aside>
      <main>
        <header>
          {badge}
          <span>
            {me.name} · {me.role}
          </span>
        </header>
        <div className="row heading">
          <h1>{pages[page]}</h1>
          {h.cases.length > 0 && (
            <select
              aria-label="Selected case"
              value={cid}
              onChange={(e) => {
                choose(e.target.value);
                show("");
              }}
            >
              {h.cases.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.reference} / {x.scope.title}
                </option>
              ))}
            </select>
          )}
          {write && (
            <button className="primary" onClick={newCase}>
              <Plus size={16} />
              New case
            </button>
          )}
        </div>
        <p>
          Test records only · Lab and shop messages are synthetic · External AI{" "}
          {h.ai ? "configured, unverified" : "unavailable"}
        </p>
        {warning}
        {busy && <p role="status">Processing…</p>}
        {page === 1 ? (
          <section>
            {edit ? (
              edit === "edit" && !c ? (
                "Loading…"
              ) : (
                caseForm
              )
            ) : (
              <List
                data={[...h.cases].reverse()}
                render={(x) => (
                  <div className="row">
                    <strong>
                      {x.reference} / {x.scope.title}
                    </strong>
                    <em>{x.scope.status}</em>
                    {stamp(x.modified)}
                    <button
                      onClick={() => {
                        choose(x.id);
                        navigate("/3");
                      }}
                    >
                      Open
                    </button>
                    {write && (
                      <button
                        onClick={() => {
                          choose(x.id);
                          show("edit");
                        }}
                      >
                        Edit
                      </button>
                    )}
                  </div>
                )}
              />
            )}
          </section>
        ) : page === 2 ? (
          <section>
            <List
              data={h.channels}
              render={(x) => (
                <>
                  <strong>
                    {x.platform} · {x.status}
                  </strong>
                  <p>{x.reason} · No live verification</p>
                </>
              )}
            />
          </section>
        ) : page === 14 ? (
          <section>
            <h2>API online · {h.database}</h2>
            <p>
              Last workspace response{" "}
              {stamp(new Date(home.dataUpdatedAt).toISOString())}
            </p>
          </section>
        ) : page === 13 ? (
          <section>
            <h2>
              {me.name} / {me.role}
            </h2>
            {admin && (
              <>
                <form className="row" onSubmit={form((x) => api("users", x))}>
                  <input required name="name" placeholder="Username" />
                  <input
                    required
                    name="password"
                    type="password"
                    minLength={12}
                    placeholder="12+ character password"
                  />
                  <select name="role">
                    <option>Investigator</option>
                    <option>Reviewer</option>
                    <option>Administrator</option>
                  </select>
                  <button>Add user</button>
                </form>
                <List
                  data={h.people}
                  render={(x) => (
                    <div className="row">
                      {x.name} · {x.role}
                      {x.id !== me.id && (
                        <button
                          onClick={() => post("users/" + x.id + "/toggle")}
                        >
                          {x.enabled ? "Disable" : "Enable"}
                        </button>
                      )}
                    </div>
                  )}
                />
              </>
            )}
          </section>
        ) : !d ? (
          <section>
            <h2>{cid ? "Loading case…" : "No assigned cases"}</h2>
            {!cid && write && (
              <p>
                Create a case to define the test objective, expiry and permitted
                participants.
              </p>
            )}
          </section>
        ) : page === 0 ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {stats.map(([name, count, i]) => (
                <button
                  key={name}
                  className="stat"
                  onClick={() => navigate("/" + i)}
                >
                  {name}
                  <b>{count}</b>
                </button>
              ))}
            </div>
            <section>
              <h2>Message volume by account</h2>
              {ts.length ? (
                <ResponsiveContainer width="100%" height={180}>
                  <BarChart
                    data={ts.map((t) => ({
                      account: t.account,
                      messages: ms.filter((m) => m.thread === t.id).length,
                    }))}
                  >
                    <XAxis dataKey="account" />
                    <Tooltip />
                    <Bar
                      dataKey="messages"
                      fill="#40d5c2"
                      radius={[5, 5, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <button onClick={() => navigate("/3")}>
                  Open conversations
                </button>
              )}
            </section>
            <section>
              <h2>Recent activity</h2>
              {events(ev.slice(-5))}
            </section>
          </>
        ) : (
          <section key={page + cid}>
            {page === 3 && write && (
              <form
                onSubmit={form((x) =>
                  api(root + "/threads", { ...x, consent: true }),
                )}
              >
                <h2>Authorize a test participant</h2>
                <div className="row">
                  <select name="platform" aria-label="Platform">
                    {[
                      "Lab A",
                      "Lab B",
                      "Shop A",
                      "Shop B",
                      ...h.channels
                        .filter(
                          (x) =>
                            x.status === "PENDING_APPROVAL" &&
                            x.platform !== "X",
                        )
                        .map((x) => x.platform),
                    ].map((p) => (
                      <option key={p}>{p}</option>
                    ))}
                  </select>
                  <input required name="account" placeholder="Test account" />
                  <button className="primary">Add participant</button>
                </div>
                {consent}
              </form>
            )}
            {(page === 3 || page === 10) && (
              <List
                data={
                  page === 10
                    ? ts.filter((t) => t.state === "PENDING_APPROVAL")
                    : ts
                }
                render={thread}
              />
            )}
            {page === 4 &&
              events(
                ev.filter((e) =>
                  [
                    "Rules",
                    "Conversation",
                    "AI unavailable or escalation",
                    "Browser",
                    "Connector",
                  ].includes(e.actor),
                ),
              )}
            {page === 6 && (
              <>
                <h2>Cross-case matches</h2>
                <p>
                  Exact identifier matches across your assigned cases. Shared
                  values do not establish identity.
                </p>
                {matches.isError ? (
                  <p role="alert">Cannot load matching cases.</p>
                ) : matches.isPending ? (
                  <Skeleton>Checking cases…</Skeleton>
                ) : matches.data.length ? (
                  <List
                    data={matches.data}
                    render={(m) => (
                      <>
                        <strong>
                          {m.kind} · {m.value}
                        </strong>{" "}
                        <em>{String(m.review?.details.status || "PENDING")}</em>
                        {m.support.map((s) => (
                          <blockquote key={s.source}>
                            <small>
                              {s.case} / {s.platform} / {s.account}
                            </small>
                            {s.body}
                            <small>{s.source}</small>
                          </blockquote>
                        ))}
                        {m.review && (
                          <p>
                            {m.review.actor} · {String(m.review.details.remark)}
                          </p>
                        )}
                        <form
                          className="row"
                          onSubmit={form((x) =>
                            api(root + "/matches/" + m.id, x),
                          )}
                        >
                          <input
                            required
                            name="remark"
                            placeholder="Cross-case review note"
                          />
                          <select
                            name="status"
                            aria-label="Cross-case decision"
                          >
                            <option>PENDING</option>
                            <option>ACCEPTED</option>
                            <option>REJECTED</option>
                          </select>
                          <button disabled={busy}>Review match</button>
                        </form>
                      </>
                    )}
                  />
                ) : (
                  <p>No shared identifiers in other accessible cases.</p>
                )}
                <h2>Within this case</h2>
              </>
            )}
            {page === 6 && !!graph.length && (
              <div style={{ height: 280 }}>
                <ReactFlow
                  fitView
                  nodes={graph.flatMap((f, i) =>
                    [f.source, f.related].map((v, j) => ({
                      id: i + "-" + j,
                      position: { x: j * 480, y: i * 110 },
                      data: {
                        label:
                          ts.find(
                            (t) => t.id === ms.find((m) => m.id === v)?.thread,
                          )?.account +
                          " / " +
                          v.slice(0, 6),
                      },
                    })),
                  )}
                  edges={graph.map((f, i) => ({
                    id: f.id,
                    source: i + "-0",
                    target: i + "-1",
                    label: f.kind,
                  }))}
                />
              </div>
            )}
            {[5, 6, 7].includes(page) && (
              <>
                <p>
                  Reviewable leads only. Shared values do not establish
                  identity.
                </p>
                <List
                  data={
                    page === 5
                      ? ind
                      : page === 6
                        ? links
                        : fs.filter((x) => x.kind === "Behaviour")
                  }
                  render={review}
                />
              </>
            )}
            {page === 8 && (
              <List
                data={d.profiles}
                render={(x) => (
                  <>
                    <h2>
                      {x.platform} / {x.account}
                    </h2>
                    <p>
                      {x.pending} pending · {x.question}
                    </p>
                    {fs
                      .filter((f) => x.findings.includes(f.id))
                      .map((f) => (
                        <details key={f.id}>
                          <summary>
                            {f.kind} · {f.value} / {f.status}
                          </summary>
                          {source(f.source)}
                          {source(f.related)}
                        </details>
                      ))}
                  </>
                )}
              />
            )}
            {page === 9 && (
              <List
                data={ms}
                render={(m) => (
                  <>
                    {source(m.id)}
                    <code>
                      {m.external} {JSON.stringify(m.raw)}
                    </code>
                  </>
                )}
              />
            )}
            {page === 11 && (
              <>
                <div className="row">
                  {["pdf", "csv", "xlsx", "zip"].map((fmt) => (
                    <button
                      key={fmt}
                      disabled={!ms.length || busy}
                      onClick={() => post(root + "/export/" + fmt)}
                    >
                      <FileDown size={16} />
                      {fmt.toUpperCase()}
                    </button>
                  ))}
                </div>
                <p>
                  Record a message before exporting. ZIP includes originals,
                  findings and a checksum manifest.
                </p>
                {events(ev.filter((e) => e.action === "Export"))}
              </>
            )}
            {page === 12 &&
              events(
                [...h.system, ...ev].sort((a, b) =>
                  a.created.localeCompare(b.created),
                ),
              )}
          </section>
        )}
      </main>
    </div>
  );
}

import { Skeleton } from "./Skeleton";
