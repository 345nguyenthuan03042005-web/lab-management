import { useCallback, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Button, Input, Modal, Pagination, QRCode, Select, Skeleton, Tag, message } from "antd";
import { CameraOutlined, DownloadOutlined, ExportOutlined, ImportOutlined, LaptopOutlined, QrcodeOutlined, SearchOutlined } from "@ant-design/icons";
import { httpClient } from "../../shared/api/httpClient";
import { getApiErrorMessage } from "../../shared/api/apiError";
import type { ApiPage, Equipment } from "../../shared/api/api.types";
import QrScannerModal from "./QrScannerModal";
import "./equipment.css";

const equipmentPhotos = import.meta.glob<string>("./images/*.webp", {
  eager: true, query: "?url", import: "default",
});
const statusOptions = [
  { value: "", label: "Tất cả trạng thái" },
  { value: "AVAILABLE", label: "Sẵn sàng" },
  { value: "BORROWED", label: "Đang mượn" },
  { value: "MAINTENANCE", label: "Bảo trì" },
  { value: "BROKEN", label: "Hỏng" },
  { value: "RETIRED", label: "Đã thanh lý" },
  { value: "UNAVAILABLE", label: "Không khả dụng" },
];
const tagColor: Record<string, string> = { AVAILABLE: "green", BORROWED: "blue", MAINTENANCE: "gold", BROKEN: "red" };

function EquipmentPhoto({ item }: { item: Equipment }) {
  const [failed, setFailed] = useState(false);
  const path = equipmentPhotos[`./images/${item.code.toUpperCase()}.webp`];
  return path && !failed
    ? <img className="equipment-photo" src={path} alt={item.name} loading="lazy" decoding="async" onError={() => setFailed(true)} />
    : <div className="equipment-photo-placeholder"><LaptopOutlined aria-hidden="true" /><span>Chưa có ảnh</span></div>;
}

export default function EquipmentPage({ permissions }: { permissions: string[] }) {
  const canImport = permissions.includes("equipment.import");
  const canExport = permissions.includes("equipment.export");
  const canManage = permissions.includes("equipment.manage");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [scannerOpen, setScannerOpen] = useState(false);
  const [qrEquipment, setQrEquipment] = useState<Equipment | null>(null);
  const [importErrors, setImportErrors] = useState<string[]>([]);
  const [transferLoading, setTransferLoading] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();
  const [messageApi, contextHolder] = message.useMessage();
  const params = new URLSearchParams();
  params.set("page", String(page));
  if (search.trim()) params.set("search", search.trim());
  if (status) params.set("status", status);
  const inventory = useQuery({ queryKey: ["equipment", search, status, page], queryFn: async () => (await httpClient.get<ApiPage<Equipment>>(`/equipment/?${params}`)).data, placeholderData: (previous) => previous });
  const rows = inventory.data?.results ?? [];
  const lookupCode = useCallback((code: string) => {
    const currentCode = code.replace(/^DEMO-(?=(?:PC|KB|DMM|OSC|PSU|SW|RT|AP|PH|EC|TEMP|PJ|CAM)-\d{2}$)/i, "TB-");
    setStatus("");
    setPage(1);
    setSearch(currentCode);
    setScannerOpen(false);
  }, []);
  const downloadExcel = async (path: string, filename: string) => {
    setTransferLoading(true);
    try {
      const response = await httpClient.get(path, { responseType: "blob" });
      const url = URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) { messageApi.error(getApiErrorMessage(error, "Không thể tải tệp Excel.")); }
    finally { setTransferLoading(false); }
  };
  const importExcel = async (file?: File) => {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    setTransferLoading(true);
    setImportErrors([]);
    try {
      const { data } = await httpClient.post<{ created: number; message: string }>("/equipment/import/", form);
      messageApi.success(data.message);
      await queryClient.invalidateQueries({ queryKey: ["equipment"] });
    } catch (error) {
      const responseData = (error as { response?: { data?: { error?: { rows?: string[] } } } }).response?.data?.error;
      if (responseData?.rows?.length) setImportErrors(responseData.rows);
      else messageApi.error(getApiErrorMessage(error, "Không thể nhập tệp Excel."));
    } finally { setTransferLoading(false); }
  };
  return <div className="page-stack inventory-page">
    {contextHolder}<input ref={fileInput} type="file" accept=".xlsx" hidden onChange={(event) => { void importExcel(event.target.files?.[0]); event.currentTarget.value = ""; }}/>
    <header className="page-title-row">
      <div><h1>Thiết bị phòng Lab</h1><p>Tra cứu thiết bị theo tên, mã hoặc trạng thái.</p></div>
      <div className="equipment-heading-actions">
        <Button icon={<CameraOutlined />} onClick={() => setScannerOpen(true)}>Quét mã QR</Button>
        {canManage && <Button icon={<DownloadOutlined />} loading={transferLoading} onClick={() => void downloadExcel("/equipment/import/template/", "labspace_equipment_template.xlsx")}>Tải mẫu</Button>}
        {canImport && <Button icon={<ImportOutlined />} loading={transferLoading} onClick={() => fileInput.current?.click()}>Nhập Excel</Button>}
        {canExport && <Button icon={<ExportOutlined />} loading={transferLoading} onClick={() => void downloadExcel("/equipment/export/", "labspace_equipment.xlsx")}>Xuất Excel</Button>}
      </div>
    </header>
    <div className="filter-toolbar">
      <Input aria-label="Tìm thiết bị" allowClear prefix={<SearchOutlined />} value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} placeholder="Tìm tên hoặc mã thiết bị" className="filter-search" />
      <Select aria-label="Trạng thái thiết bị" value={status} onChange={(value) => { setStatus(value); setPage(1); }} className="status-select" options={statusOptions} />
      {inventory.data && <span className="inventory-count" aria-live="polite">{inventory.data.count} thiết bị</span>}
    </div>
    {inventory.isError ? <Alert type="error" showIcon message="Không thể tải danh mục thiết bị" /> : inventory.isLoading ?
      <div className="equipment-grid">{Array.from({ length: 6 }, (_, index) => <Skeleton key={index} active className="equipment-skeleton" />)}</div> :
      rows.length === 0 ? <div className="empty-panel"><SearchOutlined className="empty-device" /><b>Chưa tìm thấy thiết bị</b><span>Thử thay đổi từ khóa hoặc bộ lọc.</span></div> : <>
        <div className="equipment-grid">
          {rows.map((item) => <article className="equipment-card" key={item.id}>
            <div className="equipment-visual">
              <EquipmentPhoto key={item.code} item={item} />
              <Tag bordered={false} color={tagColor[item.status] ?? "default"}>
                {statusOptions.find((option) => option.value === item.status)?.label ?? item.status}
              </Tag>
            </div>
            <div className="equipment-details">
              <span className="equipment-category">{item.category_name}</span>
              <h3>{item.name}</h3>
              <span className="equipment-code">{item.code}</span>
              <div className="inventory-card-footer">
                <span className="equipment-location"><span className="location-pin" />{item.lab_name}</span>
                <Button size="small" icon={<QrcodeOutlined />} aria-label={`Mã QR thiết bị ${item.code}`} onClick={() => setQrEquipment(item)}>Mã QR</Button>
              </div>
            </div>
          </article>)}
        </div>
        {(inventory.data?.count ?? 0) > 20 && <div className="equipment-pagination">
          <Pagination current={page} pageSize={20} total={inventory.data?.count ?? 0} showSizeChanger={false} onChange={setPage} />
        </div>}
      </>}
    <QrScannerModal open={scannerOpen} onClose={() => setScannerOpen(false)} onCode={lookupCode}/>
    <Modal title="Các dòng Excel cần sửa" open={importErrors.length > 0} onCancel={() => setImportErrors([])} footer={<Button type="primary" onClick={() => setImportErrors([])}>Đã hiểu</Button>} destroyOnClose><Alert type="error" showIcon message="Chưa có thiết bị nào được nhập. Sửa các dòng bên dưới rồi nhập lại."/><ul className="excel-import-errors">{importErrors.map((error) => <li key={error}>{error}</li>)}</ul></Modal>
    <Modal title="Mã QR thiết bị" open={Boolean(qrEquipment)} onCancel={() => setQrEquipment(null)} footer={null} destroyOnClose><div className="equipment-qr-card"><QRCode value={qrEquipment ? `LABSPACE:EQUIPMENT:${qrEquipment.code}` : ""} size={210}/><b>{qrEquipment?.name}</b><span>{qrEquipment?.code}</span><Button onClick={() => window.print()}>In mã QR</Button></div></Modal>
  </div>;
}
