"use client";

import Link from "next/link";
import { useState } from "react";

import { EmptyState, ErrorState, Loading } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/input";
import { useRequireAuth } from "@/features/auth/use-require-auth";
import { useCart, useQuote, useRemoveCartItem, useUpdateCartItem } from "@/features/cart/api";
import { errorMessage, mediaUrl } from "@/lib/api";
import { formatDateTime, formatMoney } from "@/lib/format";
import type { CartWarning, DeliveryMethod } from "@/types/api";

const WARNINGS: Record<CartWarning, string> = {
  unavailable: "No longer available — please remove it.",
  out_of_stock: "Out of stock.",
  insufficient_stock: "Not enough stock for this quantity.",
};

export default function CartPage() {
  const { user } = useRequireAuth();
  const { data: cart, isPending, isError, error } = useCart();
  const update = useUpdateCartItem();
  const remove = useRemoveCartItem();
  const quote = useQuote();
  const [delivery, setDelivery] = useState<DeliveryMethod>("delivery");

  if (!user) return <Loading />;
  if (user.role !== "customer") return <EmptyState title="Carts are for customer accounts" />;
  if (isPending) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  if (!cart.items.length) {
    return (
      <EmptyState title="Your cart is empty">
        <Link href="/products" className="underline">Browse products</Link>
      </EmptyState>
    );
  }
  const mutationError = update.error ?? remove.error;

  return (
    <div className="grid gap-8 lg:grid-cols-[1fr_320px]">
      <section aria-labelledby="cart-heading">
        <h1 id="cart-heading" className="mb-4 text-2xl font-semibold">Your cart</h1>
        {mutationError && <ErrorState error={mutationError} className="mb-4" />}
        <ul className="divide-y divide-neutral-200 rounded-lg border border-neutral-200 bg-white">
          {cart.items.map((line) => (
            <li key={line.variantId} className="flex gap-4 p-4">
              <div className="h-20 w-20 shrink-0 overflow-hidden rounded bg-neutral-100">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                {line.thumbUrl && <img src={mediaUrl(line.thumbUrl)} alt="" className="h-full w-full object-cover" />}
              </div>
              <div className="flex-1 space-y-1">
                {line.productSlug ? (
                  <Link href={`/products/${line.productSlug}`} className="font-medium hover:underline">{line.productTitle}</Link>
                ) : (
                  <span className="font-medium">{line.productTitle}</span>
                )}
                <p className="text-sm text-neutral-500">{line.label} · {formatMoney(line.unitPriceMinor, cart.currency)}</p>
                {line.warning && <p role="alert" className="text-sm text-red-600">{WARNINGS[line.warning]}</p>}
              </div>
              <div className="flex flex-col items-end gap-2">
                <label className="sr-only" htmlFor={`qty-${line.variantId}`}>Quantity for {line.productTitle}</label>
                <Select id={`qty-${line.variantId}`} className="w-20" value={line.quantity} disabled={update.isPending}
                  onChange={(e) => update.mutate({ variantId: line.variantId, quantity: Number(e.target.value), version: cart.version })}>
                  {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n}</option>)}
                </Select>
                <p className="text-sm font-medium">{formatMoney(line.lineTotalMinor, cart.currency)}</p>
                <button className="text-sm text-neutral-500 underline" onClick={() => remove.mutate(line.variantId)}>Remove</button>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <aside aria-labelledby="summary-heading" className="h-fit space-y-4 rounded-lg border border-neutral-200 bg-white p-4">
        <h2 id="summary-heading" className="text-lg font-semibold">Order summary</h2>
        <p className="flex justify-between text-sm"><span>Subtotal</span><span>{formatMoney(cart.subtotalMinor, cart.currency)}</span></p>
        <fieldset className="space-y-2 text-sm">
          <legend className="font-medium">Delivery</legend>
          {(["delivery", "pickup"] as const).map((m) => (
            <label key={m} className="flex items-center gap-2">
              <input type="radio" name="delivery" value={m} checked={delivery === m} onChange={() => { setDelivery(m); quote.reset(); }} />
              {m === "delivery" ? "Home delivery" : "Store pickup"}
            </label>
          ))}
        </fieldset>
        <Button className="w-full" disabled={cart.hasIssues || quote.isPending} onClick={() => quote.mutate(delivery)}>
          {quote.isPending ? "Checking prices…" : "Review totals"}
        </Button>
        {cart.hasIssues && <p className="text-sm text-red-600">Fix the items marked above to continue.</p>}
        {quote.isError && <p role="alert" className="text-sm text-red-600">{errorMessage(quote.error)}</p>}
        {quote.data && (
          <dl className="space-y-1 border-t pt-3 text-sm">
            <div className="flex justify-between"><dt>Subtotal</dt><dd>{formatMoney(quote.data.subtotalMinor, quote.data.currency)}</dd></div>
            <div className="flex justify-between"><dt>Shipping</dt><dd>{formatMoney(quote.data.shippingMinor, quote.data.currency)}</dd></div>
            <div className="flex justify-between font-semibold"><dt>Total</dt><dd>{formatMoney(quote.data.totalMinor, quote.data.currency)}</dd></div>
            <p className="pt-2 text-xs text-neutral-500">Prices held until {formatDateTime(quote.data.expiresAt)}. Checkout opens in the next release.</p>
          </dl>
        )}
      </aside>
    </div>
  );
}
