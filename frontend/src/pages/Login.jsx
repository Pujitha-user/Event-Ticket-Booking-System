import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext.jsx";
import { Button } from "../components/Button.jsx";
import { Input } from "../components/Input.jsx";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [values, setValues] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: "" }));
    setServerError("");
  }

  async function submit(event) {
    event.preventDefault();
    const nextErrors = {};
    if (!EMAIL_PATTERN.test(values.email.trim())) nextErrors.email = "Enter a valid email address.";
    if (values.password.length < 8) nextErrors.password = "Password must be at least 8 characters.";
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;

    setLoading(true);
    setServerError("");
    try {
      await login({ email: values.email.trim(), password: values.password });
      navigate(location.state?.from?.pathname || "/", { replace: true });
    } catch (error) {
      setServerError(error.message || "We couldn't sign you in. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout
      heading="Welcome back"
      intro="Sign in to find your next unforgettable night."
      footer={<>New to Tixly? <Link className="font-bold text-indigo-700 hover:text-indigo-900" to="/register">Create an account</Link></>}
    >
      <form className="space-y-5" noValidate onSubmit={submit}>
        {serverError && <p className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700" role="alert">{serverError}</p>}
        <Input
          autoComplete="email"
          error={errors.email}
          label="Email address"
          onChange={(event) => update("email", event.target.value)}
          placeholder="you@example.com"
          type="email"
          value={values.email}
        />
        <Input
          autoComplete="current-password"
          error={errors.password}
          label="Password"
          onChange={(event) => update("password", event.target.value)}
          placeholder="At least 8 characters"
          type="password"
          value={values.password}
        />
        <Button className="w-full" loading={loading} type="submit">Sign in</Button>
      </form>
    </AuthLayout>
  );
}

function AuthLayout({ heading, intro, footer, children }) {
  return (
    <main className="grid min-h-screen bg-slate-50 lg:grid-cols-2">
      <section className="hidden flex-col justify-between overflow-hidden bg-gradient-to-br from-indigo-700 via-violet-700 to-fuchsia-700 p-12 text-white lg:flex">
        <Link className="text-xl font-black tracking-tight" to="/">Tixly<span className="text-violet-200">.</span></Link>
        <div className="relative z-10 max-w-xl pb-16">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-indigo-200">Make room for memories</p>
          <h2 className="mt-5 text-5xl font-black leading-tight">Your next great story starts here.</h2>
          <p className="mt-6 max-w-md text-lg leading-8 text-indigo-100">Discover live moments, reserve your place, and let the night surprise you.</p>
        </div>
        <p className="text-sm text-indigo-200">A little more live. A little more you.</p>
        <div aria-hidden="true" className="absolute -left-20 top-1/4 size-80 rounded-full border border-white/10" />
      </section>
      <section className="flex items-center justify-center px-5 py-12 sm:px-8">
        <div className="w-full max-w-md">
          <Link className="mb-10 inline-block text-xl font-black tracking-tight text-slate-900 lg:hidden" to="/">Tixly<span className="text-indigo-600">.</span></Link>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-indigo-600">Your ticket to what’s next</p>
          <h1 className="mt-3 text-3xl font-black tracking-tight text-slate-900">{heading}</h1>
          <p className="mt-2 text-slate-500">{intro}</p>
          <div className="mt-8 rounded-3xl border border-slate-100 bg-white p-6 shadow-xl shadow-slate-200/60 sm:p-8">
            {children}
          </div>
          <p className="mt-6 text-center text-sm text-slate-500">{footer}</p>
        </div>
      </section>
    </main>
  );
}
