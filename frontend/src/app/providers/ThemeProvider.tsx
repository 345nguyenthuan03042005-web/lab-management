import { ConfigProvider, theme } from "antd";
import type { PropsWithChildren } from "react";

export default function ThemeProvider({ children }: PropsWithChildren) {
  return <ConfigProvider theme={{ algorithm: theme.defaultAlgorithm, token: { colorPrimary: "#168477", borderRadius: 9, fontFamily: "'DM Sans', sans-serif", colorText: "#344541", colorBgLayout: "#f5f7f6" } }}>{children}</ConfigProvider>;
}
