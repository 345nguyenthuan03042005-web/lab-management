import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Button, DatePicker, Form, Input, InputNumber, Modal, Select, Space, Table, Tag, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs, { type Dayjs } from "dayjs";
import { httpClient } from "../../shared/api/httpClient";
import { getApiErrorMessage } from "../../shared/api/apiError";
import type { ApiPage } from "../../shared/api/api.types";

type Lab = { id: number; code: string; name: string; capacity: number };
type Booking = { id: number; lab: number; lab_name: string; requester: number; requester_name: string; title: string; purpose: string; start_at: string; end_at: string; attendees: number; status: string; review_note: string };
type Values = { lab: number; title: string; purpose: string; interval: [Dayjs, Dayjs]; attendees: number };

export default function LabBookingsPage({ permissions }: { permissions: string[] }) {
  const canReview = permissions.includes("lab_bookings.review");
  const canCancelAny = permissions.includes("lab_bookings.cancel_any");
  const [open, setOpen] = useState(false);
  const [form] = Form.useForm<Values>();
  const [api, holder] = message.useMessage();
  const client = useQueryClient();
  const labs = useQuery({ queryKey: ["labs"], queryFn: async () => (await httpClient.get<ApiPage<Lab>>("/labs/")).data });
  const bookings = useQuery({ queryKey: ["lab-bookings"], queryFn: async () => (await httpClient.get<ApiPage<Booking>>("/labs/bookings/?ordering=start_at&page_size=100")).data });
  const refresh = () => { void client.invalidateQueries({ queryKey: ["lab-bookings"] }); };
  const create = useMutation({ mutationFn: (values: Values) => httpClient.post("/labs/bookings/", { lab: values.lab, title: values.title, purpose: values.purpose, start_at: values.interval[0].toISOString(), end_at: values.interval[1].toISOString(), attendees: values.attendees }), onSuccess: () => { setOpen(false); form.resetFields(); refresh(); api.success("Đã gửi đăng ký sử dụng phòng."); }, onError: (error) => api.error(getApiErrorMessage(error, "Không thể gửi đăng ký.")) });
  const review = useMutation({ mutationFn: ({ row, action }: { row: Booking; action: "approve" | "reject" }) => httpClient.post(`/labs/bookings/${row.id}/${action}/`), onSuccess: () => { refresh(); api.success("Đã cập nhật yêu cầu đặt phòng."); }, onError: (error) => api.error(getApiErrorMessage(error, "Không thể xử lý yêu cầu.")) });
  const cancel = useMutation({ mutationFn: (row: Booking) => httpClient.delete(`/labs/bookings/${row.id}/`), onSuccess: () => { refresh(); api.success("Đã hủy yêu cầu."); }, onError: (error) => api.error(getApiErrorMessage(error, "Không thể hủy yêu cầu.")) });
  const status: Record<string, { label: string; color: string }> = { PENDING: { label: "Chờ duyệt", color: "gold" }, APPROVED: { label: "Đã duyệt", color: "green" }, REJECTED: { label: "Từ chối", color: "red" }, CANCELLED: { label: "Đã hủy", color: "default" } };
  const columns: ColumnsType<Booking> = [
    { title: "Phòng", dataIndex: "lab_name" },
    { title: "Nội dung", render: (_, row) => <><b>{row.title}</b><div>{row.purpose}</div></> },
    { title: "Người đăng ký", dataIndex: "requester_name" },
    { title: "Thời gian", render: (_, row) => <>{dayjs(row.start_at).format("DD/MM/YYYY HH:mm")}<div>đến {dayjs(row.end_at).format("DD/MM/YYYY HH:mm")}</div></> },
    { title: "Số người", dataIndex: "attendees" },
    { title: "Trạng thái", dataIndex: "status", render: (value: string) => <Tag color={status[value]?.color}>{status[value]?.label ?? value}</Tag> },
    { title: "Thao tác", render: (_, row) => <Space wrap>{canReview && row.status === "PENDING" && <><Button size="small" type="primary" loading={review.isPending} onClick={() => review.mutate({ row, action: "approve" })}>Duyệt</Button><Button size="small" danger onClick={() => review.mutate({ row, action: "reject" })}>Từ chối</Button></>}{(row.status === "PENDING" || (canCancelAny && row.status === "APPROVED")) && <Button size="small" danger onClick={() => cancel.mutate(row)}>{row.status === "APPROVED" ? "Hủy lịch đã duyệt" : "Hủy"}</Button>}</Space> },
  ];
  return <div className="page-stack">{holder}<div className="page-title-row"><div><div className="overline">LAB SPACE / RESERVATIONS</div><h1>Lịch sử dụng phòng</h1><p>Đăng ký lịch nghiên cứu, kiểm tra sức chứa và tránh trùng khung giờ.</p></div><Button type="primary" onClick={() => setOpen(true)}>Đăng ký phòng</Button></div>
    {(bookings.isError || labs.isError) && <Alert type="error" showIcon message="Không thể tải dữ liệu đăng ký phòng." />}
    <Table rowKey="id" loading={bookings.isLoading} columns={columns} dataSource={bookings.data?.results ?? []} scroll={{ x: 950 }} pagination={{ pageSize: 10 }} locale={{ emptyText: "Chưa có đăng ký sử dụng phòng" }} />
    <Modal title="Đăng ký sử dụng phòng Lab" open={open} onCancel={() => setOpen(false)} footer={null} destroyOnClose><Form form={form} layout="vertical" onFinish={(values) => create.mutate(values)}>
      <Form.Item name="lab" label="Phòng Lab" rules={[{ required: true }]}><Select loading={labs.isLoading} options={labs.data?.results.map((lab) => ({ value: lab.id, label: `${lab.code} · ${lab.name} (sức chứa ${lab.capacity})` }))} /></Form.Item>
      <Form.Item name="title" label="Tên hoạt động" rules={[{ required: true, whitespace: true, max: 180 }]}><Input maxLength={180} /></Form.Item>
      <Form.Item name="purpose" label="Mục đích" rules={[{ required: true, whitespace: true, max: 500 }]}><Input.TextArea rows={3} maxLength={500} /></Form.Item>
      <Form.Item name="interval" label="Thời gian sử dụng" rules={[{ required: true }]}><DatePicker.RangePicker showTime format="DD/MM/YYYY HH:mm" className="date-input" disabledDate={(date) => date.isBefore(dayjs().startOf("day"))} /></Form.Item>
      <Form.Item name="attendees" label="Số người tham gia" initialValue={1} rules={[{ required: true }]}><InputNumber min={1} className="date-input" /></Form.Item>
      <Button type="primary" htmlType="submit" loading={create.isPending}>Gửi đăng ký</Button>
    </Form></Modal>
  </div>;
}
