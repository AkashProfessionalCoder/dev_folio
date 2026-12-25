import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "./styles/app.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false, staleTime: 30_000 } },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);

// The live preview (Sandpack and its editor) is the app's biggest chunk. Fetch it while the browser is idle,
// so template pages and the editor don't wait for it on first open.
const warmPreview = () => void import("./components/Preview");
if ("requestIdleCallback" in window) window.requestIdleCallback(warmPreview, { timeout: 4000 });
else setTimeout(warmPreview, 2000);
