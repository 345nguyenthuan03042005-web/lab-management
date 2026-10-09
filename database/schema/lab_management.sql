CREATE DATABASE IF NOT EXISTS lab_management
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE lab_management;

SET NAMES utf8mb4;

-- =========================================================
-- CO SO DU LIEU QUAN LY PHONG LAB VA THIET BI NGHIEN CUU
-- =========================================================

-- =========================================================
-- 1. KHOA
-- =========================================================
CREATE TABLE IF NOT EXISTS KHOA (
    MaKhoa VARCHAR(10) PRIMARY KEY,
    TenKhoa VARCHAR(100) NOT NULL,
    SoDienThoai VARCHAR(15),
    Email VARCHAR(254)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 2. NGUOI_DUNG
-- =========================================================
CREATE TABLE IF NOT EXISTS NGUOI_DUNG (
    MaNguoiDung VARCHAR(10) PRIMARY KEY,
    HoTen VARCHAR(100) NOT NULL,
    NgaySinh DATE,
    GioiTinh ENUM('Nam','Nữ','Khác','Không tiết lộ'),
    Email VARCHAR(254) UNIQUE,
    SoDienThoai VARCHAR(15),
    LoaiNguoiDung ENUM('Sinh viên','Giảng viên','Nhân viên','Quản trị viên') NOT NULL,
    MaKhoa VARCHAR(10),
    CONSTRAINT FK_ND_KHOA FOREIGN KEY (MaKhoa)
      REFERENCES KHOA(MaKhoa)
      ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 3. VAI_TRO
-- =========================================================
CREATE TABLE IF NOT EXISTS VAI_TRO (
    MaVaiTro INT AUTO_INCREMENT PRIMARY KEY,
    TenVaiTro VARCHAR(30) NOT NULL UNIQUE,
    MoTa VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 4. QUYEN_HAN
-- =========================================================
CREATE TABLE IF NOT EXISTS QUYEN_HAN (
    MaQuyen INT AUTO_INCREMENT PRIMARY KEY,
    TenQuyen VARCHAR(50) NOT NULL UNIQUE,
    MoTa VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 5. VAI_TRO_QUYEN_HAN
-- =========================================================
CREATE TABLE IF NOT EXISTS VAI_TRO_QUYEN_HAN (
    MaVaiTro INT NOT NULL,
    MaQuyen INT NOT NULL,
    PRIMARY KEY (MaVaiTro, MaQuyen),
    CONSTRAINT FK_VTQH_VT FOREIGN KEY (MaVaiTro)
      REFERENCES VAI_TRO(MaVaiTro)
      ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT FK_VTQH_QH FOREIGN KEY (MaQuyen)
      REFERENCES QUYEN_HAN(MaQuyen)
      ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 6. TAI_KHOAN
-- =========================================================
CREATE TABLE IF NOT EXISTS TAI_KHOAN (
    MaTaiKhoan INT AUTO_INCREMENT PRIMARY KEY,
    TenDangNhap VARCHAR(50) NOT NULL,
    MatKhau VARCHAR(255) NOT NULL,
    MaNguoiDung VARCHAR(10) NOT NULL,
    MaVaiTro INT NOT NULL,
    TrangThai BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT UQ_TAIKHOAN_TENDANGNHAP
        UNIQUE (TenDangNhap),

    CONSTRAINT UQ_TAIKHOAN_NGUOIDUNG
        UNIQUE (MaNguoiDung),

    CONSTRAINT CK_TAIKHOAN_TRANGTHAI
        CHECK (TrangThai IN (0, 1)),

    CONSTRAINT FK_TK_ND
        FOREIGN KEY (MaNguoiDung)
        REFERENCES NGUOI_DUNG(MaNguoiDung)
        ON UPDATE CASCADE ON DELETE RESTRICT,

    CONSTRAINT FK_TK_VT
        FOREIGN KEY (MaVaiTro)
        REFERENCES VAI_TRO(MaVaiTro)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 7. PHONG_LAB
-- =========================================================
CREATE TABLE IF NOT EXISTS PHONG_LAB (
    MaPhong VARCHAR(10) PRIMARY KEY,
    TenPhong VARCHAR(100) NOT NULL,
    ViTri VARCHAR(255),
    SucChua INT,
    MoTa VARCHAR(255),
    TrangThai ENUM('Hoạt động','Tạm ngưng','Bảo trì') NOT NULL DEFAULT 'Hoạt động',
    CONSTRAINT CK_PHONGLAB_SUCHUA CHECK (SucChua IS NULL OR SucChua >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 8. LOAI_THIET_BI
-- =========================================================
CREATE TABLE IF NOT EXISTS LOAI_THIET_BI (
    MaLoai VARCHAR(10) PRIMARY KEY,
    TenLoai VARCHAR(80) NOT NULL UNIQUE,
    MoTa VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 9. NHA_CUNG_CAP
-- =========================================================
CREATE TABLE IF NOT EXISTS NHA_CUNG_CAP (
    MaNCC VARCHAR(10) PRIMARY KEY,
    TenNCC VARCHAR(150) NOT NULL,
    DiaChi VARCHAR(255),
    SoDienThoai VARCHAR(15),
    Email VARCHAR(254)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 10. TINH_TRANG_THIET_BI
-- =========================================================
CREATE TABLE IF NOT EXISTS TINH_TRANG_THIET_BI (
    MaTinhTrang INT AUTO_INCREMENT PRIMARY KEY,
    TenTinhTrang VARCHAR(40) NOT NULL UNIQUE,
    MoTa VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 11. VI_TRI_THIET_BI
-- =========================================================
CREATE TABLE IF NOT EXISTS VI_TRI_THIET_BI (
    MaViTri VARCHAR(10) PRIMARY KEY,
    TenViTri VARCHAR(100) NOT NULL,
    MoTa VARCHAR(255),
    MaPhong VARCHAR(10) NOT NULL,
    CONSTRAINT FK_VTTHIETBI_PHONG FOREIGN KEY (MaPhong)
      REFERENCES PHONG_LAB(MaPhong)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE (MaPhong, TenViTri),
    UNIQUE KEY UQ_VITRI_PHONG (MaViTri, MaPhong)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 12. THIET_BI
-- =========================================================
CREATE TABLE IF NOT EXISTS THIET_BI (
    MaThietBi VARCHAR(15) PRIMARY KEY,
    TenThietBi VARCHAR(150) NOT NULL,
    MaLoai VARCHAR(10) NOT NULL,
    MaPhong VARCHAR(10) NOT NULL,
    MaNCC VARCHAR(10),
    MaTinhTrang INT NOT NULL,
    MaViTri VARCHAR(10),
    SoSerial VARCHAR(100) UNIQUE,
    NgayNhap DATE,
    GiaTri DECIMAL(18,2),
    HanBaoHanh DATE,
    MoTa VARCHAR(255),
    CONSTRAINT FK_TB_LOAI FOREIGN KEY (MaLoai)
      REFERENCES LOAI_THIET_BI(MaLoai)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_TB_PHONG FOREIGN KEY (MaPhong)
      REFERENCES PHONG_LAB(MaPhong)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_TB_NCC FOREIGN KEY (MaNCC)
      REFERENCES NHA_CUNG_CAP(MaNCC)
      ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT FK_TB_TT FOREIGN KEY (MaTinhTrang)
      REFERENCES TINH_TRANG_THIET_BI(MaTinhTrang)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    -- Composite FK: a position must belong to the same room as the equipment.
    -- RESTRICT avoids setting the mandatory MaPhong column to NULL.
    CONSTRAINT FK_TB_VITRI_PHONG FOREIGN KEY (MaViTri, MaPhong)
      REFERENCES VI_TRI_THIET_BI(MaViTri, MaPhong)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT CK_THIETBI_GIATRI CHECK (GiaTri IS NULL OR GiaTri >= 0),
    CONSTRAINT CK_THIETBI_BAOHANH CHECK (HanBaoHanh IS NULL OR NgayNhap IS NULL OR HanBaoHanh >= NgayNhap),
    INDEX IX_THIETBI_PHONG_TINHTRANG (MaPhong, MaTinhTrang),
    INDEX IX_THIETBI_LOAI (MaLoai),
    INDEX IX_THIETBI_NGAYNHAP (NgayNhap)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 13. PHIEU_DANG_KY
-- =========================================================
CREATE TABLE IF NOT EXISTS PHIEU_DANG_KY (
    MaDangKy INT AUTO_INCREMENT PRIMARY KEY,
    MaNguoiDung VARCHAR(10) NOT NULL,
    MaPhong VARCHAR(10) NOT NULL,
    NgayDangKy DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    NgaySuDung DATE NOT NULL,
    GioBatDau TIME NOT NULL,
    GioKetThuc TIME NOT NULL,
    MucDich VARCHAR(255),
    TrangThai ENUM('Chờ duyệt','Đã duyệt','Từ chối','Đã hủy','Hoàn thành') NOT NULL DEFAULT 'Chờ duyệt',
    MaNguoiDuyet VARCHAR(10),
    NgayDuyet DATETIME,
    GhiChu VARCHAR(255),
    CONSTRAINT FK_DK_ND FOREIGN KEY (MaNguoiDung)
      REFERENCES NGUOI_DUNG(MaNguoiDung)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_DK_PHONG FOREIGN KEY (MaPhong)
      REFERENCES PHONG_LAB(MaPhong)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_DK_NGUOIDUYET FOREIGN KEY (MaNguoiDuyet)
      REFERENCES NGUOI_DUNG(MaNguoiDung)
      ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT CK_DANGKY_GIO CHECK (GioKetThuc > GioBatDau),
    INDEX IX_DANGKY_LICH (MaPhong, NgaySuDung, GioBatDau, GioKetThuc),
    INDEX IX_DANGKY_NGUOI_NGAY (MaNguoiDung, NgaySuDung),
    INDEX IX_DANGKY_NGUOIDUYET (MaNguoiDuyet, NgayDuyet)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 14. PHIEU_MUON
-- =========================================================
CREATE TABLE IF NOT EXISTS PHIEU_MUON (
    MaPhieuMuon INT AUTO_INCREMENT PRIMARY KEY,
    MaNguoiDung VARCHAR(10) NOT NULL,
    MaNguoiDuyet VARCHAR(10),
    NgayMuon DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    NgayDuKienTra DATETIME NOT NULL,
    MucDichMuon VARCHAR(255),
    TrangThai ENUM('Chờ duyệt','Đã duyệt','Đang mượn','Đã trả','Quá hạn','Từ chối','Đã hủy') NOT NULL DEFAULT 'Chờ duyệt',
    GhiChu VARCHAR(255),
    CONSTRAINT FK_PM_ND FOREIGN KEY (MaNguoiDung)
      REFERENCES NGUOI_DUNG(MaNguoiDung)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_PM_NGUOIDUYET FOREIGN KEY (MaNguoiDuyet)
      REFERENCES NGUOI_DUNG(MaNguoiDung)
      ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT CK_PHIEUMUON_HANTRA CHECK (NgayDuKienTra >= NgayMuon),
    INDEX IX_PHIEUMUON_NGUOI_TRANGTHAI (MaNguoiDung, TrangThai),
    INDEX IX_PHIEUMUON_HANTRA (TrangThai, NgayDuKienTra),
    INDEX IX_PHIEUMUON_NGUOIDUYET (MaNguoiDuyet, NgayMuon)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 15. CHI_TIET_PHIEU_MUON
-- =========================================================
CREATE TABLE IF NOT EXISTS CHI_TIET_PHIEU_MUON (
    MaPhieuMuon INT NOT NULL,
    MaThietBi VARCHAR(15) NOT NULL,
    TinhTrangKhiMuon VARCHAR(255),
    GhiChu VARCHAR(255),
    PRIMARY KEY (MaPhieuMuon, MaThietBi),
    CONSTRAINT FK_CTPM_PM FOREIGN KEY (MaPhieuMuon)
      REFERENCES PHIEU_MUON(MaPhieuMuon)
      ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT FK_CTPM_TB FOREIGN KEY (MaThietBi)
      REFERENCES THIET_BI(MaThietBi)
      ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 16. PHIEU_TRA
-- =========================================================
CREATE TABLE IF NOT EXISTS PHIEU_TRA (
    MaPhieuTra INT AUTO_INCREMENT PRIMARY KEY,
    MaPhieuMuon INT NOT NULL,
    NguoiNhan VARCHAR(10),
    NgayTra DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    GhiChu VARCHAR(255),
    TrangThai ENUM('Bình thường','Trả một phần','Có vấn đề') NOT NULL DEFAULT 'Bình thường',
    CONSTRAINT FK_PT_PM FOREIGN KEY (MaPhieuMuon)
      REFERENCES PHIEU_MUON(MaPhieuMuon)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_PT_NGUOINHAN FOREIGN KEY (NguoiNhan)
      REFERENCES NGUOI_DUNG(MaNguoiDung)
      ON UPDATE CASCADE ON DELETE SET NULL,
    UNIQUE KEY UQ_PHIEUTRA_MUON (MaPhieuTra, MaPhieuMuon),
    INDEX IX_PHIEUTRA_NGUOINHAN_NGAY (NguoiNhan, NgayTra)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 16A. CHI_TIET_PHIEU_TRA
-- =========================================================
CREATE TABLE IF NOT EXISTS CHI_TIET_PHIEU_TRA (
    MaPhieuTra INT NOT NULL,
    MaPhieuMuon INT NOT NULL,
    MaThietBi VARCHAR(15) NOT NULL,
    TinhTrangKhiTra ENUM('Bình thường','Hư hỏng','Mất thiết bị','Cần kiểm tra') NOT NULL DEFAULT 'Bình thường',
    GhiChu VARCHAR(255),
    PRIMARY KEY (MaPhieuTra, MaThietBi),
    -- One physical device can only be returned once per borrowing ticket.
    UNIQUE KEY UQ_CTPT_MUON_THIETBI (MaPhieuMuon, MaThietBi),
    -- Prevent linking a return receipt to a different borrowing ticket.
    CONSTRAINT FK_CTPT_PHIEUTRA_MUON FOREIGN KEY (MaPhieuTra, MaPhieuMuon)
      REFERENCES PHIEU_TRA(MaPhieuTra, MaPhieuMuon)
      ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT FK_CTPT_CHITIETMUON FOREIGN KEY (MaPhieuMuon, MaThietBi)
      REFERENCES CHI_TIET_PHIEU_MUON(MaPhieuMuon, MaThietBi)
      ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 17. BIEN_BAN
-- =========================================================
CREATE TABLE IF NOT EXISTS BIEN_BAN (
    MaBienBan INT AUTO_INCREMENT PRIMARY KEY,
    MaThietBi VARCHAR(15) NOT NULL,
    MaNguoiDung VARCHAR(10) NOT NULL,
    NgayLap DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    LoaiBienBan ENUM('Hư hỏng','Mất thiết bị','Vi phạm nội quy','Khác') NOT NULL,
    NoiDung VARCHAR(500) NOT NULL,
    HuongXuLy VARCHAR(500),
    TrangThai ENUM('Mới lập','Đang xử lý','Đã xử lý') NOT NULL DEFAULT 'Mới lập',
    CONSTRAINT FK_BB_TB FOREIGN KEY (MaThietBi)
      REFERENCES THIET_BI(MaThietBi)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_BB_ND FOREIGN KEY (MaNguoiDung)
      REFERENCES NGUOI_DUNG(MaNguoiDung)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX IX_BIENBAN_NGAY_TRANGTHAI (NgayLap, TrangThai)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 18. PHIEU_BAO_TRI
-- =========================================================
CREATE TABLE IF NOT EXISTS PHIEU_BAO_TRI (
    MaPhieuBaoTri INT AUTO_INCREMENT PRIMARY KEY,
    MaThietBi VARCHAR(15) NOT NULL,
    MaNguoiPhuTrach VARCHAR(10),
    NgayBaoTri DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    NgayHoanThanh DATETIME,
    NoiDung VARCHAR(500) NOT NULL,
    ChiPhi DECIMAL(18,2) NOT NULL DEFAULT 0,
    TrangThai ENUM('Chờ xử lý','Đang bảo trì','Hoàn thành','Hủy') NOT NULL DEFAULT 'Chờ xử lý',
    GhiChu VARCHAR(255),
    CONSTRAINT FK_BT_TB FOREIGN KEY (MaThietBi)
      REFERENCES THIET_BI(MaThietBi)
      ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT FK_BT_ND FOREIGN KEY (MaNguoiPhuTrach)
      REFERENCES NGUOI_DUNG(MaNguoiDung)
      ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT CK_BAOTRI_CHIPHI CHECK (ChiPhi >= 0),
    CONSTRAINT CK_BAOTRI_NGAY CHECK (NgayHoanThanh IS NULL OR NgayHoanThanh >= NgayBaoTri),
    INDEX IX_BAOTRI_THIETBI_TRANGTHAI (MaThietBi, TrangThai)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- 19. QUY_DINH
-- =========================================================
CREATE TABLE IF NOT EXISTS QUY_DINH (
    MaQuyDinh INT AUTO_INCREMENT PRIMARY KEY,
    TenQuyDinh VARCHAR(120) NOT NULL,
    LoaiQuyDinh ENUM('Mượn trả','Sử dụng phòng','Xử lý vi phạm','Khác') NOT NULL,
    NoiDung TEXT NOT NULL,
    NgayBanHanh DATE,
    NgayBatDauApDung DATE,
    TrangThai BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT CK_QUYDINH_NGAY CHECK (
        NgayBanHanh IS NULL OR NgayBatDauApDung IS NULL
        OR NgayBatDauApDung >= NgayBanHanh
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================
-- DU LIEU MAU GIA LAP
-- =========================================================

INSERT IGNORE INTO KHOA (MaKhoa, TenKhoa, SoDienThoai, Email) VALUES
('CNTT', 'Khoa Công nghệ thông tin', '02838500001', 'cntt@example.edu.vn'),
('MT', 'Khoa Môi trường', '02838500002', 'moitruong@example.edu.vn'),
('QLDD', 'Khoa Quản lý đất đai', '02838500003', 'qldd@example.edu.vn');

INSERT IGNORE INTO VAI_TRO (TenVaiTro, MoTa) VALUES
('Quản trị viên', 'Quản lý tài khoản, vai trò và toàn bộ hệ thống'),
('Nhân viên', 'Quản lý phòng Lab, thiết bị, mượn trả và bảo trì'),
('Giảng viên', 'Đăng ký phòng và đề nghị mượn thiết bị'),
('Sinh viên', 'Đăng ký sử dụng phòng và mượn thiết bị theo quy định');

INSERT IGNORE INTO QUYEN_HAN (TenQuyen, MoTa) VALUES
('QUAN_LY_NGUOI_DUNG', 'Tạo, cập nhật và khóa tài khoản'),
('QUAN_LY_PHONG_LAB', 'Quản lý thông tin phòng Lab'),
('QUAN_LY_THIET_BI', 'Quản lý hồ sơ và tình trạng thiết bị'),
('DUYET_DANG_KY', 'Duyệt yêu cầu sử dụng phòng Lab'),
('DUYET_PHIEU_MUON', 'Duyệt phiếu mượn thiết bị'),
('QUAN_LY_BAO_TRI', 'Lập và theo dõi phiếu bảo trì'),
('LAP_BIEN_BAN', 'Lập biên bản sự cố và vi phạm'),
('XEM_BAO_CAO', 'Xem thống kê và báo cáo');

INSERT IGNORE INTO VAI_TRO_QUYEN_HAN (MaVaiTro, MaQuyen)
SELECT vt.MaVaiTro, qh.MaQuyen
FROM VAI_TRO vt CROSS JOIN QUYEN_HAN qh
WHERE vt.TenVaiTro = 'Quản trị viên';

INSERT IGNORE INTO VAI_TRO_QUYEN_HAN (MaVaiTro, MaQuyen)
SELECT vt.MaVaiTro, qh.MaQuyen
FROM VAI_TRO vt JOIN QUYEN_HAN qh
WHERE vt.TenVaiTro = 'Nhân viên'
  AND qh.TenQuyen IN (
    'QUAN_LY_PHONG_LAB',
    'QUAN_LY_THIET_BI',
    'DUYET_DANG_KY',
    'DUYET_PHIEU_MUON',
    'QUAN_LY_BAO_TRI',
    'LAP_BIEN_BAN',
    'XEM_BAO_CAO'
  );

INSERT IGNORE INTO VAI_TRO_QUYEN_HAN (MaVaiTro, MaQuyen)
SELECT vt.MaVaiTro, qh.MaQuyen
FROM VAI_TRO vt JOIN QUYEN_HAN qh
WHERE vt.TenVaiTro = 'Giảng viên'
  AND qh.TenQuyen = 'XEM_BAO_CAO';

INSERT IGNORE INTO NGUOI_DUNG
(MaNguoiDung, HoTen, NgaySinh, GioiTinh, Email, SoDienThoai, LoaiNguoiDung, MaKhoa) VALUES
('ND0001', 'Nguyễn Minh Quân', '1985-04-12', 'Nam', 'quan.admin@example.edu.vn', '0903000101', 'Quản trị viên', 'CNTT'),
('ND0002', 'Trần Thị Mai', '1989-09-21', 'Nữ', 'mai.nv@example.edu.vn', '0903000102', 'Nhân viên', 'CNTT'),
('ND0003', 'Lê Hoàng Nam', '1982-02-15', 'Nam', 'nam.gv@example.edu.vn', '0903000103', 'Giảng viên', 'CNTT'),
('ND0004', 'Phạm Ngọc Anh', '2004-06-18', 'Nữ', 'anh.sv@example.edu.vn', '0903000104', 'Sinh viên', 'CNTT'),
('ND0005', 'Võ Thành Đạt', '2003-11-02', 'Nam', 'dat.sv@example.edu.vn', '0903000105', 'Sinh viên', 'CNTT'),
('ND0006', 'Nguyễn Thu Hà', '1987-07-30', 'Nữ', 'ha.gv@example.edu.vn', '0903000106', 'Giảng viên', 'MT'),
('ND0007', 'Bùi Quốc Bảo', '2004-03-09', 'Nam', 'bao.sv@example.edu.vn', '0903000107', 'Sinh viên', 'MT');

-- Tai khoan demo: cac chuoi hash duoi day chi la du lieu mau.
-- Neu can dang nhap that, hay tao hash bang Django make_password().
INSERT IGNORE INTO TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
SELECT 'admin_demo','pbkdf2_sha256$1000000$07X9pFHSDyN0enAiSRhxpN$RK2UNUxeM4hkiNVgNblT6Y7Wu6x35DYQcpDD6UZh5Y4=',nd.MaNguoiDung,vt.MaVaiTro,TRUE
FROM NGUOI_DUNG nd JOIN VAI_TRO vt ON vt.TenVaiTro='Quản trị viên'
WHERE nd.MaNguoiDung='ND0001';

INSERT IGNORE INTO TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
SELECT 'mai.nv','pbkdf2_sha256$1000000$aynd8k8ipHtZNQ75zIkqrl$h/sAN2rPHB23YupHKsOy5yeqnCH7Yx5MKeBD/v3LYOY=',nd.MaNguoiDung,vt.MaVaiTro,TRUE
FROM NGUOI_DUNG nd JOIN VAI_TRO vt ON vt.TenVaiTro='Nhân viên'
WHERE nd.MaNguoiDung='ND0002';

INSERT IGNORE INTO TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
SELECT 'nam.gv','pbkdf2_sha256$1000000$XrJnjDhcbKBjhYXCFa1FMm$4WDbQRVvWNthjuEGNtpENRt74TUxHWFaAGu/AfnAYU4=',nd.MaNguoiDung,vt.MaVaiTro,TRUE
FROM NGUOI_DUNG nd JOIN VAI_TRO vt ON vt.TenVaiTro='Giảng viên'
WHERE nd.MaNguoiDung='ND0003';

INSERT IGNORE INTO TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
SELECT 'anh.sv','pbkdf2_sha256$1000000$91uWBqseHOy9HiydiY1KC7$SicvBch3Hi5ErEqbaZv11+U0TtW216nhT0RQUMA247c=',nd.MaNguoiDung,vt.MaVaiTro,TRUE
FROM NGUOI_DUNG nd JOIN VAI_TRO vt ON vt.TenVaiTro='Sinh viên'
WHERE nd.MaNguoiDung='ND0004';

INSERT IGNORE INTO TAI_KHOAN (TenDangNhap, MatKhau, MaNguoiDung, MaVaiTro, TrangThai)
SELECT 'dat.sv','pbkdf2_sha256$1000000$lYows5ougbUpmenYs0rlcn$rJ+vw7iW/s/f9okInOa7E9188w+FILgS7AwN6QQf4DI=',nd.MaNguoiDung,vt.MaVaiTro,TRUE
FROM NGUOI_DUNG nd JOIN VAI_TRO vt ON vt.TenVaiTro='Sinh viên'
WHERE nd.MaNguoiDung='ND0005';

INSERT IGNORE INTO PHONG_LAB (MaPhong, TenPhong, ViTri, SucChua, MoTa, TrangThai) VALUES
('LAB-A101', 'Phòng thực hành CNTT A101', 'Tầng 1, tòa A', 40, 'Máy tính phục vụ học phần lập trình', 'Hoạt động'),
('LAB-A202', 'Phòng mạng và hệ thống A202', 'Tầng 2, tòa A', 30, 'Thực hành mạng máy tính và quản trị hệ thống', 'Hoạt động'),
('LAB-B105', 'Phòng nghiên cứu môi trường B105', 'Tầng 1, tòa B', 24, 'Phục vụ thực hành và phân tích môi trường', 'Hoạt động'),
('LAB-C301', 'Phòng thực hành dữ liệu C301', 'Tầng 3, tòa C', 35, 'Thực hành cơ sở dữ liệu và phân tích dữ liệu', 'Tạm ngưng');

INSERT IGNORE INTO LOAI_THIET_BI (MaLoai, TenLoai, MoTa) VALUES
('LT-MT', 'Máy tính', 'Máy tính để bàn, máy tính phục vụ thực hành'),
('LT-MANG', 'Thiết bị mạng', 'Switch, router và thiết bị kết nối'),
('LT-DO', 'Thiết bị đo', 'Thiết bị đo và quan trắc môi trường'),
('LT-CHIEU', 'Thiết bị trình chiếu', 'Máy chiếu và màn chiếu'),
('LT-PK', 'Phụ kiện', 'Bàn phím, chuột và phụ kiện liên quan');

INSERT IGNORE INTO NHA_CUNG_CAP (MaNCC, TenNCC, DiaChi, SoDienThoai, Email) VALUES
('NCC001', 'Công ty Thiết bị Tin học Minh Phát', 'Quận 10, TP Hồ Chí Minh', '02873000001', 'sales1@example.com'),
('NCC002', 'Công ty Giải pháp Mạng Việt', 'Quận Tân Bình, TP Hồ Chí Minh', '02873000002', 'sales2@example.com'),
('NCC003', 'Đơn vị Thiết bị Môi trường Xanh', 'TP Thủ Đức, TP Hồ Chí Minh', '02873000003', 'sales3@example.com');

INSERT IGNORE INTO TINH_TRANG_THIET_BI (MaTinhTrang, TenTinhTrang, MoTa) VALUES
(1, 'Sẵn sàng', 'Thiết bị hoạt động bình thường và có thể cấp phát'),
(2, 'Đang mượn', 'Thiết bị đã bàn giao và chưa được trả'),
(3, 'Hỏng', 'Thiết bị hỏng, tạm ngừng sử dụng'),
(4, 'Bảo trì', 'Thiết bị đang được kiểm tra hoặc sửa chữa'),
(5, 'Thanh lý', 'Thiết bị đã ngừng sử dụng và chờ thanh lý');

INSERT IGNORE INTO VI_TRI_THIET_BI (MaViTri, TenViTri, MoTa, MaPhong) VALUES
('VT-A101-01', 'Dãy máy A1', 'Dãy máy tính phía cửa sổ', 'LAB-A101'),
('VT-A101-02', 'Tủ thiết bị A2', 'Tủ lưu thiết bị và phụ kiện', 'LAB-A101'),
('VT-A202-01', 'Tủ mạng B1', 'Tủ chứa thiết bị mạng', 'LAB-A202'),
('VT-B105-01', 'Bàn đo C1', 'Bàn đặt thiết bị đo và quan trắc', 'LAB-B105'),
('VT-A202-02', 'Kệ trình chiếu B2', 'Kệ lưu máy chiếu', 'LAB-A202');

INSERT IGNORE INTO THIET_BI
(MaThietBi, TenThietBi, MaLoai, MaPhong, MaNCC, MaTinhTrang, MaViTri,
 SoSerial, NgayNhap, GiaTri, HanBaoHanh, MoTa) VALUES
('TB-MT-001', 'Máy tính để bàn Dell OptiPlex', 'LT-MT', 'LAB-A101', 'NCC001', 1, 'VT-A101-01', 'DEMO-DL-240001', '2024-08-15', 16500000, '2027-08-15', 'Máy thực hành lập trình'),
('TB-MT-002', 'Máy tính để bàn Dell OptiPlex', 'LT-MT', 'LAB-A101', 'NCC001', 1, 'VT-A101-01', 'DEMO-DL-240002', '2024-08-15', 16500000, '2027-08-15', 'Máy thực hành lập trình'),
('TB-MT-003', 'Máy tính để bàn Dell OptiPlex', 'LT-MT', 'LAB-A101', 'NCC001', 1, 'VT-A101-01', 'DEMO-DL-240003', '2024-08-15', 16500000, '2027-08-15', 'Máy tính thực hành, đã kiểm tra sau khi trả'),
('TB-MT-004', 'Máy tính để bàn HP ProDesk', 'LT-MT', 'LAB-A101', 'NCC001', 1, 'VT-A101-01', 'DEMO-HP-240004', '2024-08-15', 15800000, '2027-08-15', 'Máy thực hành lập trình'),
('TB-SW-001', 'Switch Cisco 24 cổng', 'LT-MANG', 'LAB-A202', 'NCC002', 1, 'VT-A202-01', 'DEMO-CS-230101', '2023-11-20', 7800000, '2026-11-20', 'Switch thực hành mạng'),
('TB-RTR-001', 'Router doanh nghiệp', 'LT-MANG', 'LAB-A202', 'NCC002', 2, 'VT-A202-01', 'DEMO-RT-230201', '2023-11-20', 6200000, '2026-11-20', 'Router phục vụ bài lab'),
('TB-CH-001', 'Máy chiếu Epson', 'LT-CHIEU', 'LAB-A202', 'NCC001', 1, 'VT-A202-02', 'DEMO-EP-230301', '2023-09-10', 12500000, '2026-09-10', 'Máy chiếu phòng thực hành'),
('TB-DO-001', 'Máy đo pH cầm tay', 'LT-DO', 'LAB-B105', 'NCC003', 1, 'VT-B105-01', 'DEMO-PH-240401', '2024-03-05', 4500000, '2027-03-05', 'Đo pH mẫu nước trong thực hành'),
('TB-DO-002', 'Máy đo độ dẫn điện', 'LT-DO', 'LAB-B105', 'NCC003', 4, 'VT-B105-01', 'DEMO-EC-240402', '2024-03-05', 5200000, '2027-03-05', 'Đang kiểm tra và hiệu chuẩn'),
('TB-PK-001', 'Bộ bàn phím và chuột USB', 'LT-PK', 'LAB-A101', 'NCC001', 1, 'VT-A101-02', 'DEMO-PK-250501', '2025-01-12', 450000, '2027-01-12', 'Bộ phụ kiện máy tính');

INSERT IGNORE INTO PHIEU_DANG_KY
(MaDangKy, MaNguoiDung, MaPhong, NgayDangKy, NgaySuDung, GioBatDau, GioKetThuc,
 MucDich, TrangThai, MaNguoiDuyet, NgayDuyet, GhiChu) VALUES
(1, 'ND0004', 'LAB-A101', '2026-10-01 09:15:00', '2026-10-12', '08:00:00', '10:00:00',
 'Thực hành lập trình Python theo nhóm', 'Đã duyệt', 'ND0002', '2026-10-01 14:00:00', 'Đã xác nhận phòng'),
(2, 'ND0003', 'LAB-A202', '2026-10-02 10:00:00', '2026-10-13', '13:30:00', '16:30:00',
 'Hướng dẫn sinh viên thực hành cấu hình mạng', 'Đã duyệt', 'ND0002', '2026-10-02 15:00:00', 'Chuẩn bị switch và router'),
(3, 'ND0005', 'LAB-B105', '2026-10-08 08:30:00', '2026-10-15', '09:00:00', '11:00:00',
 'Thực hành đo pH mẫu nước', 'Chờ duyệt', NULL, NULL, 'Chờ nhân viên xác nhận thiết bị'),
(4, 'ND0006', 'LAB-B105', '2026-10-08 13:00:00', '2026-10-16', '13:00:00', '15:00:00',
 'Hướng dẫn buổi thực hành quan trắc', 'Từ chối', 'ND0002', '2026-10-08 15:00:00', 'Chưa bổ sung đủ thông tin thiết bị và kế hoạch sử dụng');
 
INSERT IGNORE INTO PHIEU_MUON
(MaPhieuMuon, MaNguoiDung, MaNguoiDuyet, NgayMuon, NgayDuKienTra, MucDichMuon, TrangThai, GhiChu) VALUES
(1, 'ND0003', 'ND0002', '2026-10-05 08:00:00', '2026-10-12 17:00:00',
 'Chuẩn bị bài thực hành lập trình', 'Đã trả', 'Đã trả máy tính ngày 09/10/2026'),
(2, 'ND0004', 'ND0002', '2026-10-06 09:00:00', '2026-10-10 17:00:00',
 'Làm bài tập nhóm môn mạng máy tính', 'Đang mượn', 'Router đã bàn giao, hẹn trả trước 10/10/2026'),
(3, 'ND0005', NULL, '2026-10-08 10:00:00', '2026-10-15 17:00:00',
 'Thu thập số liệu cho bài thực hành', 'Chờ duyệt', 'Chưa phê duyệt và chưa bàn giao thiết bị');

INSERT IGNORE INTO CHI_TIET_PHIEU_MUON
(MaPhieuMuon, MaThietBi, TinhTrangKhiMuon, GhiChu) VALUES
(1, 'TB-MT-003', 'Máy khởi động bình thường, vỏ máy nguyên vẹn', 'Đã bàn giao và đã nhận lại'),
(2, 'TB-RTR-001', 'Hoạt động bình thường', 'Đã bàn giao kèm bộ nguồn');

INSERT IGNORE INTO PHIEU_TRA
(MaPhieuTra, MaPhieuMuon, NguoiNhan, NgayTra, GhiChu, TrangThai) VALUES
(1, 1, 'ND0002', '2026-10-09 16:30:00', 'Đã trả máy tính, nhân viên kiểm tra hoạt động bình thường', 'Bình thường');

INSERT IGNORE INTO CHI_TIET_PHIEU_TRA
(MaPhieuTra, MaPhieuMuon, MaThietBi, TinhTrangKhiTra, GhiChu) VALUES
(1, 1, 'TB-MT-003', 'Bình thường', 'Đã kiểm tra máy và dây nguồn, không ghi nhận hư hỏng');

INSERT IGNORE INTO BIEN_BAN
(MaBienBan, MaThietBi, MaNguoiDung, NgayLap, LoaiBienBan, NoiDung, HuongXuLy, TrangThai) VALUES
(1, 'TB-DO-002', 'ND0002', '2026-10-07 14:20:00', 'Hư hỏng',
 'Kết quả đo không ổn định, cần kiểm tra đầu dò và hiệu chuẩn lại.',
 'Tạm ngừng cho mượn, chuyển bộ phận phụ trách kiểm tra.', 'Đang xử lý'),
(2, 'TB-CH-001', 'ND0002', '2026-09-11 10:00:00', 'Khác',
 'Đèn chiếu có dấu hiệu giảm sáng sau thời gian sử dụng.',
 'Kiểm tra đèn và vệ sinh bộ lọc trước khi tiếp tục sử dụng.', 'Đã xử lý');

INSERT IGNORE INTO PHIEU_BAO_TRI
(MaPhieuBaoTri, MaThietBi, MaNguoiPhuTrach, NgayBaoTri, NgayHoanThanh,
 NoiDung, ChiPhi, TrangThai, GhiChu) VALUES
(1, 'TB-DO-002', 'ND0002', '2026-10-07 14:30:00', NULL,
 'Kiểm tra đầu dò và hiệu chuẩn máy đo độ dẫn điện.', 0, 'Đang bảo trì',
 'Chờ kiểm tra và báo giá chi phí'),
(2, 'TB-CH-001', 'ND0002', '2026-09-11 10:30:00', '2026-09-12 15:00:00',
 'Vệ sinh bộ lọc và kiểm tra hệ thống chiếu sáng.', 350000, 'Hoàn thành',
 'Đã kiểm tra lại trước khi đưa vào sử dụng');

INSERT IGNORE INTO QUY_DINH
(MaQuyDinh, TenQuyDinh, LoaiQuyDinh, NoiDung, NgayBanHanh, NgayBatDauApDung, TrangThai) VALUES
(1, 'Quy định mượn và trả thiết bị', 'Mượn trả',
 'Người mượn phải được phê duyệt trước khi nhận thiết bị; bảo quản thiết bị và trả theo hạn trên phiếu.',
 '2026-08-15', '2026-09-01', TRUE),
(2, 'Quy định đăng ký sử dụng phòng Lab', 'Sử dụng phòng',
 'Đăng ký trước thời gian sử dụng; không tự ý thay đổi lịch; kiểm tra sức chứa và bàn giao phòng sau buổi học.',
 '2026-08-15', '2026-09-01', TRUE),
(3, 'Quy định xử lý sự cố và vi phạm', 'Xử lý vi phạm',
 'Khi phát hiện hỏng hóc, mất thiết bị hoặc vi phạm nội quy, nhân viên lập biên bản và cập nhật trạng thái xử lý.',
 '2026-08-15', '2026-09-01', TRUE);
 

-- =========================================================
-- LUU Y NGHIEP VU:
-- 1. Kiem tra lich dang ky phong trung gio khi duyet (trong transaction).
-- 2. Kiem tra thiet bi chua duoc muon va trang thai San sang truoc khi ban giao.
-- 3. Cap nhat MaTinhTrang khi muon/tra/bao tri trong cung transaction.
-- 4. Khong chay lai file tren DB co schema cu khac biet: CREATE TABLE IF NOT EXISTS
--    khong tu dong thay doi bang da ton tai. Hay backup va migration truoc.
-- =========================================================
-- CAC TRUY VAN KIEM TRA SAU KHI CHAY SCRIPT
-- =========================================================
SHOW TABLES;

SELECT 'KHOA' AS TenBang, COUNT(*) AS SoBanGhi FROM KHOA
UNION ALL SELECT 'NGUOI_DUNG', COUNT(*) FROM NGUOI_DUNG
UNION ALL SELECT 'TAI_KHOAN', COUNT(*) FROM TAI_KHOAN
UNION ALL SELECT 'PHONG_LAB', COUNT(*) FROM PHONG_LAB
UNION ALL SELECT 'THIET_BI', COUNT(*) FROM THIET_BI
UNION ALL SELECT 'PHIEU_DANG_KY', COUNT(*) FROM PHIEU_DANG_KY
UNION ALL SELECT 'PHIEU_MUON', COUNT(*) FROM PHIEU_MUON
UNION ALL SELECT 'PHIEU_TRA', COUNT(*) FROM PHIEU_TRA
UNION ALL SELECT 'CHI_TIET_PHIEU_TRA', COUNT(*) FROM CHI_TIET_PHIEU_TRA
UNION ALL SELECT 'BIEN_BAN', COUNT(*) FROM BIEN_BAN
UNION ALL SELECT 'PHIEU_BAO_TRI', COUNT(*) FROM PHIEU_BAO_TRI
UNION ALL SELECT 'QUY_DINH', COUNT(*) FROM QUY_DINH;

-- Kiem tra dinh dang hash tai khoan demo (khong hien thi gia tri hash).
SELECT TenDangNhap,
       CASE WHEN MatKhau LIKE 'pbkdf2_sha256$%$%$%'
            THEN 'Hash PBKDF2-SHA256' ELSE 'CAN KIEM TRA HASH' END AS KiemTraMatKhau
FROM TAI_KHOAN ORDER BY TenDangNhap;

-- Kiem tra chi tiet thiet bi da tra.
SELECT pt.MaPhieuTra, pt.MaPhieuMuon, ct.MaThietBi, ct.TinhTrangKhiTra
FROM PHIEU_TRA pt LEFT JOIN CHI_TIET_PHIEU_TRA ct ON ct.MaPhieuTra = pt.MaPhieuTra
ORDER BY pt.MaPhieuTra, ct.MaThietBi;

-- Danh sach tai san va phong dang quan ly
SELECT tb.MaThietBi, tb.TenThietBi, tb.SoSerial, lt.TenLoai,
       p.TenPhong, tt.TenTinhTrang, tb.NgayNhap, tb.GiaTri
FROM THIET_BI tb
JOIN LOAI_THIET_BI lt ON lt.MaLoai = tb.MaLoai
JOIN PHONG_LAB p ON p.MaPhong = tb.MaPhong
JOIN TINH_TRANG_THIET_BI tt ON tt.MaTinhTrang = tb.MaTinhTrang
ORDER BY p.MaPhong, tb.MaThietBi;

-- Thong ke thiet bi theo phong
SELECT p.MaPhong, p.TenPhong, COUNT(tb.MaThietBi) AS SoThietBi,
       COALESCE(SUM(tb.GiaTri),0) AS TongGiaTriThamKhao
FROM PHONG_LAB p
LEFT JOIN THIET_BI tb ON tb.MaPhong = p.MaPhong
GROUP BY p.MaPhong, p.TenPhong
ORDER BY p.MaPhong;

-- Danh sach phieu muon va nguoi muon
SELECT pm.MaPhieuMuon, nd.HoTen, pm.NgayMuon, pm.NgayDuKienTra,
       pm.TrangThai, tb.TenThietBi
FROM PHIEU_MUON pm
JOIN NGUOI_DUNG nd ON nd.MaNguoiDung = pm.MaNguoiDung
LEFT JOIN CHI_TIET_PHIEU_MUON ct ON ct.MaPhieuMuon = pm.MaPhieuMuon
LEFT JOIN THIET_BI tb ON tb.MaThietBi = ct.MaThietBi
ORDER BY pm.MaPhieuMuon;

-- Kiem tra phieu dang ky phong
SELECT dk.MaDangKy, nd.HoTen, p.TenPhong, dk.NgaySuDung,
       dk.GioBatDau, dk.GioKetThuc, dk.TrangThai
FROM PHIEU_DANG_KY dk
JOIN NGUOI_DUNG nd ON nd.MaNguoiDung = dk.MaNguoiDung
JOIN PHONG_LAB p ON p.MaPhong = dk.MaPhong
ORDER BY dk.NgaySuDung, dk.GioBatDau;