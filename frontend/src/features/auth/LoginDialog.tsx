import { useState } from "react";
import { Button, Form, Input, message } from "antd";
import { ArrowRightOutlined, CheckCircleFilled, ExperimentOutlined, LockOutlined, SafetyCertificateOutlined, UserOutlined } from "@ant-design/icons";
import { httpClient } from "../../shared/api/httpClient";
import { getApiErrorMessage } from "../../shared/api/apiError";

type Props = { open: boolean; onSuccess: () => void };
type AuthMode = "login" | "register" | "verify-register" | "forgot" | "verify-reset";

export default function LoginDialog({ open, onSuccess }: Props) {
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState<AuthMode>("login");
  const [draft, setDraft] = useState<{ username: string; password: string; full_name: string; email: string }>({ username: "", password: "", full_name: "", email: "" });
  const [form] = Form.useForm();
  const [messageApi, contextHolder] = message.useMessage();

  if (!open) return null;

  const submit = async (values: { username?: string; password?: string; full_name?: string; email?: string; code?: string; new_password?: string }) => {
    setLoading(true);
    try {
      if (mode === "register") {
        const account = { ...values, username: values.username!, password: values.password!, full_name: values.full_name!, email: values.email! };
        await httpClient.post("/auth/register/", account);
        setDraft(account);
        setMode("verify-register");
        messageApi.success("Mã OTP đã được gửi. Kiểm tra email để xác thực tài khoản.");
      } else if (mode === "verify-register") {
        await httpClient.post("/auth/register/verify/", { email: draft.email, code: values.code });
        setDraft((current) => ({ ...current, password: "" }));
        setMode("login");
        messageApi.success("Email đã được xác minh. Bạn có thể đăng nhập ngay.");
      } else if (mode === "forgot") {
        await httpClient.post("/auth/password-reset/", { email: values.email });
        setDraft((current) => ({ ...current, email: values.email ?? "" }));
        setMode("verify-reset");
        messageApi.success("Nếu email thuộc tài khoản đang hoạt động, bạn sẽ nhận được mã OTP.");
      } else if (mode === "verify-reset") {
        await httpClient.post("/auth/password-reset/confirm/", { email: draft.email, code: values.code, new_password: values.new_password });
        setMode("login");
        messageApi.success("Mật khẩu đã được đổi. Bạn có thể đăng nhập.");
      } else {
        const { data } = await httpClient.post<{ access: string; refresh: string }>("/auth/token/", { username: values.username, password: values.password });
        localStorage.setItem("lab_access_token", data.access);
        localStorage.setItem("lab_refresh_token", data.refresh);
        onSuccess();
      }
    } catch (error) {
      messageApi.error(getApiErrorMessage(error, mode === "register" ? "Không thể gửi mã OTP đăng ký." : "Thông tin không hợp lệ hoặc máy chủ chưa sẵn sàng."));
    } finally {
      setLoading(false);
    }
  };

  const title = mode === "login" ? "Đăng nhập" : mode === "register" ? "Tạo tài khoản" : mode === "verify-register" ? "Xác thực email" : mode === "forgot" ? "Quên mật khẩu" : "Nhập mã OTP";
  const resendCode = async () => {
    try {
      if (mode === "verify-register") await httpClient.post("/auth/register/", draft);
      else await httpClient.post("/auth/password-reset/", { email: draft.email });
      form.resetFields(["code"]);
      messageApi.success(mode === "verify-register"
        ? "Mã OTP mới đã được gửi."
        : "Nếu email thuộc tài khoản đang hoạt động, bạn sẽ nhận được mã OTP mới.");
    } catch (error) { messageApi.error(getApiErrorMessage(error, "Chưa thể gửi mã mới. Hãy thử lại sau ít nhất một phút.")); }
  };
  return (
    <main className="login-screen">
      {contextHolder}
      <section className="login-visual" aria-label="Giới thiệu LabSpace">
        <div className="login-visual-grid" />
        <div className="login-visual-content">
          <a className="login-brand" href="/" aria-label="LabSpace trang chủ"><span className="brand-icon"><ExperimentOutlined /></span><span>Lab<span>Space</span></span></a>
          <div className="login-message">
            <span className="login-eyebrow"><i /> NỀN TẢNG VẬN HÀNH PHÒNG LAB</span>
            <h1>Mỗi thiết bị.<br />Một hành trình<br /><em>nghiên cứu tốt hơn.</em></h1>
            <p>Không gian tập trung để tra cứu thiết bị, gửi yêu cầu mượn và phối hợp hoạt động nghiên cứu.</p>
            <div className="login-benefits"><span><CheckCircleFilled /> Theo dõi thiết bị theo thời gian thực</span><span><CheckCircleFilled /> Yêu cầu mượn minh bạch, dễ kiểm soát</span></div>
          </div>
          <div className="login-visual-footer"><span>LABSPACE · RESEARCH OPERATIONS</span><span>01 / 03</span></div>
        </div>
        <div className="lab-art" aria-hidden="true"><div className="art-orbit art-orbit-one" /><div className="art-orbit art-orbit-two" /><div className="art-glass"><div className="art-glass-neck" /><div className="art-liquid" /><div className="art-highlight" /></div><div className="art-spark art-spark-one" /><div className="art-spark art-spark-two" /></div>
      </section>
      <section className="login-panel">
        <div className="login-panel-top"><span>THÀNH VIÊN PHÒNG LAB</span><span className="login-online"><i /> HỆ THỐNG SẴN SÀNG</span></div>
        <div className="login-form-wrap">
          <div className="login-form-mark"><LockOutlined /></div>
          <span className="login-form-kicker">{mode === "login" ? "CHÀO MỪNG BẠN TRỞ LẠI" : "LABSPACE · RESEARCH OPERATIONS"}</span>
          <h2>{title}</h2>
          <p className="login-form-description">{mode === "login" ? "Đăng nhập để tiếp tục quản lý và sử dụng tài nguyên phòng thí nghiệm." : mode === "register" ? "Tạo tài khoản thành viên để bắt đầu sử dụng tài nguyên phòng Lab." : mode === "verify-register" ? `Nhập mã 6 chữ số vừa gửi đến ${draft.email}. Mã có hiệu lực trong 1 phút.` : mode === "forgot" ? "Nhập email đã đăng ký của tài khoản đang hoạt động để nhận mã đặt lại mật khẩu." : `Kiểm tra hộp thư ${draft.email} và nhập mã mới nhất trong vòng 1 phút. Nếu địa chỉ sai, chọn Đổi email.`}</p>
          <Form form={form} preserve={false} layout="vertical" requiredMark={false} onFinish={submit} size="large" className="login-form">
            {mode === "register" && <Form.Item name="full_name" label="Họ và tên" rules={[{ required: true, whitespace: true, message: "Nhập họ và tên" }]}><Input prefix={<UserOutlined />} autoComplete="name" placeholder="Nguyễn Văn An" /></Form.Item>}
            {(mode === "forgot" || mode === "register") && <Form.Item name="email" label="Email" rules={[{ required: true, type: "email", message: "Nhập email hợp lệ" }]}><Input autoComplete="email" placeholder="name@lab.edu.vn" /></Form.Item>}
            {(mode === "verify-register" || mode === "verify-reset") && <><Form.Item name="email" label="Email" initialValue={draft.email}><Input disabled /></Form.Item><Form.Item name="code" label="Mã OTP" rules={[{ required: true, pattern: /^\d{6}$/, message: "Nhập mã OTP gồm 6 chữ số" }]}><Input inputMode="numeric" maxLength={6} autoComplete="one-time-code" placeholder="000000" /></Form.Item></>}
            {mode === "verify-reset" && <Form.Item name="new_password" label="Mật khẩu mới" rules={[{ required: true, min: 8, message: "Mật khẩu cần có ít nhất 8 ký tự" }]}><Input.Password autoComplete="new-password" /></Form.Item>}
            {(mode === "login" || mode === "register") && <><Form.Item name="username" label="Tên đăng nhập" rules={[{ required: true, whitespace: true, message: "Nhập tên đăng nhập" }]}><Input prefix={<UserOutlined />} autoComplete="username" placeholder="Tên đăng nhập" /></Form.Item><Form.Item name="password" label="Mật khẩu" rules={[{ required: true, min: mode === "register" ? 8 : 1, message: "Mật khẩu cần có ít nhất 8 ký tự" }]}><Input.Password prefix={<LockOutlined />} autoComplete={mode === "register" ? "new-password" : "current-password"} placeholder="Mật khẩu" /></Form.Item></>}
            <Button type="primary" htmlType="submit" block loading={loading} className="login-submit">{mode === "login" ? "Vào không gian Lab" : mode === "register" ? "Gửi mã OTP" : mode.startsWith("verify") ? "Xác nhận mã OTP" : "Gửi mã OTP"} <ArrowRightOutlined /></Button>
          </Form>
          <div className="auth-links">
            {mode === "login" && <><Button type="link" onClick={() => setMode("forgot")}>Quên mật khẩu?</Button><span>Chưa có tài khoản? <Button type="link" onClick={() => setMode("register")}>Đăng ký</Button></span></>}
            {mode.startsWith("verify") && <Button type="link" onClick={() => void resendCode()}>Gửi lại mã OTP</Button>}
            {mode === "verify-reset" && <Button type="link" onClick={() => { form.resetFields(); setMode("forgot"); }}>Đổi email</Button>}
            {mode !== "login" && <Button type="link" onClick={() => setMode("login")}>Quay lại đăng nhập</Button>}
          </div>
          <div className="login-secure-note"><SafetyCertificateOutlined /> Mật khẩu được bảo vệ và lưu an toàn trong hệ thống</div>
        </div>
        <div className="login-panel-footer"><span>© {new Date().getFullYear()} LabSpace</span><span>QUẢN LÝ PHÒNG LAB & THIẾT BỊ NGHIÊN CỨU</span></div>
      </section>
    </main>
  );
}
