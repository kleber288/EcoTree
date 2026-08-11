import { useEffect, useRef, useState } from "react";
import AuthField from "../components/auth/AuthField.jsx";
import AuthLayout from "../components/auth/AuthLayout.jsx";
import {
  resendVerification,
  verifyEmail
} from "../services/api.js";

const RESEND_SECONDS = 60;

export default function VerifyEmail({
  initialEmail = "",
  onVerified,
  onShowLogin
}) {
  const [email, setEmail] = useState(initialEmail);
  const [code, setCode] = useState("");
  const [seconds, setSeconds] = useState(RESEND_SECONDS);
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const codeRef = useRef(null);

  useEffect(() => {
    codeRef.current?.focus();
  }, []);

  useEffect(() => {
    if (seconds <= 0) return undefined;
    const timer = window.setInterval(
      () => setSeconds((value) => Math.max(value - 1, 0)),
      1000
    );
    return () => window.clearInterval(timer);
  }, [seconds]);

  function updateCode(value) {
    setCode(value.replace(/\D/g, "").slice(0, 6));
  }

  async function handleVerify(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (!email.trim()) {
      setError("Informe o e-mail usado no cadastro.");
      return;
    }
    if (!/^\d{6}$/.test(code)) {
      setError("Digite os 6 dígitos do código.");
      return;
    }
    setLoading(true);
    try {
      await verifyEmail({ email: email.trim(), code });
      setMessage("E-mail verificado com sucesso. Você já pode entrar.");
      window.setTimeout(() => onVerified(email.trim().toLowerCase()), 900);
    } catch (requestError) {
      setError(requestError?.message || "Não foi possível verificar o código.");
    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {
    if (seconds > 0 || resending || !email.trim()) return;
    setResending(true);
    setError("");
    setMessage("");
    try {
      const data = await resendVerification(email.trim());
      setMessage(data.message);
      setSeconds(RESEND_SECONDS);
      codeRef.current?.focus();
    } catch (requestError) {
      setError(requestError?.message || "Não foi possível reenviar o código.");
    } finally {
      setResending(false);
    }
  }

  return (
    <AuthLayout variant="login">
      <form
        className="redesign-auth-card verify-email-card"
        onSubmit={handleVerify}
        aria-describedby={error ? "verify-error" : message ? "verify-message" : undefined}
      >
        <div className="redesign-auth-heading">
          <span>CONFIRMAÇÃO</span>
          <h2>Verifique seu e-mail</h2>
          <p>Enviamos um código de 6 dígitos. Ele expira em 10 minutos.</p>
        </div>

        <AuthField
          id="verify-email"
          label="E-mail"
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoComplete="email"
          required
        />

        <label className="field-group" htmlFor="verify-code">
          <span>Código de verificação</span>
          <input
            ref={codeRef}
            id="verify-code"
            className="verification-code-input"
            value={code}
            onChange={(event) => updateCode(event.target.value)}
            onPaste={(event) => {
              event.preventDefault();
              updateCode(event.clipboardData.getData("text"));
            }}
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="\d{6}"
            maxLength="6"
            aria-invalid={Boolean(error)}
            required
          />
        </label>

        {error && <p id="verify-error" className="alert error auth-alert" role="alert">{error}</p>}
        {message && <p id="verify-message" className="alert success auth-alert" role="status">{message}</p>}

        <button className="redesign-primary-button" disabled={loading} aria-busy={loading}>
          {loading ? "Verificando..." : "Verificar código"}
        </button>
        <button
          className="secondary-button"
          type="button"
          disabled={seconds > 0 || resending}
          onClick={handleResend}
        >
          {resending
            ? "Reenviando..."
            : seconds > 0
              ? `Reenviar código em ${seconds}s`
              : "Reenviar código"}
        </button>
        <button className="redesign-text-button" type="button" onClick={onShowLogin}>
          Voltar ao login
        </button>
      </form>
    </AuthLayout>
  );
}
