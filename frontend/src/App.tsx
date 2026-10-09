import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button, DatePicker, Form, Input, Modal, Select, message } from "antd";
import dayjs, { type Dayjs } from "dayjs";
import { useLocation, useNavigate } from "react-router-dom";
import MainLayout, { type AppSection } from "./app/layouts/MainLayout";
import LoginDialog from "./features/auth/LoginDialog";
import DashboardPage from "./features/dashboard/DashboardPage";
import BorrowingsPage from "./features/borrowings/BorrowingsPage";
import EquipmentPage from "./features/equipment/EquipmentPage";
import { httpClient } from "./shared/api/httpClient";
import { getApiErrorMessage } from "./shared/api/apiError";
import type { ApiPage, CurrentUser, Equipment } from "./shared/api/api.types";

type CreateValues = { equipment_id: number; borrow_date: Dayjs; due_date: Dayjs; purpose: string; notes?: string };

export default function App() {
  const [authenticated, setAuthenticated] = useState(() => Boolean(localStorage.getItem("lab_access_token")));
  const [createOpen, setCreateOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const section: AppSection = location.pathname === "/borrowings" ? "borrowings" : location.pathname === "/equipment" ? "equipment" : "dashboard";
  const [form] = Form.useForm<CreateValues>();
  const queryClient = useQueryClient();
  const [messageApi, contextHolder] = message.useMessage();
  const user = useQuery({ queryKey: ["current-user"], enabled: authenticated, retry: false, queryFn: async () => (await httpClient.get<CurrentUser>("/auth/me/")).data });
  const equipment = useQuery({ queryKey: ["equipment", "available"], enabled: authenticated && createOpen, queryFn: async () => (await httpClient.get<ApiPage<Equipment>>("/equipment/?status=AVAILABLE&page_size=100")).data });
  const createBorrowing = useMutation({ mutationFn: (values: CreateValues) => httpClient.post("/borrowings/", { ...values, borrow_date: values.borrow_date.format("YYYY-MM-DD"), due_date: values.due_date.format("YYYY-MM-DD") }), onSuccess: () => { setCreateOpen(false); form.resetFields(); void queryClient.invalidateQueries({ queryKey: ["borrowings"] }); void queryClient.invalidateQueries({ queryKey: ["dashboard"] }); void queryClient.invalidateQueries({ queryKey: ["equipment"] }); messageApi.success("Yêu cầu mượn đã được gửi."); }, onError: (error) => messageApi.error(getApiErrorMessage(error, "Không thể gửi yêu cầu mượn.")) });
  const logout = () => { localStorage.removeItem("lab_access_token"); localStorage.removeItem("lab_refresh_token"); queryClient.clear(); setAuthenticated(false); };
  useEffect(() => { if (user.isError) logout(); }, [user.isError]);

  if (!authenticated) return <><LoginDialog open onSuccess={() => { setAuthenticated(true); const target = (location.state as { from?: string } | null)?.from; if (target) navigate(target, { replace: true }); void queryClient.invalidateQueries({ queryKey: ["current-user"] }); }}/>{contextHolder}</>;
  if (user.isError) return <LoginDialog open onSuccess={() => setAuthenticated(true)}/>;
  if (!user.data) return <div className="session-loading"><div className="session-spinner"/><span>Đang kết nối không gian Lab...</span></div>;

  return <>
    {contextHolder}
    <MainLayout user={user.data} section={section} onNavigate={(next) => navigate(next === "dashboard" ? "/" : `/${next}`)} onLogout={logout} onCreate={() => setCreateOpen(true)}>
      {section === "dashboard" && <DashboardPage onViewAll={() => navigate("/borrowings")}/>}
      {section === "borrowings" && <BorrowingsPage user={user.data}/>}
      {section === "equipment" && <EquipmentPage/>}
    </MainLayout>
    <Modal title={<div className="modal-title"><span className="modal-title-icon">＋</span><span>Tạo yêu cầu mượn<small>Điền thông tin để gửi phiếu cho quản lý Lab.</small></span></div>} open={createOpen} onCancel={() => { setCreateOpen(false); form.resetFields(); }} footer={null} destroyOnClose className="request-modal">
      <Form form={form} layout="vertical" requiredMark={false} initialValues={{ borrow_date: dayjs(), due_date: dayjs().add(1, "day") }} onFinish={(values) => createBorrowing.mutate(values)}>
        <Form.Item name="equipment_id" label="Thiết bị cần mượn" rules={[{ required: true, message: "Chọn thiết bị cần mượn" }]}><Select showSearch optionFilterProp="label" options={equipment.data?.results.map((item) => ({ value: item.id, label: `${item.code} · ${item.name} — ${item.lab_name}` })) ?? []} loading={equipment.isLoading} placeholder="Chọn thiết bị sẵn sàng" notFoundContent={equipment.isLoading ? "Đang tải thiết bị..." : "Không có thiết bị sẵn sàng"}/></Form.Item>
        <div className="form-two-columns"><Form.Item name="borrow_date" label="Ngày mượn" rules={[{ required: true, message: "Chọn ngày mượn" }]}><DatePicker format="DD/MM/YYYY" className="date-input" disabledDate={(date) => date.isBefore(dayjs().startOf("day"))}/></Form.Item><Form.Item name="due_date" label="Ngày trả dự kiến" dependencies={["borrow_date"]} rules={[{ required: true, message: "Chọn hạn trả" }]}><DatePicker format="DD/MM/YYYY" className="date-input" disabledDate={(date) => date.isBefore(form.getFieldValue("borrow_date")?.startOf("day") ?? dayjs().startOf("day"))}/></Form.Item></div>
        <Form.Item name="purpose" label="Mục đích sử dụng" rules={[{ required: true, whitespace: true, message: "Nhập mục đích sử dụng" }]}><Input.TextArea rows={3} maxLength={255} showCount placeholder="Ví dụ: thực hành môn học, nghiên cứu..."/></Form.Item>
        <Form.Item name="notes" label="Ghi chú thêm"><Input maxLength={255} placeholder="Không bắt buộc"/></Form.Item>
        <div className="modal-actions"><Button onClick={() => setCreateOpen(false)}>Đóng</Button><Button type="primary" htmlType="submit" loading={createBorrowing.isPending}>Gửi yêu cầu</Button></div>
      </Form>
    </Modal>
  </>;
}
