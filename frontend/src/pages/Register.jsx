import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext.jsx";
import { Button } from "../components/Button.jsx";
import { Input } from "../components/Input.jsx";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [values, setValues] = useState({ name: "", email: "", password: "" });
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
    if (!values.name.trim()) nextErrors.name = "Enter your name.";
    if (!EMAIL_PATTERN.test(values.email.trim())) nextErrors.email = "Enter a valid email address.";
    if (values.password.length < 8) nextErrors.password = "Password must be at least 8 characters.";
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;

    setLoading(true);
    setServerError("");
    try {
      await register({
        name: values.name.trim(),
        email: values.email.trim(),
        password: values.password,
      });
      navigate("/", { replace: true });
    } catch (error) {
      setServerError(error.message || "Your account couldn't be created. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="grid min-h-screen bg-slate-50 lg:grid-cols-2">
      <section className="hidden flex-col justify-between bg-gradient-to-br from-indigo-700 via-violet-700 to-fuchsia-700 p-12 text-white lg:flex">
        <Link className="text-xl font-black tracking-tight" to="/">Tixly<span className="text-violet-200">.</span></Link>
        <div className="max-w-xl pb-16">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-indigo-200">A world beyond the screen</p>
          <h2 className="mt-5 text-5xl font-black leading-tight">Find your people. Feel the moment.</h2>
          <p className="mt-6 max-w-md text-lg leading-8 text-indigo-100">From front-row music to big-game energy, your next experience is waiting.</p>
        </div>
        <p className="text-sm text-indigo-200">Good nights make great stories.</p>
      </section>
      <section className="flex items-center justify-center px-5 py-12 sm:px-8">
        <div className="w-full max-w-md">
          <Link className="mb-10 inline-block text-xl font-black tracking-tight text-slate-900 lg:hidden" to="/">Tixly<span className="text-indigo-600">.</span></Link>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-indigo-600">Join the crowd</p>
          <h1 className="mt-3 text-3xl font-black tracking-tight text-slate-900">Create your account</h1>
          <p className="mt-2 text-slate-500">A few details and you’re in.</p>
          <div className="mt-8 rounded-3xl border border-slate-100 bg-white p-6 shadow-xl shadow-slate-200/60 sm:p-8">
            <form className="space-y-5" noValidate onSubmit={submit}>
              {serverError && <p className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700" role="alert">{serverError}</p>}
              <Input
                autoComplete="name"
                error={errors.name}
                label="Full name"
                onChange={(event) => update("name", event.target.value)}
                placeholder="Your name"
                value={values.name}
              />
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
                autoComplete="new-password"
                error={errors.password}
                label="Password"
                onChange={(event) => update("password", event.target.value)}
                placeholder="At least 8 characters"
                type="password"
                value={values.password}
              />
              <Button className="w-full" loading={loading} type="submit">Create account</Button>
            </form>
          </div>
          <p className="mt-6 text-center text-sm text-slate-500">
            Already have an account? <Link className="font-bold text-indigo-700 hover:text-indigo-900" to="/login">Sign in</Link>
          </p>
        </div>
      </section>
    </main>
  );
}
