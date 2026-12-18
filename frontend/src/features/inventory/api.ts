"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, toQuery } from "@/lib/api";
import type { InventoryRow, Movement } from "@/types/api";

export function useInventory(params: { q?: string; lowStock?: boolean; page?: number; limit?: number }) {
  return useQuery({
    queryKey: ["inventory", params],
    queryFn: () => api<InventoryRow[]>(`/inventory${toQuery(params)}`),
    placeholderData: keepPreviousData,
  });
}

export function useMovements(sku: string) {
  return useQuery({
    queryKey: ["movements", sku],
    queryFn: async () => (await api<Movement[]>(`/inventory/${encodeURIComponent(sku)}/movements?limit=20`)).data,
  });
}

function useInventoryMutation<V>(fn: (vars: V) => Promise<InventoryRow>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["inventory"] });
      queryClient.invalidateQueries({ queryKey: ["movements"] });
      queryClient.invalidateQueries({ queryKey: ["product"] });
    },
  });
}

export function useAdjustStock() {
  return useInventoryMutation(async ({ sku, ...body }: { sku: string; delta: number; reason: string; operationId: string }) =>
    (await api<InventoryRow>(`/inventory/${encodeURIComponent(sku)}/adjustments`, { method: "POST", body })).data,
  );
}

export function useSetThreshold() {
  return useInventoryMutation(async ({ sku, lowStockThreshold }: { sku: string; lowStockThreshold: number }) =>
    (await api<InventoryRow>(`/inventory/${encodeURIComponent(sku)}`, { method: "PATCH", body: { lowStockThreshold } })).data,
  );
}
