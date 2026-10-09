import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Alert, Input, Pagination, Select, Skeleton, Tag } from "antd";
import { SearchOutlined } from "@ant-design/icons";
import { httpClient } from "../../shared/api/httpClient";
import type { ApiPage, Equipment } from "../../shared/api/api.types";

export default function EquipmentPage() {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const params = new URLSearchParams();
  params.set("page", String(page));
  if (search.trim()) params.set("search", search.trim());
  if (status) params.set("status", status);
  const inventory = useQuery({ queryKey: ["equipment", search, status, page], queryFn: async () => (await httpClient.get<ApiPage<Equipment>>(`/equipment/?${params}`)).data, placeholderData: (previous) => previous });
  const rows = inventory.data?.results ?? [];
  const statusLabel: Record<string, string> = { AVAILABLE: "Sẵn sàng", BORROWED: "Đang mượn", MAINTENANCE: "Bảo trì", BROKEN: "Hỏng" };
  const tagColor: Record<string, string> = { AVAILABLE: "green", BORROWED: "blue", MAINTENANCE: "gold", BROKEN: "red" };
  return <div className="page-stack"><div className="page-title-row"><div><div className="overline">WORKSPACE / INVENTORY</div><h1>Thiết bị phòng Lab</h1><p>Tra cứu trạng thái và vị trí các thiết bị nghiên cứu.</p></div><div className="record-count"><b>{inventory.data?.count ?? 0}</b><span>thiết bị</span></div></div>
    <div className="filter-toolbar"><Input allowClear prefix={<SearchOutlined/>} value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} placeholder="Tìm tên hoặc mã thiết bị" className="filter-search"/><Select value={status} onChange={(value) => { setStatus(value); setPage(1); }} className="status-select" options={[{ value: "", label: "Tất cả trạng thái" }, { value: "AVAILABLE", label: "Sẵn sàng" }, { value: "BORROWED", label: "Đang mượn" }, { value: "MAINTENANCE", label: "Bảo trì" }, { value: "BROKEN", label: "Hỏng" }]}/></div>
    {inventory.isError ? <Alert type="error" showIcon message="Không thể tải danh mục thiết bị"/> : inventory.isLoading ? <div className="equipment-grid">{Array.from({ length: 6 }, (_, index) => <Skeleton key={index} active className="equipment-skeleton"/> )}</div> : rows.length === 0 ? <div className="empty-panel"><div className="empty-device">⌕</div><b>Chưa tìm thấy thiết bị</b><span>Thử thay đổi từ khóa hoặc bộ lọc.</span></div> : <><div className="equipment-grid">{rows.map((item) => <article className="equipment-card" key={item.id}><div className="equipment-visual"><div className="device-glyph">{item.category_name?.slice(0, 1).toUpperCase() || "L"}</div><Tag color={tagColor[item.status] ?? "default"}>{statusLabel[item.status] ?? item.status}</Tag></div><div className="equipment-details"><span className="equipment-category">{item.category_name}</span><h3>{item.name}</h3><span className="equipment-code">{item.code}</span><div className="equipment-location"><span className="location-pin"/>{item.lab_name}</div></div></article>)}</div><div className="equipment-pagination"><span>{inventory.data?.count ?? 0} thiết bị</span><Pagination current={page} pageSize={20} total={inventory.data?.count ?? 0} showSizeChanger={false} onChange={setPage}/></div></>}
  </div>;
}
