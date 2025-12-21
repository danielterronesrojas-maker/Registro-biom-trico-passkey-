import { useEffect, useState } from "react";
import axios from "axios";
import { QRCodeSVG } from "qrcode.react";

const api = axios.create({
  baseURL: "http://localhost:8000",
});

interface QrResponse {
  id: string;
  user_id: string;
  token: string;
  expires_at: string;
  is_used: boolean;
  used_at: string | null;
  qr_url?: string | null;
}

export function GenerateQrPage() {
  const [userId, setUserId] = useState("");
  const [ttlSeconds, setTtlSeconds] = useState(120);
  const [loading, setLoading] = useState(false);
  const [qrData, setQrData] = useState<string | null>(null);
  const [expiresAt, setExpiresAt] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Intentar leer el userId de localStorage (por si el login lo guarda ahí)
  useEffect(() => {
    const stored = localStorage.getItem("currentUserId");
    if (stored && !userId) {
      setUserId(stored);
    }
  }, [userId]);

  const handleGenerate = async () => {
    if (!userId) {
      setError("Debes indicar el ID de usuario.");
      return;
    }
    setError(null);
    setLoading(true);
    setQrData(null);
    setExpiresAt(null);

    try {
      const resp = await api.post<QrResponse>("/qr/generate", {
        user_id: userId,
        ttl_seconds: ttlSeconds,
      });

      const data = resp.data;
      // Preferimos la URL completa si viene del backend
      const value = data.qr_url || data.token;
      setQrData(value);
      setExpiresAt(data.expires_at);
    } catch (err: any) {
      console.error(err);
      const detail: string =
        err?.response?.data?.detail || "Error al generar el QR";
      setError(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        padding: "1.5rem",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: "1rem",
        background: "#020617",
        color: "#e5e7eb",
      }}
    >
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>
        Generar QR de acceso
      </h1>

      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "0.75rem",
          width: "100%",
          maxWidth: 420,
          padding: "1rem",
          borderRadius: 16,
          border: "1px solid #1e293b",
          background: "#020617",
        }}
      >
        <label style={{ fontSize: "0.85rem" }}>
          ID de usuario
          <input
            style={{
              marginTop: "0.25rem",
              width: "100%",
              padding: "0.5rem 0.75rem",
              borderRadius: 8,
              border: "1px solid #1e293b",
              background: "#020617",
              color: "#e5e7eb",
            }}
            type="text"
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            placeholder="UUID del usuario"
          />
        </label>

        <label style={{ fontSize: "0.85rem" }}>
          Duración del QR (segundos)
          <input
            style={{
              marginTop: "0.25rem",
              width: "100%",
              padding: "0.5rem 0.75rem",
              borderRadius: 8,
              border: "1px solid #1e293b",
              background: "#020617",
              color: "#e5e7eb",
            }}
            type="number"
            min={10}
            value={ttlSeconds}
            onChange={(e) => setTtlSeconds(Number(e.target.value))}
          />
        </label>

        <button
          onClick={handleGenerate}
          disabled={loading}
          style={{
            marginTop: "0.5rem",
            width: "100%",
            padding: "0.6rem 0.75rem",
            borderRadius: 999,
            border: "none",
            background: loading ? "#1e293b" : "#22c55e",
            color: "#020617",
            fontWeight: 600,
            cursor: loading ? "default" : "pointer",
          }}
        >
          {loading ? "Generando..." : "Generar QR"}
        </button>

        {error && (
          <div
            style={{
              marginTop: "0.5rem",
              padding: "0.5rem 0.75rem",
              borderRadius: 8,
              border: "1px solid #b91c1c",
              color: "#fecaca",
              background: "#450a0a",
              fontSize: "0.85rem",
            }}
          >
            {error}
          </div>
        )}
      </div>

      {qrData && (
        <div
          style={{
            marginTop: "1rem",
            padding: "1rem",
            borderRadius: 16,
            border: "1px solid #1e293b",
            background: "#020617",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: "0.75rem",
          }}
        >
          <QRCodeSVG value={qrData} size={220} />
          {expiresAt && (
            <div style={{ fontSize: "0.85rem", color: "#94a3b8" }}>
              QR válido hasta:{" "}
              <span style={{ color: "#e5e7eb" }}>{expiresAt}</span>
            </div>
          )}
          <div
            style={{
              fontSize: "0.75rem",
              color: "#64748b",
              wordBreak: "break-all",
              maxWidth: 320,
              textAlign: "center",
            }}
          >
            Contenido del QR:
            <br />
            <span style={{ color: "#e5e7eb" }}>{qrData}</span>
          </div>
        </div>
      )}
    </div>
  );
}