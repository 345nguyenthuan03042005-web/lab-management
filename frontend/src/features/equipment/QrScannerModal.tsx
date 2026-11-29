import { useEffect, useRef, useState } from "react";
import { Alert, Button, Input, Modal, message } from "antd";
import { CameraOutlined, SearchOutlined } from "@ant-design/icons";

type Props = { open: boolean; onClose: () => void; onCode: (code: string) => void };
type DetectedCode = { rawValue: string };
type Detector = { detect: (source: HTMLVideoElement) => Promise<DetectedCode[]> };
type DetectorConstructor = new (options?: { formats: string[] }) => Detector;

function equipmentCode(value: string) {
  const trimmed = value.trim();
  if (!trimmed) return "";
  if (trimmed.startsWith("LABSPACE:EQUIPMENT:")) return trimmed.slice("LABSPACE:EQUIPMENT:".length).trim();
  try {
    const url = new URL(trimmed);
    return url.searchParams.get("code") || decodeURIComponent(url.pathname.split("/").filter(Boolean).at(-1) || "");
  } catch { return trimmed; }
}

export default function QrScannerModal({ open, onClose, onCode }: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [manualCode, setManualCode] = useState("");
  const [cameraError, setCameraError] = useState("");
  const [messageApi, contextHolder] = message.useMessage();

  useEffect(() => {
    if (!open) return;
    let stopped = false;
    let stream: MediaStream | undefined;
    let frame = 0;
    const start = async () => {
      const DetectorApi = (window as Window & { BarcodeDetector?: DetectorConstructor }).BarcodeDetector;
      if (!DetectorApi) { setCameraError("Trình duyệt chưa hỗ trợ đọc QR qua camera. Bạn có thể nhập mã thiết bị bên dưới."); return; }
      if (!navigator.mediaDevices?.getUserMedia) { setCameraError("Không thể truy cập camera trong kết nối hiện tại. Hãy nhập mã thiết bị bên dưới."); return; }
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: false });
        if (stopped) { stream.getTracks().forEach((track) => track.stop()); return; }
        if (videoRef.current) { videoRef.current.srcObject = stream; await videoRef.current.play(); }
        const detector = new DetectorApi({ formats: ["qr_code"] });
        const scan = async () => {
          if (stopped || !videoRef.current || videoRef.current.readyState < HTMLMediaElement.HAVE_CURRENT_DATA) { if (!stopped) frame = requestAnimationFrame(scan); return; }
          try {
            const found = await detector.detect(videoRef.current);
            if (found[0]?.rawValue) {
              const code = equipmentCode(found[0].rawValue);
              if (code) { stopped = true; onCode(code); return; }
            }
          } catch { /* Wait for the next frame while the camera focuses. */ }
          if (!stopped) frame = requestAnimationFrame(scan);
        };
        frame = requestAnimationFrame(scan);
      } catch {
        setCameraError("Không mở được camera. Hãy cấp quyền camera hoặc nhập mã thiết bị bên dưới.");
      }
    };
    setCameraError("");
    void start();
    return () => { stopped = true; cancelAnimationFrame(frame); stream?.getTracks().forEach((track) => track.stop()); };
  }, [open, onCode]);

  const submitManual = () => {
    const code = equipmentCode(manualCode);
    if (!code) { messageApi.warning("Nhập mã thiết bị hoặc nội dung QR."); return; }
    onCode(code);
  };

  return <Modal title={<span><CameraOutlined /> Quét mã QR thiết bị</span>} open={open} onCancel={onClose} footer={null} destroyOnClose>
    {contextHolder}<div className="qr-scanner-body"><video ref={videoRef} className="qr-camera-preview" muted playsInline /><p>Đưa mã QR vào giữa khung hình. Hệ thống sẽ tra cứu thiết bị theo mã.</p>{cameraError && <Alert type="warning" showIcon message={cameraError} />}<div className="qr-manual-input"><Input value={manualCode} onChange={(event) => setManualCode(event.target.value)} onPressEnter={submitManual} placeholder="Hoặc nhập mã thiết bị, ví dụ TB-KB-01" /><Button type="primary" icon={<SearchOutlined />} onClick={submitManual}>Tra cứu</Button></div></div>
  </Modal>;
}
