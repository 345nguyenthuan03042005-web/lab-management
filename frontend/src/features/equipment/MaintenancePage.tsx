import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Button, DatePicker, Form, Input, Modal, Select, Space, Table, Tag, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs, { type Dayjs } from "dayjs";
import { httpClient } from "../../shared/api/httpClient";
import { getApiErrorMessage } from "../../shared/api/apiError";
import type { ApiPage, Equipment } from "../../shared/api/api.types";
import { useQuery as useReactQuery } from "@tanstack/react-query";

type RecordRow = { id: number; equipment: number; equipment_name: string; equipment_code: string; lab_name: string; kind: string; status: string; scheduled_for: string; next_due_date: string | null; description: string; outcome: string };
type CreateValues = { equipment: number; kind: string; scheduled_for: Dayjs; next_due_date?: Dayjs; description: string };

export default function MaintenancePage({ permissions }: { permissions: string[] }) {
  const canManage = permissions.includes("maintenance.manage");
  const canStart = permissions.includes("maintenance.start");
  const canComplete = permissions.includes("maintenance.complete");
  const [open, setOpen] = useState(false);
  const [completeRecord, setCompleteRecord] = useState<RecordRow | null>(null);
  const [form] = Form.useForm<CreateValues>();
  const [finishForm] = Form.useForm<{ outcome: string; next_due_date?: Dayjs }>();
  const client = useQueryClient();
  const [messageApi, holder] = message.useMessage();
  const records = useQuery({ queryKey: ["maintenance"], queryFn: async () => (await httpClient.get<ApiPage<RecordRow>>("/equipment/maintenance/")).data });
  const equipment = useReactQuery({ queryKey: ["equipment", "maintenance-options"], enabled: open, queryFn: async () => (await httpClient.get<ApiPage<Equipment>>("/equipment/?page_size=100")).data });
  const refresh = () => { void client.invalidateQueries({ queryKey: ["maintenance"] }); void client.invalidateQueries({ queryKey: ["equipment"] }); void client.invalidateQueries({ queryKey: ["dashboard"] }); };
  const create = useMutation({ mutationFn: (value: CreateValues) => httpClient.post("/equipment/maintenance/", { ...value, scheduled_for: value.scheduled_for.format("YYYY-MM-DD"), next_due_date: value.next_due_date?.format("YYYY-MM-DD") ?? null }), onSuccess: () => { setOpen(false); form.resetFields(); refresh(); messageApi.success("Đã tạo lịch bảo trì/hiệu chuẩn."); }, onError: (error) => messageApi.error(getApiErrorMessage(error, "Không thể tạo lịch.")) });
  const start = useMutation({ mutationFn: (id: number) => httpClient.post(`/equipment/maintenance/${id}/start/`), onSuccess: () => { refresh(); messageApi.success("Đã bắt đầu công việc; thiết bị chuyển sang trạng thái bảo trì."); }, onError: (error) => messageApi.error(getApiErrorMessage(error, "Không thể bắt đầu lịch.")) });
  const complete = useMutation({ mutationFn: ({ row, values }: { row: RecordRow; values: { outcome: string; next_due_date?: Dayjs } }) => httpClient.post(`/equipment/maintenance/${row.id}/complete/`, { outcome: values.outcome, next_due_date: values.next_due_date?.format("YYYY-MM-DD") }), onSuccess: () => { setCompleteRecord(null); finishForm.resetFields(); refresh(); messageApi.success("Đã hoàn tất và cập nhật trạng thái thiết bị."); }, onError: (error) => messageApi.error(getApiErrorMessage(error, "Không thể hoàn tất công việc.")) });
  const status: Record<string, { label: string; color: string }> = { SCHEDULED: { label: "Đã lên lịch", color: "blue" }, IN_PROGRESS: { label: "Đang thực hiện", color: "gold" }, COMPLETED: { label: "Hoàn thành", color: "green" }, CANCELLED: { label: "Đã hủy", color: "default" } };
  const columns: ColumnsType<RecordRow> = [
    { title: "Thiết bị", render: (_, row) => <><b>{row.equipment_name}</b><div>{row.equipment_code} · {row.lab_name}</div></> },
    { title: "Công việc", render: (_, row) => <><Tag color={row.kind === "CALIBRATION" ? "purple" : "cyan"}>{row.kind === "CALIBRATION" ? "Hiệu chuẩn" : "Bảo trì"}</Tag><div>{row.description}</div></> },
    { title: "Ngày dự kiến", dataIndex: "scheduled_for" },
    { title: "Hiệu chuẩn kế tiếp", dataIndex: "next_due_date", render: (value: string | null) => value || "—" },
    { title: "Trạng thái", dataIndex: "status", render: (value: string) => <Tag color={status[value]?.color}>{status[value]?.label ?? value}</Tag> },
    { title: "Thao tác", render: (_, row) => (canStart || canComplete) && <Space>{canStart && row.status === "SCHEDULED" && <Button size="small" loading={start.isPending} onClick={() => start.mutate(row.id)}>Bắt đầu</Button>}{canComplete && row.status === "IN_PROGRESS" && <Button size="small" type="primary" onClick={() => { setCompleteRecord(row); finishForm.resetFields(); }}>Hoàn tất</Button>}</Space> },
  ];
  return <div className="page-stack">{holder}<div className="page-title-row"><div><div className="overline">ASSET CARE / CALIBRATION</div><h1>Bảo trì & hiệu chuẩn</h1><p>Lập lịch, ghi nhận kết quả và theo dõi hạn hiệu chuẩn thiết bị.</p></div>{canManage && <Button type="primary" onClick={() => setOpen(true)}>Tạo lịch</Button>}</div>
    {records.isError && <Alert type="error" showIcon message="Không thể tải lịch bảo trì." />}
    <Table rowKey="id" loading={records.isLoading} columns={columns} dataSource={records.data?.results ?? []} scroll={{ x: 850 }} pagination={{ pageSize: 10 }} locale={{ emptyText: "Chưa có lịch bảo trì hoặc hiệu chuẩn" }} />
    <Modal title="Tạo lịch bảo trì / hiệu chuẩn" open={open} onCancel={() => setOpen(false)} footer={null} destroyOnClose><Form form={form} layout="vertical" onFinish={(values) => create.mutate(values)}>
      <Form.Item name="equipment" label="Thiết bị" rules={[{ required: true }]}><Select showSearch optionFilterProp="label" loading={equipment.isLoading} options={equipment.data?.results.map((item) => ({ value: item.id, label: `${item.code} · ${item.name} (${item.status})` }))} /></Form.Item>
      <Form.Item name="kind" label="Loại công việc" initialValue="MAINTENANCE" rules={[{ required: true }]}><Select options={[{ value: "MAINTENANCE", label: "Bảo trì" }, { value: "CALIBRATION", label: "Hiệu chuẩn" }]} /></Form.Item>
      <Form.Item name="scheduled_for" label="Ngày thực hiện" rules={[{ required: true }]}><DatePicker className="date-input" disabledDate={(date) => date.isBefore(dayjs().startOf("day"))} /></Form.Item>
      <Form.Item name="next_due_date" label="Ngày hiệu chuẩn kế tiếp"><DatePicker className="date-input" disabledDate={(date) => date.isBefore(dayjs().startOf("day"))} /></Form.Item>
      <Form.Item name="description" label="Nội dung" rules={[{ required: true, whitespace: true, max: 500 }]}><Input.TextArea rows={3} maxLength={500} /></Form.Item>
      <Button type="primary" htmlType="submit" loading={create.isPending}>Lưu lịch</Button>
    </Form></Modal>
    <Modal title="Hoàn tất công việc" open={Boolean(completeRecord)} onCancel={() => setCompleteRecord(null)} onOk={() => finishForm.submit()} confirmLoading={complete.isPending} destroyOnClose><Form form={finishForm} layout="vertical" onFinish={(values) => completeRecord && complete.mutate({ row: completeRecord, values })}>
      <Form.Item name="outcome" label="Kết quả thực hiện" rules={[{ required: true, whitespace: true, max: 500 }]}><Input.TextArea rows={3} maxLength={500} /></Form.Item>
      {completeRecord?.kind === "CALIBRATION" && <Form.Item name="next_due_date" label="Hạn hiệu chuẩn tiếp theo"><DatePicker className="date-input" disabledDate={(date) => date.isBefore(dayjs().startOf("day"))} /></Form.Item>}
    </Form></Modal>
  </div>;
}
