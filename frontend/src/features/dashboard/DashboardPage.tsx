import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Alert, Button, Card, Skeleton, Table, Tag, Typography } from "antd";
import {
  ArrowRightOutlined,
  CalendarOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  ExperimentOutlined,
  LaptopOutlined,
  PlusOutlined,
  SwapOutlined,
  WarningOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import { httpClient } from "../../shared/api/httpClient";
import type { Borrowing, CurrentUser, DashboardData } from "../../shared/api/api.types";
import type { ColumnsType } from "antd/es/table";

const statusColor: Record<string, string> = {
  PENDING: "gold", APPROVED: "blue", BORROWED: "cyan", RETURNED: "green",
  OVERDUE: "red", CANCELLED: "default", REJECTED: "volcano",
};

const statusNames: Record<string, string> = {
  PENDING: "Chờ duyệt", APPROVED: "Đã duyệt", BORROWED: "Đang mượn",
  OVERDUE: "Quá hạn", RETURNED: "Đã trả", CANCELLED: "Đã hủy", REJECTED: "Từ chối",
};
const statusDots: Record<string, string> = {
  PENDING: "#d99a31", APPROVED: "#5b8def", BORROWED: "#1aa592",
  OVERDUE: "#df6565", RETURNED: "#75b482", CANCELLED: "#aeb9b5", REJECTED: "#d87a6b",
};

const columns: ColumnsType<Borrowing> = [
  { title: "MÃ PHIẾU", dataIndex: "code", render: (code: string) => <span className="mono-code">{code}</span> },
  { title: "THIẾT BỊ", dataIndex: "equipment_name", render: (name: string, row) => <div className="table-equipment"><b>{name}</b><small>{row.equipment_code}</small></div> },
  { title: "NGÀY MƯỢN", dataIndex: "borrow_date", render: (value: string) => dayjs(value).format("DD/MM/YYYY") },
  { title: "HẠN TRẢ", dataIndex: "due_date", render: (value: string, row) => <span className={dayjs(value).isBefore(dayjs(), "day") && ["BORROWED", "OVERDUE"].includes(row.status) ? "text-danger" : ""}>{dayjs(value).format("DD/MM/YYYY")}</span> },
  { title: "TRẠNG THÁI", dataIndex: "status", render: (status: string) => <Tag color={statusColor[status] ?? "default"}>{statusNames[status] ?? status}</Tag> },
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

  return <div className="chart-wrap">
    <div className="chart-legend"><span><i /> Số phiếu mượn</span><small>6 tháng gần nhất</small></div>
    <svg viewBox="0 0 530 180" role="img" aria-label="Biểu đồ số phiếu mượn theo tháng" className="trend-chart">
      <defs><linearGradient id="chart-fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#38c5a0" stopOpacity=".23"/><stop offset="1" stopColor="#38c5a0" stopOpacity="0"/></linearGradient></defs>
      {[40, 74, 108, 142].map((y) => <g key={y}><line x1="28" x2="498" y1={y} y2={y} stroke="#edf1f0" strokeDasharray="3 5"/><text x="4" y={y + 3} className="axis-label">{Math.round((142 - y) / 102 * max)}</text></g>)}
      <polygon points={area} fill="url(#chart-fill)"/><polyline points={points} fill="none" stroke="#28a98e" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/>
      {data.map((item, index) => { const x = 28 + index * 94; const y = 142 - (item.count / max) * 102; return <g key={item.label}><circle cx={x} cy={y} r="4" fill="#fff" stroke="#28a98e" strokeWidth="2.5"/><text x={x} y="168" textAnchor="middle" className="axis-label">{item.label}</text></g>; })}
    </svg>
    <div className="chart-data-list" aria-label="Số phiếu theo tháng">{data.map((item) => <span key={item.label}>{item.label}: <b>{item.count}</b></span>)}</div>
  </div>;
}

type Props = { user: CurrentUser; onViewAll: () => void; onCreate: () => void };

export default function DashboardPage({ user, onViewAll, onCreate }: Props) {
  const dashboard = useQuery({ queryKey: ["dashboard"], queryFn: async () => (await httpClient.get<DashboardData>("/dashboard/")).data, refetchInterval: 60000 });
  const data = dashboard.data;
  const stats = data?.stats;
  const total = data?.status_distribution.reduce((sum, item) => sum + item.total, 0) || 1;
  const firstName = user.full_name.trim().split(/\s+/).at(-1) || user.username;
  const cards = [
    { label: "Tổng phiếu mượn", value: stats?.requests ?? 0, icon: <SwapOutlined />, tone: "mint", note: "Tất cả yêu cầu đã gửi" },
    { label: "Chờ phê duyệt", value: stats?.pending ?? 0, icon: <ClockCircleOutlined />, tone: "amber", note: "Đang chờ quản lý xử lý" },
    { label: "Phiếu đang hoạt động", value: stats?.active ?? 0, icon: <LaptopOutlined />, tone: "blue", note: "Đã duyệt, đang mượn hoặc quá hạn" },
    { label: "Thiết bị sẵn sàng", value: stats?.available_equipment ?? 0, icon: <CheckCircleOutlined />, tone: "violet", note: `Trong tổng số ${stats?.equipment ?? 0} thiết bị` },
  ];

  return <div className="page-stack dashboard-stack">
    <section className="dashboard-hero">
      <div className="hero-copy">
        <span className="hero-eyebrow"><ExperimentOutlined /> LABSPACE · RESEARCH OPERATIONS</span>
        <h1>Xin chào, {firstName}<span>.</span></h1>
        <p>Mọi nguồn lực nghiên cứu của bạn, được kết nối trong một không gian.</p>
        <div className="hero-actions"><Button type="primary" icon={<PlusOutlined />} onClick={onCreate}>Tạo yêu cầu mượn</Button><Button className="hero-secondary" onClick={onViewAll}>Theo dõi phiếu <ArrowRightOutlined /></Button></div>
      </div>
      <div className="hero-side">
        <div className="hero-date"><CalendarOutlined />{new Intl.DateTimeFormat("vi-VN", { weekday: "long", day: "2-digit", month: "long", year: "numeric" }).format(new Date())}</div>
        <div className="hero-equipment-art" aria-hidden="true"><div className="hero-ring hero-ring-one"/><div className="hero-ring hero-ring-two"/><div className="hero-flask"><span/></div><i className="hero-star hero-star-one"/><i className="hero-star hero-star-two"/></div>
        <div className="hero-footnote"><span className="hero-live-dot"/>DỮ LIỆU ĐƯỢC LÀM MỚI MỖI PHÚT</div>
      </div>
    </section>

    {dashboard.isError && <Alert type="error" showIcon message="Không thể tải dữ liệu tổng quan" description="Kiểm tra kết nối API hoặc đăng nhập lại." />}

    <section className="dashboard-section">
      <div className="section-heading"><div><span className="section-kicker">LAB AT A GLANCE</span><h2>Toàn cảnh phòng Lab</h2></div><span className="section-caption">Chỉ số vận hành cập nhật trực tiếp</span></div>
      <div className="metric-grid">{cards.map((card, index) => <Card key={card.label} className={`metric-card metric-card-${card.tone}`} bordered={false}><div className="metric-top"><span>{card.label}</span><span className={`metric-icon ${card.tone}`}>{card.icon}</span></div>{dashboard.isLoading ? <Skeleton.Input active size="large"/> : <><div className="metric-value-row"><b className="metric-value">{card.value}</b><span className="metric-index">0{index + 1}</span></div><div className="metric-hint"><span className="metric-dot"/>{card.note}</div></>}</Card>)}</div>
    </section>

    <div className="overview-grid"><Card className="panel-card chart-panel" bordered={false}><div className="panel-heading"><div><span className="panel-kicker">HOẠT ĐỘNG</span><Typography.Title level={4}>Nhu cầu sử dụng thiết bị</Typography.Title><Typography.Text type="secondary">Lượt gửi yêu cầu mượn theo thời gian</Typography.Text></div><span className="chart-badge">6 tháng gần nhất</span></div>{dashboard.isLoading ? <Skeleton active paragraph={{ rows: 4 }}/> : <TrendChart values={data?.monthly_requests ?? []}/>}</Card>
      <Card className="panel-card status-panel" bordered={false}><div className="panel-heading"><div><span className="panel-kicker">TRẠNG THÁI PHIẾU</span><Typography.Title level={4}>Tiến độ xử lý</Typography.Title><Typography.Text type="secondary">Phân bổ các yêu cầu mượn</Typography.Text></div></div>{dashboard.isLoading ? <Skeleton active paragraph={{ rows: 4 }}/> : <><div className="status-total"><b>{stats?.requests ?? 0}</b><span>Tổng yêu cầu trong hệ thống</span></div><div className="status-track" role="img" aria-label="Phân bổ trạng thái phiếu mượn">{data?.status_distribution.map((item) => <i key={item.status} style={{ width: `${item.total / total * 100}%` }} className={`segment segment-${item.status.toLowerCase()}`} />)}</div><div className="status-legend">{data?.status_distribution.map((item) => <div key={item.status}><span className="legend-name"><i style={{ background: statusDots[item.status] ?? "#aeb9b5" }}/>{statusNames[item.status] ?? item.status}</span><b>{item.total}</b></div>)}</div></>}</Card>
    </div>

    <Card className="panel-card recent-panel" bordered={false}><div className="panel-heading recent-heading"><div><span className="panel-kicker">CẬP NHẬT MỚI NHẤT</span><Typography.Title level={4}>Yêu cầu mượn gần đây</Typography.Title><Typography.Text type="secondary">Theo dõi các hoạt động mới nhất trong phòng Lab</Typography.Text></div><Button type="text" className="text-action" onClick={onViewAll}>Tất cả phiếu <ArrowRightOutlined /></Button></div>{dashboard.isLoading ? <Skeleton active paragraph={{ rows: 4 }}/> : <Table<Borrowing> rowKey="id" dataSource={data?.recent_borrowings ?? []} columns={columns} pagination={false} locale={{ emptyText: <div className="table-empty"><WarningOutlined/>Chưa có phiếu mượn nào</div>}}/>}</Card>
  </div>;
}
