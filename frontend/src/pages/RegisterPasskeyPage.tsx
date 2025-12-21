import { useState } from "react";
import {startRegistration} from "@simplewebauthn/browser";
import api from "../api/client";

interface User{
    id: string;
    email: string;
    fullname: string | null;
    role: string;
    is_active: boolean;
    created_at: string;
}

const RegisterPasskeyPage: React.FC= () => {
    const [email, setEmail] = useState('');
    const [fullName, setFullname] = useState('');
    const [status, setStatus] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);

    const handleRegister = async () => {
        setError(null);

        try {
            if (!email) {
                setError('Es un email valido');
                return;
            }

            setStatus('Iniciando registro...');
            const userResp = await api.post<User>('/users/', {
                email,
                full_name: fullName || null,
            });
            const user = userResp.data;

            setStatus('Obteniendo opciones de registro de passkey...');
            const optionsResp = await api.post('/auth/webauthn/register/options', {
                user_id: user.id,
            });
            const options = optionsResp.data;

            setStatus('Iniciando registro de passkey en el navegador...');

            const attResp = await startRegistration(options as any);

            setStatus('Completando registro de passkey en el servidor...');
            const verifyResp = await api.post('/auth/webauthn/register/verify', {
                user_id: user.id,
                credential: attResp,
            });

                if (verifyResp.data?.verified){
                    setStatus('Passkey registrada exitosamente!');
                } else {
                    setError('La verificación de la passkey falló.');
                }
            } catch (err: any) {
                console.error(err);
                if (err?.name=== 'NotAllowedError') {
                setError('Operación cancelada o no permitida por el navegador/dispositivo (el usuario canceló o el dispositivo no soporta WebAuthn).');
            } else {
                const serverError = err?.response?.data?.detail;
                setError(serverError ?? err?.message ?? 'Ocurrió un error desconocido.');
            }
            setStatus(null);
        }
    };

    return (
        <div style={{ maxWidth: 480, margin: '40px auto', fontFamily: 'system-ui' }}>
        <h1>Registro biométrico (passkey)</h1>
        <p style={{ fontSize: 14, color: '#555' }}>
            Se creará un usuario y luego registrarás una credencial biométrica usando tu dispositivo
            (Windows Hello, huella, PIN seguro, etc.).
        </p>

        <label style={{ display: 'block', marginTop: 16 }}>
            Email
            <input
            type="email"
            value={email}
            onChange={e => setEmail(e.target.value)}
            style={{ width: '100%', padding: 8, marginTop: 4 }}
            />
        </label>

        <label style={{ display: 'block', marginTop: 16 }}>
            Nombre completo (opcional)
            <input
            type="text"
            value={fullName}
            onChange={e => setFullname(e.target.value)}
            style={{ width: '100%', padding: 8, marginTop: 4 }}
            />
        </label>

        <button
            onClick={handleRegister}
            style={{
            marginTop: 24,
            padding: '10px 16px',
            borderRadius: 8,
            border: 'none',
            background: '#2563eb',
            color: 'white',
            fontWeight: 600,
            cursor: 'pointer',
            }}
        >
            Registrar usuario + credencial biométrica
        </button>

        {status && (
            <p style={{ marginTop: 16, fontSize: 14 }}>
            <strong>Estado:</strong> {status}
            </p>
        )}
        {error && (
            <p style={{ marginTop: 8, fontSize: 14, color: 'crimson' }}>
            <strong>Error:</strong> {error}
            </p>
        )}
        </div>
    );
    };

    export default RegisterPasskeyPage;