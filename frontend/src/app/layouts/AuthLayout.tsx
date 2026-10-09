import type { PropsWithChildren } from "react";
import { AppstoreOutlined } from "@ant-design/icons";

export default function AuthLayout({ children }: PropsWithChildren) {
  return <main className="auth-layout"><div className="auth-layout-brand"><span className="brand-icon"><AppstoreOutlined /></span><b>Lab<span>Space</span></b></div><section className="auth-layout-content">{children}</section><small className="auth-layout-footer">LABSPACE · RESEARCH OPERATIONS</small></main>;
}
