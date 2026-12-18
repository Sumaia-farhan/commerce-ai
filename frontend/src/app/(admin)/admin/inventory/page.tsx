"use client";

import { Fragment, useState } from "react";

import { EmptyState, ErrorState, Loading, Pagination, StatusBadge } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAdjustStock, useInventory, useMovements, useSetThreshold } from "@/features/inventory/api";
import { errorMessage } from "@/lib/api";
import { formatDateTime, newOperationId } from "@/lib/format";
import type { InventoryRow } from "@/types/api";

const LIMIT = 50;
type Panel = { sku: string; kind: "adjust" | "history" };

function AdjustForm({ row, onDone }: { row: InventoryRow; onDone: () => void }) {
  const adjust = useAdjustStock();
  const [delta, setDelta] = useState("");
  const [reason, setReason] = useState("");
  // One ID per intended adjustment: a double click or retry can't apply it twice.
  const [operationId, setOperationId] = useState(newOperationId);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const done = await adjust.mutateAsync({ sku: row.sku, delta: Number(delta), reason, operationId }).catch(() => null);
    if (done) {
      setOperationId(newOperationId());
      onDone();
    }
  }

  return (
    <form className="flex flex-wrap items-start gap-2" onSubmit={onSubmit}>
      <Input
        aria-label="Change (+ or −)"
        className="w-28"
        type="number"
        step={1}
        required
        placeholder="+10 or -2"
        value={delta}
        onChange={(e) => setDelta(e.target.value)}
      />
      <Input
        aria-label="Reason"
        className="w-64"
        required
        maxLength={200}
        placeholder="Reason, e.g. Delivery received"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
      />
      <Button type="submit" disabled={adjust.isPending || !Number(delta)}>
        Apply
      </Button>
      {adjust.isError && (
        <p role="alert" className="w-full text-sm text-red-600">
          {errorMessage(adjust.error)}
        </p>
      )}
    </form>
  );
}

function ThresholdInput({ row }: { row: InventoryRow }) {
  const setThreshold = useSetThreshold();
  const [value, setValue] = useState(String(row.lowStockThreshold));
  return (
    <Input
      aria-label={`Low-stock threshold for ${row.sku}`}
      className="w-20"
      type="number"
      min={0}
      value={value}
      onChange={(e) => setValue(e.target.value)}
      onBlur={() => {
        if (value !== "" && Number(value) !== row.lowStockThreshold) {
          setThreshold.mutate({ sku: row.sku, lowStockThreshold: Number(value) });
        }
      }}
    />
  );
}

function History({ sku }: { sku: string }) {
  const { data, isPending, isError, error } = useMovements(sku);
  if (isPending) return <Loading label="Loading history…" />;
  if (isError) return <ErrorState error={error} />;
  if (!data.length) return <p className="text-sm text-neutral-500">No stock movements yet.</p>;
  return (
    <ul className="space-y-1 text-sm">
      {data.map((m) => (
        <li key={m.id} className="flex gap-3">
          <span className="w-44 text-neutral-500">{formatDateTime(m.createdAt)}</span>
          <span className="w-20">{m.type}</span>
          <span className={m.deltaOnHand < 0 ? "w-12 text-red-600" : "w-12 text-green-700"}>
            {m.deltaOnHand > 0 ? `+${m.deltaOnHand}` : m.deltaOnHand}
          </span>
          <span>{m.reason}</span>
        </li>
      ))}
    </ul>
  );
}

export default function InventoryPage() {
  const [q, setQ] = useState("");
  const [lowStock, setLowStock] = useState(false);
  const [page, setPage] = useState(1);
  const [panel, setPanel] = useState<Panel | null>(null);
  const { data, isPending, isError, error } = useInventory({ q: q || undefined, lowStock: lowStock || undefined, page, limit: LIMIT });

  const toggle = (sku: string, kind: Panel["kind"]) =>
    setPanel(panel?.sku === sku && panel.kind === kind ? null : { sku, kind });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Inventory</h1>
      <div className="flex flex-wrap items-center gap-4">
        <Input
          aria-label="Search SKU or product"
          className="max-w-xs"
          placeholder="Search SKU or product"
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
        />
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={lowStock}
            onChange={(e) => {
              setLowStock(e.target.checked);
              setPage(1);
            }}
          />
          Low stock only
        </label>
      </div>
      {isPending ? (
        <Loading />
      ) : isError ? (
        <ErrorState error={error} />
      ) : data.data.length === 0 ? (
        <EmptyState title={lowStock ? "Nothing is low on stock" : "No SKUs yet"}>Variants appear here once added to a product.</EmptyState>
      ) : (
        <>
          <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-neutral-50 text-neutral-600">
                <tr>
                  <th className="p-3">SKU</th>
                  <th className="p-3">Product</th>
                  <th className="p-3">On hand</th>
                  <th className="p-3">Reserved</th>
                  <th className="p-3">Available</th>
                  <th className="p-3">Alert at</th>
                  <th className="p-3">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.data.map((row) => (
                  <Fragment key={row.variantId}>
                    <tr className="border-t border-neutral-100">
                      <td className="p-3 font-mono text-xs">{row.sku}</td>
                      <td className="p-3">
                        {row.productTitle} <span className="text-neutral-500">· {row.label}</span>
                      </td>
                      <td className="p-3">{row.onHand}</td>
                      <td className="p-3">{row.reserved}</td>
                      <td className="p-3">
                        {row.available}{" "}
                        {row.lowStock && (
                          <StatusBadge tone={row.available === 0 ? "red" : "amber"}>{row.available === 0 ? "out" : "low"}</StatusBadge>
                        )}
                      </td>
                      <td className="p-3">
                        <ThresholdInput key={row.lowStockThreshold} row={row} />
                      </td>
                      <td className="space-x-2 whitespace-nowrap p-3">
                        <Button variant="secondary" className="px-2 py-1" onClick={() => toggle(row.sku, "adjust")}>
                          Adjust
                        </Button>
                        <Button variant="ghost" className="px-2 py-1" onClick={() => toggle(row.sku, "history")}>
                          History
                        </Button>
                      </td>
                    </tr>
                    {panel?.sku === row.sku && (
                      <tr className="bg-neutral-50">
                        <td colSpan={7} className="p-3">
                          {panel.kind === "adjust" ? <AdjustForm row={row} onDone={() => setPanel(null)} /> : <History sku={row.sku} />}
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={page} limit={LIMIT} total={data.meta?.total ?? 0} onPage={setPage} />
        </>
      )}
    </div>
  );
}
