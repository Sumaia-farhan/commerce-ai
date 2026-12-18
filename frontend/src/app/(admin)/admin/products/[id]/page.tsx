"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";

import { ErrorState, Loading, StatusBadge } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Field, Input, Select, Textarea } from "@/components/ui/input";
import { flattenCategories, useCategories } from "@/features/categories/api";
import {
  useArchiveImage,
  useArchiveProduct,
  useCreateVariant,
  useProduct,
  useUpdateProduct,
  useUpdateVariant,
  useUploadImage,
} from "@/features/products/api";
import { ApiError, errorMessage, mediaUrl } from "@/lib/api";
import type { ProductDetail, Variant } from "@/types/api";

const toCents = (dollars: string) => Math.round(Number(dollars) * 100);

function MutationError({ error }: { error: unknown }) {
  if (!error) return null;
  const details =
    error instanceof ApiError && Array.isArray(error.details) && error.details.every((d) => typeof d === "string")
      ? (error.details as string[])
      : [];
  return (
    <div role="alert" className="text-sm text-red-600">
      {errorMessage(error)}
      {details.length > 0 && (
        <ul className="list-disc pl-5">
          {details.map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

type DetailsState = { title: string; slug: string; categoryId: string; description: string; tags: string; featured: boolean };

function DetailsForm({ product }: { product: ProductDetail }) {
  const update = useUpdateProduct(product.id);
  const { data: categories } = useCategories();
  const [form, setForm] = useState<DetailsState>({
    title: product.title,
    slug: product.slug,
    categoryId: product.categoryId,
    description: product.description,
    tags: product.tags.join(", "),
    featured: product.featured,
  });
  const set = <K extends keyof DetailsState>(key: K, value: DetailsState[K]) => setForm((f) => ({ ...f, [key]: value }));

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const tags = form.tags.split(",").map((t) => t.trim()).filter(Boolean);
    update.mutate({ ...form, tags });
  }

  return (
    <form className="space-y-3" onSubmit={onSubmit}>
      <fieldset disabled={product.status === "archived"} className="space-y-3">
        <Field id="p-title" label="Title">
          <Input id="p-title" required value={form.title} onChange={(e) => set("title", e.target.value)} />
        </Field>
        <Field id="p-slug" label="URL slug">
          <Input id="p-slug" required value={form.slug} onChange={(e) => set("slug", e.target.value)} />
        </Field>
        <Field id="p-category" label="Category">
          <Select id="p-category" value={form.categoryId} onChange={(e) => set("categoryId", e.target.value)}>
            {flattenCategories(categories ?? []).map(({ node, depth }) => (
              <option key={node.id} value={node.id}>
                {"  ".repeat(depth) + node.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field id="p-desc" label="Description">
          <Textarea id="p-desc" rows={6} value={form.description} onChange={(e) => set("description", e.target.value)} />
        </Field>
        <Field id="p-tags" label="Tags (comma separated)">
          <Input id="p-tags" value={form.tags} onChange={(e) => set("tags", e.target.value)} />
        </Field>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={form.featured} onChange={(e) => set("featured", e.target.checked)} />
          Featured on home page
        </label>
        <MutationError error={update.error} />
        {update.isSuccess && (
          <p role="status" className="text-sm text-green-700">
            Saved.
          </p>
        )}
        <Button type="submit" disabled={update.isPending}>
          Save details
        </Button>
      </fieldset>
    </form>
  );
}

function StatusActions({ product }: { product: ProductDetail }) {
  const update = useUpdateProduct(product.id);
  const archive = useArchiveProduct(product.id);
  if (product.status === "archived") {
    return <p className="text-sm text-neutral-600">Archived products stay for order history and can’t be edited.</p>;
  }
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        {product.status === "draft" ? (
          <Button onClick={() => update.mutate({ status: "active" })} disabled={update.isPending}>
            Publish
          </Button>
        ) : (
          <Button variant="secondary" onClick={() => update.mutate({ status: "draft" })} disabled={update.isPending}>
            Unpublish
          </Button>
        )}
        <Button
          variant="danger"
          disabled={archive.isPending}
          onClick={() => {
            if (window.confirm("Archive this product? It will disappear from the store.")) archive.mutate();
          }}
        >
          Archive
        </Button>
      </div>
      <MutationError error={update.error ?? archive.error} />
    </div>
  );
}

function VariantRow({ productId, variant, readOnly }: { productId: string; variant: Variant; readOnly: boolean }) {
  const update = useUpdateVariant(productId);
  const [price, setPrice] = useState((variant.priceMinor / 100).toFixed(2));
  const changed = toCents(price) !== variant.priceMinor;

  return (
    <tr className="border-t border-neutral-100 align-top">
      <td className="p-2 font-mono text-xs">{variant.sku}</td>
      <td className="p-2">{variant.label}</td>
      <td className="p-2">
        <form
          className="flex gap-1"
          onSubmit={(e) => {
            e.preventDefault();
            update.mutate({ id: variant.id, priceMinor: toCents(price) });
          }}
        >
          <Input
            aria-label={`Price for ${variant.sku}`}
            className="w-24"
            type="number"
            min={0}
            step="0.01"
            value={price}
            disabled={readOnly}
            onChange={(e) => setPrice(e.target.value)}
          />
          {!readOnly && changed && (
            <Button type="submit" variant="secondary" className="px-2">
              Save
            </Button>
          )}
        </form>
      </td>
      <td className="p-2">{variant.inventory ? `${variant.inventory.available} / ${variant.inventory.onHand}` : variant.available}</td>
      <td className="p-2">
        <label className="flex items-center gap-1">
          <input
            type="checkbox"
            checked={variant.active}
            disabled={readOnly || update.isPending}
            onChange={(e) => update.mutate({ id: variant.id, active: e.target.checked })}
          />
          <span className="sr-only">Active</span>
        </label>
        <MutationError error={update.error} />
      </td>
    </tr>
  );
}

const EMPTY_VARIANT = { sku: "", label: "", price: "", size: "", color: "", threshold: "5" };

function NewVariantForm({ productId }: { productId: string }) {
  const create = useCreateVariant(productId);
  const [form, setForm] = useState(EMPTY_VARIANT);
  const set = (key: keyof typeof EMPTY_VARIANT) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const created = await create
      .mutateAsync({
        sku: form.sku,
        label: form.label,
        priceMinor: toCents(form.price),
        attributes: { size: form.size || undefined, color: form.color || undefined },
        lowStockThreshold: Number(form.threshold) || 0,
      })
      .catch(() => null);
    if (created) setForm(EMPTY_VARIANT);
  }

  return (
    <form className="grid gap-2 sm:grid-cols-3" onSubmit={onSubmit}>
      <Input aria-label="SKU" placeholder="SKU" required value={form.sku} onChange={set("sku")} />
      <Input aria-label="Label" placeholder="Label, e.g. 42 / Black" required value={form.label} onChange={set("label")} />
      <Input aria-label="Price" placeholder="Price (USD)" type="number" min={0} step="0.01" required value={form.price} onChange={set("price")} />
      <Input aria-label="Size" placeholder="Size (optional)" value={form.size} onChange={set("size")} />
      <Input aria-label="Color" placeholder="Color (optional)" value={form.color} onChange={set("color")} />
      <Input aria-label="Low-stock threshold" placeholder="Low-stock alert at" type="number" min={0} value={form.threshold} onChange={set("threshold")} />
      <div className="sm:col-span-3">
        <MutationError error={create.error} />
      </div>
      <Button type="submit" variant="secondary" disabled={create.isPending} className="sm:col-span-3 sm:w-fit">
        Add variant
      </Button>
    </form>
  );
}

function Images({ product }: { product: ProductDetail }) {
  const upload = useUploadImage(product.id);
  const archive = useArchiveImage(product.id);
  const [file, setFile] = useState<File | null>(null);
  const [altText, setAltText] = useState("");
  const readOnly = product.status === "archived";

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formEl = e.currentTarget;
    if (!file) return;
    if (await upload.mutateAsync({ file, altText }).catch(() => null)) {
      setFile(null);
      setAltText("");
      formEl.reset();
    }
  }

  return (
    <div className="space-y-3">
      <ul className="grid grid-cols-3 gap-3 sm:grid-cols-5">
        {product.images.map((img) => (
          <li key={img.id} className="space-y-1">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={mediaUrl(img.thumbUrl)} alt={img.altText ?? ""} className="aspect-square w-full rounded object-cover" />
            {!readOnly && (
              <button className="text-xs text-red-600 underline" onClick={() => archive.mutate(img.id)}>
                Remove
              </button>
            )}
          </li>
        ))}
      </ul>
      {!readOnly && (
        <form className="flex flex-wrap items-end gap-2" onSubmit={onSubmit}>
          <Field id="img-file" label="Image (JPEG, PNG or WebP, max 5 MB)">
            <input
              id="img-file"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              required
              className="text-sm"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </Field>
          <Field id="img-alt" label="Alt text">
            <Input id="img-alt" value={altText} maxLength={200} onChange={(e) => setAltText(e.target.value)} />
          </Field>
          <Button type="submit" variant="secondary" disabled={upload.isPending || !file}>
            {upload.isPending ? "Uploading…" : "Upload"}
          </Button>
        </form>
      )}
      <MutationError error={upload.error ?? archive.error} />
    </div>
  );
}

export default function AdminProductPage() {
  const { id } = useParams<{ id: string }>();
  const { data: product, isPending, isError, error } = useProduct(id);
  if (isPending) return <Loading />;
  if (isError) return <ErrorState error={error} />;
  const readOnly = product.status === "archived";
  const tone = product.status === "active" ? "green" : product.status === "draft" ? "amber" : "neutral";

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center gap-3">
        <Link href="/admin/products" className="text-sm text-neutral-500 hover:underline">
          ← Products
        </Link>
        <h1 className="text-2xl font-semibold">{product.title}</h1>
        <StatusBadge tone={tone}>{product.status}</StatusBadge>
        {product.status === "active" && (
          <Link href={`/products/${product.slug}`} className="text-sm underline">
            View in store
          </Link>
        )}
      </div>
      <StatusActions product={product} />

      <div className="grid gap-8 lg:grid-cols-2">
        <section className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h2 className="font-semibold">Details</h2>
          <DetailsForm key={product.updatedAt} product={product} />
        </section>
        <section className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <h2 className="font-semibold">Images</h2>
          <Images product={product} />
        </section>
      </div>

      <section className="space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
        <h2 className="font-semibold">Variants</h2>
        <p className="text-sm text-neutral-500">
          Stock is changed on the{" "}
          <Link href="/admin/inventory" className="underline">
            Inventory
          </Link>{" "}
          page.
        </p>
        {product.variants.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-neutral-600">
                <tr>
                  <th className="p-2">SKU</th>
                  <th className="p-2">Label</th>
                  <th className="p-2">Price (USD)</th>
                  <th className="p-2">Available / on hand</th>
                  <th className="p-2">Active</th>
                </tr>
              </thead>
              <tbody>
                {product.variants.map((v) => (
                  <VariantRow key={`${v.id}-${v.priceMinor}`} productId={product.id} variant={v} readOnly={readOnly} />
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!readOnly && <NewVariantForm productId={product.id} />}
      </section>
    </div>
  );
}
