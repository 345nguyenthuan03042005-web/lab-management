import { useState } from "react";
import { Button, Form, Input, Modal, Typography, message } from "antd";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { getApiErrorMessage } from "../../shared/api/apiError";
import type { CurrentUser } from "../../shared/api/api.types";
import { httpClient } from "../../shared/api/httpClient";

type EmailChangeValues = { email: string; password: string };

export default function ProfileDialog({ user, onClose }: { user: CurrentUser; onClose: () => void }) {
  const [editingEmail, setEditingEmail] = useState(false);
  const [pendingEmail, setPendingEmail] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [feedback, contextHolder] = message.useMessage();
  const queryClient = useQueryClient();
  const canUpdate = user.permissions.includes("profile.update_own");

  const saveName = useMutation({
    mutationFn: async (values: { full_name: string }) =>
      (await httpClient.patch<CurrentUser>("/auth/me/", values)).data,
    onSuccess: (data) => {
      queryClient.setQueryData(["current-user"], data);
      onClose();
    },
    onError: (error) => feedback.error(getApiErrorMessage(error, "Không thể cập nhật họ và tên.")),
  });
  const sendCode = useMutation({
    mutationFn: (values: EmailChangeValues) => httpClient.post("/auth/me/email/", values),
    onSuccess: (_, values) => {
      const email = values.email.trim().toLowerCase();
      setNewEmail(email);
      setPendingEmail(email);
    },
    onError: (error) => feedback.error(getApiErrorMessage(error, "Không thể gửi mã xác nhận.")),
  });
  const confirmEmail = useMutation({
    mutationFn: async ({ code }: { code: string }) =>
      (await httpClient.post<CurrentUser>("/auth/me/email/confirm/", { email: pendingEmail, code })).data,
    onSuccess: (data) => {
      queryClient.setQueryData(["current-user"], data);
      setPendingEmail("");
      setNewEmail("");
      setEditingEmail(false);
      feedback.success("Email đã được xác minh và cập nhật.");
    },
    onError: (error) => feedback.error(getApiErrorMessage(error, "Không thể xác minh email mới.")),
  });

  return <Modal title={editingEmail ? "Đổi email" : "Thông tin tài khoản"} open onCancel={onClose} footer={null}>
    {contextHolder}
    {!editingEmail && <Form key="profile" layout="vertical" requiredMark={false} initialValues={{ full_name: user.full_name }} onFinish={(values: { full_name: string }) => saveName.mutate(values)}>
      <Form.Item label="Tên đăng nhập"><Input value={user.username} disabled /></Form.Item>
      <Form.Item name="full_name" label="Họ và tên" rules={[{ required: true, whitespace: true, message: "Nhập họ và tên." }]}>
        <Input autoComplete="name" disabled={!canUpdate} />
      </Form.Item>
      <Form.Item label="Email khôi phục"><Input value={user.email} readOnly placeholder="Chưa có email" /></Form.Item>
      {canUpdate && <div className="modal-actions">
        <Button onClick={() => setEditingEmail(true)}>Đổi email</Button>
        <Button type="primary" htmlType="submit" loading={saveName.isPending}>Lưu họ và tên</Button>
      </div>}
    </Form>}
    {editingEmail && !pendingEmail && <Form key="request-email" layout="vertical" requiredMark={false} initialValues={{ email: newEmail }} onFinish={(values: EmailChangeValues) => sendCode.mutate(values)}>
      <Form.Item name="email" label="Email mới" rules={[{ required: true, type: "email", message: "Nhập email hợp lệ." }]}>
        <Input autoComplete="email" />
      </Form.Item>
      <Form.Item name="password" label="Mật khẩu hiện tại" rules={[{ required: true, message: "Nhập mật khẩu hiện tại." }]}>
        <Input.Password autoComplete="current-password" />
      </Form.Item>
      <div className="modal-actions">
        <Button onClick={() => setEditingEmail(false)} disabled={sendCode.isPending}>Quay lại</Button>
        <Button type="primary" htmlType="submit" loading={sendCode.isPending}>Gửi mã OTP</Button>
      </div>
    </Form>}
    {editingEmail && pendingEmail && <Form key="confirm-email" layout="vertical" requiredMark={false} onFinish={(values: { code: string }) => confirmEmail.mutate(values)}>
      <Typography.Paragraph>Nhập mã đã gửi đến <strong>{pendingEmail}</strong>. Mã có hiệu lực trong 1 phút.</Typography.Paragraph>
      <Form.Item name="code" label="Mã OTP" rules={[{ required: true, pattern: /^\d{6}$/, message: "Nhập đúng 6 chữ số." }]}>
        <Input inputMode="numeric" autoComplete="one-time-code" maxLength={6} />
      </Form.Item>
      <div className="modal-actions">
        <Button onClick={() => setPendingEmail("")} disabled={confirmEmail.isPending}>Gửi mã mới</Button>
        <Button type="primary" htmlType="submit" loading={confirmEmail.isPending}>Xác nhận email</Button>
      </div>
    </Form>}
  </Modal>;
}
