"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { EmptyState, ErrorState, Loading, Pagination, StatusBadge } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Field, Input, Select, Textarea } from "@/components/ui/input";
import { flattenCategories, useCategories, useCreateCategory } from "@/features/categories/api";
import { type ProductQuery, useCreateProduct, useProducts } from "@/features/products/api";
import { errorMessage } from "@/lib/api";
import { formatPriceRange } from "@/lib/format";

const LIMIT = 20;
const STATUS_TONE = { active: "green", draft: "amber", archived: "neutral" } as const;

function CategoryOptions() {
  const { data } = useCategories();
  return (
    <>
      {flattenCategories(data ?? []).map(({ node, depth }) => (
        <option key={node.id} value={node.id}>
          {"  ".repeat(depth) + node.name}
        </option>
      ))}
    </>
  );
}

function NewProductForm() {
  const router = useRouter();
  const create = useCreateProduct();
  const [title, setTitle] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [description, setDescription] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const product = await create.mutateAsync({ title, categoryId, description }).catch(() => null);
    if (product) router.push(`/admin/products/${product.id}`);
  }

  return (
    <form className="space-y-3" onSubmit={onSubmit}>
      <h2 className="font-semibold">New product</h2>
      <Field id="np-title" label="Title">
        <Input id="np-title" required value={title} onChange={(e) => setTitle(e.target.value)} />
      </Field>
      <Field id="np-category" label="Category">
        <Select id="np-category" required value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
          <option value="">Choose…</option>
          <CategoryOptions />
        </Select>
      </Field>
      <Field id="np-desc" label="Description">
        <Textarea id="np-desc" value={description} onChange={(e) => setDescription(e.target.value)} />
      </Field>
      {create.isError && (
        <p role="alert" className="text-sm text-red-600">
          {errorMessage(create.error)}
        </p>
      )}
      <Button type="submit" disabled={create.isPending}>
        Create draft
      </Button>
    </form>
  );
}

function NewCategoryForm() {
  const create = useCreateCategory();
  const [name, setName] = useState("");
  const [parentId, setParentId] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (await create.mutateAsync({ name, parentId: parentId || null }).catch(() => null)) setName("");
  }

  return (
    <form className="space-y-3" onSubmit={onSubmit}>
      <h2 className="font-semibold">New category</h2>
      <Field id="nc-name" label="Name">
        <Input id="nc-name" required value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field id="nc-parent" label="Parent (optional)">
        <Select id="nc-parent" value={parentId} onChange={(e) => setParentId(e.target.value)}>
          <option value="">Top level</option>
          <CategoryOptions />
        </Select>
      </Field>
      {create.isError && (
        <p role="alert" className="text-sm text-red-600">
          {errorMessage(create.error)}
        </p>
      )}
      {create.isSuccess && (
        <p role="status" className="text-sm text-green-700">
          Category created.
        </p>
      )}
      <Button type="submit" variant="secondary" disabled={create.isPending}>
        Add category
      </Button>
    </form>
  );
}

export default function AdminProductsPage() {
  const [status, setStatus] = useState<NonNullable<ProductQuery["status"]>>("all");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const { data, isPending, isError, error } = useProducts({ status, q: q || undefined, page, limit: LIMIT, sort: "newest" });

  return (
    <div className="grid gap-8 xl:grid-cols-[1fr_300px]">
      <section className="space-y-4">
        <h1 className="text-2xl font-semibold">Products</h1>
        <div className="flex flex-wrap gap-3">
          <Input
            aria-label="Search products"
            className="max-w-xs"
            placeholder="Search products"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setPage(1);
            }}
          />
          <Select
            aria-label="Status"
            className="max-w-40"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value as NonNullable<ProductQuery["status"]>);
              setPage(1);
            }}
          >
            <option value="all">All statuses</option>
            <option value="active">Active</option>
            <option value="draft">Draft</option>
            <option value="archived">Archived</option>
          </Select>
        </div>
        {isPending ? (
          <Loading />
        ) : isError ? (
          <ErrorState error={error} />
        ) : data.data.length === 0 ? (
          <EmptyState title="No products yet">Create a category, then your first product.</EmptyState>
        ) : (
          <>
            <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
              <table className="w-full text-left text-sm">
                <thead className="bg-neutral-50 text-neutral-600">
                  <tr>
                    <th className="p-3">Title</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Price</th>
                    <th className="p-3">Stock</th>
                  </tr>
                </thead>
                <tbody>
                  {data.data.map((p) => (
                    <tr key={p.id} className="border-t border-neutral-100">
                      <td className="p-3">
                        <Link href={`/admin/products/${p.id}`} className="font-medium hover:underline">
                          {p.title}
                        </Link>
                      </td>
                      <td className="p-3">
                        <StatusBadge tone={STATUS_TONE[p.status]}>{p.status}</StatusBadge>
                      </td>
                      <td className="p-3">{formatPriceRange(p.priceMinMinor, p.priceMaxMinor, p.currency)}</td>
                      <td className="p-3">{p.inStock ? "In stock" : <span className="text-red-600">Out</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={page} limit={LIMIT} total={data.meta?.total ?? 0} onPage={setPage} />
          </>
        )}
      </section>
      <aside className="h-fit space-y-8 rounded-lg border border-neutral-200 bg-white p-4">
        <NewProductForm />
        <NewCategoryForm />
      </aside>
    </div>
  );
}
