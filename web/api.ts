export type TraceStep = {
  request_id?: string;
  name: string;
  ms: number;
  input: object;
  output: unknown;
};
export type Order = {
  id: string;
  account: string;
  eligibility?: string;
  customer: string;
  tier: string;
  region: string;
  item: string;
  condition: string;
  hold: number;
  paid: number;
  status: string;
  purchased: string;
  carrier: string;
  delivered: string | null;
  customer_notes: string;
  refunded: number | null;
  refunded_at: string | null;
  source: string | null;
  receipt: string | null;
};
export type Citation = {
  id: string;
  name: string;
  version: string;
  effective: string;
  section: string;
  text: string;
};
export type Decision = {
  eligible: boolean;
  amount: number;
  rule: string;
  explanation: string;
};
export type Operation = {
  paid: number;
  trace?: TraceStep[];
  key: string;
  chat: string;
  order_id: string;
  customer: string;
  amount: number;
  action: string;
  state: string;
  events: string[];
  decision: Decision;
  citations: Citation[];
  chaos: boolean;
};
export type Message = {
  display?: Message["lines"];
  trace?: TraceStep[];
  question: string;
  events: string[];
  lines: { text: string; focus?: string; citations: Citation[] }[];
  order_id: string | null;
  escalated: boolean;
  injection: boolean;
  decision: Decision | null;
  proposal: string | null;
};
type Score = {
  passed: number;
  total: number;
  rate: number | null;
  errors?: number;
};
export type Report = {
  id?: string;
  provider?: string;
  suite?: string;
  state?: string;
  finished?: string;
  error?: string;
  planned?: number;
  not_run?: number;
  settlement_latency?: {
    samples: number;
    p50_ms: number | null;
    p95_ms: number | null;
  };
  total_tokens?: number;
  estimated_usd?: number;
  at: string;
  model: string;
  overall: Score;
  ticket_turn_latency?: { p50_ms: number | null; p95_ms: number | null };
  groups: Record<string, Score>;
  cases: {
    id: number;
    group: string;
    input: string[];
    expected: object;
    actual: object[];
    execution?: object;
    passed: boolean;
    diagnostic?: string;
    provider_error?: boolean;
    duration_ms?: number;
    total_tokens?: number;
    estimated_usd?: number;
  }[];
};
export type State = {
  reviews: { chat: string; label: string; at: string }[];
  orders: Order[];
  operations: Operation[];
  activity: { at: string; label: string; chat: string | null }[];
  chats: {
    chat: string;
    title: string;
    current_id?: string;
    updated: string;
  }[];
  report: Report | null;
  latest: Report | null;
  provider: string;
  model: string;
  status: string;
  database: string;
  policy_integrity?: boolean;
};

export async function api<T>(path: string, body?: object): Promise<T> {
  const res = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: { "X-OpsLedger": "1", "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
    signal: AbortSignal.timeout(55000),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok || !data)
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : `The ${path.split("/")[0]} request failed (HTTP ${res.status}). Check the deployment logs if this continues.`,
    );
  return data;
}
export const money = (cents: number) =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(
    cents / 100,
  );
export const stamp = (s: string) =>
  new Date(s).toLocaleString("en-GB", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
export const action = (op: Operation) =>
  op.action === "cancel" ? "Cancel shipment and refund" : "Refund payment";
