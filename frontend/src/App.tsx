import {BrowserRouter, Routes, Route, Link} from "react-router-dom"
import RegisterPasskeyPage from "./pages/RegisterPasskeyPage";
import LoginPasskeyPage from "./pages/LoginPasskeyPage";
import {QrScannerPage} from "./pages/QrScannerPage";
import {GenerateQrPage} from "./pages/GenerateQrPage";

function HomePage() {
  return (
    <div style={{padding: "1.5rem"}}>
      <h1>Biometric QR Auth</h1>

      <nav style={{marginBottom: "1.5rem", display: "flex", gap: "1rem"}}>
        <Link to="/">Inicio (Registro + Login)</Link>
        <Link to="/generate-qr">Generar QR</Link>
        <Link to="/qr-scanner">Lector QR</Link>
      </nav>
      

      <RegisterPasskeyPage/>
      <hr style={{margin: "40px 0"}}/>
      <LoginPasskeyPage/>
    </div>
  );
}

function App() {
  return(
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage/>}/>

        <Route path="/register-passkey" element={<RegisterPasskeyPage/>}/>
        <Route path="/login-passkey" element={<LoginPasskeyPage/>}/>
        
        <Route path="/generate-qr" element={<GenerateQrPage/>}/>
        <Route path="/qr-scanner" element={<QrScannerPage/>}/>
      </Routes>
    </BrowserRouter>
  );
}

export default App;