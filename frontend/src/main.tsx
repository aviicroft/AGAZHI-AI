import { createRoot } from "react-dom/client";
import { HashRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import App from "./App";
import "@xyflow/react/dist/style.css";
import "./style.css";
createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <QueryClientProvider
      client={
        new QueryClient({
          defaultOptions: { queries: { retry: false, refetchInterval: 8000 } },
        })
      }
    >
      <App />
    </QueryClientProvider>
  </HashRouter>,
);
