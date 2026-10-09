import { useState } from "react";
import { Avatar, Button, Layout, Menu, Tooltip, Typography } from "antd";
import { AppstoreOutlined, BellOutlined, LaptopOutlined, LogoutOutlined, MenuFoldOutlined, MenuUnfoldOutlined, PlusOutlined, SwapOutlined } from "@ant-design/icons";
import type { ReactNode } from "react";
import type { CurrentUser } from "../../shared/api/api.types";

export type AppSection = "dashboard" | "borrowings" | "equipment";
const navItems = [
  { key: "dashboard", icon: <AppstoreOutlined />, label: "Tổng quan" },
  { key: "borrowings", icon: <SwapOutlined />, label: "Phiếu mượn" },
  { key: "equipment", icon: <LaptopOutlined />, label: "Thiết bị" },
];

type Props = { user: CurrentUser; section: AppSection; onNavigate: (section: AppSection) => void; onLogout: () => void; onCreate: () => void; children: ReactNode };

export default function MainLayout({ user, section, onNavigate, onLogout, onCreate, children }: Props) {
  const [collapsed, setCollapsed] = useState(false);
  const title = navItems.find((item) => item.key === section)?.label ?? "Tổng quan";
  return <Layout className="workspace">
    <Layout.Sider className="workspace-sider" width={252} collapsedWidth={76} collapsed={collapsed} theme="light">
      <div className="brand-row"><div className="brand-icon"><AppstoreOutlined /></div>{!collapsed && <div className="brand-name">Lab<span>Space</span><small>RESEARCH OPERATIONS</small></div>}</div>
      <div className="side-caption">WORKSPACE</div>
      <Menu mode="inline" selectedKeys={[section]} items={navItems} onClick={({ key }) => onNavigate(key as AppSection)} className="side-menu" />
      {!collapsed && <div className="sider-callout"><span className="callout-icon"><LaptopOutlined /></span><b>Thiết bị sẵn sàng</b><small>Gửi yêu cầu mượn chỉ trong vài bước.</small><Button type="primary" icon={<PlusOutlined />} onClick={onCreate}>Tạo phiếu mượn</Button></div>}
      <div className="sider-footer"><Avatar size={36} className="user-avatar">{user.full_name.slice(0, 1).toUpperCase()}</Avatar>{!collapsed && <div className="user-meta"><b>{user.full_name}</b><span>{user.is_staff ? "Quản lý Lab" : "Thành viên Lab"}</span></div>}<Tooltip title="Đăng xuất"><Button type="text" aria-label="Đăng xuất" icon={<LogoutOutlined />} onClick={onLogout} /></Tooltip></div>
    </Layout.Sider>
    <Layout className="workspace-main">
      <Layout.Header className="workspace-header"><div className="header-leading"><Button type="text" aria-label="Thu gọn menu" icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />} onClick={() => setCollapsed(!collapsed)} /><span className="header-divider" /><div><span className="header-eyebrow">LAB MANAGEMENT</span><b>{title}</b></div></div><div className="header-actions"><span className="header-date">{new Intl.DateTimeFormat("vi-VN", { weekday: "long", day: "2-digit", month: "long", year: "numeric" }).format(new Date())}</span><Button type="text" className="notification-button" icon={<BellOutlined />} aria-label="Thông báo" /><Avatar size={34} className="user-avatar">{user.full_name.slice(0, 1).toUpperCase()}</Avatar></div></Layout.Header>
      <Layout.Content className="workspace-content"><div className="content-inner">{children}<Typography.Text className="copyright">LABSPACE <span>·</span> Hệ thống quản lý phòng thí nghiệm</Typography.Text></div></Layout.Content>
    </Layout>
  </Layout>;
}
