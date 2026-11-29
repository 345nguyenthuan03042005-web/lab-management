import { useState } from "react";
import { Avatar, Button, Layout, Menu, Tooltip, Typography } from "antd";
import { AppstoreOutlined, CalendarOutlined, ExperimentOutlined, LaptopOutlined, LogoutOutlined, MenuFoldOutlined, MenuUnfoldOutlined, PlusOutlined, SafetyCertificateOutlined, SwapOutlined, TeamOutlined } from "@ant-design/icons";
import type { ReactNode } from "react";
import type { CurrentUser } from "../../shared/api/api.types";

export type AppSection = "dashboard" | "borrowings" | "equipment" | "maintenance" | "lab-bookings" | "accounts";
const navItems = [
  { key: "dashboard", permission: ["dashboard.view_own", "dashboard.view_all"], icon: <AppstoreOutlined />, label: "Tổng quan" },
  { key: "borrowings", permission: ["borrowings.view_own", "borrowings.view_all"], icon: <SwapOutlined />, label: "Phiếu mượn" },
  { key: "equipment", permission: ["equipment.view"], icon: <LaptopOutlined />, label: "Thiết bị" },
  { key: "maintenance", permission: ["maintenance.view"], icon: <SafetyCertificateOutlined />, label: "Bảo trì & hiệu chuẩn", compactLabel: "Bảo trì" },
  { key: "lab-bookings", permission: ["lab_bookings.view_own", "lab_bookings.view_all"], icon: <CalendarOutlined />, label: "Lịch phòng Lab", compactLabel: "Lịch Lab" },
  { key: "accounts", permission: ["identity.users.view"], icon: <TeamOutlined />, label: "Quản lý tài khoản", compactLabel: "Tài khoản" },
];
type Props = { user: CurrentUser; section: AppSection; onNavigate: (section: AppSection) => void; onLogout: () => void; onCreate: () => void; onProfile: () => void; children: ReactNode };

export default function MainLayout({ user, section, onNavigate, onLogout, onCreate, onProfile, children }: Props) {
  const [collapsed, setCollapsed] = useState(false);
  const visibleItems = navItems.filter((item) => item.permission.some((code) => user.permissions.includes(code)));
  const title = navItems.find((item) => item.key === section)?.label ?? "Tổng quan";
  const initials = user.full_name.trim().charAt(0).toUpperCase() || user.username.charAt(0).toUpperCase();
  return <Layout className={`workspace workspace--${section}`}>
    <a className="skip-link" href="#main-content">Đi đến nội dung chính</a>
    <Layout.Sider className="workspace-sider" width={252} collapsedWidth={76} collapsed={collapsed} theme="light">
      <div className="brand-row"><div className="brand-icon"><ExperimentOutlined /></div>{!collapsed && <div className="brand-name">Lab<span>Space</span><small>RESEARCH OPERATIONS</small></div>}</div>
      <div className="side-caption">KHÔNG GIAN LÀM VIỆC</div>
      <Menu mode="inline" selectedKeys={[section]} items={visibleItems} onClick={({ key }) => onNavigate(key as AppSection)} className="side-menu" />
      {!collapsed && section !== "borrowings" && user.permissions.includes("borrowings.create") && <div className="sider-callout"><span className="callout-icon"><LaptopOutlined /></span><b>Cần thiết bị cho nghiên cứu?</b><small>Gửi yêu cầu mượn và theo dõi trạng thái ngay tại đây.</small><Button type="primary" icon={<PlusOutlined />} onClick={onCreate}>Tạo yêu cầu mượn</Button></div>}
      <div className="sider-footer"><Button type="text" className="profile-trigger" aria-label="Thông tin tài khoản" onClick={onProfile}><Avatar size={36} className="user-avatar">{initials}</Avatar>{!collapsed && <div className="user-meta"><b>{user.full_name || user.username}</b><span>{user.permissions.includes("borrowings.approve") ? "Quản lý phòng Lab" : "Thành viên phòng Lab"}</span></div>}</Button><Tooltip title="Đăng xuất"><Button type="text" aria-label="Đăng xuất" icon={<LogoutOutlined />} onClick={onLogout} /></Tooltip></div>
    </Layout.Sider>
    <nav className="workspace-bottom-nav" aria-label="Không gian làm việc">
      {visibleItems.map(({ key, icon, label, compactLabel }) => (
        <button key={key} type="button" aria-label={label} aria-current={key === section ? "page" : undefined} onClick={() => onNavigate(key as AppSection)}>
          {icon}
          <span>{compactLabel ?? label}</span>
        </button>
      ))}
    </nav>
    <Layout className="workspace-main">
      <Layout.Header className="workspace-header"><div className="header-leading"><Button type="text" aria-label={collapsed ? "Mở rộng menu" : "Thu gọn menu"} icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />} onClick={() => setCollapsed(!collapsed)} /><span className="header-divider" /><div><span className="header-eyebrow">LABSPACE / PHÒNG THÍ NGHIỆM</span><b>{title}</b></div></div><div className="header-actions"><span className="header-date">{new Intl.DateTimeFormat("vi-VN", { weekday: "long", day: "2-digit", month: "long", year: "numeric" }).format(new Date())}</span><Tooltip title="Thông tin tài khoản"><Button type="text" className="header-profile-button" aria-label="Thông tin tài khoản" onClick={onProfile}><Avatar size={35} className="user-avatar">{initials}</Avatar></Button></Tooltip></div></Layout.Header>
      <Layout.Content className="workspace-content"><div className="content-inner" id="main-content" tabIndex={-1}>{children}<Typography.Text className="copyright">LABSPACE <span>·</span> Hệ thống quản lý phòng Lab & thiết bị nghiên cứu</Typography.Text></div></Layout.Content>
    </Layout>
  </Layout>;
}
