import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router";
import { Wordmark } from "../components/Shell";
import { Button, TextField } from "../components/ui";
import { ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";

type Mode = "signin" | "signup";

interface Props {
  mode: Mode;
  onSubmit: (email: string, password: string) => void;
  busy?: boolean;
  error?: string | null;
  initialEmail?: string;
}

export function AuthView({ mode, onSubmit, busy, error, initialEmail = "" }: Props) {
  const [email, setEmail] = useState(initialEmail);
  const [password, setPassword] = useState("");
  const [local, setLocal] = useState<{ email?: string; password?: string }>({});
  const signup = mode === "signup";

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const problems: typeof local = {};
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) problems.email = "Enter an email address like name@example.com.";
    if (signup ? password.length < 8 : !password) problems.password = signup ? "Use at least 8 characters." : "Enter your password.";
    setLocal(problems);
    if (!problems.email && !problems.password) onSubmit(email.trim(), password);
  };

  return (
    <div className="min-h-dvh grid lg:grid-cols-2">
      <section className="bg-ink text-paper on-ink p-6 sm:p-10 flex flex-col justify-between gap-16 min-h-[40vh] lg:min-h-dvh">
        <div className="text-paper [&_a]:text-paper"><Wordmark /></div>
        <div className="flex flex-col gap-6">
          <span className="label text-paper/60">03 / {signup ? "Sign up" : "Sign in"}</span>
          <h1 className="text-display font-medium">{signup ? <>Make an<br />account.</> : <>Sign<br />in.</>}</h1>
          <p className="text-paper/75 max-w-md leading-relaxed">
            {signup
              ? "An email and a password. Your reviews, projects and stats are private to your account."
              : "Your reviews, projects and stats are where you left them."}
          </p>
        </div>
      </section>

      <section className="p-6 sm:p-10 flex flex-col justify-center">
        <form onSubmit={submit} noValidate className="w-full max-w-md mx-auto flex flex-col gap-7" aria-label={signup ? "Sign up" : "Sign in"}>
          {error && (
            <div role="alert" className="border border-ink p-4 flex gap-3 items-start">
              <span className="bg-ink text-paper font-mono text-xs px-1.5 py-0.5">!</span>
              <p className="text-sm leading-relaxed">{error}</p>
            </div>
          )}
          <TextField label="Email" type="email" autoComplete="email" placeholder="name@example.com" value={email} onChange={(e) => setEmail(e.target.value)} error={local.email} autoFocus />
          <TextField
            label="Password"
            type="password"
            autoComplete={signup ? "new-password" : "current-password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={local.password}
            hint={signup ? "At least 8 characters." : undefined}
          />
          <Button type="submit" disabled={busy} className="h-14 w-full">
            {busy ? (signup ? "Creating account…" : "Signing in…") : signup ? "Create account" : "Sign in"} <span aria-hidden>→</span>
          </Button>
          <p className="text-sm text-sub border-t border-rule pt-5">
            {signup ? "Already have an account? " : "New to FeedCode? "}
            <Link to={signup ? "/signin" : "/signup"} state={{ email }} className="text-ink underline underline-offset-4 decoration-1 hover:decoration-2">
              {signup ? "Sign in" : "Create an account"}
            </Link>
          </p>
        </form>
      </section>
    </div>
  );
}

export function AuthScreen({ mode }: { mode: Mode }) {
  const { signIn, signUp } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (email: string, password: string) => {
    setBusy(true);
    setError(null);
    try {
      await (mode === "signup" ? signUp(email, password) : signIn(email, password));
      navigate((location.state as { from?: string } | null)?.from ?? "/app/review", { replace: true });
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) setError("An account with this email already exists. Sign in instead.");
      else if (e instanceof ApiError && e.status === 401) setError("That email and password don't match an account.");
      else if (e instanceof ApiError && e.status === 0) setError("Can't reach the server. The free instance may be waking up; try again in a minute.");
      else setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  };

  const carried = (location.state as { email?: string } | null)?.email ?? "";
  return <AuthView key={mode} mode={mode} onSubmit={submit} busy={busy} error={error} initialEmail={carried} />;
}
