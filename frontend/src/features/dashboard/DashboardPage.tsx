import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Alert, Card, Skeleton, Table, Tag, Typography } from "antd";
import { ArrowUpOutlined, CalendarOutlined, CheckCircleOutlined, ClockCircleOutlined, LaptopOutlined, SyncOutlined, WarningOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import { httpClient } from "../../shared/api/httpClient";
import type { Borrowing, DashboardData } from "../../shared/api/api.types";
import type { ColumnsType } from "antd/es/table";

const statusColor: Record<string, string> = { PENDING: "gold", APPROVED: "blue", BORROWED: "cyan", RETURNED: "green", OVERDUE: "red", CANCELLED: "default", REJECTED: "volcano" };
const columns: ColumnsType<Borrowing> = [
  { title: "MÃ PHIẾU", dataIndex: "code", render: (code: string) => <span className="mono-code">{code}</span> },
  { title: "THIẾT BỊ", dataIndex: "equipment_name", render: (name: string, row) => <div className="table-equipment"><b>{name}</b><small>{row.equipment_code}</small></div> },
  { title: "NGÀY MƯỢN", dataIndex: "borrow_date", render: (value: string) => dayjs(value).format("DD/MM/YYYY") },
  { title: "HẠN TRẢ", dataIndex: "due_date", render: (value: string, row) => <span className={dayjs(value).isBefore(dayjs(), "day") && ["BORROWED", "OVERDUE"].includes(row.status) ? "text-danger" : ""}>{dayjs(value).format("DD/MM/YYYY")}</span> },
  { title: "TRẠNG THÁI", dataIndex: "status", render: (status: string, row) => <Tag color={statusColor[status] ?? "default"}>{row.status_display}</Tag> },
];

function TrendChart({ values }: { values: { month: string; total: number }[] }) {
  const data = useMemo(() => Array.from({ length: 6 }, (_, index) => {
    const month = dayjs().subtract(5 - index, "month");
    const match = values.find((item) => dayjs(item.month).isSame(month, "month"));
    return { label: month.format("MM/YY"), count: match?.total ?? 0 };
  }), [values]);
  const max = Math.max(4, ...data.map((item) => item.count));
  const points = data.map((item, index) => `${28 + index * 94},${142 - (item.count / max) * 102}`).join(" ");
  const area = `28,142 ${points} 498,142`;
  return <div className="chart-wrap"><div className="chart-legend"><span><i /> Số phiếu mượn</span><small>6 tháng gần nhất</small></div><svg viewBox="0 0 530 180" role="img" aria-label="Biểu đồ số phiếu mượn theo tháng" className="trend-chart"><defs><linearGradient id="chart-fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#16877b" stopOpacity=".18"/><stop offset="1" stopColor="#16877b" stopOpacity="0"/></linearGradient></defs>{[40, 74, 108, 142].map((y) => <g key={y}><line x1="28" x2="498" y1={y} y2={y} stroke="#edf1f0" strokeDasharray="3 5"/><text x="4" y={y + 3} className="axis-label">{Math.round((142 - y) / 102 * max)}</text></g>)}<polygon points={area} fill="url(#chart-fill)"/><polyline points={points} fill="none" stroke="#16877b" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/>{data.map((item, index) => { const x = 28 + index * 94; const y = 142 - (item.count / max) * 102; return <g key={item.label}><circle cx={x} cy={y} r="4" fill="#fff" stroke="#16877b" strokeWidth="2.5"/><text x={x} y="168" textAnchor="middle" className="axis-label">{item.label}</text></g>; })}</svg></div>;
}

export default function DashboardPage({ onViewAll }: { onViewAll: () => void }) {
  const dashboard = useQuery({ queryKey: ["dashboard"], queryFn: async () => (await httpClient.get<DashboardData>("/dashboard/")).data, refetchInterval: 60000 });
  const data = dashboard.data;
  const stats = data?.stats;
  const total = data?.status_distribution.reduce((sum, item) => sum + item.total, 0) || 1;
  const cards = [
    { label: "Tổng phiếu mượn", value: stats?.requests ?? 0, icon: <SyncOutlined />, tone: "mint", hint: "Tất cả yêu cầu" },
    { label: "Chờ phê duyệt", value: stats?.pending ?? 0, icon: <ClockCircleOutlined />, tone: "amber", hint: "Đang chờ xử lý" },
    { label: "Đang sử dụng", value: stats?.active ?? 0, icon: <LaptopOutlined />, tone: "blue", hint: "Đã được duyệt" },
    { label: "Thiết bị sẵn sàng", value: stats?.available_equipment ?? 0, icon: <CheckCircleOutlined />, tone: "violet", hint: `trên ${stats?.equipment ?? 0} thiết bị` },
  ];
  return <div className="page-stack">
    <div className="page-title-row"><div><div className="overline">WORKSPACE / OVERVIEW</div><Typography.Title level={2}>Tổng quan</Typography.Title><Typography.Text type="secondary">Chào mừng bạn trở lại. Đây là tình hình hoạt động của phòng Lab.</Typography.Text></div><div className="date-chip"><CalendarOutlined/>{dayjs().format("DD MMMM YYYY")}</div></div>
    {dashboard.isError && <Alert type="error" showIcon message="Không thể tải dữ liệu dashboard" description="Kiểm tra kết nối API hoặc đăng nhập lại." />}
    <div className="metric-grid">{cards.map((card) => <Card key={card.label} className="metric-card" bordered={false}><div className="metric-top"><span>{card.label}</span><span className={`metric-icon ${card.tone}`}>{card.icon}</span></div>{dashboard.isLoading ? <Skeleton.Input active size="large"/> : <><b className="metric-value">{card.value}</b><div className="metric-hint"><span className="metric-dot"/>{card.hint}</div></>}</Card>)}</div>
    <div className="overview-grid"><Card className="panel-card chart-panel" bordered={false}><div className="panel-heading"><div><span className="panel-kicker">HOẠT ĐỘNG</span><Typography.Title level={4}>Lượt mượn theo thời gian</Typography.Title><Typography.Text type="secondary">Xu hướng yêu cầu mượn thiết bị</Typography.Text></div><span className="chart-badge"><ArrowUpOutlined/> 6 tháng</span></div>{dashboard.isLoading ? <Skeleton active paragraph={{ rows: 4 }}/> : <TrendChart values={data?.monthly_requests ?? []}/>}</Card>
      <Card className="panel-card status-panel" bordered={false}><div className="panel-heading"><div><span className="panel-kicker">TRẠNG THÁI</span><Typography.Title level={4}>Phiếu mượn</Typography.Title><Typography.Text type="secondary">Phân bổ theo trạng thái</Typography.Text></div></div>{dashboard.isLoading ? <Skeleton active paragraph={{ rows: 4 }}/> : <><div className="status-total"><b>{stats?.requests ?? 0}</b><span>Tổng yêu cầu</span></div><div className="status-track">{data?.status_distribution.map((item) => <i key={item.status} style={{ width: `${item.total / total * 100}%` }} className={`segment segment-${item.status.toLowerCase()}`} />)}</div><div className="status-legend">{[{ key: "PENDING", name: "Chờ duyệt", color: "#d99a31" }, { key: "APPROVED", name: "Đã duyệt", color: "#5b8def" }, { key: "BORROWED", name: "Đang mượn", color: "#1aa592" }, { key: "OVERDUE", name: "Quá hạn", color: "#df6565" }].map((entry) => <div key={entry.key}><span className="legend-name"><i style={{ background: entry.color }}/>{entry.name}</span><b>{data?.status_distribution.find((item) => item.status === entry.key)?.total ?? 0}</b></div>)}</div></>}</Card>
    </div>
    <Card className="panel-card recent-panel" bordered={false}><div className="panel-heading recent-heading"><div><span className="panel-kicker">MỚI CẬP NHẬT</span><Typography.Title level={4}>Phiếu mượn gần đây</Typography.Title><Typography.Text type="secondary">Theo dõi yêu cầu mượn thiết bị mới nhất</Typography.Text></div><button className="text-action" onClick={onViewAll}>Xem tất cả <ArrowUpOutlined/></button></div>{dashboard.isLoading ? <Skeleton active paragraph={{ rows: 4 }}/> : <Table<Borrowing> rowKey="id" dataSource={data?.recent_borrowings ?? []} columns={columns} pagination={false} locale={{ emptyText: <div className="table-empty"><WarningOutlined/>Chưa có phiếu mượn nào</div>}}/>}</Card>
  </div>;
}
