import type { PropsWithChildren } from "react";
import { Navigate } from "react-router-dom";

type Props = PropsWithChildren<{ allowed: boolean; fallback?: string }>;

export default function PermissionGuard({ allowed, fallback = "/", children }: Props) {
  return allowed ? children : <Navigate to={fallback} replace />;
}
