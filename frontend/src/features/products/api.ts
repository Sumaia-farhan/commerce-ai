"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, toQuery } from "@/lib/api";
import type { Media, ProductDetail, ProductStatus, ProductSummary, Variant } from "@/types/api";

export type ProductQuery = {
  q?: string;
  category?: string;
  minPrice?: number;
  maxPrice?: number;
  inStock?: boolean;
  featured?: boolean;
  sort?: "relevance" | "newest" | "price_asc" | "price_desc";
  status?: ProductStatus | "all";
  page?: number;
  limit?: number;
};

export function useProducts(params: ProductQuery, enabled = true) {
  return useQuery({
    queryKey: ["products", params],
    queryFn: () => api<ProductSummary[]>(`/products${toQuery(params)}`),
    placeholderData: keepPreviousData,
    enabled,
  });
}

export function useProduct(idOrSlug: string | undefined) {
  return useQuery({
    queryKey: ["product", idOrSlug],
    queryFn: async () => (await api<ProductDetail>(`/products/${idOrSlug}`)).data,
    enabled: !!idOrSlug,
  });
}

// ---------- staff mutations ----------

function useCatalogMutation<V, R>(fn: (vars: V) => Promise<R>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["products"] });
      queryClient.invalidateQueries({ queryKey: ["product"] });
      queryClient.invalidateQueries({ queryKey: ["inventory"] });
    },
  });
}

export type ProductInput = { title: string; categoryId: string; description?: string; tags?: string[]; featured?: boolean };

export function useCreateProduct() {
  return useCatalogMutation(async (body: ProductInput) =>
    (await api<ProductDetail>("/products", { method: "POST", body })).data,
  );
}

export function useUpdateProduct(id: string) {
  return useCatalogMutation(async (body: Partial<ProductInput> & { status?: "draft" | "active"; slug?: string }) =>
    (await api<ProductDetail>(`/products/${id}`, { method: "PATCH", body })).data,
  );
}

export function useArchiveProduct(id: string) {
  return useCatalogMutation(async () => (await api<ProductDetail>(`/products/${id}`, { method: "DELETE" })).data);
}

export type VariantInput = {
  sku: string;
  label: string;
  priceMinor: number;
  attributes?: { color?: string; size?: string };
  lowStockThreshold?: number;
  imageId?: string | null;
};

export function useCreateVariant(productId: string) {
  return useCatalogMutation(async (body: VariantInput) =>
    (await api<Variant>(`/products/${productId}/variants`, { method: "POST", body })).data,
  );
}

export function useUpdateVariant(productId: string) {
  return useCatalogMutation(
    async ({ id, ...body }: { id: string; label?: string; priceMinor?: number; active?: boolean; imageId?: string | null }) =>
      (await api<Variant>(`/products/${productId}/variants/${id}`, { method: "PATCH", body })).data,
  );
}

export function useUploadImage(productId: string) {
  return useCatalogMutation(async ({ file, altText }: { file: File; altText: string }) => {
    const form = new FormData();
    form.append("file", file);
    if (altText) form.append("altText", altText);
    return (await api<Media>(`/products/${productId}/images`, { method: "POST", form })).data;
  });
}

export function useArchiveImage(productId: string) {
  return useCatalogMutation(async (mediaId: string) =>
    (await api<Media>(`/products/${productId}/images/${mediaId}`, { method: "DELETE" })).data,
  );
}
