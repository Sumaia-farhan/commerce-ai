import { Suspense } from "react";

import { RegisterForm } from "@/features/auth/auth-forms";

export default function RegisterPage() {
  return (
    <>
      <h1 className="mb-6 text-2xl font-semibold">Create your account</h1>
      <Suspense>
        <RegisterForm />
      </Suspense>
    </>
  );
}
