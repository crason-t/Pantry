import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.tsx";
import { EnvBadge, SandboxLabel } from "./components/EnvBadge.tsx";
import { AuthProvider } from "./context/AuthContext.tsx";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <SandboxLabel />
        <App />
        <EnvBadge />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
);
