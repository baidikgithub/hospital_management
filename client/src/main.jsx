import { MantineProvider, createTheme } from "@mantine/core";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./app/App.jsx";
import { AuthProvider } from "./app/auth.jsx";
import "./styles/index.css";

const BLUE = ["#e8f1fc", "#cfe0f6", "#a3c2ec", "#74a2e1", "#4d86d6", "#3273cc", "#1d5fbf", "#174c99", "#123d7b", "#0c2c5b"];
const theme = createTheme({
  colors: { blue: BLUE },
  primaryColor: "blue",
  fontFamily: '"Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
});

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <MantineProvider theme={theme} forceColorScheme="light">
      <BrowserRouter>
        <AuthProvider>
          <App />
        </AuthProvider>
      </BrowserRouter>
    </MantineProvider>
  </StrictMode>,
);
