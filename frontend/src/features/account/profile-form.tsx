"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/input";
import { api, errorMessage } from "@/lib/api";
import { useAuth } from "@/providers/auth-provider";
import type { User } from "@/types/api";

const schema = z.object({
  fullName: z.string().trim().min(1, "Enter your name").max(100),
  phone: z
    .string()
    .trim()
    .regex(/^$|^[0-9+()\-\s]{5,30}$/, "Enter a valid phone number"),
});

export function ProfileForm({ user }: { user: User }) {
  const { setUser } = useAuth();
  const form = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: { fullName: user.fullName, phone: user.phone ?? "" },
  });
  const { errors, isSubmitting, isSubmitSuccessful } = form.formState;

  const onSubmit = form.handleSubmit(async ({ fullName, phone }) => {
    try {
      const { data } = await api<User>("/users/me", { method: "PATCH", body: { fullName, phone: phone || null } });
      setUser(data);
    } catch (error) {
      form.setError("root", { message: errorMessage(error) });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4">
      <Field id="fullName" label="Full name" error={errors.fullName?.message}>
        <Input id="fullName" autoComplete="name" aria-invalid={!!errors.fullName} {...form.register("fullName")} />
      </Field>
      <Field id="phone" label="Phone (optional)" error={errors.phone?.message}>
        <Input id="phone" type="tel" autoComplete="tel" aria-invalid={!!errors.phone} {...form.register("phone")} />
      </Field>
      {errors.root && <p role="alert" className="text-sm text-red-600">{errors.root.message}</p>}
      {isSubmitSuccessful && !errors.root && <p role="status" className="text-sm text-green-700">Saved.</p>}
      <Button type="submit" disabled={isSubmitting}>
        {isSubmitting ? "Saving…" : "Save changes"}
      </Button>
    </form>
  );
}
