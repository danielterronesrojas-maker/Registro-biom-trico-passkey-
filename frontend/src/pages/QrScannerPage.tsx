import {useState} from 'react';
import axios from 'axios';
import {Scanner, type IDetectedBarcode} from '@yudiel/react-qr-scanner';

const api = axios.create({
    baseURL: "http://localhost:8000",
});

type ScanStatus = "idle" | "validating" | "success" | "expired" | "used" | "error";

interface ValitatedUser{
    id: string;
    email: string;
    full_name: string | null;
}

export function QrScannerPage(){
    const [lastValue, setLastvalue] = useState<string | null>(null);
    const [status, setStatus] = useState<ScanStatus>("idle");
    const [message, setMessage] = useState<string | null>(null);
    const [user, setUser] = useState<ValitatedUser | null>(null);

    const handleScan = async (codes:IDetectedBarcode[]) => {
        if(!codes.length) return;

        const raw = codes[0].rawValue;
        if(!raw) return;

        if(raw === lastValue && status === "success") return;
        setLastvalue(raw);

        let token = raw;
        try{
            if (raw.startsWith("http")){
                const url = new URL(raw);
                const parts = url.pathname.split("/");
                token = parts[parts.length -1];
            }
        } catch{
            token = raw;
        }

        setStatus("validating");
        setMessage("Validando QR");
        setUser(null);

        try{
            const resp = await api.get(`/qr/validate/${token}`);
            const data = resp.data;

            setStatus("success");
            setUser(data.user);
            setMessage(
                `Acceso concedido para ${
                    data.user.full_name || data.user.email
                }`
            ); 
        } catch(err:any){
            console.error(err);
            const detail: string = err?.response?.data?.detail ?? "Error al validad QR";

            setMessage(detail);

            if (detail.toLowerCase().includes("expirado")){
                setStatus("expired");
            } else if (detail.toLowerCase().includes("utilizado")){
                setStatus("used");
            } else {
                setStatus("error");
            }
        }
    }; 

    const handleError = (error: unknown) => {
    console.error("Scanner error:", error);
    setStatus("error");
    setMessage(
      error instanceof Error ? error.message : "Error al acceder a la cámara"
    );
  };

  const getStatusColor = () => {
    switch (status) {
      case "success":
        return "#16a34a"; // verde
      case "expired":
      case "used":
        return "#f59e0b"; // ámbar
      case "error":
        return "#ef4444"; // rojo
      default:
        return "#64748b"; // gris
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
        Lector de QR - Puesto de control
      </h1>
      <p style={{ fontSize: "0.9rem", color: "#94a3b8", textAlign: "center" }}>
        Apunta la cámara al código QR generado después del login biométrico.
        Este lector llamará a <code>/qr/validate/&lt;token&gt;</code> y
        mostrará si el acceso es válido.
      </p>

      <div
        style={{
          width: "100%",
          maxWidth: 380,
          borderRadius: 16,
          overflow: "hidden",
          border: "1px solid #1e293b",
          background: "#000",
        }}
      >
        <Scanner
          onScan={handleScan}
          onError={handleError}
        />
      </div>

      {message && (
        <div
          style={{
            marginTop: "0.5rem",
            padding: "0.75rem 1rem",
            borderRadius: 999,
            border: `1px solid ${getStatusColor()}`,
            color: getStatusColor(),
            fontSize: "0.9rem",
            textAlign: "center",
            maxWidth: 420,
          }}
        >
          {message}
        </div>
      )}

      {user && (
        <div
          style={{
            marginTop: "0.5rem",
            padding: "0.75rem 1rem",
            borderRadius: 12,
            border: "1px solid #1e293b",
            background: "#020617",
            fontSize: "0.9rem",
            maxWidth: 420,
          }}
        >
          <div>
            <strong>ID:</strong> {user.id}
          </div>
          <div>
            <strong>Email:</strong> {user.email}
          </div>
          {user.full_name && (
            <div>
              <strong>Nombre:</strong> {user.full_name}
            </div>
          )}
        </div>
      )}
    </div>
  );
}