import { ConfigProvider, theme } from "antd";
import viVN from "antd/locale/vi_VN";
import dayjs from "dayjs";
import "dayjs/locale/vi";
import type { PropsWithChildren } from "react";

dayjs.locale("vi");

export default function ThemeProvider({ children }: PropsWithChildren) {
  return <ConfigProvider locale={viVN} theme={{
    algorithm: theme.defaultAlgorithm,
    token: {
      colorPrimary: "#168477",
      borderRadius: 9,
      fontFamily: "var(--lab-font)",
      fontFamilyCode: "var(--lab-font)",
      fontSize: 16,
      colorText: "#344541",
      colorBgLayout: "#f5f7f6",
    },
  }}>{children}</ConfigProvider>;
}
