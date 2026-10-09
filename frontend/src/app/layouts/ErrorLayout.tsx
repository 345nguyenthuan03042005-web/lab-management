import { Button, Result } from "antd";
import { useNavigate } from "react-router-dom";

export default function ErrorLayout() {
  const navigate = useNavigate();
  return <div className="error-layout"><Result status="404" title="Không tìm thấy trang" subTitle="Đường dẫn này không tồn tại hoặc đã được thay đổi." extra={<Button type="primary" onClick={() => navigate("/", { replace: true })}>Về tổng quan</Button>} /></div>;
}
