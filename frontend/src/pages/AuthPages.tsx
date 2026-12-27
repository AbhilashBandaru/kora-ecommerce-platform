import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { ArrowRight, CheckCircle2, Lock } from "lucide-react";
import { api } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { getErrorMessage } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/primitives";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
});

const registerSchema = z
  .object({
    first_name: z.string().min(1, "First name is required"),
    last_name: z.string().optional(),
    email: z.string().email("Enter a valid email"),
    phone: z.string().optional(),
    password: z.string().min(8, "Use at least 8 characters"),
    password_confirm: z.string().min(8),
  })
  .refine((d) => d.password === d.password_confirm, {
    message: "Passwords do not match",
    path: ["password_confirm"],
  });

export function LoginPage() {
  const { login, verifyMfaChallenge } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = params.get("next") || "/";
  const [submitting, setSubmitting] = useState(false);
  const [mfaState, setMfaState] = useState<{ token: string; detail: string } | null>(null);
  const [mfaCode, setMfaCode] = useState("");

  const form = useForm<z.infer<typeof loginSchema>>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: z.infer<typeof loginSchema>) => {
    setSubmitting(true);
    try {
      const result = await login(values.email, values.password);
      if (result.mfaRequired) {
        setMfaState({ token: result.mfaToken, detail: result.detail });
        toast.info("Enter your 2FA verification code to finish signing in.");
        return;
      }
      toast.success(`Welcome back, ${result.user.first_name}!`);
      navigate(result.user.is_admin_role && next === "/" ? "/admin" : next);
    } catch (err) {
      toast.error(getErrorMessage(err, "Invalid email or password."));
    } finally {
      setSubmitting(false);
    }
  };

  const onVerifyMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!mfaState) return;
    setSubmitting(true);
    try {
      const user = await verifyMfaChallenge(mfaState.token, mfaCode);
      toast.success(`Welcome back, ${user.first_name}!`);
      navigate(user.is_admin_role && next === "/" ? "/admin" : next);
    } catch (err) {
      toast.error(getErrorMessage(err, "Invalid verification code."));
    } finally {
      setSubmitting(false);
    }
  };

  if (mfaState) {
    return (
      <div className="container py-16 flex justify-center">
        <form onSubmit={onVerifyMfa} className="w-full max-w-md rounded-3xl border border-[#E5E2DC] bg-white p-8 sm:p-10 shadow-sm space-y-5">
          <div className="text-center">
            <Lock className="h-10 w-10 mx-auto text-[#B45309] mb-3" />
            <h1 className="text-2xl font-semibold tracking-tight">Two-Factor Verification</h1>
            <p className="text-sm text-[#6B6862] mt-1">{mfaState.detail}</p>
          </div>
          <Input
            required
            autoFocus
            placeholder="6-digit code or XXXX-XXXX backup code"
            value={mfaCode}
            onChange={(e) => setMfaCode(e.target.value)}
            className="text-center font-mono tracking-widest text-base"
          />
          <Button type="submit" size="lg" className="w-full" disabled={submitting}>
            {submitting ? "Verifying..." : "Verify & Sign in"}
          </Button>
          <Button type="button" variant="ghost" className="w-full" onClick={() => setMfaState(null)}>
            Back to login
          </Button>
        </form>
      </div>
    );
  }

  return (
    <div className="container py-16 flex justify-center">
      <div className="w-full max-w-md rounded-3xl border border-[#E5E2DC] bg-white p-8 sm:p-10 shadow-sm space-y-6">
        <div className="text-center">
          <span className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-[#141413] text-white font-serif text-xl mb-4">
            K
          </span>
          <h1 className="text-2xl font-semibold tracking-tight">Sign in to KORA</h1>
          <p className="text-sm text-[#6B6862] mt-1">Manage orders, addresses, and your wishlist.</p>
        </div>

        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <Input type="email" placeholder="Email address" {...form.register("email")} />
            {form.formState.errors.email && (
              <p className="text-xs text-rose-600 mt-1">{form.formState.errors.email.message}</p>
            )}
          </div>
          <div>
            <Input type="password" placeholder="Password" {...form.register("password")} />
            {form.formState.errors.password && (
              <p className="text-xs text-rose-600 mt-1">{form.formState.errors.password.message}</p>
            )}
          </div>
          <div className="flex justify-end">
            <Link to="/forgot-password" className="text-xs text-[#6B6862] hover:text-[#141413] hover:underline">
              Forgot password?
            </Link>
          </div>
          <Button type="submit" size="lg" className="w-full" disabled={submitting}>
            {submitting ? "Signing in..." : "Sign in"} <ArrowRight className="h-4 w-4" />
          </Button>
        </form>

        <div className="rounded-2xl bg-[#F5F4F0] p-4 text-xs text-[#5A5751] space-y-1">
          <p className="font-semibold text-[#141413]">Demo Accounts</p>
          <p>Customer: <code className="font-mono">aarav@example.com</code> / <code className="font-mono">Customer@12345</code></p>
          <p>Admin: <code className="font-mono">admin@kora.example.com</code> / <code className="font-mono">Admin@12345</code></p>
        </div>

        <p className="text-center text-sm text-[#6B6862]">
          New to KORA?{" "}
          <Link to="/register" className="font-semibold text-[#141413] hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}

export function RegisterPage() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);

  const form = useForm<z.infer<typeof registerSchema>>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (values: z.infer<typeof registerSchema>) => {
    setSubmitting(true);
    try {
      await registerUser(values);
      toast.success("Account created! Welcome to KORA.");
      navigate("/account");
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container py-14 flex justify-center">
      <div className="w-full max-w-md rounded-3xl border border-[#E5E2DC] bg-white p-8 sm:p-10 shadow-sm space-y-6">
        <div className="text-center">
          <h1 className="text-2xl font-semibold tracking-tight">Create Your Account</h1>
          <p className="text-sm text-[#6B6862] mt-1">Faster checkout, order tracking, and exclusive drops.</p>
        </div>

        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Input placeholder="First name" {...form.register("first_name")} />
              {form.formState.errors.first_name && (
                <p className="text-xs text-rose-600 mt-1">{form.formState.errors.first_name.message}</p>
              )}
            </div>
            <Input placeholder="Last name" {...form.register("last_name")} />
          </div>
          <div>
            <Input type="email" placeholder="Email address" {...form.register("email")} />
            {form.formState.errors.email && (
              <p className="text-xs text-rose-600 mt-1">{form.formState.errors.email.message}</p>
            )}
          </div>
          <Input placeholder="Phone (optional)" {...form.register("phone")} />
          <div>
            <Input type="password" placeholder="Password (min. 8 characters)" {...form.register("password")} />
            {form.formState.errors.password && (
              <p className="text-xs text-rose-600 mt-1">{form.formState.errors.password.message}</p>
            )}
          </div>
          <div>
            <Input type="password" placeholder="Confirm password" {...form.register("password_confirm")} />
            {form.formState.errors.password_confirm && (
              <p className="text-xs text-rose-600 mt-1">{form.formState.errors.password_confirm.message}</p>
            )}
          </div>
          <Button type="submit" size="lg" className="w-full" disabled={submitting}>
            {submitting ? "Creating account..." : "Create Account"}
          </Button>
        </form>

        <p className="text-center text-sm text-[#6B6862]">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-[#141413] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/auth/forgot-password/", { email });
    setSent(true);
  };

  return (
    <div className="container py-20 flex justify-center">
      <div className="w-full max-w-md rounded-3xl border border-[#E5E2DC] bg-white p-8 space-y-5 text-center">
        {sent ? (
          <>
            <CheckCircle2 className="h-12 w-12 text-emerald-600 mx-auto" />
            <h1 className="text-xl font-semibold">Check your inbox</h1>
            <p className="text-sm text-[#6B6862]">
              If an account exists for <strong>{email}</strong>, a password reset link has been sent (logged to console in dev mode).
            </p>
            <Button asChild variant="outline" className="w-full">
              <Link to="/login">Return to Sign in</Link>
            </Button>
          </>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <Lock className="h-10 w-10 mx-auto text-[#8E8A82]" />
            <h1 className="text-xl font-semibold">Reset Password</h1>
            <p className="text-sm text-[#6B6862]">Enter the email address associated with your account.</p>
            <Input required type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
            <Button type="submit" className="w-full">Send Reset Link</Button>
          </form>
        )}
      </div>
    </div>
  );
}

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get("token") || "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/auth/reset-password/", {
        token,
        new_password: password,
        new_password_confirm: confirm,
      });
      toast.success("Password updated. Please sign in.");
      navigate("/login");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div className="container py-20 flex justify-center">
      <form onSubmit={handleSubmit} className="w-full max-w-md rounded-3xl border border-[#E5E2DC] bg-white p-8 space-y-4">
        <h1 className="text-xl font-semibold text-center">Set a New Password</h1>
        <Input required type="password" minLength={8} placeholder="New password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <Input required type="password" minLength={8} placeholder="Confirm password" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        <Button type="submit" className="w-full">Reset Password</Button>
      </form>
    </div>
  );
}

export function VerifyEmailPage() {
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [status, setStatus] = useState<"verifying" | "success" | "error">("verifying");
  const [message, setMessage] = useState("Verifying your email address...");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMessage("Verification token is missing from the link.");
      return;
    }
    api
      .post("/auth/verify-email/", { token })
      .then((res) => {
        setStatus("success");
        setMessage(res.data.detail || "Email verified successfully.");
      })
      .catch((err) => {
        setStatus("error");
        setMessage(getErrorMessage(err, "Invalid or expired verification token."));
      });
  }, [token]);

  return (
    <div className="container py-20 flex justify-center">
      <div className="w-full max-w-md rounded-3xl border border-[#E5E2DC] bg-white p-8 text-center space-y-4">
        {status === "verifying" && <p className="text-sm text-[#6B6862]">{message}</p>}
        {status === "success" && (
          <>
            <CheckCircle2 className="h-12 w-12 text-emerald-600 mx-auto" />
            <h1 className="text-xl font-semibold">Email Verified</h1>
            <p className="text-sm text-[#6B6862]">{message}</p>
            <Button asChild className="w-full">
              <Link to="/account">Go to My Account</Link>
            </Button>
          </>
        )}
        {status === "error" && (
          <>
            <Lock className="h-10 w-10 text-rose-500 mx-auto" />
            <h1 className="text-xl font-semibold">Verification Failed</h1>
            <p className="text-sm text-[#6B6862]">{message}</p>
            <Button asChild variant="outline" className="w-full">
              <Link to="/login">Back to Sign in</Link>
            </Button>
          </>
        )}
      </div>
    </div>
  );
}
