"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { useAuth } from "@/providers/auth-provider";
import type { Cart, DeliveryMethod, Quote } from "@/types/api";

export function useCart() {
  const { user } = useAuth();
  return useQuery({
    queryKey: ["cart", user?.id],
    queryFn: async () => (await api<Cart>("/cart")).data,
    enabled: user?.role === "customer",
  });
}

function useCartMutation<V>(fn: (vars: V) => Promise<Cart>) {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  return useMutation({
    mutationFn: fn,
    onSuccess: (cart) => queryClient.setQueryData(["cart", user?.id], cart),
    onError: () => queryClient.invalidateQueries({ queryKey: ["cart"] }),
  });
}

export function useAddToCart() {
  return useCartMutation(async (vars: { variantId: string; quantity: number }) =>
    (await api<Cart>("/cart/items", { method: "POST", body: vars })).data,
  );
}

export function useUpdateCartItem() {
  return useCartMutation(async ({ variantId, ...body }: { variantId: string; quantity: number; version: number }) =>
    (await api<Cart>(`/cart/items/${variantId}`, { method: "PATCH", body })).data,
  );
}

export function useRemoveCartItem() {
  return useCartMutation(async (variantId: string) => (await api<Cart>(`/cart/items/${variantId}`, { method: "DELETE" })).data);
}

export function useQuote() {
  return useMutation({
    mutationFn: async (deliveryMethod: DeliveryMethod) =>
      (await api<Quote>("/checkout/quote", { method: "POST", body: { deliveryMethod } })).data,
  });
}
