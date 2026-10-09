import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Button, Input, Popconfirm, Select, Table, Tag, Tooltip, message } from "antd";
import { CheckOutlined, CloseOutlined, SearchOutlined } from "@ant-design/icons";
import type { ColumnsType, TablePaginationConfig } from "antd/es/table";
import dayjs from "dayjs";
import { httpClient } from "../../shared/api/httpClient";
import type { ApiPage, Borrowing, CurrentUser } from "../../shared/api/api.types";
import { getApiErrorMessage } from "../../shared/api/apiError";

const statusColor: Record<string, string> = { PENDING: "gold", APPROVED: "blue", BORROWED: "cyan", RETURNED: "green", OVERDUE: "red", CANCELLED: "default", REJECTED: "volcano" };
const statusOptions = [{ value: "", label: "Tất cả trạng thái" }, { value: "PENDING", label: "Chờ duyệt" }, { value: "APPROVED", label: "Đã duyệt" }, { value: "BORROWED", label: "Đang mượn" }, { value: "RETURNED", label: "Đã trả" }, { value: "OVERDUE", label: "Quá hạn" }, { value: "CANCELLED", label: "Đã hủy" }];

export default function BorrowingsPage({ user }: { user: CurrentUser }) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const queryClient = useQueryClient();
  const [messageApi, contextHolder] = message.useMessage();
  const params = new URLSearchParams({ page: String(page) });
  if (search.trim()) params.set("search", search.trim());
  if (status) params.set("status", status);
  const list = useQuery({ queryKey: ["borrowings", page, search, status], queryFn: async () => (await httpClient.get<ApiPage<Borrowing>>(`/borrowings/?${params}`)).data, placeholderData: (previous) => previous });
  const action = useMutation({ mutationFn: ({ id, kind }: { id: number; kind: "approve" | "cancel" }) => httpClient.post(`/borrowings/${id}/${kind}/`), onSuccess: (_, variables) => { messageApi.success(variables.kind === "approve" ? "Đã phê duyệt phiếu mượn." : "Đã hủy phiếu mượn."); void queryClient.invalidateQueries({ queryKey: ["borrowings"] }); void queryClient.invalidateQueries({ queryKey: ["dashboard"] }); }, onError: (error) => messageApi.error(getApiErrorMessage(error, "Thao tác chưa thành công.")) });
  const columns: ColumnsType<Borrowing> = [
    { title: "MÃ PHIẾU", dataIndex: "code", render: (value: string) => <span className="mono-code">{value}</span> },
    ...(user.is_staff ? [{ title: "NGƯỜI MƯỢN", dataIndex: "borrower_username", render: (value: string) => <span className="borrower-name">{value}</span> }] : []),
    { title: "THIẾT BỊ", dataIndex: "equipment_name", render: (value: string, row) => <div className="table-equipment"><b>{value}</b><small>{row.equipment_code}</small></div> },
    { title: "NGÀY MƯỢN", dataIndex: "borrow_date", render: (value: string) => dayjs(value).format("DD/MM/YYYY") },
    { title: "HẠN TRẢ", dataIndex: "due_date", render: (value: string) => <span className={dayjs(value).isBefore(dayjs(), "day") && ["BORROWED", "OVERDUE"].includes(list.data?.results.find((item) => item.due_date === value)?.status ?? "") ? "text-danger" : ""}>{dayjs(value).format("DD/MM/YYYY")}</span> },
    { title: "TRẠNG THÁI", dataIndex: "status", render: (value: string, row) => <Tag color={statusColor[value] ?? "default"}>{row.status_display}</Tag> },
    { title: "THAO TÁC", key: "actions", width: 112, render: (_, row) => <div className="row-actions">{user.is_staff && row.status === "PENDING" && <Tooltip title="Phê duyệt"><Popconfirm title="Phê duyệt phiếu mượn này?" onConfirm={() => action.mutate({ id: row.id, kind: "approve" })}><Button type="text" className="approve-action" icon={<CheckOutlined/>}/></Popconfirm></Tooltip>}{(row.status === "PENDING" || row.status === "APPROVED") && (user.is_staff || row.borrower === user.id) && <Tooltip title="Hủy phiếu"><Popconfirm title="Hủy phiếu mượn này?" onConfirm={() => action.mutate({ id: row.id, kind: "cancel" })}><Button type="text" danger icon={<CloseOutlined/>}/></Popconfirm></Tooltip>}</div> },
  ];
  const pagination: TablePaginationConfig = { current: page, pageSize: 20, total: list.data?.count ?? 0, showSizeChanger: false, onChange: (next) => setPage(next), showTotal: (total, range) => `${range[0]}–${range[1]} / ${total} phiếu` };
  return <div className="page-stack"><div className="page-title-row"><div><div className="overline">WORKSPACE / REQUESTS</div><h1>Phiếu mượn</h1><p>Theo dõi, tìm kiếm và xử lý các yêu cầu mượn thiết bị.</p></div><div className="record-count"><b>{list.data?.count ?? 0}</b><span>phiếu mượn</span></div></div>{contextHolder}
    <div className="filter-toolbar"><Input allowClear prefix={<SearchOutlined/>} value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} placeholder="Tìm mã phiếu hoặc thiết bị" className="filter-search"/><Select value={status} options={statusOptions} onChange={(value) => { setStatus(value); setPage(1); }} className="status-select"/></div>
    {list.isError ? <Alert type="error" showIcon message="Không thể tải danh sách phiếu mượn"/> : <div className="table-shell"><Table<Borrowing> rowKey="id" loading={list.isLoading || action.isPending} dataSource={list.data?.results ?? []} columns={columns} pagination={pagination} scroll={{ x: 900 }} locale={{ emptyText: <div className="table-empty">Chưa có phiếu phù hợp với bộ lọc</div> }}/></div>}
  </div>;
}
