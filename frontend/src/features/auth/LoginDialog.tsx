import { useState } from "react";
import { Button, Form, Input, Modal, Typography, message } from "antd";
import { AppstoreOutlined, LockOutlined, UserOutlined } from "@ant-design/icons";
import { httpClient } from "../../shared/api/httpClient";
import { getApiErrorMessage } from "../../shared/api/apiError";

type Props = { open: boolean; onSuccess: () => void };
export default function LoginDialog({ open, onSuccess }: Props) {
  const [loading, setLoading] = useState(false);
  const [messageApi, contextHolder] = message.useMessage();
  const submit = async (values: { username: string; password: string }) => {
    setLoading(true);
    try {
      const { data } = await httpClient.post<{ access: string; refresh: string }>("/auth/token/", values);
      localStorage.setItem("lab_access_token", data.access);
      localStorage.setItem("lab_refresh_token", data.refresh);
      onSuccess();
    } catch (error) { messageApi.error(getApiErrorMessage(error, "Thông tin đăng nhập chưa chính xác. Vui lòng thử lại.")); }
    finally { setLoading(false); }
  };
  return <Modal open={open} closable={false} footer={null} centered width={410} className="login-modal">
    {contextHolder}<div className="login-brand"><div className="brand-icon"><AppstoreOutlined /></div><span>Lab<span>Space</span></span></div>
    <Typography.Title level={3}>Chào mừng trở lại</Typography.Title><Typography.Paragraph type="secondary">Đăng nhập để quản lý thiết bị và yêu cầu mượn của bạn.</Typography.Paragraph>
    <Form layout="vertical" requiredMark={false} onFinish={submit} size="large"><Form.Item name="username" label="Tên đăng nhập" rules={[{ required: true, message: "Nhập tên đăng nhập của bạn" }]}><Input prefix={<UserOutlined />} autoComplete="username" placeholder="Tên đăng nhập" /></Form.Item><Form.Item name="password" label="Mật khẩu" rules={[{ required: true, message: "Nhập mật khẩu của bạn" }]}><Input.Password prefix={<LockOutlined />} autoComplete="current-password" placeholder="Mật khẩu" /></Form.Item><Button type="primary" htmlType="submit" block loading={loading}>Đăng nhập</Button></Form>
    <div className="login-footnote">Tài khoản được cấp bởi quản trị viên phòng Lab.</div>
  </Modal>;
}
