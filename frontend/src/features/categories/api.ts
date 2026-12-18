"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { CategoryNode } from "@/types/api";

export function useCategories() {
  return useQuery({ queryKey: ["categories"], queryFn: async () => (await api<CategoryNode[]>("/categories")).data });
}

/** Depth-first list with indentation level, for selects and menus. */
export function flattenCategories(nodes: CategoryNode[], depth = 0): { node: CategoryNode; depth: number }[] {
  return nodes.flatMap((node) => [{ node, depth }, ...flattenCategories(node.children, depth + 1)]);
}

export function useCreateCategory() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (body: { name: string; parentId?: string | null }) =>
      (await api<CategoryNode>("/categories", { method: "POST", body })).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["categories"] }),
  });
}
