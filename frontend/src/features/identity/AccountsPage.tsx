import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Avatar, Button, Descriptions, Empty, Input, Modal, Pagination, Select, Spin, Tag, message } from "antd";
import { SearchOutlined, TeamOutlined } from "@ant-design/icons";
import { getApiErrorMessage } from "../../shared/api/apiError";
import type { ApiPage, CurrentUser } from "../../shared/api/api.types";
import { httpClient } from "../../shared/api/httpClient";
import "./accounts.css";

type Account = {
  id: number;
  username: string;
  full_name: string;
  email: string;
  is_active: boolean;
  is_superuser: boolean;
  date_joined: string;
  profile: { role_id: number; role_name: string } | null;
};

type AccountRole = {
  id: number;
  name: string;
  permissions: { code: string; name: string; module: string }[];
};

const pageSize = 20;
const dateFormat = new Intl.DateTimeFormat("vi-VN", { dateStyle: "medium" });

function roleLabel(name: string) {
  return name === "LabSpace Administrator" ? "Quản trị viên LabSpace" : name;
}

function AccountStatus({ account }: { account: Account }) {
  return <Tag bordered={false} color={account.is_active ? "success" : "default"}>
    {account.is_active ? "Hoạt động" : "Không hoạt động"}
  </Tag>;
}

export default function AccountsPage({ user }: { user: CurrentUser }) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [accountId, setAccountId] = useState<number>();
  const [roleId, setRoleId] = useState<number>();
  const queryClient = useQueryClient();
  const [feedback, contextHolder] = message.useMessage();
  const mayAssign = user.is_superuser && user.permissions.includes("identity.users.assign_role");

  const accounts = useQuery({
    queryKey: ["admin-accounts", "list", page, search, status],
    queryFn: async ({ signal }) => (await httpClient.get<ApiPage<Account>>("/identity/users/", {
      params: { page, page_size: pageSize, search: search || undefined, is_active: status || undefined },
      signal,
    })).data,
  });
  const detail = useQuery({
    queryKey: ["admin-accounts", "detail", accountId],
    enabled: accountId !== undefined,
    queryFn: async ({ signal }) => (await httpClient.get<Account>(`/identity/users/${accountId}/`, { signal })).data,
  });
  const account = detail.data;
  const canEdit = mayAssign && !!account?.is_active && !!account.profile && !account.is_superuser && account.id !== user.id;
  const roles = useQuery({
    queryKey: ["admin-account-roles", user.id],
    enabled: canEdit,
    queryFn: async ({ signal }) => (await httpClient.get<{ results: AccountRole[] }>("/identity/roles/", { signal })).data.results,
  });
  const selectedRole = roles.data?.find((role) => role.id === (roleId ?? account?.profile?.role_id));
  const assignment = useMutation({
    mutationFn: ({ accountId, roleId }: { accountId: number; roleId: number }) =>
      httpClient.post(`/identity/users/${accountId}/assign-role/`, { role_id: roleId }),
    onSuccess: () => {
      closeAccount();
      void queryClient.invalidateQueries({ queryKey: ["admin-accounts"] });
      feedback.success("Đã cập nhật vai trò của tài khoản.");
    },
  });

  function closeAccount() {
    setAccountId(undefined);
    setRoleId(undefined);
    assignment.reset();
  }

  function setFilter(value: string, update: (value: string) => void) {
    update(value);
    setPage(1);
  }

  const rows = accounts.data?.results ?? [];

  return <section className="page-stack accounts-page">
    {contextHolder}
    <header className="accounts-heading">
      <span className="accounts-heading-icon"><TeamOutlined /></span>
      <div><h1>Quản lý tài khoản</h1><p>Tra cứu hồ sơ, trạng thái và vai trò của thành viên LabSpace.</p></div>
    </header>

    <div className="accounts-panel">
      <div className="accounts-filters">
        <Input aria-label="Tìm tài khoản" prefix={<SearchOutlined />} value={search} allowClear
          maxLength={150} onChange={(event) => setFilter(event.target.value, setSearch)}
          placeholder="Tìm theo họ tên, tên đăng nhập hoặc email" />
        <Select aria-label="Trạng thái tài khoản" value={status} onChange={(value) => setFilter(value, setStatus)}
          options={[{ value: "", label: "Tất cả trạng thái" }, { value: "true", label: "Hoạt động" }, { value: "false", label: "Không hoạt động" }]} />
        {accounts.data && <span className="accounts-count" aria-live="polite">{accounts.data.count} tài khoản</span>}
      </div>
      {accounts.isError ? <Alert type="error" showIcon
        message={getApiErrorMessage(accounts.error, "Không thể tải danh sách tài khoản.")}
        action={<Button size="small" onClick={() => void accounts.refetch()}>Thử lại</Button>}
      /> : <Spin spinning={accounts.isFetching}>
        <div className="accounts-column-labels" aria-hidden="true">
          <span>Tài khoản</span><span>Email</span><span>Vai trò</span><span>Trạng thái</span><span>Thao tác</span>
        </div>
        {rows.length > 0 ? <ul className="accounts-list" aria-label="Danh sách tài khoản">
          {rows.map((row) => <li key={row.id} className="accounts-row">
            <div className="accounts-person">
              <Avatar aria-hidden="true" className="user-avatar">{row.full_name.charAt(0).toUpperCase()}</Avatar>
              <div><strong>{row.full_name}</strong><span>@{row.username}</span></div>
            </div>
            <span className="accounts-email">{row.email || "Chưa có email"}</span>
            <span className="accounts-role">{row.profile ? roleLabel(row.profile.role_name) : "Chưa có vai trò"}</span>
            <div className="accounts-status"><AccountStatus account={row} /></div>
            <Button className="accounts-open" size="small" aria-label={`Chi tiết tài khoản ${row.username}`}
              onClick={() => setAccountId(row.id)}>Chi tiết</Button>
          </li>)}
        </ul> : !accounts.isFetching && <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Không tìm thấy tài khoản" />}
      </Spin>}
      {(accounts.data?.count ?? 0) > pageSize && <div className="accounts-pagination">
        <Pagination current={page} pageSize={pageSize} total={accounts.data?.count} showSizeChanger={false} onChange={setPage} />
      </div>}
    </div>

    <Modal title="Chi tiết tài khoản" open={accountId !== undefined} onCancel={closeAccount}
      closable={!assignment.isPending} maskClosable={!assignment.isPending} keyboard={!assignment.isPending}
      width={590} destroyOnHidden footer={[
        <Button key="close" disabled={assignment.isPending} onClick={closeAccount}>Đóng</Button>,
        ...(canEdit ? [<Button key="save" type="primary" loading={assignment.isPending}
          disabled={!account || !roleId || !selectedRole || account.profile?.role_id === roleId}
          onClick={() => { if (account && roleId) assignment.mutate({ accountId: account.id, roleId }); }}>Lưu vai trò</Button>] : []),
      ]}>
      {detail.isError ? <Alert type="error" showIcon message={getApiErrorMessage(detail.error, "Không thể tải hồ sơ tài khoản.")} /> :
        !account ? <div className="accounts-detail-loading"><Spin /></div> : <div className="accounts-detail">
          <Descriptions column={1} size="small" items={[
            { key: "name", label: "Họ và tên", children: account.full_name },
            { key: "username", label: "Tên đăng nhập", children: account.username },
            { key: "email", label: "Email", children: account.email || "Chưa có email" },
            { key: "date", label: "Ngày tạo", children: dateFormat.format(new Date(account.date_joined)) },
            { key: "status", label: "Trạng thái", children: <AccountStatus account={account} /> },
            { key: "role", label: "Vai trò hiện tại", children: account.profile ? roleLabel(account.profile.role_name) : "Chưa có vai trò" },
          ]} />

          {mayAssign && !canEdit && <Alert type="info" showIcon message={
            account.id === user.id ? "Bạn không thể đổi vai trò của chính mình." :
            account.is_superuser ? "Vai trò của tài khoản quản trị đặc biệt được bảo vệ." :
            !account.is_active ? "Tài khoản phải hoạt động trước khi được gán vai trò." :
            "Tài khoản cần có hồ sơ LabSpace trước khi được gán vai trò."
          } />}
          {canEdit && <div className="accounts-role-editor">
            <label htmlFor="account-role-picker">Gán vai trò</label>
            <Select id="account-role-picker" aria-label="Gán vai trò" value={selectedRole?.id}
              loading={roles.isFetching} disabled={roles.isError || assignment.isPending}
              placeholder="Chọn vai trò" options={roles.data?.map((role) => ({ value: role.id, label: roleLabel(role.name) }))}
              onChange={(value) => { assignment.reset(); setRoleId(value); }} />
            {roles.isError && <Alert type="error" showIcon
              message={getApiErrorMessage(roles.error, "Không thể tải danh sách vai trò.")}
              action={<Button size="small" onClick={() => void roles.refetch()}>Thử lại</Button>} />}
            {selectedRole && <details className="accounts-permissions">
              <summary>Quyền trong vai trò ({selectedRole.permissions.length})</summary>
              {selectedRole.permissions.length ? <ul>{selectedRole.permissions.map((permission) =>
                <li key={permission.code}>{permission.name}{permission.module ? <span>{permission.module}</span> : null}</li>
              )}</ul> : <p>Vai trò này chưa có quyền.</p>}
            </details>}
          </div>}
          {assignment.isError && <Alert type="error" showIcon message={getApiErrorMessage(assignment.error, "Không thể cập nhật vai trò.")} />}
        </div>}
    </Modal>
  </section>;
}
