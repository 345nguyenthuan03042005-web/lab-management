import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import App from "../../App";
import ErrorLayout from "../layouts/ErrorLayout";
import AuthGuard from "./guards/AuthGuard";
const ResetPasswordPage = lazy(() => import("../../features/auth/ResetPasswordPage"));

export default function AppRoutes() {
  return <Routes>
    <Route path="/" element={<App />} />
    <Route path="/reset-password" element={<Suspense fallback={<div className="session-loading">Đang tải...</div>}><ResetPasswordPage /></Suspense>} />
    <Route path="/borrowings" element={<AuthGuard><App /></AuthGuard>} />
    <Route path="/equipment" element={<AuthGuard><App /></AuthGuard>} />
    <Route path="/maintenance" element={<AuthGuard><App /></AuthGuard>} />
    <Route path="/lab-bookings" element={<AuthGuard><App /></AuthGuard>} />
    <Route path="/accounts" element={<AuthGuard><App /></AuthGuard>} />
    <Route path="*" element={<ErrorLayout />} />
  </Routes>;
}
