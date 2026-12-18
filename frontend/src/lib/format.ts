export function formatMoney(minor: number | null | undefined, currency = "USD"): string {
  if (minor === null || minor === undefined) return "—";
  return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(minor / 100);
}

export function formatPriceRange(min: number | null, max: number | null, currency: string): string {
  if (min === null) return "—";
  return min === max || max === null ? formatMoney(min, currency) : `${formatMoney(min, currency)} – ${formatMoney(max, currency)}`;
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString();
}

export function newOperationId(): string {
  return crypto.randomUUID().replace(/-/g, "");
}
