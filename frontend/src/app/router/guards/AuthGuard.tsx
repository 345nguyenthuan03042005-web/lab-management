import type { PropsWithChildren } from "react";
import { Navigate, useLocation } from "react-router-dom";

export default function AuthGuard({ children }: PropsWithChildren) {
  const location = useLocation();
  const isAuthenticated = Boolean(localStorage.getItem("lab_access_token"));
  if (!isAuthenticated) return <Navigate to="/" replace state={{ from: location.pathname }} />;
  return children;
}
