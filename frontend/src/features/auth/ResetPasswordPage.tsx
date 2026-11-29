import { useState } from "react";
import { Button, Form, Input, message } from "antd";
import { Link } from "react-router-dom";
import { httpClient } from "../../shared/api/httpClient";
import { getApiErrorMessage } from "../../shared/api/apiError";

type ResetRequest = { email: string };
type ResetConfirm = { email: string; code: string; new_password: string; confirm_password: string };

export default function ResetPasswordPage() {
  const [requestedEmail, setRequestedEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [messageApi, contextHolder] = message.useMessage();

  const requestCode = async ({ email }: ResetRequest) => {
    setLoading(true);
    try {
      await httpClient.post("/auth/password-reset/", { email });
      setRequestedEmail(email);
      messageApi.success("Nếu email tồn tại, mã đặt lại mật khẩu đã được gửi.");
    } catch (error) {
      messageApi.error(getApiErrorMessage(error, "Chưa thể gửi mã đặt lại mật khẩu."));
    } finally { setLoading(false); }
  };

  const confirmReset = async ({ email, code, new_password }: ResetConfirm) => {
    setLoading(true);
    try {
      await httpClient.post("/auth/password-reset/confirm/", { email, code, new_password });
      messageApi.success("Đã đổi mật khẩu. Bây giờ bạn có thể đăng nhập.");
      setRequestedEmail("");
    } catch (error) {
      messageApi.error(getApiErrorMessage(error, "Mã không hợp lệ hoặc đã hết hạn."));
    } finally { setLoading(false); }
  };

  return <main className="reset-password-screen">{contextHolder}<section className="reset-password-card">
    <span className="login-form-kicker">BẢO MẬT TÀI KHOẢN</span><h1>Đặt lại mật khẩu</h1>
    {!requestedEmail ? <>
      <p>Nhập email để nhận mã xác minh một lần.</p>
      <Form layout="vertical" onFinish={requestCode}>
        <Form.Item name="email" label="Email" rules={[{ required: true, type: "email" }]}><Input autoComplete="email" /></Form.Item>
        <Button type="primary" htmlType="submit" block loading={loading}>Gửi mã OTP</Button>
      </Form>
    </> : <>
      <p>Nhập mã đã gửi đến email. Nếu email chưa có tài khoản hoạt động, hệ thống vẫn hiển thị thông báo chung.</p>
      <Form layout="vertical" initialValues={{ email: requestedEmail }} onFinish={confirmReset}>
        <Form.Item name="email" label="Email" rules={[{ required: true, type: "email" }]}><Input readOnly /></Form.Item>
        <Form.Item name="code" label="Mã OTP" rules={[{ required: true, pattern: /^\d{6}$/ }]}><Input inputMode="numeric" maxLength={6} autoComplete="one-time-code" /></Form.Item>
        <Form.Item name="new_password" label="Mật khẩu mới" rules={[{ required: true, min: 8 }]}><Input.Password autoComplete="new-password" /></Form.Item>
        <Form.Item name="confirm_password" label="Nhập lại mật khẩu" dependencies={["new_password"]} rules={[{ required: true }, ({ getFieldValue }) => ({ validator(_, value) { return !value || getFieldValue("new_password") === value ? Promise.resolve() : Promise.reject(new Error("Mật khẩu nhập lại chưa khớp.")); } })]}><Input.Password autoComplete="new-password" /></Form.Item>
        <Button type="primary" htmlType="submit" block loading={loading}>Cập nhật mật khẩu</Button>
      </Form>
    </>}
    <Link to="/">Quay lại đăng nhập</Link>
  </section></main>;
}
