import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { DatePicker, Form, Input, Modal, Select, message } from "antd";
import dayjs, { type Dayjs } from "dayjs";
import { useLocation, useNavigate } from "react-router-dom";
import MainLayout, { type AppSection } from "./app/layouts/MainLayout";
import ProfileDialog from "./features/auth/ProfileDialog";
import { httpClient } from "./shared/api/httpClient";
import { getApiErrorMessage } from "./shared/api/apiError";
import type { ApiPage, CurrentUser, Equipment } from "./shared/api/api.types";

type CreateValues = { equipment_ids: number[]; borrow_date: Dayjs; due_date: Dayjs; purpose: string; notes?: string };
const LoginDialog = lazy(() => import("./features/auth/LoginDialog"));
const DashboardPage = lazy(() => import("./features/dashboard/DashboardPage"));
const BorrowingsPage = lazy(() => import("./features/borrowings/BorrowingsPage"));
const EquipmentPage = lazy(() => import("./features/equipment/EquipmentPage"));
const MaintenancePage = lazy(() => import("./features/equipment/MaintenancePage"));
const LabBookingsPage = lazy(() => import("./features/laboratories/LabBookingsPage"));
const AccountsPage = lazy(() => import("./features/identity/AccountsPage"));

const sections: Partial<Record<string, AppSection>> = {
  "/borrowings": "borrowings",
  "/equipment": "equipment",
  "/maintenance": "maintenance",
  "/lab-bookings": "lab-bookings",
  "/accounts": "accounts",
};

export default function App() {
  const [authenticated, setAuthenticated] = useState(() => Boolean(localStorage.getItem("lab_access_token")));
  const [createOpen, setCreateOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const section = sections[location.pathname] ?? "dashboard";
  const [form] = Form.useForm<CreateValues>();
  const queryClient = useQueryClient();
  const [messageApi, contextHolder] = message.useMessage();
  const user = useQuery({ queryKey: ["current-user"], enabled: authenticated, retry: false, queryFn: async () => (await httpClient.get<CurrentUser>("/auth/me/")).data });
  const equipment = useQuery({ queryKey: ["equipment", "available"], enabled: authenticated && createOpen, queryFn: async () => (await httpClient.get<ApiPage<Equipment>>("/equipment/?status=AVAILABLE&page_size=100")).data });
  const createBorrowing = useMutation({ mutationFn: (values: CreateValues) => { const { equipment_ids, ...fields } = values; return httpClient.post("/borrowings/", { ...fields, items: equipment_ids.map((equipment_id) => ({ equipment_id })), borrow_date: values.borrow_date.format("YYYY-MM-DD"), due_date: values.due_date.format("YYYY-MM-DD") }); }, onSuccess: () => { setCreateOpen(false); form.resetFields(); void queryClient.invalidateQueries({ queryKey: ["borrowings"] }); void queryClient.invalidateQueries({ queryKey: ["dashboard"] }); void queryClient.invalidateQueries({ queryKey: ["equipment"] }); messageApi.success("Yêu cầu mượn đã được gửi."); }, onError: (error) => messageApi.error(getApiErrorMessage(error, "Không thể gửi yêu cầu mượn.")) });
  const logout = useCallback(() => { localStorage.removeItem("lab_access_token"); localStorage.removeItem("lab_refresh_token"); queryClient.clear(); setAuthenticated(false); }, [queryClient]);
  useEffect(() => { if (user.isError) logout(); }, [user.isError, logout]);

  if (!authenticated) return <><Suspense fallback={<div className="session-loading">Đang tải...</div>}><LoginDialog open onSuccess={() => { setAuthenticated(true); const target = (location.state as { from?: string } | null)?.from; if (target) navigate(target, { replace: true }); void queryClient.invalidateQueries({ queryKey: ["current-user"] }); }}/></Suspense>{contextHolder}</>;
  if (user.isError) return <Suspense fallback={<div className="session-loading">Đang tải...</div>}><LoginDialog open onSuccess={() => setAuthenticated(true)}/></Suspense>;
  if (!user.data) return <div className="session-loading"><div className="session-spinner"/><span>Đang kết nối không gian Lab...</span></div>;
  const can = (code: string) => user.data.permissions.includes(code);
  const canCreateBorrowing = can("borrowings.create");
  const canViewSection: Record<AppSection, boolean> = {
    dashboard: can("dashboard.view_own") || can("dashboard.view_all"),
    borrowings: can("borrowings.view_own") || can("borrowings.view_all"),
    equipment: can("equipment.view"),
    maintenance: can("maintenance.view"),
    "lab-bookings": can("lab_bookings.view_own") || can("lab_bookings.view_all"),
    accounts: can("identity.users.view"),
  };
  const visibleSection = canViewSection[section] ? section : "dashboard";

  return <>
    {contextHolder}
    <MainLayout user={user.data} section={visibleSection} onNavigate={(next) => navigate(next === "dashboard" ? "/" : `/${next}`)} onLogout={logout} onCreate={() => setCreateOpen(true)} onProfile={() => setProfileOpen(true)}>
      <Suspense fallback={<div className="session-loading">Đang tải...</div>}>
        {visibleSection === "dashboard" && <DashboardPage user={user.data} onViewAll={() => navigate("/borrowings")} onCreate={() => setCreateOpen(true)}/>}
        {visibleSection === "borrowings" && <BorrowingsPage user={user.data} onCreate={() => setCreateOpen(true)}/>}
        {visibleSection === "equipment" && <EquipmentPage permissions={user.data.permissions}/>}
        {visibleSection === "maintenance" && <MaintenancePage permissions={user.data.permissions}/>}
        {visibleSection === "lab-bookings" && <LabBookingsPage permissions={user.data.permissions}/>}
        {visibleSection === "accounts" && <AccountsPage user={user.data}/>}
      </Suspense>
    </MainLayout>
    {profileOpen && <ProfileDialog user={user.data} onClose={() => setProfileOpen(false)} />}
    {canCreateBorrowing && <Modal
      title={<div className="modal-title"><span className="modal-title-icon" aria-hidden="true">＋</span><span>Tạo yêu cầu mượn</span></div>}
      open={createOpen} onCancel={() => { setCreateOpen(false); form.resetFields(); }}
      okText="Gửi yêu cầu" cancelText="Đóng" confirmLoading={createBorrowing.isPending}
      okButtonProps={{ htmlType: "submit", form: "create-borrowing-request" }}
      destroyOnClose width={620} className="request-modal" wrapClassName="borrowing-dialog-wrap"
    >
      <Form id="create-borrowing-request" form={form} layout="vertical" size="large" requiredMark={false} initialValues={{ borrow_date: dayjs(), due_date: dayjs().add(1, "day") }} onFinish={(values) => createBorrowing.mutate(values)}>
        <Form.Item name="equipment_ids" label="Thiết bị cần mượn" rules={[{ required: true, type: "array", min: 1, message: "Chọn ít nhất một thiết bị" }]}><Select mode="multiple" maxCount={50} showSearch optionFilterProp="label" options={equipment.data?.results.map((item) => ({ value: item.id, label: `${item.code} · ${item.name} — ${item.lab_name}` })) ?? []} loading={equipment.isLoading} placeholder="Chọn một hoặc nhiều thiết bị sẵn sàng" notFoundContent={equipment.isLoading ? "Đang tải thiết bị..." : "Không có thiết bị sẵn sàng"}/></Form.Item>
        <div className="form-two-columns"><Form.Item name="borrow_date" label="Ngày mượn" rules={[{ required: true, message: "Chọn ngày mượn" }]}><DatePicker format="DD/MM/YYYY" className="date-input" disabledDate={(date) => date.isBefore(dayjs().startOf("day"))}/></Form.Item><Form.Item name="due_date" label="Ngày trả dự kiến" dependencies={["borrow_date"]} rules={[{ required: true, message: "Chọn hạn trả" }]}><DatePicker format="DD/MM/YYYY" className="date-input" disabledDate={(date) => date.isBefore(form.getFieldValue("borrow_date")?.startOf("day") ?? dayjs().startOf("day"))}/></Form.Item></div>
        <Form.Item name="purpose" label="Mục đích sử dụng" rules={[{ required: true, whitespace: true, message: "Nhập mục đích sử dụng" }]}><Input.TextArea rows={3} maxLength={255} showCount placeholder="Ví dụ: thực hành môn học, nghiên cứu..."/></Form.Item>
        <Form.Item name="notes" label="Ghi chú thêm"><Input maxLength={255} placeholder="Không bắt buộc"/></Form.Item>
      </Form>
    </Modal>}
  </>;
}
