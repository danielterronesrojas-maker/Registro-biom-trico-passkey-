import {useState} from 'react';
import {startAuthentication} from '@simplewebauthn/browser';
import api from '../api/client';

interface AuthenticatedUser{
    id:string;
    email: string;
    full_name: string | null;
}

const LoginPasskeyPage: React.FC = () => {
    const [email, setEmail] = useState('');
    const [status, setStatus] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [user, setUser] = useState<AuthenticatedUser | null>(null);

    const handleLogin = async () => {
        setError(null);
        setUser(null);

        if (!email){
            setError('Ingresa tu email');
            return;
        }
        
        try{
            setStatus('Obteniendo opciones de autenticacion');
            const optionsResp = await api.post('/auth/webauthn/login/options', {
                email,
            });
            const options = optionsResp.data;
            
            setStatus('Iniciando autenticacion biometrica');
            const assertion = await startAuthentication({
                optionsJSON: options,
            });

            setStatus('Verificando respuesta en el backend');
            const verifyResp = await api.post('/auth/webauthn/login/verify', {
                email,
                credential: assertion, 
            });

            if (verifyResp.data?.authenticated){
                setStatus('La verificacion fue exitosa');
                setUser(verifyResp.data.user);
            } else {
                setStatus(null);
                setError('La verificacion tuvo un error.');
            }
        } catch(err:any){
            console.error(err);
            if (err?.name === 'NotAllowedError'){
                setError('Operacion cancelada o no permitida por el navegador o dispositivo');
            } else {
                setError(err?.response?.data?.detail ?? err?.message ?? 'Error inesperado');
            }
            setStatus(null);
        }
    };

    return (
    <div style={{ maxWidth: 480, margin: '40px auto 80px', fontFamily: 'system-ui' }}>
      <h2>Login biométrico (passkey)</h2>
      <p style={{ fontSize: 14, color: '#555' }}>
        Ingresa tu email y autentícate usando la passkey registrada en tu dispositivo.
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

      <button
        onClick={handleLogin}
        style={{
          marginTop: 24,
          padding: '10px 16px',
          borderRadius: 8,
          border: 'none',
          background: '#16a34a',
          color: 'white',
          fontWeight: 600,
          cursor: 'pointer',
        }}
      >
        Iniciar sesión con passkey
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

      {user && (
        <div
          style={{
            marginTop: 24,
            padding: 12,
            borderRadius: 8,
            border: '1px solid #e5e7eb',
            background: '#f9fafb',
            fontSize: 14,
          }}
        >
          <strong>Usuario autenticado:</strong>
          <div>ID: {user.id}</div>
          <div>Email: {user.email}</div>
          <div>Nombre: {user.full_name ?? '(sin nombre)'}</div>
        </div>
      )}
    </div>
  );
};

export default LoginPasskeyPage;