-- LabSpace reference schema and sample data for SQL Server.
-- Django authentication uses dbo.auth_user, created by manage.py migrate.
-- Create website administrators with manage.py createsuperuser and bootstrap_labspace_admin.
USE [master];
GO
IF DB_ID(N'lab_management') IS NULL
    EXEC(N'CREATE DATABASE [lab_management] COLLATE Vietnamese_100_CI_AI');
GO
USE [lab_management];
GO

SET XACT_ABORT ON;
SET NOCOUNT ON;
SET ANSI_NULLS ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET QUOTED_IDENTIFIER ON;
SET NUMERIC_ROUNDABORT OFF;

BEGIN TRY
    BEGIN TRANSACTION;
    DECLARE @schema_lock INT;
    EXEC @schema_lock = sys.sp_getapplock
        @Resource = N'LabSpaceReferenceSchema',
        @LockMode = 'Exclusive',
        @LockOwner = 'Transaction',
        @LockTimeout = 10000;
    IF @schema_lock < 0
        THROW 50001, N'Could not lock the LabSpace schema for setup.', 1;

    -- SQL Server disallows multiple cascading paths to a table.
    -- The affected foreign keys retain referential checks and reject key changes
    -- that would require both paths to cascade.
    -- =========================================================
    -- CO SO DU LIEU QUAN LY PHONG LAB VA THIET BI NGHIEN CUU
    -- =========================================================

    -- =========================================================
    -- 1. KHOA
    -- =========================================================
    IF OBJECT_ID(N'dbo.KHOA', N'U') IS NULL
        CREATE TABLE dbo.KHOA (
            MaKhoa NVARCHAR(10) PRIMARY KEY,
            TenKhoa NVARCHAR(100) NOT NULL,
            SoDienThoai NVARCHAR(15) NULL,
            Email NVARCHAR(254) NULL
        );

    -- =========================================================
    -- 2. NGUOI_DUNG
    -- =========================================================
    IF OBJECT_ID(N'dbo.NGUOI_DUNG', N'U') IS NULL
        CREATE TABLE dbo.NGUOI_DUNG (
            MaNguoiDung NVARCHAR(10) PRIMARY KEY,
            HoTen NVARCHAR(100) NOT NULL,
            NgaySinh DATE NULL,
            GioiTinh NVARCHAR(30) NULL CHECK (GioiTinh IN (N'Nam',N'Nữ',N'Khác',N'Không tiết lộ')),
            Email NVARCHAR(254) NULL,
            SoDienThoai NVARCHAR(15) NULL,
            LoaiNguoiDung NVARCHAR(30) NOT NULL CHECK (LoaiNguoiDung IN (N'Sinh viên',N'Giảng viên',N'Nhân viên',N'Quản trị viên')),
            MaKhoa NVARCHAR(10) NULL,
            CONSTRAINT FK_ND_KHOA FOREIGN KEY (MaKhoa)
              REFERENCES dbo.KHOA(MaKhoa)
              ON UPDATE CASCADE ON DELETE SET NULL
        );

    -- =========================================================
    -- 3. VAI_TRO
    -- =========================================================
    IF OBJECT_ID(N'dbo.VAI_TRO', N'U') IS NULL
        CREATE TABLE dbo.VAI_TRO (
            MaVaiTro INT IDENTITY(1, 1) PRIMARY KEY,
            TenVaiTro NVARCHAR(30) NOT NULL UNIQUE,
            MoTa NVARCHAR(255) NULL
        );

    -- =========================================================
    -- 4. QUYEN_HAN
    -- =========================================================
    IF OBJECT_ID(N'dbo.QUYEN_HAN', N'U') IS NULL
        CREATE TABLE dbo.QUYEN_HAN (
            MaQuyen INT IDENTITY(1, 1) PRIMARY KEY,
            TenQuyen NVARCHAR(50) NOT NULL UNIQUE,
            MoTa NVARCHAR(255) NULL
        );

    -- =========================================================
    -- 5. VAI_TRO_QUYEN_HAN
    -- =========================================================
    IF OBJECT_ID(N'dbo.VAI_TRO_QUYEN_HAN', N'U') IS NULL
        CREATE TABLE dbo.VAI_TRO_QUYEN_HAN (
            MaVaiTro INT NOT NULL,
            MaQuyen INT NOT NULL,
            PRIMARY KEY (MaVaiTro, MaQuyen),
            CONSTRAINT FK_VTQH_VT FOREIGN KEY (MaVaiTro)
              REFERENCES dbo.VAI_TRO(MaVaiTro)
              ON UPDATE NO ACTION ON DELETE CASCADE,
            CONSTRAINT FK_VTQH_QH FOREIGN KEY (MaQuyen)
              REFERENCES dbo.QUYEN_HAN(MaQuyen)
              ON UPDATE NO ACTION ON DELETE CASCADE
        );

    -- =========================================================
    -- 6. TAI_KHOAN
    -- =========================================================
    IF OBJECT_ID(N'dbo.TAI_KHOAN', N'U') IS NULL
        CREATE TABLE dbo.TAI_KHOAN (
            MaTaiKhoan INT IDENTITY(1, 1) PRIMARY KEY,
            TenDangNhap NVARCHAR(50) NOT NULL,
            MatKhau NVARCHAR(255) NOT NULL,
            MaNguoiDung NVARCHAR(10) NOT NULL,
            MaVaiTro INT NOT NULL,
            TrangThai BIT NOT NULL DEFAULT 1,

            CONSTRAINT UQ_TAIKHOAN_TENDANGNHAP
                UNIQUE (TenDangNhap),

            CONSTRAINT UQ_TAIKHOAN_NGUOIDUNG
                UNIQUE (MaNguoiDung),

            CONSTRAINT CK_TAIKHOAN_TRANGTHAI
                CHECK (TrangThai IN (0, 1)),

            CONSTRAINT FK_TK_ND
                FOREIGN KEY (MaNguoiDung)
                REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
                ON UPDATE CASCADE ON DELETE NO ACTION,

            CONSTRAINT FK_TK_VT
                FOREIGN KEY (MaVaiTro)
                REFERENCES dbo.VAI_TRO(MaVaiTro)
                ON UPDATE NO ACTION ON DELETE NO ACTION
        );

    -- =========================================================
    -- 7. PHONG_LAB
    -- =========================================================
    IF OBJECT_ID(N'dbo.PHONG_LAB', N'U') IS NULL
        CREATE TABLE dbo.PHONG_LAB (
            MaPhong NVARCHAR(10) PRIMARY KEY,
            TenPhong NVARCHAR(100) NOT NULL,
            ViTri NVARCHAR(255) NULL,
            SucChua INT NULL,
            MoTa NVARCHAR(255) NULL,
            TrangThai NVARCHAR(30) NOT NULL DEFAULT N'Hoạt động' CHECK (TrangThai IN (N'Hoạt động',N'Tạm ngưng',N'Bảo trì')),
            CONSTRAINT CK_PHONGLAB_SUCHUA CHECK (SucChua IS NULL OR SucChua >= 0)
        );

    -- =========================================================
    -- 8. LOAI_THIET_BI
    -- =========================================================
    IF OBJECT_ID(N'dbo.LOAI_THIET_BI', N'U') IS NULL
        CREATE TABLE dbo.LOAI_THIET_BI (
            MaLoai NVARCHAR(10) PRIMARY KEY,
            TenLoai NVARCHAR(80) NOT NULL UNIQUE,
            MoTa NVARCHAR(255) NULL
        );

    -- =========================================================
    -- 9. NHA_CUNG_CAP
    -- =========================================================
    IF OBJECT_ID(N'dbo.NHA_CUNG_CAP', N'U') IS NULL
        CREATE TABLE dbo.NHA_CUNG_CAP (
            MaNCC NVARCHAR(10) PRIMARY KEY,
            TenNCC NVARCHAR(150) NOT NULL,
            DiaChi NVARCHAR(255) NULL,
            SoDienThoai NVARCHAR(15) NULL,
            Email NVARCHAR(254) NULL
        );

    -- =========================================================
    -- 10. TINH_TRANG_THIET_BI
    -- =========================================================
    IF OBJECT_ID(N'dbo.TINH_TRANG_THIET_BI', N'U') IS NULL
        CREATE TABLE dbo.TINH_TRANG_THIET_BI (
            MaTinhTrang INT IDENTITY(1, 1) PRIMARY KEY,
            TenTinhTrang NVARCHAR(40) NOT NULL UNIQUE,
            MoTa NVARCHAR(255) NULL
        );

    -- =========================================================
    -- 11. VI_TRI_THIET_BI
    -- =========================================================
    IF OBJECT_ID(N'dbo.VI_TRI_THIET_BI', N'U') IS NULL
        CREATE TABLE dbo.VI_TRI_THIET_BI (
            MaViTri NVARCHAR(10) PRIMARY KEY,
            TenViTri NVARCHAR(100) NOT NULL,
            MoTa NVARCHAR(255) NULL,
            MaPhong NVARCHAR(10) NOT NULL,
            CONSTRAINT FK_VTTHIETBI_PHONG FOREIGN KEY (MaPhong)
              REFERENCES dbo.PHONG_LAB(MaPhong)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            UNIQUE (MaPhong, TenViTri),
            CONSTRAINT UQ_VITRI_PHONG UNIQUE (MaViTri, MaPhong)
        );

    -- =========================================================
    -- 12. THIET_BI
    -- =========================================================
    IF OBJECT_ID(N'dbo.THIET_BI', N'U') IS NULL
        CREATE TABLE dbo.THIET_BI (
            MaThietBi NVARCHAR(15) PRIMARY KEY,
            TenThietBi NVARCHAR(150) NOT NULL,
            MaLoai NVARCHAR(10) NOT NULL,
            MaPhong NVARCHAR(10) NOT NULL,
            MaNCC NVARCHAR(10) NULL,
            MaTinhTrang INT NOT NULL,
            MaViTri NVARCHAR(10) NULL,
            SoSerial NVARCHAR(100) NULL,
            NgayNhap DATE NULL,
            GiaTri DECIMAL(18,2) NULL,
            HanBaoHanh DATE NULL,
            MoTa NVARCHAR(255) NULL,
            CONSTRAINT FK_TB_LOAI FOREIGN KEY (MaLoai)
              REFERENCES dbo.LOAI_THIET_BI(MaLoai)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            CONSTRAINT FK_TB_PHONG FOREIGN KEY (MaPhong)
              REFERENCES dbo.PHONG_LAB(MaPhong)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            CONSTRAINT FK_TB_NCC FOREIGN KEY (MaNCC)
              REFERENCES dbo.NHA_CUNG_CAP(MaNCC)
              ON UPDATE CASCADE ON DELETE SET NULL,
            CONSTRAINT FK_TB_TT FOREIGN KEY (MaTinhTrang)
              REFERENCES dbo.TINH_TRANG_THIET_BI(MaTinhTrang)
              ON UPDATE NO ACTION ON DELETE NO ACTION,
            -- Composite FK: a position must belong to the same room as the equipment.
            -- NO ACTION avoids setting the mandatory MaPhong column to NULL.
            CONSTRAINT FK_TB_VITRI_PHONG FOREIGN KEY (MaViTri, MaPhong)
              REFERENCES dbo.VI_TRI_THIET_BI(MaViTri, MaPhong)
              ON UPDATE NO ACTION ON DELETE NO ACTION,
            CONSTRAINT CK_THIETBI_GIATRI CHECK (GiaTri IS NULL OR GiaTri >= 0),
            CONSTRAINT CK_THIETBI_BAOHANH CHECK (HanBaoHanh IS NULL OR NgayNhap IS NULL OR HanBaoHanh >= NgayNhap),
            INDEX IX_THIETBI_PHONG_TINHTRANG NONCLUSTERED (MaPhong, MaTinhTrang),
            INDEX IX_THIETBI_LOAI NONCLUSTERED (MaLoai),
            INDEX IX_THIETBI_NGAYNHAP NONCLUSTERED (NgayNhap)
        );

    -- =========================================================
    -- 13. PHIEU_DANG_KY
    -- =========================================================
    IF OBJECT_ID(N'dbo.PHIEU_DANG_KY', N'U') IS NULL
        CREATE TABLE dbo.PHIEU_DANG_KY (
            MaDangKy INT IDENTITY(1, 1) PRIMARY KEY,
            MaNguoiDung NVARCHAR(10) NOT NULL,
            MaPhong NVARCHAR(10) NOT NULL,
            NgayDangKy DATETIME2(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
            NgaySuDung DATE NOT NULL,
            GioBatDau TIME(0) NOT NULL,
            GioKetThuc TIME(0) NOT NULL,
            MucDich NVARCHAR(255) NULL,
            TrangThai NVARCHAR(30) NOT NULL DEFAULT N'Chờ duyệt' CHECK (TrangThai IN (N'Chờ duyệt',N'Đã duyệt',N'Từ chối',N'Đã hủy',N'Hoàn thành')),
            MaNguoiDuyet NVARCHAR(10) NULL,
            NgayDuyet DATETIME2(0) NULL,
            GhiChu NVARCHAR(255) NULL,
            CONSTRAINT FK_DK_ND FOREIGN KEY (MaNguoiDung)
              REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            CONSTRAINT FK_DK_PHONG FOREIGN KEY (MaPhong)
              REFERENCES dbo.PHONG_LAB(MaPhong)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            CONSTRAINT FK_DK_NGUOIDUYET FOREIGN KEY (MaNguoiDuyet)
              REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
              ON UPDATE NO ACTION ON DELETE SET NULL,
            CONSTRAINT CK_DANGKY_GIO CHECK (GioKetThuc > GioBatDau),
            INDEX IX_DANGKY_LICH NONCLUSTERED (MaPhong, NgaySuDung, GioBatDau, GioKetThuc),
            INDEX IX_DANGKY_NGUOI_NGAY NONCLUSTERED (MaNguoiDung, NgaySuDung),
            INDEX IX_DANGKY_NGUOIDUYET NONCLUSTERED (MaNguoiDuyet, NgayDuyet)
        );

    -- =========================================================
    -- 14. PHIEU_MUON
    -- =========================================================
    IF OBJECT_ID(N'dbo.PHIEU_MUON', N'U') IS NULL
        CREATE TABLE dbo.PHIEU_MUON (
            MaPhieuMuon INT IDENTITY(1, 1) PRIMARY KEY,
            MaNguoiDung NVARCHAR(10) NOT NULL,
            MaNguoiDuyet NVARCHAR(10) NULL,
            NgayMuon DATETIME2(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
            NgayDuKienTra DATETIME2(0) NOT NULL,
            MucDichMuon NVARCHAR(255) NULL,
            TrangThai NVARCHAR(30) NOT NULL DEFAULT N'Chờ duyệt' CHECK (TrangThai IN (N'Chờ duyệt',N'Đã duyệt',N'Đang mượn',N'Đã trả',N'Quá hạn',N'Từ chối',N'Đã hủy')),
            GhiChu NVARCHAR(255) NULL,
            CONSTRAINT FK_PM_ND FOREIGN KEY (MaNguoiDung)
              REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            CONSTRAINT FK_PM_NGUOIDUYET FOREIGN KEY (MaNguoiDuyet)
              REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
              ON UPDATE NO ACTION ON DELETE SET NULL,
            CONSTRAINT CK_PHIEUMUON_HANTRA CHECK (NgayDuKienTra >= NgayMuon),
            INDEX IX_PHIEUMUON_NGUOI_TRANGTHAI NONCLUSTERED (MaNguoiDung, TrangThai),
            INDEX IX_PHIEUMUON_HANTRA NONCLUSTERED (TrangThai, NgayDuKienTra),
            INDEX IX_PHIEUMUON_NGUOIDUYET NONCLUSTERED (MaNguoiDuyet, NgayMuon)
        );

    -- =========================================================
    -- 15. CHI_TIET_PHIEU_MUON
    -- =========================================================
    IF OBJECT_ID(N'dbo.CHI_TIET_PHIEU_MUON', N'U') IS NULL
        CREATE TABLE dbo.CHI_TIET_PHIEU_MUON (
            MaPhieuMuon INT NOT NULL,
            MaThietBi NVARCHAR(15) NOT NULL,
            TinhTrangKhiMuon NVARCHAR(255) NULL,
            GhiChu NVARCHAR(255) NULL,
            PRIMARY KEY (MaPhieuMuon, MaThietBi),
            CONSTRAINT FK_CTPM_PM FOREIGN KEY (MaPhieuMuon)
              REFERENCES dbo.PHIEU_MUON(MaPhieuMuon)
              ON UPDATE NO ACTION ON DELETE CASCADE,
            CONSTRAINT FK_CTPM_TB FOREIGN KEY (MaThietBi)
              REFERENCES dbo.THIET_BI(MaThietBi)
              ON UPDATE CASCADE ON DELETE NO ACTION
        );

    -- =========================================================
    -- 16. PHIEU_TRA
    -- =========================================================
    IF OBJECT_ID(N'dbo.PHIEU_TRA', N'U') IS NULL
        CREATE TABLE dbo.PHIEU_TRA (
            MaPhieuTra INT IDENTITY(1, 1) PRIMARY KEY,
            MaPhieuMuon INT NOT NULL,
            NguoiNhan NVARCHAR(10) NULL,
            NgayTra DATETIME2(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
            GhiChu NVARCHAR(255) NULL,
            TrangThai NVARCHAR(30) NOT NULL DEFAULT N'Bình thường' CHECK (TrangThai IN (N'Bình thường',N'Trả một phần',N'Có vấn đề')),
            CONSTRAINT FK_PT_PM FOREIGN KEY (MaPhieuMuon)
              REFERENCES dbo.PHIEU_MUON(MaPhieuMuon)
              ON UPDATE NO ACTION ON DELETE NO ACTION,
            CONSTRAINT FK_PT_NGUOINHAN FOREIGN KEY (NguoiNhan)
              REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
              ON UPDATE CASCADE ON DELETE SET NULL,
            CONSTRAINT UQ_PHIEUTRA_MUON UNIQUE (MaPhieuTra, MaPhieuMuon),
            INDEX IX_PHIEUTRA_NGUOINHAN_NGAY NONCLUSTERED (NguoiNhan, NgayTra)
        );

    -- =========================================================
    -- 16A. CHI_TIET_PHIEU_TRA
    -- =========================================================
    IF OBJECT_ID(N'dbo.CHI_TIET_PHIEU_TRA', N'U') IS NULL
        CREATE TABLE dbo.CHI_TIET_PHIEU_TRA (
            MaPhieuTra INT NOT NULL,
            MaPhieuMuon INT NOT NULL,
            MaThietBi NVARCHAR(15) NOT NULL,
            TinhTrangKhiTra NVARCHAR(30) NOT NULL DEFAULT N'Bình thường' CHECK (TinhTrangKhiTra IN (N'Bình thường',N'Hư hỏng',N'Mất thiết bị',N'Cần kiểm tra')),
            GhiChu NVARCHAR(255) NULL,
            PRIMARY KEY (MaPhieuTra, MaThietBi),
            -- One physical device can only be returned once per borrowing ticket.
            CONSTRAINT UQ_CTPT_MUON_THIETBI UNIQUE (MaPhieuMuon, MaThietBi),
            -- Prevent linking a return receipt to a different borrowing ticket.
            CONSTRAINT FK_CTPT_PHIEUTRA_MUON FOREIGN KEY (MaPhieuTra, MaPhieuMuon)
              REFERENCES dbo.PHIEU_TRA(MaPhieuTra, MaPhieuMuon)
              ON UPDATE CASCADE ON DELETE CASCADE,
            CONSTRAINT FK_CTPT_CHITIETMUON FOREIGN KEY (MaPhieuMuon, MaThietBi)
              REFERENCES dbo.CHI_TIET_PHIEU_MUON(MaPhieuMuon, MaThietBi)
              ON UPDATE NO ACTION ON DELETE NO ACTION
        );

    -- =========================================================
    -- 17. BIEN_BAN
    -- =========================================================
    IF OBJECT_ID(N'dbo.BIEN_BAN', N'U') IS NULL
        CREATE TABLE dbo.BIEN_BAN (
            MaBienBan INT IDENTITY(1, 1) PRIMARY KEY,
            MaThietBi NVARCHAR(15) NOT NULL,
            MaNguoiDung NVARCHAR(10) NOT NULL,
            NgayLap DATETIME2(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
            LoaiBienBan NVARCHAR(30) NOT NULL CHECK (LoaiBienBan IN (N'Hư hỏng',N'Mất thiết bị',N'Vi phạm nội quy',N'Khác')),
            NoiDung NVARCHAR(500) NOT NULL,
            HuongXuLy NVARCHAR(500) NULL,
            TrangThai NVARCHAR(30) NOT NULL DEFAULT N'Mới lập' CHECK (TrangThai IN (N'Mới lập',N'Đang xử lý',N'Đã xử lý')),
            CONSTRAINT FK_BB_TB FOREIGN KEY (MaThietBi)
              REFERENCES dbo.THIET_BI(MaThietBi)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            CONSTRAINT FK_BB_ND FOREIGN KEY (MaNguoiDung)
              REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            INDEX IX_BIENBAN_NGAY_TRANGTHAI NONCLUSTERED (NgayLap, TrangThai)
        );

    -- =========================================================
    -- 18. PHIEU_BAO_TRI
    -- =========================================================
    IF OBJECT_ID(N'dbo.PHIEU_BAO_TRI', N'U') IS NULL
        CREATE TABLE dbo.PHIEU_BAO_TRI (
            MaPhieuBaoTri INT IDENTITY(1, 1) PRIMARY KEY,
            MaThietBi NVARCHAR(15) NOT NULL,
            MaNguoiPhuTrach NVARCHAR(10) NULL,
            NgayBaoTri DATETIME2(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
            NgayHoanThanh DATETIME2(0) NULL,
            NoiDung NVARCHAR(500) NOT NULL,
            ChiPhi DECIMAL(18,2) NOT NULL DEFAULT 0,
            TrangThai NVARCHAR(30) NOT NULL DEFAULT N'Chờ xử lý' CHECK (TrangThai IN (N'Chờ xử lý',N'Đang bảo trì',N'Hoàn thành',N'Hủy')),
            GhiChu NVARCHAR(255) NULL,
            CONSTRAINT FK_BT_TB FOREIGN KEY (MaThietBi)
              REFERENCES dbo.THIET_BI(MaThietBi)
              ON UPDATE CASCADE ON DELETE NO ACTION,
            CONSTRAINT FK_BT_ND FOREIGN KEY (MaNguoiPhuTrach)
              REFERENCES dbo.NGUOI_DUNG(MaNguoiDung)
              ON UPDATE CASCADE ON DELETE SET NULL,
            CONSTRAINT CK_BAOTRI_CHIPHI CHECK (ChiPhi >= 0),
            CONSTRAINT CK_BAOTRI_NGAY CHECK (NgayHoanThanh IS NULL OR NgayHoanThanh >= NgayBaoTri),
            INDEX IX_BAOTRI_THIETBI_TRANGTHAI NONCLUSTERED (MaThietBi, TrangThai)
        );

    -- =========================================================
    -- 19. QUY_DINH
    -- =========================================================
    IF OBJECT_ID(N'dbo.QUY_DINH', N'U') IS NULL
        CREATE TABLE dbo.QUY_DINH (
            MaQuyDinh INT IDENTITY(1, 1) PRIMARY KEY,
            TenQuyDinh NVARCHAR(120) NOT NULL,
            LoaiQuyDinh NVARCHAR(30) NOT NULL CHECK (LoaiQuyDinh IN (N'Mượn trả',N'Sử dụng phòng',N'Xử lý vi phạm',N'Khác')),
            NoiDung NVARCHAR(MAX) NOT NULL,
            NgayBanHanh DATE NULL,
            NgayBatDauApDung DATE NULL,
            TrangThai BIT NOT NULL DEFAULT 1,
            CONSTRAINT CK_QUYDINH_NGAY CHECK (
                NgayBanHanh IS NULL OR NgayBatDauApDung IS NULL
                OR NgayBatDauApDung >= NgayBanHanh
            )
        );

    -- UNIQUE in SQL Server permits only one NULL without a filter.
    IF NOT EXISTS (
        SELECT 1 FROM sys.indexes
        WHERE object_id = OBJECT_ID(N'dbo.NGUOI_DUNG') AND name = N'UQ_NGUOI_DUNG_EMAIL'
    )
        CREATE UNIQUE INDEX UQ_NGUOI_DUNG_EMAIL ON dbo.NGUOI_DUNG (Email) WHERE Email IS NOT NULL;

    IF NOT EXISTS (
        SELECT 1 FROM sys.indexes
        WHERE object_id = OBJECT_ID(N'dbo.THIET_BI') AND name = N'UQ_THIET_BI_SERIAL'
    )
        CREATE UNIQUE INDEX UQ_THIET_BI_SERIAL ON dbo.THIET_BI (SoSerial) WHERE SoSerial IS NOT NULL;

    -- Add the linked sample records only to an empty schema.
    IF NOT EXISTS (
        SELECT 1 FROM dbo.KHOA
        UNION ALL SELECT 1 FROM dbo.NGUOI_DUNG
        UNION ALL SELECT 1 FROM dbo.VAI_TRO
        UNION ALL SELECT 1 FROM dbo.QUYEN_HAN
        UNION ALL SELECT 1 FROM dbo.VAI_TRO_QUYEN_HAN
        UNION ALL SELECT 1 FROM dbo.TAI_KHOAN
        UNION ALL SELECT 1 FROM dbo.PHONG_LAB
        UNION ALL SELECT 1 FROM dbo.LOAI_THIET_BI
        UNION ALL SELECT 1 FROM dbo.NHA_CUNG_CAP
        UNION ALL SELECT 1 FROM dbo.TINH_TRANG_THIET_BI
        UNION ALL SELECT 1 FROM dbo.VI_TRI_THIET_BI
        UNION ALL SELECT 1 FROM dbo.THIET_BI
        UNION ALL SELECT 1 FROM dbo.PHIEU_DANG_KY
        UNION ALL SELECT 1 FROM dbo.PHIEU_MUON
        UNION ALL SELECT 1 FROM dbo.CHI_TIET_PHIEU_MUON
        UNION ALL SELECT 1 FROM dbo.PHIEU_TRA
        UNION ALL SELECT 1 FROM dbo.CHI_TIET_PHIEU_TRA
        UNION ALL SELECT 1 FROM dbo.BIEN_BAN
        UNION ALL SELECT 1 FROM dbo.PHIEU_BAO_TRI
        UNION ALL SELECT 1 FROM dbo.QUY_DINH
    )
    BEGIN
        INSERT INTO dbo.KHOA (MaKhoa, TenKhoa, SoDienThoai, Email) VALUES
        (N'CNTT', N'Khoa Công nghệ thông tin', N'02838500001', N'cntt@example.edu.vn'),
        (N'MT', N'Khoa Môi trường', N'02838500002', N'moitruong@example.edu.vn'),
        (N'QLDD', N'Khoa Quản lý đất đai', N'02838500003', N'qldd@example.edu.vn');

        INSERT INTO dbo.VAI_TRO (TenVaiTro, MoTa) VALUES
        (N'Quản trị viên', N'Quản lý tài khoản, vai trò và toàn bộ hệ thống'),
        (N'Nhân viên', N'Quản lý phòng Lab, thiết bị, mượn trả và bảo trì'),
        (N'Giảng viên', N'Đăng ký phòng và đề nghị mượn thiết bị'),
        (N'Sinh viên', N'Đăng ký sử dụng phòng và mượn thiết bị theo quy định');

        INSERT INTO dbo.QUYEN_HAN (TenQuyen, MoTa) VALUES
        (N'QUAN_LY_NGUOI_DUNG', N'Tạo, cập nhật và khóa tài khoản'),
        (N'QUAN_LY_PHONG_LAB', N'Quản lý thông tin phòng Lab'),
        (N'QUAN_LY_THIET_BI', N'Quản lý hồ sơ và tình trạng thiết bị'),
        (N'DUYET_DANG_KY', N'Duyệt yêu cầu sử dụng phòng Lab'),
        (N'DUYET_PHIEU_MUON', N'Duyệt phiếu mượn thiết bị'),
        (N'QUAN_LY_BAO_TRI', N'Lập và theo dõi phiếu bảo trì'),
        (N'LAP_BIEN_BAN', N'Lập biên bản sự cố và vi phạm'),
        (N'XEM_BAO_CAO', N'Xem thống kê và báo cáo');

        INSERT INTO dbo.VAI_TRO_QUYEN_HAN (MaVaiTro, MaQuyen)
        SELECT vt.MaVaiTro, qh.MaQuyen
        FROM dbo.VAI_TRO vt CROSS JOIN dbo.QUYEN_HAN qh
        WHERE vt.TenVaiTro = N'Quản trị viên';

        INSERT INTO dbo.VAI_TRO_QUYEN_HAN (MaVaiTro, MaQuyen)
        SELECT vt.MaVaiTro, qh.MaQuyen
        FROM dbo.VAI_TRO vt CROSS JOIN dbo.QUYEN_HAN qh
        WHERE vt.TenVaiTro = N'Nhân viên'
          AND qh.TenQuyen IN (
            N'QUAN_LY_PHONG_LAB',
            N'QUAN_LY_THIET_BI',
            N'DUYET_DANG_KY',
            N'DUYET_PHIEU_MUON',
            N'QUAN_LY_BAO_TRI',
            N'LAP_BIEN_BAN',
            N'XEM_BAO_CAO'
          );

        INSERT INTO dbo.VAI_TRO_QUYEN_HAN (MaVaiTro, MaQuyen)
        SELECT vt.MaVaiTro, qh.MaQuyen
        FROM dbo.VAI_TRO vt CROSS JOIN dbo.QUYEN_HAN qh
        WHERE vt.TenVaiTro = N'Giảng viên'
          AND qh.TenQuyen = N'XEM_BAO_CAO';

        INSERT INTO dbo.NGUOI_DUNG
        (MaNguoiDung, HoTen, NgaySinh, GioiTinh, Email, SoDienThoai, LoaiNguoiDung, MaKhoa) VALUES
        (N'ND0001', N'Nguyễn Minh Quân', N'1985-04-12', N'Nam', N'quan.admin@example.edu.vn', N'0903000101', N'Quản trị viên', N'CNTT'),
        (N'ND0002', N'Trần Thị Mai', N'1989-09-21', N'Nữ', N'mai.nv@example.edu.vn', N'0903000102', N'Nhân viên', N'CNTT'),
        (N'ND0003', N'Lê Hoàng Nam', N'1982-02-15', N'Nam', N'nam.gv@example.edu.vn', N'0903000103', N'Giảng viên', N'CNTT'),
        (N'ND0004', N'Phạm Ngọc Anh', N'2004-06-18', N'Nữ', N'anh.sv@example.edu.vn', N'0903000104', N'Sinh viên', N'CNTT'),
        (N'ND0005', N'Võ Thành Đạt', N'2003-11-02', N'Nam', N'dat.sv@example.edu.vn', N'0903000105', N'Sinh viên', N'CNTT'),
        (N'ND0006', N'Nguyễn Thu Hà', N'1987-07-30', N'Nữ', N'ha.gv@example.edu.vn', N'0903000106', N'Giảng viên', N'MT'),
        (N'ND0007', N'Bùi Quốc Bảo', N'2004-03-09', N'Nam', N'bao.sv@example.edu.vn', N'0903000107', N'Sinh viên', N'MT');

        -- Tai khoan mau: cac chuoi hash duoi day chi la du lieu mau.
        -- Neu can dang nhap that, hay tao hash bang Django make_password().
        INSERT INTO dbo.TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
        SELECT N'quan.admin',N'pbkdf2_sha256$1000000$07X9pFHSDyN0enAiSRhxpN$RK2UNUxeM4hkiNVgNblT6Y7Wu6x35DYQcpDD6UZh5Y4=',nd.MaNguoiDung,vt.MaVaiTro,1
        FROM dbo.NGUOI_DUNG nd JOIN dbo.VAI_TRO vt ON vt.TenVaiTro=N'Quản trị viên'
        WHERE nd.MaNguoiDung=N'ND0001';

        INSERT INTO dbo.TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
        SELECT N'mai.nv',N'pbkdf2_sha256$1000000$aynd8k8ipHtZNQ75zIkqrl$h/sAN2rPHB23YupHKsOy5yeqnCH7Yx5MKeBD/v3LYOY=',nd.MaNguoiDung,vt.MaVaiTro,1
        FROM dbo.NGUOI_DUNG nd JOIN dbo.VAI_TRO vt ON vt.TenVaiTro=N'Nhân viên'
        WHERE nd.MaNguoiDung=N'ND0002';

        INSERT INTO dbo.TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
        SELECT N'nam.gv',N'pbkdf2_sha256$1000000$XrJnjDhcbKBjhYXCFa1FMm$4WDbQRVvWNthjuEGNtpENRt74TUxHWFaAGu/AfnAYU4=',nd.MaNguoiDung,vt.MaVaiTro,1
        FROM dbo.NGUOI_DUNG nd JOIN dbo.VAI_TRO vt ON vt.TenVaiTro=N'Giảng viên'
        WHERE nd.MaNguoiDung=N'ND0003';

        INSERT INTO dbo.TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
        SELECT N'anh.sv',N'pbkdf2_sha256$1000000$91uWBqseHOy9HiydiY1KC7$SicvBch3Hi5ErEqbaZv11+U0TtW216nhT0RQUMA247c=',nd.MaNguoiDung,vt.MaVaiTro,1
        FROM dbo.NGUOI_DUNG nd JOIN dbo.VAI_TRO vt ON vt.TenVaiTro=N'Sinh viên'
        WHERE nd.MaNguoiDung=N'ND0004';

        INSERT INTO dbo.TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
        SELECT N'dat.sv',N'pbkdf2_sha256$1000000$lYows5ougbUpmenYs0rlcn$rJ+vw7iW/s/f9okInOa7E9188w+FILgS7AwN6QQf4DI=',nd.MaNguoiDung,vt.MaVaiTro,1
        FROM dbo.NGUOI_DUNG nd JOIN dbo.VAI_TRO vt ON vt.TenVaiTro=N'Sinh viên'
        WHERE nd.MaNguoiDung=N'ND0005';

        INSERT INTO dbo.PHONG_LAB (MaPhong, TenPhong, ViTri, SucChua, MoTa, TrangThai) VALUES
        (N'LAB-A101', N'Phòng thực hành CNTT A101', N'Tầng 1, tòa A', 40, N'Máy tính phục vụ học phần lập trình', N'Hoạt động'),
        (N'LAB-A202', N'Phòng mạng và hệ thống A202', N'Tầng 2, tòa A', 30, N'Thực hành mạng máy tính và quản trị hệ thống', N'Hoạt động'),
        (N'LAB-B105', N'Phòng nghiên cứu môi trường B105', N'Tầng 1, tòa B', 24, N'Phục vụ thực hành và phân tích môi trường', N'Hoạt động'),
        (N'LAB-C301', N'Phòng thực hành dữ liệu C301', N'Tầng 3, tòa C', 35, N'Thực hành cơ sở dữ liệu và phân tích dữ liệu', N'Tạm ngưng');

        INSERT INTO dbo.LOAI_THIET_BI (MaLoai, TenLoai, MoTa) VALUES
        (N'LT-MT', N'Máy tính', N'Máy tính để bàn, máy tính phục vụ thực hành'),
        (N'LT-MANG', N'Thiết bị mạng', N'Switch, router và thiết bị kết nối'),
        (N'LT-DO', N'Thiết bị đo', N'Thiết bị đo và quan trắc môi trường'),
        (N'LT-CHIEU', N'Thiết bị trình chiếu', N'Máy chiếu và màn chiếu'),
        (N'LT-PK', N'Phụ kiện', N'Bàn phím, chuột và phụ kiện liên quan');

        INSERT INTO dbo.NHA_CUNG_CAP (MaNCC, TenNCC, DiaChi, SoDienThoai, Email) VALUES
        (N'NCC001', N'Công ty Thiết bị Tin học Minh Phát', N'Quận 10, TP Hồ Chí Minh', N'02873000001', N'sales1@example.com'),
        (N'NCC002', N'Công ty Giải pháp Mạng Việt', N'Quận Tân Bình, TP Hồ Chí Minh', N'02873000002', N'sales2@example.com'),
        (N'NCC003', N'Đơn vị Thiết bị Môi trường Xanh', N'TP Thủ Đức, TP Hồ Chí Minh', N'02873000003', N'sales3@example.com');

        SET IDENTITY_INSERT dbo.TINH_TRANG_THIET_BI ON;
        INSERT INTO dbo.TINH_TRANG_THIET_BI (MaTinhTrang, TenTinhTrang, MoTa) VALUES
        (1, N'Sẵn sàng', N'Thiết bị hoạt động bình thường và có thể cấp phát'),
        (2, N'Đang mượn', N'Thiết bị đã bàn giao và chưa được trả'),
        (3, N'Hỏng', N'Thiết bị hỏng, tạm ngừng sử dụng'),
        (4, N'Bảo trì', N'Thiết bị đang được kiểm tra hoặc sửa chữa'),
        (5, N'Thanh lý', N'Thiết bị đã ngừng sử dụng và chờ thanh lý');
        SET IDENTITY_INSERT dbo.TINH_TRANG_THIET_BI OFF;

        INSERT INTO dbo.VI_TRI_THIET_BI (MaViTri, TenViTri, MoTa, MaPhong) VALUES
        (N'VT-A101-01', N'Dãy máy A1', N'Dãy máy tính phía cửa sổ', N'LAB-A101'),
        (N'VT-A101-02', N'Tủ thiết bị A2', N'Tủ lưu thiết bị và phụ kiện', N'LAB-A101'),
        (N'VT-A202-01', N'Tủ mạng B1', N'Tủ chứa thiết bị mạng', N'LAB-A202'),
        (N'VT-B105-01', N'Bàn đo C1', N'Bàn đặt thiết bị đo và quan trắc', N'LAB-B105'),
        (N'VT-A202-02', N'Kệ trình chiếu B2', N'Kệ lưu máy chiếu', N'LAB-A202');

        INSERT INTO dbo.THIET_BI
        (MaThietBi, TenThietBi, MaLoai, MaPhong, MaNCC, MaTinhTrang, MaViTri,
         SoSerial, NgayNhap, GiaTri, HanBaoHanh, MoTa) VALUES
        (N'TB-MT-001', N'Máy tính để bàn Dell OptiPlex', N'LT-MT', N'LAB-A101', N'NCC001', 1, N'VT-A101-01', N'SN-DL-240001', N'2024-08-15', 16500000, N'2027-08-15', N'Máy thực hành lập trình'),
        (N'TB-MT-002', N'Máy tính để bàn Dell OptiPlex', N'LT-MT', N'LAB-A101', N'NCC001', 1, N'VT-A101-01', N'SN-DL-240002', N'2024-08-15', 16500000, N'2027-08-15', N'Máy thực hành lập trình'),
        (N'TB-MT-003', N'Máy tính để bàn Dell OptiPlex', N'LT-MT', N'LAB-A101', N'NCC001', 1, N'VT-A101-01', N'SN-DL-240003', N'2024-08-15', 16500000, N'2027-08-15', N'Máy tính thực hành, đã kiểm tra sau khi trả'),
        (N'TB-MT-004', N'Máy tính để bàn HP ProDesk', N'LT-MT', N'LAB-A101', N'NCC001', 1, N'VT-A101-01', N'SN-HP-240004', N'2024-08-15', 15800000, N'2027-08-15', N'Máy thực hành lập trình'),
        (N'TB-SW-001', N'Switch Cisco 24 cổng', N'LT-MANG', N'LAB-A202', N'NCC002', 1, N'VT-A202-01', N'SN-CS-230101', N'2023-11-20', 7800000, N'2026-11-20', N'Switch thực hành mạng'),
        (N'TB-RTR-001', N'Router doanh nghiệp', N'LT-MANG', N'LAB-A202', N'NCC002', 2, N'VT-A202-01', N'SN-RT-230201', N'2023-11-20', 6200000, N'2026-11-20', N'Router phục vụ bài lab'),
        (N'TB-CH-001', N'Máy chiếu Epson', N'LT-CHIEU', N'LAB-A202', N'NCC001', 1, N'VT-A202-02', N'SN-EP-230301', N'2023-09-10', 12500000, N'2026-09-10', N'Máy chiếu phòng thực hành'),
        (N'TB-DO-001', N'Máy đo pH cầm tay', N'LT-DO', N'LAB-B105', N'NCC003', 1, N'VT-B105-01', N'SN-PH-240401', N'2024-03-05', 4500000, N'2027-03-05', N'Đo pH mẫu nước trong thực hành'),
        (N'TB-DO-002', N'Máy đo độ dẫn điện', N'LT-DO', N'LAB-B105', N'NCC003', 4, N'VT-B105-01', N'SN-EC-240402', N'2024-03-05', 5200000, N'2027-03-05', N'Đang kiểm tra và hiệu chuẩn'),
        (N'TB-PK-001', N'Bộ bàn phím và chuột USB', N'LT-PK', N'LAB-A101', N'NCC001', 1, N'VT-A101-02', N'SN-PK-250501', N'2025-01-12', 450000, N'2027-01-12', N'Bộ phụ kiện máy tính');

        SET IDENTITY_INSERT dbo.PHIEU_DANG_KY ON;
        INSERT INTO dbo.PHIEU_DANG_KY
        (MaDangKy, MaNguoiDung, MaPhong, NgayDangKy, NgaySuDung, GioBatDau, GioKetThuc,
         MucDich, TrangThai, MaNguoiDuyet, NgayDuyet, GhiChu) VALUES
        (1, N'ND0004', N'LAB-A101', N'2026-10-01T09:15:00', N'2026-10-12', N'08:00:00', N'10:00:00',
         N'Thực hành lập trình Python theo nhóm', N'Đã duyệt', N'ND0002', N'2026-10-01T14:00:00', N'Đã xác nhận phòng'),
        (2, N'ND0003', N'LAB-A202', N'2026-10-02T10:00:00', N'2026-10-13', N'13:30:00', N'16:30:00',
         N'Hướng dẫn sinh viên thực hành cấu hình mạng', N'Đã duyệt', N'ND0002', N'2026-10-02T15:00:00', N'Chuẩn bị switch và router'),
        (3, N'ND0005', N'LAB-B105', N'2026-10-08T08:30:00', N'2026-10-15', N'09:00:00', N'11:00:00',
         N'Thực hành đo pH mẫu nước', N'Chờ duyệt', NULL, NULL, N'Chờ nhân viên xác nhận thiết bị'),
        (4, N'ND0006', N'LAB-B105', N'2026-10-08T13:00:00', N'2026-10-16', N'13:00:00', N'15:00:00',
         N'Hướng dẫn buổi thực hành quan trắc', N'Từ chối', N'ND0002', N'2026-10-08T15:00:00', N'Chưa bổ sung đủ thông tin thiết bị và kế hoạch sử dụng');
        SET IDENTITY_INSERT dbo.PHIEU_DANG_KY OFF;

        SET IDENTITY_INSERT dbo.PHIEU_MUON ON;
        INSERT INTO dbo.PHIEU_MUON
        (MaPhieuMuon, MaNguoiDung, MaNguoiDuyet, NgayMuon, NgayDuKienTra, MucDichMuon, TrangThai, GhiChu) VALUES
        (1, N'ND0003', N'ND0002', N'2026-10-05T08:00:00', N'2026-10-12T17:00:00',
         N'Chuẩn bị bài thực hành lập trình', N'Đã trả', N'Đã trả máy tính ngày 09/10/2026'),
        (2, N'ND0004', N'ND0002', N'2026-10-06T09:00:00', N'2026-10-10T17:00:00',
         N'Làm bài tập nhóm môn mạng máy tính', N'Đang mượn', N'Router đã bàn giao, hẹn trả trước 10/10/2026'),
        (3, N'ND0005', NULL, N'2026-10-08T10:00:00', N'2026-10-15T17:00:00',
         N'Thu thập số liệu cho bài thực hành', N'Chờ duyệt', N'Chưa phê duyệt và chưa bàn giao thiết bị');
        SET IDENTITY_INSERT dbo.PHIEU_MUON OFF;

        INSERT INTO dbo.CHI_TIET_PHIEU_MUON
        (MaPhieuMuon, MaThietBi, TinhTrangKhiMuon, GhiChu) VALUES
        (1, N'TB-MT-003', N'Máy khởi động bình thường, vỏ máy nguyên vẹn', N'Đã bàn giao và đã nhận lại'),
        (2, N'TB-RTR-001', N'Hoạt động bình thường', N'Đã bàn giao kèm bộ nguồn');

        SET IDENTITY_INSERT dbo.PHIEU_TRA ON;
        INSERT INTO dbo.PHIEU_TRA
        (MaPhieuTra, MaPhieuMuon, NguoiNhan, NgayTra, GhiChu, TrangThai) VALUES
        (1, 1, N'ND0002', N'2026-10-09T16:30:00', N'Đã trả máy tính, nhân viên kiểm tra hoạt động bình thường', N'Bình thường');
        SET IDENTITY_INSERT dbo.PHIEU_TRA OFF;

        INSERT INTO dbo.CHI_TIET_PHIEU_TRA
        (MaPhieuTra, MaPhieuMuon, MaThietBi, TinhTrangKhiTra, GhiChu) VALUES
        (1, 1, N'TB-MT-003', N'Bình thường', N'Đã kiểm tra máy và dây nguồn, không ghi nhận hư hỏng');

        SET IDENTITY_INSERT dbo.BIEN_BAN ON;
        INSERT INTO dbo.BIEN_BAN
        (MaBienBan, MaThietBi, MaNguoiDung, NgayLap, LoaiBienBan, NoiDung, HuongXuLy, TrangThai) VALUES
        (1, N'TB-DO-002', N'ND0002', N'2026-10-07T14:20:00', N'Hư hỏng',
         N'Kết quả đo không ổn định, cần kiểm tra đầu dò và hiệu chuẩn lại.',
         N'Tạm ngừng cho mượn, chuyển bộ phận phụ trách kiểm tra.', N'Đang xử lý'),
        (2, N'TB-CH-001', N'ND0002', N'2026-09-11T10:00:00', N'Khác',
         N'Đèn chiếu có dấu hiệu giảm sáng sau thời gian sử dụng.',
         N'Kiểm tra đèn và vệ sinh bộ lọc trước khi tiếp tục sử dụng.', N'Đã xử lý');
        SET IDENTITY_INSERT dbo.BIEN_BAN OFF;

        SET IDENTITY_INSERT dbo.PHIEU_BAO_TRI ON;
        INSERT INTO dbo.PHIEU_BAO_TRI
        (MaPhieuBaoTri, MaThietBi, MaNguoiPhuTrach, NgayBaoTri, NgayHoanThanh,
         NoiDung, ChiPhi, TrangThai, GhiChu) VALUES
        (1, N'TB-DO-002', N'ND0002', N'2026-10-07T14:30:00', NULL,
         N'Kiểm tra đầu dò và hiệu chuẩn máy đo độ dẫn điện.', 0, N'Đang bảo trì',
         N'Chờ kiểm tra và báo giá chi phí'),
        (2, N'TB-CH-001', N'ND0002', N'2026-09-11T10:30:00', N'2026-09-12T15:00:00',
         N'Vệ sinh bộ lọc và kiểm tra hệ thống chiếu sáng.', 350000, N'Hoàn thành',
         N'Đã kiểm tra lại trước khi đưa vào sử dụng');
        SET IDENTITY_INSERT dbo.PHIEU_BAO_TRI OFF;

        SET IDENTITY_INSERT dbo.QUY_DINH ON;
        INSERT INTO dbo.QUY_DINH
        (MaQuyDinh, TenQuyDinh, LoaiQuyDinh, NoiDung, NgayBanHanh, NgayBatDauApDung, TrangThai) VALUES
        (1, N'Quy định mượn và trả thiết bị', N'Mượn trả',
         N'Người mượn phải được phê duyệt trước khi nhận thiết bị; bảo quản thiết bị và trả theo hạn trên phiếu.',
         N'2026-08-15', N'2026-09-01', 1),
        (2, N'Quy định đăng ký sử dụng phòng Lab', N'Sử dụng phòng',
         N'Đăng ký trước thời gian sử dụng; không tự ý thay đổi lịch; kiểm tra sức chứa và bàn giao phòng sau buổi học.',
         N'2026-08-15', N'2026-09-01', 1),
        (3, N'Quy định xử lý sự cố và vi phạm', N'Xử lý vi phạm',
         N'Khi phát hiện hỏng hóc, mất thiết bị hoặc vi phạm nội quy, nhân viên lập biên bản và cập nhật trạng thái xử lý.',
         N'2026-08-15', N'2026-09-01', 1);
        SET IDENTITY_INSERT dbo.QUY_DINH OFF;
    END;

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO

-- Quy trình nghiệp vụ cần kiểm tra lịch trùng khi duyệt đăng ký phòng.
-- Khi bàn giao, xác nhận thiết bị sẵn sàng và chưa được mượn.
-- Cập nhật tình trạng thiết bị trong cùng giao dịch mượn, trả hoặc bảo trì.

-- Kiểm tra kết quả sau khi khởi tạo.
SELECT name AS TenBang FROM sys.tables WHERE schema_id = SCHEMA_ID(N'dbo') ORDER BY name;

SELECT 'KHOA' AS TenBang, COUNT(*) AS SoBanGhi FROM dbo.KHOA
UNION ALL SELECT 'NGUOI_DUNG', COUNT(*) FROM dbo.NGUOI_DUNG
UNION ALL SELECT 'TAI_KHOAN', COUNT(*) FROM dbo.TAI_KHOAN
UNION ALL SELECT 'PHONG_LAB', COUNT(*) FROM dbo.PHONG_LAB
UNION ALL SELECT 'THIET_BI', COUNT(*) FROM dbo.THIET_BI
UNION ALL SELECT 'PHIEU_DANG_KY', COUNT(*) FROM dbo.PHIEU_DANG_KY
UNION ALL SELECT 'PHIEU_MUON', COUNT(*) FROM dbo.PHIEU_MUON
UNION ALL SELECT 'PHIEU_TRA', COUNT(*) FROM dbo.PHIEU_TRA
UNION ALL SELECT 'CHI_TIET_PHIEU_TRA', COUNT(*) FROM dbo.CHI_TIET_PHIEU_TRA
UNION ALL SELECT 'BIEN_BAN', COUNT(*) FROM dbo.BIEN_BAN
UNION ALL SELECT 'PHIEU_BAO_TRI', COUNT(*) FROM dbo.PHIEU_BAO_TRI
UNION ALL SELECT 'QUY_DINH', COUNT(*) FROM dbo.QUY_DINH;

-- Kiem tra dinh dang hash tai khoan mau (khong hien thi gia tri hash).
SELECT TenDangNhap,
       CASE WHEN MatKhau LIKE 'pbkdf2_sha256$%$%$%'
            THEN 'Hash PBKDF2-SHA256' ELSE 'CAN KIEM TRA HASH' END AS KiemTraMatKhau
FROM dbo.TAI_KHOAN ORDER BY TenDangNhap;

-- Kiem tra chi tiet thiet bi da tra.
SELECT pt.MaPhieuTra, pt.MaPhieuMuon, ct.MaThietBi, ct.TinhTrangKhiTra
FROM dbo.PHIEU_TRA pt LEFT JOIN dbo.CHI_TIET_PHIEU_TRA ct ON ct.MaPhieuTra = pt.MaPhieuTra
ORDER BY pt.MaPhieuTra, ct.MaThietBi;

-- Danh sach tai san va phong dang quan ly
SELECT tb.MaThietBi, tb.TenThietBi, tb.SoSerial, lt.TenLoai,
       p.TenPhong, tt.TenTinhTrang, tb.NgayNhap, tb.GiaTri
FROM dbo.THIET_BI tb
JOIN dbo.LOAI_THIET_BI lt ON lt.MaLoai = tb.MaLoai
JOIN dbo.PHONG_LAB p ON p.MaPhong = tb.MaPhong
JOIN dbo.TINH_TRANG_THIET_BI tt ON tt.MaTinhTrang = tb.MaTinhTrang
ORDER BY p.MaPhong, tb.MaThietBi;

-- Thong ke thiet bi theo phong
SELECT p.MaPhong, p.TenPhong, COUNT(tb.MaThietBi) AS SoThietBi,
       COALESCE(SUM(tb.GiaTri),0) AS TongGiaTriThamKhao
FROM dbo.PHONG_LAB p
LEFT JOIN dbo.THIET_BI tb ON tb.MaPhong = p.MaPhong
GROUP BY p.MaPhong, p.TenPhong
ORDER BY p.MaPhong;

-- Danh sach phieu muon va nguoi muon
SELECT pm.MaPhieuMuon, nd.HoTen, pm.NgayMuon, pm.NgayDuKienTra,
       pm.TrangThai, tb.TenThietBi
FROM dbo.PHIEU_MUON pm
JOIN dbo.NGUOI_DUNG nd ON nd.MaNguoiDung = pm.MaNguoiDung
LEFT JOIN dbo.CHI_TIET_PHIEU_MUON ct ON ct.MaPhieuMuon = pm.MaPhieuMuon
LEFT JOIN dbo.THIET_BI tb ON tb.MaThietBi = ct.MaThietBi
ORDER BY pm.MaPhieuMuon;

-- Kiem tra phieu dang ky phong
SELECT dk.MaDangKy, nd.HoTen, p.TenPhong, dk.NgaySuDung,
       dk.GioBatDau, dk.GioKetThuc, dk.TrangThai
FROM dbo.PHIEU_DANG_KY dk
JOIN dbo.NGUOI_DUNG nd ON nd.MaNguoiDung = dk.MaNguoiDung
JOIN dbo.PHONG_LAB p ON p.MaPhong = dk.MaPhong
ORDER BY dk.NgaySuDung, dk.GioBatDau;

select * from tai_khoan;

USE [lab_management];

SELECT id, username, email, is_active, date_joined
FROM dbo.auth_user
ORDER BY date_joined DESC;