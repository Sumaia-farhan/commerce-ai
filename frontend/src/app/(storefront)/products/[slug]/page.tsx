"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";

import { ErrorState, Loading } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Label, Select } from "@/components/ui/input";
import { useAddToCart } from "@/features/cart/api";
import { useProduct, useProducts } from "@/features/products/api";
import { ProductGrid } from "@/features/products/product-card";
import { errorMessage, mediaUrl } from "@/lib/api";
import { formatMoney } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";
import type { ProductDetail } from "@/types/api";

function Suggestions({ product }: { product: ProductDetail }) {
  const { data } = useProducts({ category: product.categoryId, limit: 5 });
  const others = (data?.data ?? []).filter((p) => p.id !== product.id).slice(0, 4);
  if (!others.length) return null;
  return (
    <section className="space-y-4">
      <h2 className="text-xl font-semibold">You may also like</h2>
      <ProductGrid products={others} />
    </section>
  );
}

export default function ProductPage() {
  const { slug } = useParams<{ slug: string }>();
  const { data: product, isPending, isError, error } = useProduct(slug);
  const { user } = useAuth();
  const router = useRouter();
  const addToCart = useAddToCart();
  const [variantId, setVariantId] = useState<string | null>(null);
  const [imageIndex, setImageIndex] = useState(0);
  const [quantity, setQuantity] = useState(1);

  if (isPending) return <Loading />;
  if (isError) return <ErrorState error={error} />;

  const variant = product.variants.find((v) => v.id === variantId) ?? product.variants.find((v) => v.inStock) ?? product.variants[0];
  const image = product.images[imageIndex] ?? product.images[0];
  const maxQuantity = Math.min(10, variant?.available ?? 0);

  async function onAdd() {
    if (!user) return router.push(`/login?next=/products/${product!.slug}`);
    if (!variant) return;
    addToCart.mutate({ variantId: variant.id, quantity });
  }

  return (
    <div className="space-y-12">
      <div className="grid gap-8 md:grid-cols-2">
        <div className="space-y-3">
          <div className="aspect-square overflow-hidden rounded-lg bg-neutral-100">
            {image ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={mediaUrl(image.url)} alt={image.altText ?? product.title} className="h-full w-full object-cover" />
            ) : (
              <div className="flex h-full items-center justify-center text-neutral-400">No image</div>
            )}
          </div>
          {product.images.length > 1 && (
            <div className="flex gap-2">
              {product.images.map((img, i) => (
                <button key={img.id} onClick={() => setImageIndex(i)} aria-label={`Show image ${i + 1}`}
                  className={cn("h-16 w-16 overflow-hidden rounded border", i === imageIndex ? "border-neutral-900" : "border-neutral-200")}>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={mediaUrl(img.thumbUrl)} alt="" className="h-full w-full object-cover" />
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-5">
          {product.category && (
            <Link href={`/products?category=${product.category.slug}`} className="text-sm text-neutral-500 hover:underline">
              {product.category.name}
            </Link>
          )}
          <h1 className="text-3xl font-semibold">{product.title}</h1>
          {variant && <p className="text-2xl">{formatMoney(variant.priceMinor, variant.currency)}</p>}

          {product.variants.length > 1 && (
            <fieldset>
              <legend className="mb-2 text-sm font-medium">Options</legend>
              <div className="flex flex-wrap gap-2">
                {product.variants.map((v) => (
                  <button key={v.id} onClick={() => { setVariantId(v.id); setQuantity(1); }} aria-pressed={v.id === variant?.id}
                    className={cn("rounded-md border px-3 py-1.5 text-sm",
                      v.id === variant?.id ? "border-neutral-900 bg-neutral-900 text-white" : "border-neutral-300 bg-white",
                      !v.inStock && "line-through opacity-60")}>
                    {v.label}
                    {!v.inStock && <span className="sr-only"> (out of stock)</span>}
                  </button>
                ))}
              </div>
            </fieldset>
          )}

          <p className={cn("text-sm font-medium", variant?.inStock ? "text-green-700" : "text-red-600")}>
            {variant?.inStock ? (variant.available <= 5 ? `Only ${variant.available} left` : "In stock") : "Out of stock"}
          </p>

          {user?.role !== "staff" && user?.role !== "admin" && (
            <div className="flex items-end gap-3">
              <div className="w-24 space-y-1">
                <Label htmlFor="qty">Quantity</Label>
                <Select id="qty" value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} disabled={!variant?.inStock}>
                  {Array.from({ length: Math.max(1, maxQuantity) }, (_, i) => i + 1).map((n) => (
                    <option key={n} value={n}>{n}</option>
                  ))}
                </Select>
              </div>
              <Button onClick={onAdd} disabled={!variant?.inStock || addToCart.isPending}>
                {addToCart.isPending ? "Adding…" : "Add to cart"}
              </Button>
            </div>
          )}
          {addToCart.isSuccess && (
            <p role="status" className="text-sm text-green-700">
              Added. <Link href="/cart" className="underline">View cart</Link>
            </p>
          )}
          {addToCart.isError && <p role="alert" className="text-sm text-red-600">{errorMessage(addToCart.error)}</p>}

          <div className="whitespace-pre-line text-neutral-700">{product.description}</div>
          {variant && Object.keys(variant.attributes).length > 0 && (
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
              {Object.entries(variant.attributes).map(([k, v]) => (
                <div key={k} className="contents">
                  <dt className="capitalize text-neutral-500">{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
          )}
        </div>
      </div>
      <Suggestions product={product} />
    </div>
  );
}
