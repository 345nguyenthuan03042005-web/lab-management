import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Button, Checkbox, Form, Input, Modal, Pagination, Radio, Select, Spin, Table, Tag, Tooltip, message } from "antd";
import { CheckOutlined, ClockCircleOutlined, FilterOutlined, PlusOutlined, ProfileOutlined, RollbackOutlined, SearchOutlined, SwapOutlined, WarningOutlined } from "@ant-design/icons";
import type { ColumnsType, TablePaginationConfig } from "antd/es/table";
import dayjs from "dayjs";
import { httpClient } from "../../shared/api/httpClient";
import type { ApiPage, Borrowing, CurrentUser } from "../../shared/api/api.types";
import { getApiErrorMessage } from "../../shared/api/apiError";
import "./borrowings.css";

type Action = "approve" | "cancel" | "checkout" | "return" | "returns";
type ConfirmAction = { id: number; code: string; kind: "approve" | "cancel" | "checkout" };
type ReturnValues = { condition: "GOOD" | "DAMAGED"; notes: string };
type ItemizedReturnValues = { items: { borrowing_item_id: number; condition_code: "GOOD" | "DAMAGED" | "NEEDS_INSPECTION"; notes: string }[]; notes: string };
type ReturnCondition = ItemizedReturnValues["items"][number]["condition_code"];
const statusOptions = [
  { value: "", label: "Tất cả trạng thái" },
  { value: "PENDING", label: "Chờ duyệt" },
  { value: "APPROVED", label: "Đã duyệt" },
  { value: "BORROWED", label: "Đang mượn" },
  { value: "PARTIALLY_RETURNED", label: "Đã trả một phần" },
  { value: "RETURNED", label: "Đã trả" },
  { value: "OVERDUE", label: "Quá hạn" },
  { value: "CANCELLED", label: "Đã hủy" },
  { value: "REJECTED", label: "Từ chối" },
];
const quickFilters = [
  { value: "", label: "Tất cả", icon: ProfileOutlined },
  { value: "PENDING", label: "Chờ duyệt", icon: ClockCircleOutlined },
  { value: "BORROWED", label: "Đang mượn", icon: SwapOutlined },
  { value: "OVERDUE", label: "Quá hạn", icon: WarningOutlined },
];
const returnableStatuses = ["BORROWED", "OVERDUE", "PARTIALLY_RETURNED"];
const formatDate = (value: string) => dayjs(value).format("DD/MM/YYYY");
const confirmationCopy = {
  approve: { label: "Duyệt phiếu", detail: "Yêu cầu sẽ chuyển sang trạng thái Đã duyệt." },
  checkout: { label: "Bàn giao", detail: "Xác nhận thiết bị đã được giao cho người mượn." },
  cancel: { label: "Hủy phiếu", detail: "Yêu cầu sẽ chuyển sang trạng thái Đã hủy." },
};

function BorrowerName({ name }: { name: string }) {
  const initials = name.trim().split(/\s+/).slice(-2).map((part) => part[0]).join("").toUpperCase();
  return <div className="borrowing-person">
    <span className="borrowing-person-initials" aria-hidden="true">{initials}</span>
    <span>{name}</span>
  </div>;
}

function EquipmentSummary({ borrowing }: { borrowing: Borrowing }) {
  const devices = borrowing.items?.length ? borrowing.items : [borrowing];
  const description = devices.map((device) => `${device.equipment_name} · ${device.equipment_code}`).join(", ");
  return <Tooltip title={description}>
    <div className="borrowing-equipment">
      <span>{devices[0].equipment_name}</span>
      {devices.length > 1 && <small>+{devices.length - 1} thiết bị</small>}
    </div>
  </Tooltip>;
}

function BorrowingStatus({ borrowing }: { borrowing: Borrowing }) {
  const overdue = borrowing.status === "BORROWED" && dayjs(borrowing.due_date).isBefore(dayjs(), "day");
  const status = overdue ? "OVERDUE" : borrowing.status;
  const label = statusOptions.find((option) => option.value === status)?.label ?? borrowing.status_display;
  return <Tag className="borrowing-status" data-status={status} bordered={false}>
    {label}
  </Tag>;
}

function DueDate({ borrowing }: { borrowing: Borrowing }) {
  const overdue = returnableStatuses.includes(borrowing.status) && dayjs(borrowing.due_date).isBefore(dayjs(), "day");
  return <span className={overdue ? "borrowing-date-overdue" : undefined}>{formatDate(borrowing.due_date)}</span>;
}

export default function BorrowingsPage({ user, onCreate }: { user: CurrentUser; onCreate: () => void }) {
  const can = (permission: string) => user.permissions.includes(permission);
  const canViewAll = can("borrowings.view_all");
  const canApprove = can("borrowings.approve");
  const canCheckout = can("borrowings.checkout");
  const canReceiveReturn = can("borrowings.receive_return");
  const canCancelAny = can("borrowings.cancel_any");
  const canCreate = can("borrowings.create");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [confirmation, setConfirmation] = useState<ConfirmAction | null>(null);
  const [returning, setReturning] = useState<Borrowing | null>(null);
  const [selectedReturnItemIds, setSelectedReturnItemIds] = useState<number[]>([]);
  const [returnConditions, setReturnConditions] = useState<Record<number, ReturnCondition>>({});
  const [returnForm] = Form.useForm<ReturnValues>();
  const queryClient = useQueryClient();
  const [messageApi, contextHolder] = message.useMessage();
  const params = new URLSearchParams({ page: String(page) });
  if (search.trim()) params.set("search", search.trim());
  if (status) params.set("status", status);
  const list = useQuery({ queryKey: ["borrowings", page, search, status], queryFn: async () => (await httpClient.get<ApiPage<Borrowing>>(`/borrowings/?${params}`)).data, placeholderData: (previous) => previous });
  const action = useMutation({
    mutationFn: ({ id, kind, payload }: { id: number; kind: Action; payload?: ReturnValues | ItemizedReturnValues }) => httpClient.post(`/borrowings/${id}/${kind}/`, payload),
    onSuccess: (_, variables) => {
      const success = { approve: "Đã duyệt phiếu mượn.", cancel: "Đã hủy phiếu mượn.", checkout: "Đã ghi nhận bàn giao thiết bị.", return: "Đã ghi nhận trả thiết bị.", returns: "Đã ghi nhận đợt trả thiết bị." };
      messageApi.success(success[variables.kind]);
      setConfirmation(null);
      setReturning(null);
      returnForm.resetFields();
      void queryClient.invalidateQueries({ queryKey: ["borrowings"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      void queryClient.invalidateQueries({ queryKey: ["equipment"] });
    },
    onError: (error) => messageApi.error(getApiErrorMessage(error, "Thao tác chưa thành công.")),
  });
  const submitReturn = () => {
    const borrowing = returning;
    if (!borrowing) return;
    const outstanding = borrowing.items?.filter((item) => !item.return_item);
    if (outstanding?.length) {
      if (!selectedReturnItemIds.length) {
        messageApi.error("Chọn ít nhất một thiết bị cho đợt trả này.");
        return;
      }
      if (selectedReturnItemIds.some((id) => !returnConditions[id])) {
        messageApi.error("Chọn tình trạng cho từng thiết bị.");
        return;
      }
      action.mutate({
        id: borrowing.id,
        kind: "returns",
        payload: {
          items: selectedReturnItemIds.map((borrowing_item_id) => ({
            borrowing_item_id,
            condition_code: returnConditions[borrowing_item_id],
            notes: "",
          })),
          notes: returnForm.getFieldValue("notes") ?? "",
        },
      });
      return;
    }
    returnForm.submit();
  };
  const openReturn = (row: Borrowing) => {
    const outstanding = row.items?.filter((item) => !item.return_item) ?? [];
    setReturning(row);
    setSelectedReturnItemIds(outstanding.map((item) => item.id));
    setReturnConditions(Object.fromEntries(outstanding.map((item) => [item.id, "GOOD"])));
    returnForm.setFieldsValue({ condition: "GOOD", notes: "" });
  };
  const renderActions = (row: Borrowing) => {
    const approve = canApprove && row.status === "PENDING";
    const checkout = canCheckout && row.status === "APPROVED";
    const today = dayjs().format("YYYY-MM-DD");
    const canHandOverToday = row.borrow_date <= today && today <= row.due_date;
    const receive = canReceiveReturn && returnableStatuses.includes(row.status)
      && (!row.items || row.items.some((item) => !item.return_item));
    const cancel = canCancelAny
      ? row.status === "PENDING" || row.status === "APPROVED"
      : row.status === "PENDING" && row.borrower === user.id && can("borrowings.cancel_own");
    if (!approve && !checkout && !receive && !cancel) return null;

    return <div className="borrowing-actions">
      {approve && <Button className="borrowing-action-primary" size="small" icon={<CheckOutlined />} onClick={() => setConfirmation({ id: row.id, code: row.code, kind: "approve" })}>Duyệt</Button>}
      {checkout && <Tooltip title={canHandOverToday ? undefined : `Chỉ bàn giao từ ${formatDate(row.borrow_date)} đến ${formatDate(row.due_date)}.`}>
        <Button className="borrowing-action-primary" size="small" icon={<SwapOutlined />} disabled={!canHandOverToday} onClick={() => setConfirmation({ id: row.id, code: row.code, kind: "checkout" })}>Bàn giao</Button>
      </Tooltip>}
      {receive && <Button className="borrowing-action-primary" size="small" icon={<RollbackOutlined />} onClick={() => openReturn(row)}>Nhận trả</Button>}
      {cancel && <Button className="borrowing-action-cancel" aria-label={`Hủy phiếu ${row.code}`} size="small" danger onClick={() => setConfirmation({ id: row.id, code: row.code, kind: "cancel" })}>Hủy phiếu</Button>}
    </div>;
  };
  const columns: ColumnsType<Borrowing> = [
    {
      title: "Mã phiếu", dataIndex: "code",
      render: (value: string) => <span className="borrowing-code">{value}</span>,
    },
    ...(canViewAll ? [{
      title: "Người mượn", key: "borrower",
      render: (_: unknown, row: Borrowing) => <BorrowerName name={row.borrower_full_name || row.borrower_username} />,
    }] : []),
    {
      title: "Thiết bị", key: "equipment",
      render: (_, row) => <EquipmentSummary borrowing={row} />,
    },
    { title: "Ngày mượn", dataIndex: "borrow_date", className: "borrowing-date", render: formatDate },
    { title: "Hạn trả", key: "due_date", className: "borrowing-date", render: (_, row) => <DueDate borrowing={row} /> },
    { title: "Trạng thái", key: "status", render: (_, row) => <BorrowingStatus borrowing={row} /> },
    { title: "Thao tác", key: "actions", className: "borrowing-actions-cell", width: 260, render: (_, row) => renderActions(row) },
  ];
  const rows = list.data?.results ?? [];
  const hasFilters = Boolean(search.trim() || status);
  const busy = list.isFetching || action.isPending;
  const confirmCopy = confirmation ? confirmationCopy[confirmation.kind] : undefined;
  const emptyText = hasFilters ? "Không tìm thấy phiếu phù hợp" : "Chưa có phiếu mượn";
  const selectStatus = (value: string) => { setStatus(value); setPage(1); };
  const resetFilters = () => { setSearch(""); selectStatus(""); };
  const pagination: TablePaginationConfig = { current: page, pageSize: 20, total: list.data?.count ?? 0, showSizeChanger: false, onChange: (next) => setPage(next), showTotal: (total, range) => `${range[0]}–${range[1]} / ${total} phiếu` };
  return <div className="page-stack borrowings-page">
    <header className="borrowings-heading">
      <div className="borrowings-heading-title">
        <div className="borrowings-heading-icon" aria-hidden="true"><ProfileOutlined /></div>
        <div><h1>Phiếu mượn</h1><p>{canViewAll ? "Phiếu mượn của phòng Lab" : "Phiếu mượn của bạn"}</p></div>
      </div>
      {canCreate && <Button className="borrowings-create" icon={<PlusOutlined />} onClick={onCreate}>Tạo yêu cầu mượn</Button>}
    </header>
    {contextHolder}
    <section className="table-shell borrowings-table" aria-label="Danh sách phiếu mượn">
      <div className="borrowings-quick-filters" role="group" aria-label="Lọc nhanh phiếu mượn">
        {quickFilters.map(({ value, label, icon: Icon }) => (
          <button key={value} type="button" aria-pressed={status === value} onClick={() => selectStatus(value)}>
            <Icon aria-hidden="true" /> {label}
          </button>
        ))}
      </div>
      <div className="borrowings-toolbar">
        <Input aria-label="Tìm phiếu mượn" allowClear prefix={<SearchOutlined />} value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} placeholder={canViewAll ? "Tìm mã phiếu, họ tên hoặc thiết bị" : "Tìm mã phiếu hoặc thiết bị"} />
        <Select aria-label="Lọc theo trạng thái" prefix={<FilterOutlined />} value={status} options={statusOptions} onChange={selectStatus} />
        {hasFilters && <Button type="link" onClick={resetFilters}>Đặt lại</Button>}
        {list.data && <span className="borrowings-total" aria-live="polite">{list.data.count} phiếu</span>}
      </div>
      {list.isError ? <Alert type="error" showIcon message="Không thể tải danh sách phiếu mượn" action={
        <Button size="small" onClick={() => void list.refetch()}>Thử lại</Button>
      } /> : <>
        <div className="borrowings-table-view">
          <Table<Borrowing>
            rowKey="id" loading={busy} dataSource={rows} columns={columns} pagination={pagination}
            scroll={{ x: canViewAll ? 1120 : 940 }}
            locale={{ emptyText: <div className="borrowings-empty">{emptyText}</div> }}
          />
        </div>
        <div className="borrowings-card-view">
          <Spin spinning={busy}>
            {rows.length ? <ul className="borrowings-cards">
              {rows.map((row) => <li key={row.id} className="borrowing-card">
                <div className="borrowing-card-header">
                  <span className="borrowing-code">{row.code}</span>
                  <BorrowingStatus borrowing={row} />
                </div>
                <EquipmentSummary borrowing={row} />
                {canViewAll && <BorrowerName name={row.borrower_full_name || row.borrower_username} />}
                <dl className="borrowing-card-dates">
                  <div><dt>Ngày mượn</dt><dd>{formatDate(row.borrow_date)}</dd></div>
                  <div><dt>Hạn trả</dt><dd><DueDate borrowing={row} /></dd></div>
                </dl>
                {renderActions(row)}
              </li>)}
            </ul> : <div className="borrowings-empty">{emptyText}</div>}
          </Spin>
          {(list.data?.count ?? 0) > 20 && <Pagination {...pagination} size="small" responsive />}
        </div>
      </>}
    </section>
    <Modal
      title={confirmation && confirmCopy ? `${confirmCopy.label} ${confirmation.code}?` : undefined}
      open={Boolean(confirmation)}
      onCancel={() => setConfirmation(null)}
      onOk={() => confirmation && action.mutate({ id: confirmation.id, kind: confirmation.kind })}
      confirmLoading={action.isPending}
      okText={confirmCopy?.label}
      cancelText={confirmation?.kind === "cancel" ? "Giữ phiếu" : "Đóng"}
      okButtonProps={{ danger: confirmation?.kind === "cancel" }}
      width={500} className="borrowing-action-confirm" wrapClassName="borrowing-dialog-wrap"
    >
      {confirmCopy?.detail}
    </Modal>
    <Modal title={`Nhận trả thiết bị ${returning?.code ?? ""}`} open={Boolean(returning)} onCancel={() => setReturning(null)} onOk={submitReturn} confirmLoading={action.isPending} okText="Xác nhận trả" cancelText="Đóng" width={620} className="borrowing-return-dialog" wrapClassName="borrowing-dialog-wrap">
      <Form form={returnForm} layout="vertical" size="large" onFinish={(values) => returning && action.mutate({ id: returning.id, kind: "return", payload: values })}>
        {returning?.items?.filter((item) => !item.return_item).length ? <>
          <p>Chọn các thiết bị nhận trong đợt này. Thiết bị chưa chọn có thể được trả ở đợt sau.</p>
          <Checkbox.Group className="borrowing-return-devices" value={selectedReturnItemIds} onChange={(values) => setSelectedReturnItemIds(values.map(Number))} options={returning.items.filter((item) => !item.return_item).map((item) => ({ value: item.id, label: `${item.equipment_code} · ${item.equipment_name}` }))}/>
          {returning.items.filter((item) => selectedReturnItemIds.includes(item.id) && !item.return_item).map((item) => <Form.Item key={item.id} label={`${item.equipment_code} — tình trạng khi nhận`}><Select value={returnConditions[item.id]} onChange={(value: ReturnCondition) => setReturnConditions((current) => ({ ...current, [item.id]: value }))} options={[{ value: "GOOD", label: "Tốt, có thể sử dụng" }, { value: "DAMAGED", label: "Hư hỏng" }, { value: "NEEDS_INSPECTION", label: "Cần kiểm tra" }]}/></Form.Item>)}
        </> : <Form.Item name="condition" label="Tình trạng khi nhận lại" rules={[{ required: true }]}><Radio.Group options={[{ value: "GOOD", label: "Tốt, có thể sử dụng" }, { value: "DAMAGED", label: "Hư hỏng, cần kiểm tra" }]}/></Form.Item>}
        <Form.Item name="notes" label="Ghi chú bàn giao"><Input.TextArea rows={3} maxLength={500} showCount placeholder="Mô tả hư hỏng hoặc tình trạng phụ kiện"/></Form.Item>
      </Form>
    </Modal>
  </div>;
}
