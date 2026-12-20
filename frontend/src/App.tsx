import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";

// Each page is its own chunk, so the first load only downloads what the login screen needs.
const LoginPage = lazy(() => import("./pages/LoginPage"));
const RegisterPage = lazy(() => import("./pages/RegisterPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const ScanPage = lazy(() => import("./pages/ScanPage"));
const MembersPage = lazy(() => import("./pages/MembersPage"));
const MemberDetailPage = lazy(() => import("./pages/MemberDetailPage"));
const MyAccountPage = lazy(() => import("./pages/MyAccountPage"));
const EventsPage = lazy(() => import("./pages/EventsPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));
const CardDesignPage = lazy(() => import("./pages/CardDesignPage"));
const ApplicationsPage = lazy(() => import("./pages/ApplicationsPage"));
const AuthorizePage = lazy(() => import("./pages/AuthorizePage"));
const SelfEnrollPage = lazy(() => import("./pages/SelfEnrollPage"));

export default function App() {
  return (
    <Suspense fallback={<p className="center">Loading…</p>}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/enroll/:token" element={<SelfEnrollPage />} />
        <Route path="/authorize" element={<AuthorizePage />} />
        <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
          <Route index element={<DashboardPage />} />
          <Route path="scan" element={<ScanPage />} />
          <Route path="members" element={<MembersPage />} />
          <Route path="members/:id" element={<MemberDetailPage />} />
          <Route path="me" element={<MyAccountPage />} />
          <Route path="events" element={<EventsPage />} />
          <Route path="card-design" element={<CardDesignPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="applications" element={<ApplicationsPage />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
