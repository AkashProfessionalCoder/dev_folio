import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import { Layout, RequireAuth } from "./components/Layout";
import { Spinner } from "./components/ui";
import Landing from "./pages/Landing";

// Pages load on demand; the editor and preview runtime are the heaviest.
const Login = lazy(() => import("./pages/Auth").then((m) => ({ default: m.Login })));
const Register = lazy(() => import("./pages/Auth").then((m) => ({ default: m.Register })));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Moderation = lazy(() => import("./pages/Moderation"));
const Templates = lazy(() => import("./pages/Templates"));
const TemplateDetail = lazy(() => import("./pages/TemplateDetail"));
const TemplateComposer = lazy(() => import("./pages/TemplateComposer"));
const Components = lazy(() => import("./pages/Components"));
const ComponentDetail = lazy(() => import("./pages/ComponentDetail"));
const ComponentEditor = lazy(() => import("./pages/ComponentEditor"));
const Leaderboard = lazy(() => import("./pages/Leaderboard"));
const Editor = lazy(() => import("./pages/editor/Editor"));
const NotFound = lazy(() => import("./pages/NotFound"));

export default function App() {
  return (
    <Suspense fallback={<Spinner />}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Landing />} />
          <Route path="login" element={<Login />} />
          <Route path="register" element={<Register />} />
          <Route path="templates" element={<Templates />} />
          <Route path="templates/new" element={<RequireAuth><TemplateComposer /></RequireAuth>} />
          <Route path="templates/:slug" element={<TemplateDetail />} />
          <Route path="templates/:slug/new-version" element={<RequireAuth><TemplateComposer /></RequireAuth>} />
          <Route path="components" element={<Components />} />
          <Route path="components/new" element={<RequireAuth><ComponentEditor /></RequireAuth>} />
          <Route path="components/:slug" element={<ComponentDetail />} />
          <Route path="components/:slug/new-version" element={<RequireAuth><ComponentEditor /></RequireAuth>} />
          <Route path="leaderboard" element={<Leaderboard />} />
          <Route path="dashboard" element={<RequireAuth><Dashboard /></RequireAuth>} />
          <Route path="moderation" element={<RequireAuth><Moderation /></RequireAuth>} />
          <Route path="*" element={<NotFound />} />
        </Route>
        <Route element={<Layout bare />}>
          <Route path="portfolios/:id" element={<RequireAuth><Editor /></RequireAuth>} />
        </Route>
      </Routes>
    </Suspense>
  );
}
